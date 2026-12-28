(() => {
  const byId = id => document.getElementById(id);
  const make = (tag, text) => { const n = document.createElement(tag); n.textContent = text ?? "n/a"; return n; };
  const say = (text, type = "info") => { byId("note").className = text ? `alert alert-${type}` : ""; byId("note").textContent = text; };

  async function call(url, options) {
    say("Loading...");
    try {
      const response = await fetch(url, options);
      const data = await response.json();
      if (!response.ok) throw new Error(data.error);
      say("");
      return data;
    } catch (error) { say(error.message || "Something went wrong. Try again.", "danger"); throw error; }
  }

  async function loadList() {
    const { rows } = await call("/api/watchlist");
    if (!rows.length) say("No stocks yet. Add a ticker to start.");
    byId("watchRows").replaceChildren(...rows.map(r => {
      const tr = make("tr", ""), link = make("a", r.symbol), button = make("button", "Remove");
      link.href = `/dashboard?symbol=${encodeURIComponent(r.symbol)}`;
      button.className = "btn btn-sm btn-outline-danger";
      button.onclick = async () => { await call(`/api/watchlist/${encodeURIComponent(r.symbol)}`, { method: "DELETE" }); loadList(); };
      const first = make("td", ""), last = make("td", "");
      first.append(link); last.append(button);
      tr.append(first, make("td", r.price), make("td", r.change), make("td", r.month), last);
      return tr;
    }));
  }

  if (byId("addForm")) {
    byId("addForm").onsubmit = async e => {
      e.preventDefault();
      await call("/api/watchlist", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbol: byId("addSymbol").value }) });
      e.target.reset(); say("Stock added.", "success"); loadList();
    };
    loadList();
  }

  if (byId("reportForm")) {
    byId("reportForm").onsubmit = async e => {
      e.preventDefault();
      byId("reportArea").hidden = true;
      const symbol = encodeURIComponent(byId("reportSymbol").value.trim().toUpperCase());
      const data = await call(`/api/indicators/${symbol}`);
      byId("summary").replaceChildren(...Object.entries(data.indicators).map(([key, item]) => {
        const box = make("div", ""); box.append(make("span", key), make("b", item.value), make("small", item.meaning)); return box;
      }));
      for (const [id, kind] of [["csv", "csv"], ["txt", "report"], ["png", "chart"]]) byId(id).href = `/download/${kind}/${symbol}`;
      byId("reportArea").hidden = false;
      const info = await call(`/api/company/${symbol}`);
      byId("companyName").textContent = info.name;
      byId("companyMeta").textContent = [info.sector, info.industry, info.country, info.currency].filter(Boolean).join(", ");
      byId("companySummary").textContent = info.summary;
    };
  }
})();
