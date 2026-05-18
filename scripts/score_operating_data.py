import csv
from collections import defaultdict
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ANALYSIS = ROOT / "analysis"
OUTPUTS = ANALYSIS / "outputs"
OUTPUTS.mkdir(parents=True, exist_ok=True)


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fieldnames):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


catalog = {row["product_id"]: row for row in read_csv(DATA / "product_catalog.csv")}
sales = read_csv(DATA / "sales_daily.csv")
events = read_csv(DATA / "touchpoint_events.csv")
incidents = read_csv(DATA / "data_quality_incidents.csv")
actions = {row["product_id"]: row for row in read_csv(DATA / "recommended_actions.csv")}

sales_by_product = defaultdict(list)
for row in sales:
    sales_by_product[row["product_id"]].append(row)

event_by_product = defaultdict(list)
for row in events:
    event_by_product[row["product_id"]].append(row)

incident_by_product = defaultdict(list)
for row in incidents:
    incident_by_product[row["product_id"]].append(row)


def average(values):
    return sum(values) / len(values) if values else 0


def pct_change(first, last):
    return ((last - first) / first) * 100 if first else 0


score_rows = []
for product_id, product in catalog.items():
    rows = sorted(sales_by_product[product_id], key=lambda r: r["date"])
    first_30 = rows[:30]
    last_30 = rows[-30:]
    revenue_120 = sum(float(r["revenue"]) for r in rows)
    revenue_first = sum(float(r["revenue"]) for r in first_30)
    revenue_last = sum(float(r["revenue"]) for r in last_30)
    growth = pct_change(revenue_first, revenue_last)
    avg_conversion = average([float(r["conversion_rate"]) for r in rows])
    sample_to_order = sum(int(r["orders"]) for r in rows) / max(sum(int(r["sample_requests"]) for r in rows), 1)
    avg_margin = average([float(r["gross_margin_rate"]) for r in rows])
    avg_return = average([float(r["return_rate"]) for r in rows])
    engagement = average([float(e["engagement_score"]) for e in event_by_product[product_id]])
    pipeline = sum(float(e["estimated_pipeline_value"]) for e in event_by_product[product_id])
    high_incidents = sum(1 for i in incident_by_product[product_id] if i["severity"] == "High" and i["status"] != "Resolved")
    open_incidents = sum(1 for i in incident_by_product[product_id] if i["status"] != "Resolved")
    affected_rows = sum(int(i["affected_rows"]) for i in incident_by_product[product_id] if i["status"] != "Resolved")
    inventory = float(product["inventory_readiness"])
    action = actions[product_id]
    effort = float(action["effort_hours"])
    expected_lift = float(action["expected_lift_pct"])

    revenue_score = min(revenue_120 / 600000, 1) * 18
    growth_score = max(min((growth + 20) / 60, 1), 0) * 17
    conversion_score = min(avg_conversion / 0.035, 1) * 14
    engagement_score = min(engagement / 90, 1) * 12
    margin_score = min(avg_margin / 0.65, 1) * 11
    sample_score = min(sample_to_order / 0.22, 1) * 10
    readiness_score = min(inventory / 95, 1) * 8
    lift_score = min(expected_lift / 18, 1) * 6
    effort_penalty = min(effort / 50, 1) * 5
    quality_penalty = high_incidents * 4.5 + open_incidents * 1.5 + min(affected_rows / 400, 5)
    return_penalty = min(avg_return / 0.12, 1) * 4

    score = revenue_score + growth_score + conversion_score + engagement_score + margin_score + sample_score + readiness_score + lift_score - effort_penalty - quality_penalty - return_penalty
    score = max(0, min(100, score))
    trust_score = max(0, 100 - quality_penalty * 5)
    decision_lane = action["lane"]
    if trust_score < 70:
        decision_lane = "Fix data trust"
    elif inventory < 68:
        decision_lane = "Protect availability"
    elif growth > 12 and engagement > 72:
        decision_lane = "Scale demand"

    score_rows.append(
        {
            "product_id": product_id,
            "product_name": product["product_name"],
            "brand": product["brand"],
            "category": product["category"],
            "region": product["region"],
            "touchpoint": product["primary_touchpoint"],
            "relevance_score": round(score, 1),
            "trust_score": round(trust_score, 1),
            "revenue_120d": round(revenue_120, 2),
            "revenue_growth_pct": round(growth, 1),
            "conversion_rate": round(avg_conversion, 4),
            "sample_to_order_rate": round(sample_to_order, 4),
            "engagement_score": round(engagement, 1),
            "inventory_readiness": round(inventory, 1),
            "open_quality_issues": open_incidents,
            "estimated_pipeline_value": round(pipeline, 2),
            "expected_lift_pct": expected_lift,
            "effort_hours": int(effort),
            "decision_lane": decision_lane,
            "recommendation": action["recommendation"],
            "owner": action["owner"],
        }
    )

