import { api } from "../api.js";
import { state } from "../state.js";
import { formatBeijingTime } from "../components/time.js";
import { loading, sectionTitle } from "../components/layout.js";
import { probabilityGrid } from "../components/probability.js";
import { scorelineList } from "../components/scorelines.js";
import { vipGate } from "../components/vipGate.js";

function metaLine(data, meta) {
  return `
    <div class="kickoff">
      ${data.model_version || ""} · ${formatBeijingTime(data.data_updated_at || data.generated_at, "Update time unavailable")} · ${meta?.source || ""}
    </div>
  `;
}

function vipSection(data) {
  return `
    <section class="card">
      <h2>VIP data</h2>
      <div class="prob-grid">
        <div class="prob-box"><div class="prob-label">Over 2.5 goals</div><div class="prob-value">${percent(data.over25)}</div></div>
        <div class="prob-box"><div class="prob-label">Both teams to score</div><div class="prob-value">${percent(data.btts)}</div></div>
        <div class="prob-box"><div class="prob-label">Market edge</div><div class="prob-value">${data.market_edge ? "Yes" : "-"}</div></div>
      </div>
      <h3>Top 15 scorelines</h3>
      ${scorelineList(data.top_scorelines || [], 15)}
    </section>
  `;
}

const percent = x => Number.isFinite(x) ? (x * 100).toFixed(1) + "%" : "—";

export function method(data) {
  if (data.prediction_mode === "model_only") return "Model-only forecast";
  if (data.prediction_mode === "market_only") return "Market baseline";
  const w = data.model_weight;
  return data.prediction_mode === "blended" && Number.isFinite(w) && w >= 0 && w <= 1
    ? "Model weight in market blend · " + percent(w) : "";
}

const requests = new WeakMap();
export async function renderPrediction(root, fixtureId) {
  const key = Symbol(), route = window.location.hash, token = state.sessionToken;
  requests.set(root, key);
  const current = () => requests.get(root) === key && window.location.hash === route && token === state.sessionToken;
  root.innerHTML = loading("Loading forecast...");
  const login = '<p role="alert">Please sign in again to continue.</p>';
  function gate(box) {
    box.innerHTML = vipGate("Unlock the full forecast with a VIP code");
    box.querySelectorAll("[data-route]").forEach(b => b.onclick = () => { window.location.hash = b.dataset.route; });
  }
  function failed(box, e, retry) {
    if (!current()) return;
    if (e.status === 401) { box.innerHTML = login; return; }
    if (e.status === 403 && e.code === "vip_required") return gate(box);
    box.innerHTML = '<p role="alert">Temporarily unavailable. <button>Retry</button></p>';
    box.querySelector("button").onclick = retry;
  }
  let basic;
  try {
    basic = await api.prediction(fixtureId, state.userId, state.sessionToken);
  } catch (e) {
    failed(root, e, () => renderPrediction(root, fixtureId));
    return;
  }
  if (!current()) return;
  const { data, meta } = basic;
  root.innerHTML = sectionTitle(data.home_team + " vs " + data.away_team) +
    '<section class="card">' + method(data) + metaLine(data, meta) + probabilityGrid(data.probabilities || {}) +
    '</section><section class="card"><h2>Most likely scores</h2>' +
    scorelineList(data.top_scorelines || [], 3) + '</section><div data-vip></div>';
  const box = root.querySelector("[data-vip]");
  function show(detail) {
    box.innerHTML = vipSection(detail) + '<section class="card"><h2>AI analysis</h2><div data-ai><button>Show analysis</button></div></section>';
    const panel = box.querySelector("[data-ai]");
    async function expand() {
      if (!current()) return;
      panel.innerHTML = loading("Generating analysis...");
      try {
        const result = await api.analysis(fixtureId, state.userId, token);
        if (!result.data?.analysis) throw new Error("Empty response");
        if (current()) panel.textContent = result.data.analysis;
      } catch (e) { failed(panel, e, expand); }
    }
    panel.querySelector("button").onclick = expand;
  }
  if (["basic", "free"].includes(meta?.tier)) return gate(box);
  if ("over25" in data && "btts" in data) return show(data);
  async function supplement() {
    if (!current()) return;
    box.innerHTML = loading("Checking access...");
    try {
      const vip = await api.vipPrediction(fixtureId, state.userId, token);
      if (current()) show(vip.data);
    } catch (e) { failed(box, e, supplement); }
  }
  await supplement();
}
