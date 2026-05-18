import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ANALYSIS = ROOT / "analysis"
OUTPUTS = ANALYSIS / "outputs"
random.seed(1889)

brands = ["Heritage Textiles", "Modern Wallcovering", "Custom Floorcovering", "Studio Paint", "Editorial Shop"]
categories = ["Fabric", "Wallpaper", "Trim", "Rug", "Paint", "Furniture"]
regions = ["Northeast", "Southeast", "Midwest", "Southwest", "West"]
touchpoints = ["Trade showroom", "Digital catalog", "Sales rep", "Sample library"]
segments = ["Residential designer", "Hospitality", "Retail partner", "Architect", "Luxury homeowner"]
owners = ["Merchandising", "Sales", "Data Insights", "Product", "Showroom Ops"]
collections = [
    "Archive Revival",
    "Atelier Stripe",
    "Botanical Study",
    "Contract Essentials",
    "Color Lab",
    "Pattern House",
    "Heritage Edit",
    "Studio Neutrals",
]


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def clamp(value, low, high):
    return max(low, min(high, value))


products = []
for i in range(1, 49):
    category = categories[(i + random.randint(0, 5)) % len(categories)]
    brand = brands[(i * 2 + random.randint(0, 3)) % len(brands)]
    launch_month = random.choice(["2025-09", "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03"])
    readiness = round(clamp(random.gauss(82, 12), 46, 99), 1)
    price_tier = random.choice(["Core", "Premium", "Ultra"])
    margin = {"Core": random.uniform(0.42, 0.52), "Premium": random.uniform(0.50, 0.62), "Ultra": random.uniform(0.58, 0.68)}[price_tier]
    products.append(
        {
            "product_id": f"PRD{i:03d}",
            "product_name": f"{random.choice(collections)} {category} {i:02d}",
            "brand": brand,
            "category": category,
            "collection": random.choice(collections),
            "region": random.choice(regions),
            "primary_touchpoint": random.choice(touchpoints),
            "launch_month": launch_month,
            "price_tier": price_tier,
            "margin_band": round(margin, 3),
            "inventory_readiness": readiness,
            "target_segment": random.choice(segments),
            "merchant_owner": random.choice(owners),
        }
    )

write_csv(
    DATA / "product_catalog.csv",
    products,
    [
        "product_id",
        "product_name",
        "brand",
        "category",
        "collection",
        "region",
        "primary_touchpoint",
        "launch_month",
        "price_tier",
        "margin_band",
        "inventory_readiness",
        "target_segment",
        "merchant_owner",
    ],
)

start = date(2026, 1, 1)
daily_rows = []
for product in products:
    base_revenue = {"Core": 2100, "Premium": 3400, "Ultra": 4700}[product["price_tier"]]
    category_factor = {"Fabric": 1.22, "Wallpaper": 1.08, "Trim": 0.74, "Rug": 1.35, "Paint": 0.66, "Furniture": 1.48}[product["category"]]
    touch_factor = {"Trade showroom": 1.18, "Digital catalog": 1.05, "Sales rep": 1.12, "Sample library": 0.92}[product["primary_touchpoint"]]
    trend = random.uniform(-0.0018, 0.0038)
    for day in range(120):
        current = start + timedelta(days=day)
        weekday = 1.08 if current.weekday() in (1, 2, 3) else 0.92
        seasonal = 1 + 0.11 * math.sin(day / 14)
        readiness_drag = 0.72 + float(product["inventory_readiness"]) / 220
        noise = random.uniform(0.86, 1.17)
        revenue = base_revenue * category_factor * touch_factor * weekday * seasonal * readiness_drag * (1 + trend * day) * noise
        sample_requests = max(4, int(revenue / random.uniform(380, 760)))
        showroom_quotes = max(1, int(sample_requests * random.uniform(0.18, 0.54)))
        orders = max(1, int(showroom_quotes * random.uniform(0.16, 0.42)))
        site_views = max(80, int(sample_requests * random.uniform(28, 72)))
        trade_visits = max(5, int(sample_requests * random.uniform(1.4, 4.2)))
        conversion_rate = orders / max(site_views, 1)
        return_rate = clamp(random.gauss(0.035, 0.018), 0.006, 0.12)
        daily_rows.append(
            {
                "date": current.isoformat(),
                "product_id": product["product_id"],
                "revenue": round(revenue, 2),
                "orders": orders,
                "sample_requests": sample_requests,
                "site_views": site_views,
                "showroom_quotes": showroom_quotes,
                "trade_account_visits": trade_visits,
                "conversion_rate": round(conversion_rate, 4),
                "gross_margin_rate": product["margin_band"],
                "return_rate": round(return_rate, 4),
            }
        )

