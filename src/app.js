const paths = {
  scores: "analysis/outputs/product_relevance_scores.csv",
  queue: "analysis/outputs/priority_queue.csv",
  quality: "analysis/outputs/data_quality_summary.csv",
};

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

const number = new Intl.NumberFormat("en-US");

function parseCsv(text) {
  const rows = [];
  let current = "";
  let row = [];
  let quoted = false;

  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    const next = text[index + 1];
    if (char === '"' && quoted && next === '"') {
      current += char;
      index += 1;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === "," && !quoted) {
      row.push(current);
      current = "";
    } else if ((char === "\n" || char === "\r") && !quoted) {
      if (char === "\r" && next === "\n") {
        index += 1;
      }
      row.push(current);
      if (row.some((cell) => cell !== "")) {
        rows.push(row);
      }
      row = [];
      current = "";
    } else {
      current += char;
    }
  }

  if (current || row.length) {
    row.push(current);
    rows.push(row);
  }

  const headers = rows.shift();
  return rows.map((cells) => Object.fromEntries(headers.map((header, index) => [header, cells[index] ?? ""])));
}

async function loadCsv(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Unable to load ${path}`);
  }
  return parseCsv(await response.text());
}

function sum(rows, key) {
  return rows.reduce((total, row) => total + Number(row[key]), 0);
}

function average(rows, key) {
  return rows.length ? sum(rows, key) / rows.length : 0;
}

function groupBy(rows, key) {
  return rows.reduce((groups, row) => {
    const value = row[key];
    groups[value] = groups[value] || [];
    groups[value].push(row);
    return groups;
  }, {});
}

function renderMetrics(scores, queue) {
  const portfolioRevenue = sum(scores, "revenue_120d");
  const avgGrowth = average(scores, "revenue_growth_pct");
  const avgRelevance = average(scores, "relevance_score");
  const avgTrust = average(scores, "trust_score");
  const queueRevenue = sum(queue, "revenue_120d");

  const metrics = [
    ["Portfolio revenue", currency.format(portfolioRevenue), `${queue.length} products queued`],
    ["Avg growth", `${avgGrowth.toFixed(1)}%`, "120-day modeled trend"],
    ["Relevance score", avgRelevance.toFixed(1), `${currency.format(queueRevenue)} in priority queue`],
    ["Data trust", avgTrust.toFixed(1), "Score after open quality risk"],
  ];

  document.querySelector("#metric-grid").innerHTML = metrics
    .map(([label, value, note]) => `<article class="metric-card"><span>${label}</span><strong>${value}</strong><em>${note}</em></article>`)
    .join("");
}

function renderCategoryBars(scores) {
  const grouped = groupBy(scores, "category");
  const rows = Object.entries(grouped)
    .map(([category, items]) => ({
      category,
      score: average(items, "relevance_score"),
      revenue: sum(items, "revenue_120d"),
    }))
    .sort((a, b) => b.score - a.score);
  const maxScore = Math.max(...rows.map((row) => row.score));

  document.querySelector("#category-bars").innerHTML = rows
    .map(
      (row) => `
        <div class="bar-row">
          <header><strong>${row.category}</strong><span>${row.score.toFixed(1)} score, ${currency.format(row.revenue)}</span></header>
          <div class="bar-track"><div class="bar-fill" style="width:${(row.score / maxScore) * 100}%"></div></div>
        </div>
      `,
    )
    .join("");
}

function renderLaneMix(queue) {
  const grouped = groupBy(queue, "decision_lane");
  const rows = Object.entries(grouped)
    .map(([lane, items]) => ({ lane, count: items.length, revenue: sum(items, "revenue_120d") }))
    .sort((a, b) => b.count - a.count);
  const maxCount = Math.max(...rows.map((row) => row.count));

  document.querySelector("#lane-list").innerHTML = rows
    .map(
      (row) => `
        <div class="lane-row">
          <header><strong>${row.lane}</strong><span>${row.count} products</span></header>
          <div class="lane-track"><div class="lane-fill" style="width:${(row.count / maxCount) * 100}%"></div></div>
        </div>
      `,
    )
    .join("");
}

function renderQueue(queue) {
  document.querySelector("#priority-table").innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Rank</th>
          <th>Product</th>
          <th>Score</th>
          <th>Revenue</th>
          <th>Growth</th>
          <th>Lane</th>
          <th>Owner</th>
        </tr>
      </thead>
      <tbody>
        ${queue
          .map(
            (row) => `
              <tr>
                <td>${row.rank}</td>
                <td class="product-cell"><strong>${row.product_name}</strong><span>${row.brand} | ${row.category} | ${row.region}</span></td>
                <td><span class="score-pill">${row.relevance_score}</span></td>
                <td>${currency.format(Number(row.revenue_120d))}</td>
                <td>${Number(row.revenue_growth_pct).toFixed(1)}%</td>
                <td><span class="tag">${row.decision_lane}</span></td>
                <td>${row.owner}</td>
              </tr>
            `,
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function renderMemo(queue) {
  const top = queue[0];
  const trustRisk = queue.find((row) => Number(row.trust_score) < 75) || queue[queue.length - 1];
  const highestLift = [...queue].sort((a, b) => Number(b.expected_lift_pct) - Number(a.expected_lift_pct))[0];

  document.querySelector("#action-memo").innerHTML = `
    <div class="memo-list">
      <div class="memo-item">
        <strong>Scale first</strong>
        <span>${top.product_name} combines ${top.relevance_score} relevance, ${top.revenue_growth_pct}% growth, and ${top.engagement_score} engagement.</span>
      </div>
      <div class="memo-item">
        <strong>Validate before scaling</strong>
        <span>${trustRisk.product_name} has a ${trustRisk.trust_score} trust score and ${trustRisk.open_quality_issues} open source issues.</span>
      </div>
      <div class="memo-item">
        <strong>Best action leverage</strong>
        <span>${highestLift.product_name} has ${highestLift.expected_lift_pct}% expected lift for ${highestLift.effort_hours} hours of effort.</span>
      </div>
    </div>
  `;
}

function renderQuality(quality) {
  const maxOpen = Math.max(...quality.map((row) => Number(row.open_count)));
  document.querySelector("#quality-list").innerHTML = quality
    .map(
      (row) => `
        <div class="quality-row">
          <header><strong>${row.system}</strong><span>${row.open_count} open, ${row.high_open_count} high</span></header>
          <div class="quality-track"><div class="quality-fill" style="width:${(Number(row.open_count) / maxOpen) * 100}%"></div></div>
          <p>${number.format(Number(row.affected_rows_open))} affected rows, oldest open item ${row.oldest_open_days} days.</p>
        </div>
      `,
    )
    .join("");
}

function renderInsightBrief(queue, quality) {
  const top = queue[0];
  const trustOpen = sum(quality, "open_count");
  const highOpen = sum(quality, "high_open_count");
  const revenueAtStake = sum(queue.slice(0, 5), "revenue_120d");
  const laneCounts = groupBy(queue, "decision_lane");
  const leadingLane = Object.entries(laneCounts).sort((a, b) => b[1].length - a[1].length)[0][0];

  document.querySelector("#insight-brief").innerHTML = `
    <p><strong>This week, the portfolio review should start with ${top.product_name}.</strong> It is the clearest demand acceleration candidate in the modeled queue, with ${top.relevance_score} relevance and ${currency.format(Number(top.revenue_120d))} in 120-day revenue.</p>
    <p>The top five opportunities represent ${currency.format(revenueAtStake)} in modeled revenue. The dominant decision lane is <strong>${leadingLane}</strong>, which means the business should align merchandising, sales follow-up, and source-system readiness before adding more reporting.</p>
    <p>Data ownership remains part of the strategy decision. There are ${trustOpen} open quality issues across source systems, including ${highOpen} high-severity issues that could distort brand, category, region, or revenue cuts in executive dashboards.</p>
  `;
}

function wireTabs() {
  const buttons = [...document.querySelectorAll(".tab-button")];
  const surfaces = [...document.querySelectorAll(".surface")];
  const title = document.querySelector("#page-title");

  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      buttons.forEach((item) => item.classList.toggle("is-active", item === button));
      surfaces.forEach((surface) => surface.classList.toggle("is-visible", surface.id === button.dataset.target));
      title.textContent = button.textContent;
    });
  });
}

async function init() {
  wireTabs();
  const [scores, queue, quality] = await Promise.all([loadCsv(paths.scores), loadCsv(paths.queue), loadCsv(paths.quality)]);
  renderMetrics(scores, queue);
  renderCategoryBars(scores);
  renderLaneMix(queue);
  renderQueue(queue);
  renderMemo(queue);
  renderQuality(quality);
  renderInsightBrief(queue, quality);
}

init().catch((error) => {
  document.querySelector(".content-area").innerHTML = `<section class="panel"><h2>Data load failed</h2><p>${error.message}</p></section>`;
});