score_rows.sort(key=lambda r: float(r["relevance_score"]), reverse=True)
for rank, row in enumerate(score_rows, start=1):
    row["rank"] = rank

fields = [
    "rank",
    "product_id",
    "product_name",
    "brand",
    "category",
    "region",
    "touchpoint",
    "relevance_score",
    "trust_score",
    "revenue_120d",
    "revenue_growth_pct",
    "conversion_rate",
    "sample_to_order_rate",
    "engagement_score",
    "inventory_readiness",
    "open_quality_issues",
    "estimated_pipeline_value",
    "expected_lift_pct",
    "effort_hours",
    "decision_lane",
    "recommendation",
    "owner",
]

write_csv(OUTPUTS / "product_relevance_scores.csv", score_rows, fields)
write_csv(OUTPUTS / "priority_queue.csv", score_rows[:15], fields)

summary = []
for system in sorted(set(i["system"] for i in incidents)):
    system_rows = [i for i in incidents if i["system"] == system]
    open_rows = [i for i in system_rows if i["status"] != "Resolved"]
    high_open = [i for i in open_rows if i["severity"] == "High"]
    summary.append(
        {
            "system": system,
            "incident_count": len(system_rows),
            "open_count": len(open_rows),
            "high_open_count": len(high_open),
            "affected_rows_open": sum(int(i["affected_rows"]) for i in open_rows),
            "oldest_open_days": max([int(i["days_open"]) for i in open_rows] or [0]),
        }
    )

write_csv(
    OUTPUTS / "data_quality_summary.csv",
    summary,
    ["system", "incident_count", "open_count", "high_open_count", "affected_rows_open", "oldest_open_days"],
)

top = score_rows[0]
low_trust = sorted(score_rows, key=lambda r: float(r["trust_score"]))[0]
total_revenue = sum(float(r["revenue_120d"]) for r in score_rows)
avg_growth = average([float(r["revenue_growth_pct"]) for r in score_rows])
avg_trust = average([float(r["trust_score"]) for r in score_rows])
queue_revenue = sum(float(r["revenue_120d"]) for r in score_rows[:15])

(ANALYSIS / "executive_findings.md").write_text(
    "# Executive Findings\n\n"
    "## What I analyzed\n\n"
    "I modeled a multi-brand design-commerce product portfolio across product master data, 120 days of sales signals, touchpoint events, data quality incidents, and action candidates.\n\n"
    "## Findings\n\n"
    f"- The top ranked opportunity is {top['product_name']} with a relevance score of {top['relevance_score']} and {top['revenue_growth_pct']} percent 120-day growth.\n"
    f"- The top 15 queue represents ${queue_revenue:,.0f} of modeled 120-day revenue, which is {queue_revenue / total_revenue:.1%} of portfolio revenue.\n"
    f"- Average data trust across the scored portfolio is {avg_trust:.1f}; the lowest trust product is {low_trust['product_name']} with {low_trust['open_quality_issues']} open quality issues.\n"
    f"- Average product revenue growth is {avg_growth:.1f} percent, but high growth without inventory readiness or data trust is routed away from scale decisions.\n\n"
    "## Recommendation\n\n"
    "Use the relevance queue as a weekly decision artifact: scale high-trust products with demand signals, fix product records that block executive reporting, and protect availability before amplifying demand.\n"
)

(ANALYSIS / "methodology.md").write_text(
    "# Methodology\n\n"
    "The score is a transparent heuristic rather than a production machine learning model. It combines commercial traction, customer engagement, product readiness, margin quality, and data trust.\n\n"
    "Inputs include revenue growth, conversion rate, sample-to-order rate, engagement score, gross margin, inventory readiness, expected lift, action effort, unresolved data quality incidents, affected rows, and return rate.\n\n"
    "Synthetic data was generated with deterministic random seeds. The distributions model a design-commerce environment with premium product categories, trade showrooms, digital catalog behavior, sample requests, sales rep motion, and source-system quality issues.\n"
)

(ANALYSIS / "analysis_plan.md").write_text(
    "# Analysis Plan\n\n"
    "1. Reconcile product master data to sales, touchpoint, action, and data quality records.\n"
    "2. Score every product using relevance, trust, readiness, and actionability inputs.\n"
    "3. Route each product into one of four decision lanes: scale demand, fix data trust, improve conversion, or protect availability.\n"
    "4. Publish a weekly queue and executive brief for merchandising, sales, product, and data stakeholders.\n"
)

print(f"Scored {len(score_rows)} products. Top opportunity: {top['product_name']} at {top['relevance_score']}.")
