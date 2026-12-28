const $ = id => document.getElementById(id);
const charts = {};
const el = (tag, text, cls) => { const n = document.createElement(tag); n.textContent = text ?? "n/a"; if (cls) n.className = cls; return n; };

async function getJSON(url) {
  $("message").className = "alert alert-info";
  $("message").textContent = "Loading...";
  try {
    const response = await fetch(url);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    $("message").className = ""; $("message").textContent = "";
    return data;
  } catch (error) {
    $("message").className = "alert alert-danger";
    $("message").textContent = error.message || "Could not load data. Try again.";
    throw error;
  }
}

function draw(id, labels, series, type = "line") {
  charts[id]?.destroy();
  const colors = ["#f2b134", "#6db3ff", "#c79bff"];
  charts[id] = new Chart($(id), { type, data: { labels, datasets: series.map(([label, data], i) =>
    ({ label, data, borderColor: colors[i], backgroundColor: colors[i], borderWidth: 2, pointRadius: 0 })) },
    options: { maintainAspectRatio: false, animation: false, interaction: { mode: "index", intersect: false },
      scales: { x: { ticks: { maxTicksLimit: 8, color: "#9fb0c8" } }, y: { ticks: { color: "#9fb0c8" }, grid: { color: "#22344f" } } },
      plugins: { legend: { labels: { color: "#e8eef6" } } } } });
}

function cards(id, list) {
  $(id).replaceChildren(...list.map(([label, value, note]) => {
    const box = el("div", ""); box.append(el("span", label), el("b", value));
    if (note) box.append(el("small", note));
    return box;
  }));
}

if (document.querySelector('[data-page="dashboard"]')) {
  let symbol = new URLSearchParams(location.search).get("symbol") || "TCS.NS";
  let period = "6mo", latest = 0;

  async function load() {
    const request = ++latest;
    document.querySelectorAll("[data-period]").forEach(b => b.classList.toggle("active", b.dataset.period === period));
    const data = await getJSON(`/api/chart/${encodeURIComponent(symbol)}?period=${period}`);
    if (request !== latest) return;
    const rows = data.rows, last = rows.at(-1), prev = rows.at(-2) || last;
    const diff = last.close - prev.close;
    const col = key => rows.map(r => r[key]);
    $("symbol").textContent = data.symbol;
    $("price").textContent = last.close.toLocaleString();
    $("change").textContent = `${diff >= 0 ? "+" : ""}${diff.toFixed(2)} (${(diff / prev.close * 100).toFixed(2)}%) on ${last.date}`;
    $("change").className = diff >= 0 ? "up" : "down";
    const ret = (last.close / rows[0].close - 1) * 100;
    cards("stats", [["Highest", Math.max(...col("high"))], ["Lowest", Math.min(...col("low"))],
      ["Latest volume", last.volume.toLocaleString()], ["Change over period", ret.toFixed(2) + "%"],
      ["Trend", last.close >= last.sma20 ? "Above average" : "Below average", "Compared with the 20-day average"]]);
    draw("priceChart", col("date"), [["Close", col("close")], ["SMA 20", col("sma20")], ["EMA 20", col("ema20")]]);
    draw("volumeChart", col("date"), [["Volume", col("volume")]], "bar");
    draw("rsiChart", col("date"), [["RSI", col("rsi")]]);
    draw("macdChart", col("date"), [["MACD", col("macd")], ["Signal", col("signal")]]);
    cards("indicators", Object.entries(data.indicators).map(([k, v]) => [k, v.value, v.meaning]));
    $("rows").replaceChildren(...rows.slice(-10).reverse().map(r => {
      const tr = el("tr", "");
      tr.append(...["date", "open", "high", "low", "close", "volume"].map(k => el("td", r[k])));
      return tr;
    }));
  }

  $("periods").onclick = e => { if (e.target.dataset.period) { period = e.target.dataset.period; load(); } };
  $("search").onsubmit = async e => {
    e.preventDefault();
    const { results } = await getJSON(`/api/search?q=${encodeURIComponent($("query").value)}`);
    if (!results.length) $("message").textContent = "No matching stock. Try another name.";
    $("results").replaceChildren(...results.map(r => {
      const button = el("button", `${r.symbol}: ${r.name} (${r.exchange})`, "list-group-item list-group-item-action");
      button.onclick = () => { symbol = r.symbol; $("results").replaceChildren(); load(); };
      return button;
    }));
  };
  load();
}

if (document.querySelector('[data-page="prediction"]')) {
  $("predictForm").onsubmit = async e => {
    e.preventDefault();
    const button = e.target.querySelector("button");
    button.disabled = true;
    try {
      const d = await getJSON(`/api/predict/${encodeURIComponent($("ticker").value.trim())}?days=${$("days").value}`);
      cards("scores", [["Last close", d.last_close], ["Predicted price", d.predicted_price, `${d.days_ahead} trading days ahead`],
        ["MAE", d.test_scores.MAE, "Average mistake"], ["MAE with no change", d.test_scores.MAE_if_price_unchanged, "Simple guess to beat"],
        ["RMSE", d.test_scores.RMSE], ["R²", d.test_scores.R2]]);
      const rows = d.actual_vs_predicted;
      draw("testChart", rows.map(r => r.made_on), [["Actual", rows.map(r => r.actual)], ["Predicted", rows.map(r => r.predicted)]]);
    } finally { button.disabled = false; }
  };
}