write_csv(
    DATA / "sales_daily.csv",
    daily_rows,
    [
        "date",
        "product_id",
        "revenue",
        "orders",
        "sample_requests",
        "site_views",
        "showroom_quotes",
        "trade_account_visits",
        "conversion_rate",
        "gross_margin_rate",
        "return_rate",
    ],
)

event_rows = []
event_types = ["launch", "sample spike", "showroom feature", "stockout risk", "collection story", "sales enablement"]
for i in range(1, 421):
    product = random.choice(products)
    event_type = random.choice(event_types)
    engagement = clamp(random.gauss(68, 18), 18, 98)
    if event_type in ("sample spike", "showroom feature", "launch"):
        engagement += random.uniform(4, 12)
    event_rows.append(
        {
            "event_id": f"EVT{i:04d}",
            "event_date": (start + timedelta(days=random.randint(0, 119))).isoformat(),
            "product_id": product["product_id"],
            "touchpoint": random.choice(touchpoints),
            "event_type": event_type,
            "engagement_score": round(clamp(engagement, 0, 100), 1),
            "estimated_pipeline_value": round(random.uniform(2500, 42000), 2),
        }
    )

write_csv(
    DATA / "touchpoint_events.csv",
    event_rows,
    ["event_id", "event_date", "product_id", "touchpoint", "event_type", "engagement_score", "estimated_pipeline_value"],
)

incident_rows = []
systems = ["Snowflake mart", "Postgres commerce", "SQL Server ERP", "Power BI semantic model"]
fields = ["category", "brand", "region", "revenue", "inventory_status", "touchpoint"]
for i in range(1, 161):
    product = random.choice(products)
    severity = random.choices(["Low", "Medium", "High"], weights=[42, 38, 20])[0]
    incident_rows.append(
        {
            "incident_id": f"DQ{i:04d}",
            "opened_date": (start + timedelta(days=random.randint(0, 119))).isoformat(),
            "product_id": product["product_id"],
            "system": random.choice(systems),
            "field": random.choice(fields),
            "severity": severity,
            "status": random.choices(["Open", "In review", "Resolved"], weights=[20, 28, 52])[0],
            "days_open": random.randint(1, 28) if severity != "Low" else random.randint(1, 12),
            "affected_rows": random.randint(8, 420) if severity == "High" else random.randint(3, 140),
        }
    )

write_csv(
    DATA / "data_quality_incidents.csv",
    incident_rows,
    ["incident_id", "opened_date", "product_id", "system", "field", "severity", "status", "days_open", "affected_rows"],
)

action_rows = []
lanes = ["Scale demand", "Fix data trust", "Improve conversion", "Protect availability"]
for i, product in enumerate(products, start=1):
    lane = random.choice(lanes)
    action = {
        "Scale demand": "Increase showroom and digital merchandising for a high-relevance product family.",
        "Fix data trust": "Resolve source mismatches before this product enters recurring executive reporting.",
        "Improve conversion": "Tighten sample follow-up and sales enablement for high-interest, low-order traffic.",
        "Protect availability": "Review replenishment and substitute options before demand is accelerated.",
    }[lane]
    action_rows.append(
        {
            "action_id": f"ACT{i:04d}",
            "product_id": product["product_id"],
            "recommendation": action,
            "owner": random.choice(owners),
            "lane": lane,
            "effort_hours": random.randint(8, 46),
            "expected_lift_pct": round(random.uniform(4.5, 18.5), 1),
            "status": random.choice(["Proposed", "In review", "Queued"]),
        }
    )

write_csv(
    DATA / "recommended_actions.csv",
    action_rows,
    ["action_id", "product_id", "recommendation", "owner", "lane", "effort_hours", "expected_lift_pct", "status"],
)

(DATA / "synthetic_operating_data.csv").write_text(
    "dataset,row_count,grain\n"
    f"product_catalog,{len(products)},product\n"
    f"sales_daily,{len(daily_rows)},product-day\n"
    f"touchpoint_events,{len(event_rows)},event\n"
    f"data_quality_incidents,{len(incident_rows)},incident\n"
    f"recommended_actions,{len(action_rows)},product-action\n"
)

print(f"Generated {len(products)} products, {len(daily_rows)} daily rows, {len(event_rows)} events, and {len(incident_rows)} data quality incidents.")
