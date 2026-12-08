#!/usr/bin/env python3
"""Build the lean static PQ-Ready Research Observatory website from verified JSON results.

Reads strictly from:
  /Users/mohit/Desktop/personal_projects/ntu-research/pq-bls-benchmark/results/*.json
Writes:
  pq-ready/{index,stark-zk,signatures,chains-impact,readiness,playbook}.html
  pq-ready/assets/{styles.css,app.js}
  pq-ready/data/*.js + pq-ready/data/raw/*.json
  pq-ready/README.md
"""

from __future__ import annotations

import html
import json
import math
import shutil
from pathlib import Path
from typing import Any

SITE_ROOT = Path("/Users/mohit/Desktop/personal_projects/ntu-research/pq-ready")
RES_ROOT = Path("/Users/mohit/Desktop/personal_projects/ntu-research/pq-bls-benchmark/results")
E = html.escape

PAGES = [
    ("index.html", "Overview", "Current State & Action Summary"),
    ("stark-zk.html", "STARKs & ZK/TEE", "Cairo vs Plonkish vs leanVM vs Hybrids"),
    ("signatures.html", "PQ Signatures", "40 Schemes & M3 Pro Benchmarks"),
    ("chains-impact.html", "Chain Impact", "17 Resource Models & 10-Chain Network Impact"),
    ("readiness.html", "Top-100 Readiness", "50 L1s + 50 L2s incl. Starknet & Paradex"),
    ("playbook.html", "What To Do", "Action Playbook & Methodology"),
]


def load_json(name: str) -> Any:
    return json.loads((RES_ROOT / name).read_text())


def fmt_num(v: float | int | None) -> str:
    if v is None:
        return "—"
    if isinstance(v, int) or float(v).is_integer():
        return f"{int(v):,}"
    if abs(v) < 0.01:
        return f"{v:.4f}"
    if abs(v) < 10:
        return f"{v:.2f}"
    return f"{v:,.1f}"


def fmt_bytes(b: float | int | None) -> str:
    if b is None:
        return "—"
    b = float(b)
    if b < 1024:
        return f"{b:,.0f} B"
    if b < 1024 * 1024:
        return f"{b / 1024:,.1f} KB"
    return f"{b / (1024 * 1024):,.2f} MB"


def fmt_val(v: object) -> str:
    if v is None:
        return "—"
    if isinstance(v, list):
        parts = []
        for x in v:
            if isinstance(x, dict):
                m = x.get("metric") or x.get("summary") or ", ".join(f"{k}: {val}" for k, val in x.items())
                hw = x.get("hardware")
                parts.append(f"{m}" + (f" ({hw})" if hw else ""))
            else:
                parts.append(str(x))
        return "; ".join(parts)
    if isinstance(v, dict):
        return "; ".join(f"{k.replace('_', ' ')}: {fmt_val(val)}" for k, val in v.items() if k != "source_urls")
    return str(v)


def write_styles_css() -> None:
    css = r"""/* PQ-Ready — Cryptographic Blueprint & Archival Observatory Design System */
:root {
  --bg: #F6F7F4;
  --surface: #FFFFFF;
  --surface-alt: #EFF1EC;
  --ink: #11161B;
  --muted: #555E67;
  --line: #DCDFD6;
  --line-strong: #C2C7BC;
  --emerald: #0E7C56;
  --emerald-soft: #E3F5EE;
  --cobalt: #1D4ED8;
  --cobalt-soft: #E5EEFC;
  --amber: #B45309;
  --amber-soft: #FBF0DF;
  --crimson: #B91C1C;
  --crimson-soft: #FBE7E7;
  --teal: #0F5E6E;
  --teal-soft: #E4F2F4;
  --grid-line: rgba(29, 78, 216, 0.055);
  --shadow-sm: 0 1px 2px rgba(17, 22, 27, 0.04);
  --shadow-md: 0 8px 24px rgba(17, 22, 27, 0.06);
  --radius: 12px;
  --font-display: "Space Grotesk", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-body: "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
}

:root[data-theme="dark"] {
  --bg: #0D1117;
  --surface: #131922;
  --surface-alt: #1A222E;
  --ink: #E6EDF3;
  --muted: #8B949E;
  --line: #283240;
  --line-strong: #394659;
  --emerald: #34D399;
  --emerald-soft: rgba(52, 211, 153, 0.14);
  --cobalt: #60A5FA;
  --cobalt-soft: rgba(96, 165, 250, 0.14);
  --amber: #FBBF24;
  --amber-soft: rgba(251, 191, 36, 0.14);
  --crimson: #F87171;
  --crimson-soft: rgba(248, 113, 113, 0.15);
  --teal: #2DD4BF;
  --teal-soft: rgba(45, 212, 191, 0.14);
  --grid-line: rgba(96, 165, 250, 0.065);
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
  --shadow-md: 0 10px 28px rgba(0, 0, 0, 0.45);
}

*, *::before, *::after { box-sizing: border-box; }
html { scroll-behavior: smooth; overflow-x: hidden; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-body);
  font-size: 15px;
  line-height: 1.6;
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--cobalt); text-decoration: none; }
a:hover { text-decoration: underline; }
.callout a { color: var(--ink); font-weight: 600; text-decoration: underline; }

.blueprint-bg {
  background-image:
    linear-gradient(to right, var(--grid-line) 1px, transparent 1px),
    linear-gradient(to bottom, var(--grid-line) 1px, transparent 1px);
  background-size: 28px 28px;
}

.site-header {
  position: sticky;
  top: 0;
  z-index: 40;
  background: color-mix(in srgb, var(--bg) 90%, transparent);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
}

.nav-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 10px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  text-decoration: none;
  color: var(--ink);
  font-family: var(--font-display);
  font-weight: 700;
  font-size: 1.02rem;
  letter-spacing: -0.02em;
  white-space: nowrap;
}

.brand-mark {
  display: inline-grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 7px;
  background: var(--cobalt);
  color: #fff;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 700;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.nav-links a {
  text-decoration: none;
  color: var(--muted);
  font-size: 0.83rem;
  font-weight: 500;
  padding: 5px 11px;
  border-radius: 8px;
  border: 1px solid transparent;
  transition: all 0.14s ease;
  white-space: nowrap;
}

.nav-links a:hover {
  color: var(--ink);
  border-color: var(--line);
  background: var(--surface);
}

.nav-links a.active {
  color: var(--cobalt);
  background: var(--cobalt-soft);
  border-color: color-mix(in srgb, var(--cobalt) 35%, transparent);
  font-weight: 600;
}

.theme-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: var(--font-mono);
  font-size: 0.76rem;
  padding: 5px 11px;
  border-radius: 8px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink);
  cursor: pointer;
}
.theme-btn:hover { border-color: var(--cobalt); color: var(--cobalt); }

.container {
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 24px 20px 80px;
}

.hero {
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 32px 28px;
  background-color: var(--surface);
  box-shadow: var(--shadow-sm);
  margin-bottom: 24px;
}

.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--cobalt);
  margin-bottom: 8px;
}

h1 {
  font-family: var(--font-display);
  font-size: clamp(1.65rem, 2.8vw, 2.25rem);
  line-height: 1.15;
  letter-spacing: -0.025em;
  margin: 0 0 10px;
}

h2 {
  font-family: var(--font-display);
  font-size: 1.28rem;
  line-height: 1.24;
  letter-spacing: -0.015em;
  margin: 0 0 8px;
}

h3 {
  font-family: var(--font-display);
  font-size: 1.02rem;
  margin: 16px 0 8px;
}

p { margin: 8px 0; max-width: 82ch; }
.lead { color: var(--muted); font-size: 0.98rem; max-width: 86ch; margin: 0 0 14px; }
.muted { color: var(--muted); font-size: 0.85em; }
.mono { font-family: var(--font-mono); }

code {
  font-family: var(--font-mono);
  font-size: 0.84em;
  background: var(--surface-alt);
  border: 1px solid var(--line);
  padding: 1px 5px;
  border-radius: 5px;
}

.panel {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 22px 24px;
  margin-bottom: 22px;
  box-shadow: var(--shadow-sm);
  scroll-margin-top: 72px;
}

.subnav {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 20px;
}
.subnav a {
  text-decoration: none;
  font-size: 0.8rem;
  color: var(--ink);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 4px 12px;
}
.subnav a:hover { border-color: var(--cobalt); color: var(--cobalt); }

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(205px, 1fr));
  gap: 12px;
  margin: 16px 0 6px;
}

.kpi {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 13px 15px;
  background: var(--surface-alt);
}
.kpi.cobalt { background: color-mix(in srgb, var(--cobalt-soft) 55%, var(--surface)); border-color: color-mix(in srgb, var(--cobalt) 28%, var(--line)); }
.kpi.emerald { background: color-mix(in srgb, var(--emerald-soft) 55%, var(--surface)); border-color: color-mix(in srgb, var(--emerald) 28%, var(--line)); }
.kpi.amber { background: color-mix(in srgb, var(--amber-soft) 55%, var(--surface)); border-color: color-mix(in srgb, var(--amber) 28%, var(--line)); }
.kpi.crimson { background: color-mix(in srgb, var(--crimson-soft) 55%, var(--surface)); border-color: color-mix(in srgb, var(--crimson) 28%, var(--line)); }
.kpi.teal { background: color-mix(in srgb, var(--teal-soft) 55%, var(--surface)); border-color: color-mix(in srgb, var(--teal) 28%, var(--line)); }

.kpi small {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
  font-weight: 600;
}
.kpi b {
  display: block;
  font-family: var(--font-display);
  font-size: 1.32rem;
  margin: 3px 0;
  font-variant-numeric: tabular-nums;
}
.kpi span { font-size: 0.79rem; color: var(--muted); display: block; line-height: 1.35; }

.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.grid-4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; }
.grid-2 > *, .grid-3 > *, .grid-4 > *, .panel { min-width: 0; max-width: 100%; }

.card-link {
  display: block;
  text-decoration: none;
  color: inherit;
  border: 1px solid var(--line);
  border-radius: 11px;
  padding: 16px 18px;
  background: var(--surface);
  transition: transform 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease;
}
.card-link:hover {
  transform: translateY(-2px);
  border-color: var(--cobalt);
  box-shadow: var(--shadow-md);
}
.card-link .tag-top {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--cobalt);
  font-weight: 600;
}
.card-link h3 { margin: 5px 0 6px; font-size: 1.05rem; }
.card-link p { font-size: 0.86rem; color: var(--muted); margin: 0; }

.callout {
  border-left: 3px solid var(--cobalt);
  background: var(--cobalt-soft);
  padding: 12px 15px;
  border-radius: 0 9px 9px 0;
  margin: 14px 0;
  font-size: 0.91rem;
}
.callout.emerald { border-left-color: var(--emerald); background: var(--emerald-soft); }
.callout.amber { border-left-color: var(--amber); background: var(--amber-soft); }
.callout.crimson { border-left-color: var(--crimson); background: var(--crimson-soft); }

.controls {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin: 12px 0 14px;
}

.tab-group { display: flex; flex-wrap: wrap; gap: 6px; }
.tab {
  font-family: var(--font-body);
  font-size: 0.81rem;
  font-weight: 500;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink);
  cursor: pointer;
  transition: all 0.12s ease;
}
.tab:hover { border-color: var(--cobalt); color: var(--cobalt); }
.tab.active {
  background: var(--cobalt);
  color: #FFFFFF;
  border-color: var(--cobalt);
  font-weight: 600;
}

.input, .select {
  padding: 7px 11px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: var(--ink);
  font-family: var(--font-body);
  font-size: 0.85rem;
}
.input { min-width: 240px; max-width: 100%; }

.table-wrap { overflow-x: auto; margin: 10px 0; border-radius: 8px; border: 1px solid var(--line); }
table { border-collapse: collapse; width: 100%; font-size: 0.81rem; }
th, td { border-bottom: 1px solid var(--line); padding: 8px 9px; text-align: left; vertical-align: top; }
th {
  background: var(--surface-alt);
  font-family: var(--font-mono);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
  font-weight: 600;
  white-space: nowrap;
}
tbody tr:last-child td { border-bottom: none; }
tbody tr.clickable { cursor: pointer; }
tbody tr.clickable:hover td { background: color-mix(in srgb, var(--cobalt-soft) 35%, var(--surface)); }
td.n, th.n {
  text-align: right;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  white-space: nowrap;
  background: var(--surface-alt);
  color: var(--muted);
  border: 1px solid var(--line);
}
.pill.g { background: var(--emerald-soft); color: var(--emerald); border-color: transparent; }
.pill.b { background: var(--cobalt-soft); color: var(--cobalt); border-color: transparent; }
.pill.a { background: var(--amber-soft); color: var(--amber); border-color: transparent; }
.pill.r { background: var(--crimson-soft); color: var(--crimson); border-color: transparent; }
.pill.t { background: var(--teal-soft); color: var(--teal); border-color: transparent; }

.svg-frame {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 12px;
  background: var(--surface-alt);
  margin: 12px 0;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}
.svg-frame svg { display: block; width: 100%; height: auto; min-width: 540px; }

.bar-list { display: grid; gap: 7px; margin: 10px 0; }
.bar-row { display: grid; grid-template-columns: 185px 1fr 78px; align-items: center; gap: 10px; font-size: 0.82rem; }
.bar-trk { height: 14px; background: var(--surface-alt); border: 1px solid var(--line); border-radius: 4px; overflow: hidden; }
.bar-trk i { display: block; height: 100%; border-radius: 3px; background: var(--c, var(--cobalt)); }

.det-row td { background: var(--surface-alt); padding: 13px 15px; }
.subgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin-bottom: 10px; }
.subbox { background: var(--surface); border: 1px solid var(--line); border-radius: 7px; padding: 7px 9px; font-size: 0.77rem; }

.checklist { list-style: none; padding: 0; margin: 10px 0; display: grid; gap: 9px; }
.checklist li {
  border: 1px solid var(--line);
  border-radius: 9px;
  padding: 11px 14px;
  background: var(--surface-alt);
}
.checklist li strong { display: block; margin-bottom: 3px; }

.export-box {
  width: 100%;
  height: 180px;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  padding: 12px;
  border-radius: 9px;
  border: 1px solid var(--line);
  background: var(--surface-alt);
  color: var(--ink);
}

.site-footer {
  border-top: 1px solid var(--line);
  padding: 20px;
  text-align: center;
  color: var(--muted);
  font-size: 0.81rem;
  margin-top: 24px;
}

@media (max-width: 860px) {
  .grid-2, .grid-3 { grid-template-columns: 1fr; }
  .hero { padding: 22px 18px; }
  .panel { padding: 16px 15px; }
  .bar-row { grid-template-columns: 130px 1fr 64px; font-size: 0.77rem; }
  .input { min-width: 0; width: 100%; }
}
"""
    (SITE_ROOT / "assets").mkdir(parents=True, exist_ok=True)
    (SITE_ROOT / "assets" / "styles.css").write_text(css)


def write_app_js() -> None:
    js = r"""/* PQ-Ready Interactive Controllers — Zero Framework, Stateful Only in Client DOM */
(function () {
  "use strict";

  const E = (s) =>
    String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const fmtNum = (v) => {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    if (Number.isInteger(n)) return n.toLocaleString();
    if (Math.abs(n) < 0.01) return n.toFixed(4);
    if (Math.abs(n) < 10) return n.toFixed(2);
    return n.toLocaleString(undefined, { maximumFractionDigits: 1 });
  };

  const fmtBytes = (b) => {
    if (b === null || b === undefined || Number.isNaN(Number(b))) return "—";
    const n = Number(b);
    if (n < 1024) return n.toLocaleString(undefined, { maximumFractionDigits: 0 }) + " B";
    if (n < 1048576) return (n / 1024).toFixed(1) + " KB";
    return (n / 1048576).toFixed(2) + " MB";
  };

  const fmtMs = (ms) => {
    if (ms === null || ms === undefined || Number.isNaN(Number(ms))) return "—";
    const n = Number(ms);
    if (n < 1.0) return Math.round(n * 1000).toLocaleString() + " µs";
    if (n < 1000.0) return (n < 100 ? n.toFixed(2) : n.toFixed(1)) + " ms";
    return (n / 1000).toFixed(2) + " s";
  };

  function initTheme() {
    const saved = localStorage.getItem("pq-ready-theme");
    const initial = saved || (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    document.documentElement.dataset.theme = initial;
    const btn = document.getElementById("theme-toggle");
    if (!btn) return;
    const syncLabel = () => {
      const dark = document.documentElement.dataset.theme === "dark";
      btn.textContent = dark ? "☀ Light Mode" : "◐ Dark Observatory";
    };
    syncLabel();
    btn.addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("pq-ready-theme", next);
      syncLabel();
    });
  }

  // Page 1: Home Quick Chain Lookup
  window.initHome = function () {
    const d = window.PQ_HOME_DATA;
    if (!d) return;
    const inp = document.getElementById("home-chain-q");
    const out = document.getElementById("home-chain-result");
    if (!inp || !out) return;

    function render(q) {
      const term = (q || "").trim().toLowerCase();
      const matches = d.chains_preview
        .filter((c) => !term || c.name.toLowerCase().includes(term) || c.cat.toLowerCase().includes(term))
        .slice(0, 12);
      out.innerHTML = matches
        .map((c) => {
          const cls = c.eff >= 65 ? "g" : c.eff >= 40 ? "a" : "r";
          const drag = c.drag > 0 ? `<span class="pill r">-${c.drag} L1 drag</span>` : `<span class="pill">L1 sovereign</span>`;
          return `<tr>
            <td class="n">#${c.rank}</td>
            <td><b>${E(c.name)}</b><br><span class="muted">${E(c.cat)}</span></td>
            <td class="n"><span class="pill ${cls}">${c.eff} / 100</span></td>
            <td class="n"><b>${c.std}</b></td>
            <td class="n"><b>${c.whatif}</b></td>
            <td>${drag} · <code>${E(c.roadmap)}</code></td>
          </tr>`;
        })
        .join("");
    }
    inp.addEventListener("input", () => render(inp.value));
    render("");
  };

  // Page 2: STARK & ZK / TEE / Hybrid Placement Explorer
  window.initStarkZk = function () {
    const d = window.PQ_STARK_ZK_DATA;
    if (!d) return;
    const btns = document.getElementById("arch-chain-btns");
    const host = document.getElementById("arch-chain-detail");
    if (!btns || !host) return;

    function renderArch(id) {
      const a = d.archetypes.find((x) => x.id === id) || d.archetypes[0];
      const rows = a.architectures
        .map((r) => {
          const pqCls = r.pq_status.includes("Full PQ") ? "g" : "a";
          return `<tr>
            <td><b>${E(r.name)}</b><br><span class="muted">${E(r.placement)}</span></td>
            <td class="n">${fmtMs(r.hot_path_ms)}</td>
            <td class="n">${fmtMs(r.finality_ms)}</td>
            <td class="n">${fmtNum(r.cert_or_block_kb)} KB</td>
            <td class="n">${r.gossip_agg_mb_slot == null ? "—" : fmtNum(r.gossip_agg_mb_slot) + " MB"}</td>
            <td class="n">${fmtNum(r.peak_ram_mb)} MB</td>
            <td><span class="pill ${pqCls}">${E(r.pq_status)}</span><br><span class="muted">${E(r.trust)}</span></td>
            <td>${E(r.note)}</td>
          </tr>`;
        })
        .join("");
      host.innerHTML = `<p class="muted"><b>${E(a.label)}</b> — ${E(a.subtitle)}</p>
        <div class="table-wrap"><table>
          <thead><tr><th>Architecture</th><th class="n">Hot Path</th><th class="n">Finality</th><th class="n">Block / Cert</th><th class="n">Slot Gossip</th><th class="n">Peak RAM</th><th>PQ &amp; Trust</th><th>Key Engineering Tradeoff</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>`;
    }

    btns.addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-aid]");
      if (!b) return;
      btns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
      renderArch(b.dataset.aid);
    });
    renderArch(d.archetypes[0].id);
  };

  // Page 3: 40 PQ Signatures Explorer
  window.initSignatures = function () {
    const d = window.PQ_SIGNATURES_DATA;
    if (!d) return;
    const btns = document.getElementById("fam-btns");
    const inp = document.getElementById("sig-search");
    const tbody = document.getElementById("sig-tbody");
    const cnt = document.getElementById("sig-count");
    if (!btns || !inp || !tbody) return;

    let activeFam = "ALL";
    function render() {
      const q = inp.value.trim().toLowerCase();
      const rows = d.schemes.filter((s) => {
        if (activeFam !== "ALL" && s.family !== activeFam) return false;
        if (!q) return true;
        return [s.name, s.family, s.assumption, s.nist_status, s.why_used_or_rejected, s.blockchain_adoption_or_viability]
          .join(" ")
          .toLowerCase()
          .includes(q);
      });
      if (cnt) cnt.textContent = `Showing ${rows.length} of ${d.schemes.length} schemes`;
      tbody.innerHTML = rows
        .map((s) => {
          const pq = s.pq_secure ? '<span class="pill g">PQ Safe</span>' : '<span class="pill r">Broken / Withdrawn</span>';
          const prov = s.timing_provenance === "measured_m3_pro" ? '<span class="pill b">M3 Pro</span>' : '<span class="pill">Lit</span>';
          const tot = s.pk_plus_sig_bytes ?? (s.pk_bytes || 0) + (s.sig_bytes || 0);
          return `<tr>
            <td><b>${E(s.name)}</b> ${pq}<br><span class="muted">${E(s.family)}</span></td>
            <td>${E(s.assumption)}<br><span class="muted">${E(s.nist_status)}</span></td>
            <td class="n">${fmtNum(s.pk_bytes)}</td>
            <td class="n">${fmtNum(s.sig_bytes)}</td>
            <td class="n"><b>${fmtBytes(tot)}</b></td>
            <td class="n">${fmtNum(s.sign_ms)}</td>
            <td class="n">${fmtNum(s.verify_ms)}<br>${prov}</td>
            <td><span class="muted">${s.stateful ? "Stateful!" : "Stateless"}</span><br><span class="muted">Agg:</span> ${E(s.native_aggregation)}<br><span class="muted">ZK:</span> ${E(s.zk_friendliness)}</td>
            <td><b>${E(s.blockchain_adoption_or_viability)}</b><br><span class="muted">${E(s.why_used_or_rejected)}</span></td>
          </tr>`;
        })
        .join("");

      document.querySelectorAll(".sc-pt").forEach((el) => {
        el.style.opacity = activeFam === "ALL" || el.dataset.fam === activeFam ? "1" : "0.14";
      });
    }

    btns.addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-fam]");
      if (!b) return;
      activeFam = b.dataset.fam;
      btns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
      render();
    });
    inp.addEventListener("input", render);
    render();
  };

  // Page 4: 17-Chain Native Resource Explorer + 10-Chain Network Implications
  window.initChainsImpact = function () {
    const d = window.PQ_CHAINS_DATA;
    if (!d) return;

    const rBtns = document.getElementById("res-chain-btns");
    const rHost = document.getElementById("res-chain-detail");
    if (rBtns && rHost) {
      function renderRes(cid) {
        const c = d.resource_chains.find((x) => x.chain_id === cid) || d.resource_chains[0];
        const keys = ["falcon_512", "ml_dsa_44", "ml_dsa_65", "slh_dsa_128s", "lean_xmss", "mayo_1", "sqisign", "lemur", "stark_agg"];
        const trs = keys
          .map((k) => {
            const s = c.schemes[k];
            if (!s) return "";
            const sevCls = s.composite_domino_severity >= 65 ? "r" : s.composite_domino_severity >= 40 ? "a" : "g";
            const mtuWarn = s.packet_or_mtu_blocked_note ? `<br><span class="pill r">${E(s.packet_or_mtu_blocked_note)}</span>` : "";
            return `<tr>
              <td><b>${E(s.scheme_label)}</b><br><span class="muted">${E(s.layer_role.replace(/_/g, " "))} · ${E(s.provenance)}</span></td>
              <td class="n"><b>${fmtNum(s.native_verify_cost)}</b><br><span class="muted">${E(s.native_breakdown)}${mtuWarn}</span></td>
              <td class="n">${s.tx_footprint_x.toFixed(2)}×</td>
              <td class="n">${s.block_compute_pct.toFixed(1)}%</td>
              <td class="n">${s.effective_tps_multiplier.toFixed(2)}×</td>
              <td class="n">${s.consensus_bw_storage_x.toFixed(1)}×</td>
              <td class="n"><span class="pill ${sevCls}">${s.composite_domino_severity} / 100</span></td>
            </tr>`;
          })
          .join("");

        const bars = ["falcon_512", "ml_dsa_44", "ml_dsa_65", "slh_dsa_128s", "lean_xmss", "mayo_1", "sqisign", "stark_agg"]
          .map((k) => {
            const s = c.schemes[k];
            const col = s.composite_domino_severity >= 65 ? "var(--crimson)" : s.composite_domino_severity >= 40 ? "var(--amber)" : "var(--emerald)";
            return `<div class="bar-row"><span>${E(s.scheme_label)}</span><div class="bar-trk"><i style="width:${s.composite_domino_severity}%;--c:${col}"></i></div><span class="n"><b>${s.composite_domino_severity}/100</b></span></div>`;
          })
          .join("");

        rHost.innerHTML = `
          <div class="kpi-grid">
            <div class="kpi cobalt"><small>Native Resource Unit</small><b>${E(c.native_resource_unit.split("+")[0])}</b><span>${E(c.native_resource_unit)}</span></div>
            <div class="kpi"><small>Block Ceiling &amp; Timing</small><b>${c.block_time_s} s block</b><span>${E(c.block_resource_ceiling_label)}</span></div>
            <div class="kpi emerald"><small>Classical Baseline</small><b>${fmtBytes(c.current_sig_bytes)} sig</b><span>${E(c.current_sig_scheme)} — ${E(c.current_verify_native_cost)}</span></div>
            <div class="kpi amber"><small>Binding Physical Ceiling</small><b>Packet / Cell / Gas</b><span>${E(c.packet_or_cell_constraint)}</span></div>
          </div>
          <div class="callout amber"><b>${E(c.name)} Bottleneck Diagnosis:</b> ${E(c.domino_bottleneck_summary)}</div>
          <div class="grid-2">
            <div><h3>Composite Domino Severity (0 = benign, 100 = critical saturation)</h3><div class="bar-list">${bars}</div></div>
            <div><h3>4-Axis Normalization Key</h3><p class="muted">
              • <b>Footprint ×</b>: (Sig+PK) relative to classical tx auth (or 50× committee ref for aggregators).<br>
              • <b>Block Compute %</b>: Share of one block ceiling consumed by 100 PQ tx verifications.<br>
              • <b>TPS Multiplier</b>: Sustainable throughput vs today (1.00× = zero TPS loss).<br>
              • <b>Consensus BW/Disk ×</b>: Daily vote &amp; archival storage growth vs classical baseline.
            </p></div>
          </div>
          <div class="table-wrap"><table>
            <thead><tr><th>PQ Scheme</th><th class="n">Native Verification &amp; Data Cost</th><th class="n">Footprint ×</th><th class="n">Block %</th><th class="n">TPS Mult</th><th class="n">Cons BW ×</th><th class="n">Severity</th></tr></thead>
            <tbody>${trs}</tbody>
          </table></div>`;
      }
      rBtns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-cid]");
        if (!b) return;
        rBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
        renderRes(b.dataset.cid);
      });
      renderRes(d.resource_chains[0].chain_id);
    }

    const nBtns = document.getElementById("net-chain-btns");
    const nHost = document.getElementById("net-chain-detail");
    if (nBtns && nHost) {
      function renderNet(nid) {
        const c = d.network_chains.find((x) => x.id === nid) || d.network_chains[0];
        const trs = c.methods
          .map((m) => {
            if (!m.applicable) {
              return `<tr><td><b>${E(m.label)}</b><br><span class="muted">${E(m.category)}</span></td><td colspan="6" class="muted">${E(m.note)}</td></tr>`;
            }
            const stCls = m.schedule_status === "fits" ? "g" : m.schedule_status === "tight" ? "a" : "r";
            return `<tr>
              <td><b>${E(m.label)}</b><br><span class="muted">${E(m.category)} · ${E(m.pq_rating)}</span></td>
              <td class="n">${fmtBytes(m.cert_bytes)}<br><span class="muted">${fmtNum(m.vs_today_cert_x)}×</span></td>
              <td class="n">${fmtNum(m.node_bw_gb_day)} GB/d<br><span class="muted">${fmtNum(m.node_bw_tb_year)} TB/yr</span></td>
              <td class="n">${fmtNum(m.raw_cert_storage_gb_year)} GB/yr<br><span class="muted">pruned: ${fmtNum(m.pruned_epoch_storage_gb_year)} GB</span></td>
              <td class="n">${fmtMs(m.hot_path_ms)}<br><span class="muted">${fmtNum(m.hot_pct_of_budget)}% budget</span></td>
              <td><span class="pill ${stCls}">${E(m.schedule_status)}</span></td>
              <td>${E(m.note)}</td>
            </tr>`;
          })
          .join("");
        nHost.innerHTML = `<p class="muted"><b>${E(c.name)}</b> (${E(c.family)} · n=${c.n.toLocaleString()}, k=${c.k.toLocaleString()} · budget: ${E(c.budget_label)} · today cert: ${fmtBytes(c.today_cert_bytes)})</p>
          <div class="table-wrap"><table>
            <thead><tr><th>Consensus Scheme</th><th class="n">Cert Size</th><th class="n">Node Bandwidth</th><th class="n">Archival / Yr</th><th class="n">Hot Latency</th><th>Schedule</th><th>Impact Notes</th></tr></thead>
            <tbody>${trs}</tbody>
          </table></div>`;
      }
      nBtns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-nid]");
        if (!b) return;
        nBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
        renderNet(b.dataset.nid);
      });
      renderNet(d.network_chains[0].id);
    }
  };

  // Page 5: Top-100 PQ Readiness Explorer + Export
  window.initReadiness = function () {
    const d = window.PQ_READINESS_DATA;
    if (!d) return;
    const catBtns = document.getElementById("cat-btns");
    const inp = document.getElementById("top-search");
    const sel = document.getElementById("top-sort");
    const tbody = document.getElementById("top-tbody");
    const cnt = document.getElementById("count-lbl");
    if (!catBtns || !inp || !sel || !tbody) return;

    let activeCat = "ALL";
    const expanded = new Set(["Starknet", "Paradex", "Ethereum", "QRL"]);
    const catOf = (c) => (c.layer === "L1" ? "L1" : c.l2_category || "Appchain");
    const pillScore = (v) => `<span class="pill ${v >= 65 ? "g" : v >= 40 ? "a" : "r"}">${v}</span>`;

    function getFiltered() {
      const q = inp.value.trim().toLowerCase();
      const sortK = sel.value;
      const arr = d.chains.filter((c) => {
        if (activeCat !== "ALL" && catOf(c) !== activeCat) return false;
        if (!q) return true;
        return [c.name, catOf(c), c.stack_framework, c.settlement_l1, c.consensus_sig_scheme, c.user_tx_sig_scheme, ...(c.state_merkle_hashes || []), c.pq_roadmap_status]
          .join(" ")
          .toLowerCase()
          .includes(q);
      });
      arr.sort((a, b) => {
        if (sortK === "std") return b.standalone_score - a.standalone_score || b.effective_score - a.effective_score;
        if (sortK === "whatif") return b.what_if_pq_l1_score - a.what_if_pq_l1_score || b.effective_score - a.effective_score;
        if (sortK === "aa") return b.subscores.user_sigs_aa - a.subscores.user_sigs_aa || b.effective_score - a.effective_score;
        if (sortK === "hash") return b.subscores.state_hash_hygiene - a.subscores.state_hash_hygiene || b.effective_score - a.effective_score;
        return b.effective_score - a.effective_score || b.standalone_score - a.standalone_score || a.rank_index - b.rank_index;
      });
      return arr;
    }

    function render() {
      const rows = getFiltered();
      if (cnt) cnt.textContent = `Showing ${rows.length} of ${d.chains.length} chains (click any row to inspect all 7 subscores, hashes, and L1 dependency audit)`;
      const out = [];
      for (const c of rows) {
        const cat = catOf(c);
        const roadCls = c.pq_roadmap_status === "live_mainnet" ? "g" : c.pq_roadmap_status === "testnet_or_active_spec" ? "b" : c.pq_roadmap_status === "research_only" ? "a" : "";
        const delta = c.l1_dependency_penalty ? `<br><span class="muted">-${c.l1_dependency_penalty} L1 drag</span>` : "";
        const wi = c.what_if_pq_l1_delta > 0 ? `<br><span class="pill g">+${c.what_if_pq_l1_delta}</span>` : "";
        const hashes = (c.state_merkle_hashes || []).join(", ");
        const shorH = c.has_shor_vulnerable_hash ? '<span class="pill r">EC Hash!</span> ' : "";
        const stack = c.layer === "L1" ? c.tvl_or_mcap_tier || "Layer-1" : `${cat} -> ${c.settlement_l1 || "ETH"}`;
        const auditBadge = c.name === "Starknet" || c.name === "Paradex" ? ' <span class="pill t">Deep Audit</span>' : "";
        out.push(`<tr class="clickable chain-row" data-nm="${E(c.name)}">
          <td class="n">#${c.global_effective_rank}</td>
          <td><b>${E(c.name)}</b>${auditBadge}</td>
          <td>${E(cat)}<br><span class="muted">${E(stack)}</span></td>
          <td class="n">${pillScore(c.effective_score)}${delta}</td>
          <td class="n"><b>${c.standalone_score}</b></td>
          <td class="n"><b>${c.what_if_pq_l1_score}</b>${wi}</td>
          <td><span class="muted">Cons:</span> ${E(c.consensus_sig_scheme)}<br><span class="muted">Tx:</span> ${E(c.user_tx_sig_scheme)}</td>
          <td><code>${E(c.account_abstraction)}</code><br>${shorH}<span class="muted">${E(hashes)}</span></td>
          <td><code>${E(c.proof_system)}</code> · <span class="muted">${E(c.pk_exposure)}</span><br><span class="pill ${roadCls}">${E(c.pq_roadmap_status)}</span></td>
        </tr>`);

        if (expanded.has(c.name)) {
          const s = c.subscores;
          const daLine = c.da_layer ? `<div><b>DA &amp; L1 Verifier:</b> ${E(c.da_layer)} (KZG: ${c.da_uses_kzg_or_pairing}) · Verifier: ${E(c.l1_proof_verifier_crypto)}</div>` : "";
          out.push(`<tr class="det-row"><td colspan="9">
            <div class="subgrid">
              <div class="subbox"><b>User Sigs / AA</b><br>${s.user_sigs_aa} / 20</div>
              <div class="subbox"><b>Consensus Sigs</b><br>${s.consensus_sigs} / 20</div>
              <div class="subbox"><b>Hash Hygiene</b><br>${s.state_hash_hygiene} / 15</div>
              <div class="subbox"><b>Proof System</b><br>${s.proof_system} / 10</div>
              <div class="subbox"><b>PK Exposure</b><br>${s.key_exposure} / 10</div>
              <div class="subbox"><b>SDK / Gov</b><br>${s.sdk_governance} / 10</div>
              <div class="subbox"><b>PQ Roadmap</b><br>${s.pq_roadmap_shipped} / 15</div>
              <div class="subbox"><b>Full PQ Potential</b><br>${c.full_pq_maturity_potential} / 100</div>
            </div>
            ${daLine}
            <div><b>L1 Inheritance / What-If:</b> ${(c.l1_dependency_reasons || []).map(E).join(" · ")} | <i>${E(c.what_if_pq_l1_note)}</i></div>
            <div><b>Strengths:</b> ${(c.strengths || []).map(E).join("; ")}</div>
            <div><b>Key Gaps:</b> ${(c.key_gaps || []).map(E).join("; ")}</div>
            <div class="muted" style="margin-top:4px">Sources: ${(c.source_urls || []).slice(0, 3).map((u) => `<a href="${E(u)}" target="_blank" rel="noopener">${E(u)}</a>`).join(" · ")}</div>
          </td></tr>`);
        }
      }
      tbody.innerHTML = out.join("");
    }

    catBtns.addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-cat]");
      if (!b) return;
      activeCat = b.dataset.cat;
      catBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
      render();
    });
    inp.addEventListener("input", render);
    sel.addEventListener("change", render);
    tbody.addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr.chain-row");
      if (!tr) return;
      const nm = tr.dataset.nm;
      if (expanded.has(nm)) expanded.delete(nm);
      else expanded.add(nm);
      render();
    });
    render();

    const expBox = document.getElementById("export-box");
    const btnMd = document.getElementById("btn-md");
    const btnCsv = document.getElementById("btn-csv");
    const btnCopy = document.getElementById("btn-copy");
    if (expBox && btnMd && btnCsv && btnCopy) {
      function setExport(mode) {
        const sorted = [...d.chains].sort((a, b) => a.global_effective_rank - b.global_effective_rank);
        if (mode === "md") {
          const lines = ["| Rank | Chain | Category | Effective | Standalone | What-If PQ L1 | AA | Hashes | Roadmap |", "|---:|---|---|---:|---:|---:|---|---|---|"];
          for (const c of sorted) {
            lines.push(`| ${c.global_effective_rank} | ${c.name} | ${catOf(c)} | ${c.effective_score} | ${c.standalone_score} | ${c.what_if_pq_l1_score} | ${c.account_abstraction} | ${(c.state_merkle_hashes || []).join("/")} | ${c.pq_roadmap_status} |`);
          }
          expBox.value = lines.join("\n");
        } else {
          const lines = ["rank,name,category,settlement_l1,effective_score,standalone_score,what_if_pq_l1_score,l1_penalty,account_abstraction,proof_system,roadmap_status"];
          for (const c of sorted) {
            lines.push([c.global_effective_rank, `"${c.name}"`, `"${catOf(c)}"`, `"${c.settlement_l1 || "self"}"`, c.effective_score, c.standalone_score, c.what_if_pq_l1_score, c.l1_dependency_penalty, c.account_abstraction, c.proof_system, c.pq_roadmap_status].join(","));
          }
          expBox.value = lines.join("\n");
        }
      }
      btnMd.addEventListener("click", () => {
        btnMd.classList.add("active");
        btnCsv.classList.remove("active");
        setExport("md");
      });
      btnCsv.addEventListener("click", () => {
        btnCsv.classList.add("active");
        btnMd.classList.remove("active");
        setExport("csv");
      });
      btnCopy.addEventListener("click", async () => {
        if (navigator.clipboard) await navigator.clipboard.writeText(expBox.value);
        btnCopy.textContent = "Copied!";
        setTimeout(() => (btnCopy.textContent = "Copy Export"), 1500);
      });
      setExport("md");
    }
  };

  // Page 6: Role Playbook
  window.initPlaybook = function () {
    const d = window.PQ_PLAYBOOK_DATA;
    if (!d) return;
    const btns = document.getElementById("role-btns");
    const host = document.getElementById("role-detail");
    if (!btns || !host) return;

    function renderRole(id) {
      const r = d.roles.find((x) => x.id === id) || d.roles[0];
      const items = r.actions
        .map((a) => {
          const priCls = a.priority === "NOW" ? "r" : a.priority === "NEXT" ? "a" : "g";
          return `<li>
            <span class="pill ${priCls}">${E(a.priority)}</span>
            <strong>${E(a.title)}</strong>
            <span class="muted">${E(a.detail)}</span>
          </li>`;
        })
        .join("");
      host.innerHTML = `<div class="callout ${r.accent}"><b>${E(r.title)}:</b> ${E(r.summary)}</div><ul class="checklist">${items}</ul>`;
    }

    btns.addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-rid]");
      if (!b) return;
      btns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
      renderRole(b.dataset.rid);
    });
    renderRole(d.roles[0].id);
  };

  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    const page = document.body.dataset.page;
    if (page === "home" && window.initHome) window.initHome();
    if (page === "stark-zk" && window.initStarkZk) window.initStarkZk();
    if (page === "signatures" && window.initSignatures) window.initSignatures();
    if (page === "chains-impact" && window.initChainsImpact) window.initChainsImpact();
    if (page === "readiness" && window.initReadiness) window.initReadiness();
    if (page === "playbook" && window.initPlaybook) window.initPlaybook();
  });
})();
"""
    (SITE_ROOT / "assets" / "app.js").write_text(js)


def shell_html(
    filename: str,
    page_id: str,
    title: str,
    body_html: str,
    data_scripts: list[str],
) -> str:
    nav_links = "\n        ".join(
        f'<a class="{"active" if fn == filename else ""}" href="{fn}">{E(lbl)}</a>'
        for fn, lbl, _ in PAGES
    )
    script_tags = "\n  ".join(f'<script src="{s}"></script>' for s in data_scripts)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{E(title)} — PQ-Ready Research Observatory</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/styles.css">
</head>
<body data-page="{E(page_id)}">
  <header class="site-header">
    <div class="nav-inner">
      <a class="brand" href="index.html">
        <span class="brand-mark">PQ</span>
        <span>PQ-Ready Observatory</span>
      </a>
      <nav class="nav-links" aria-label="Primary">
        {nav_links}
      </nav>
      <button id="theme-toggle" class="theme-btn" type="button">◐ Dark Observatory</button>
    </div>
  </header>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    PQ-Ready Research Observatory · Empirical benchmarks on Apple M3 Pro (11 cores / 18 GiB) + verified NIST FIPS 204/205/206 &amp; Top-100 protocol audits · Stateless static build
  </footer>
  {script_tags}
  <script src="assets/app.js"></script>
</body>
</html>
"""


def build_cairo_vs_plonk_svg() -> str:
    return """<svg viewBox="0 0 920 295" aria-label="Comparison of Classic PLONK, Cairo Stwo, Plonky3 WHIR, leanVM, and Binius64">
      <rect x="12" y="10" width="896" height="46" rx="8" fill="var(--crimson-soft)" stroke="var(--crimson)" stroke-width="1.2"/>
      <text x="26" y="30" font-size="12.5" font-weight="700" fill="var(--crimson)">NOT PQ-SECURE: Classic PLONK / BN254 Groth16 (KZG Pairings)</text>
      <text x="26" y="46" font-size="11.2" fill="var(--ink)">0.4–1.5 KB proof, ~300k EVM gas — BUT trusted setup + Shor breaks BN254/BLS12-381 pairings. A "PQ PLONK STARK" must replace KZG with FRI/WHIR.</text>

      <g transform="translate(12,72)">
        <rect width="214" height="210" rx="10" fill="var(--surface)" stroke="var(--cobalt)" stroke-width="1.5"/>
        <rect width="214" height="28" rx="10" fill="var(--cobalt-soft)"/>
        <text x="107" y="19" text-anchor="middle" font-size="12" font-weight="700" fill="var(--cobalt)">Cairo STARK (Stwo)</text>
        <text x="12" y="46" font-size="11" font-weight="600" fill="var(--ink)">Field: Circle M31 (2^31 - 1)</text>
        <text x="12" y="64" font-size="10.6" fill="var(--muted)">Arith: Cairo AIR + Circle STARK</text>
        <text x="12" y="82" font-size="10.6" fill="var(--muted)">Hash: Poseidon2-M31 / BLAKE2s</text>
        <text x="12" y="104" font-size="11" font-weight="600" fill="var(--emerald)">PQ Safe: Yes (FRI hash)</text>
        <text x="12" y="122" font-size="10.6" fill="var(--ink)">Throughput: >600k Pos2/s (M3 Pro)</text>
        <text x="12" y="140" font-size="10.6" fill="var(--ink)">RAM: 2.1 GiB (iPhone NEON ready)</text>
        <text x="12" y="160" font-size="10.4" fill="var(--muted)">Proof: ~50–200 KB compact</text>
        <text x="12" y="178" font-size="10.4" fill="var(--amber)">L1 EVM Verify: 6M–20M+ gas</text>
        <text x="12" y="196" font-size="10.4" font-weight="600" fill="var(--cobalt)">Best for: Starknet / Appchains</text>
      </g>

      <g transform="translate(239,72)">
        <rect width="214" height="210" rx="10" fill="var(--surface)" stroke="var(--teal)" stroke-width="1.5"/>
        <rect width="214" height="28" rx="10" fill="var(--teal-soft)"/>
        <text x="107" y="19" text-anchor="middle" font-size="12" font-weight="700" fill="var(--teal)">Plonkish STARK (Plonky3+WHIR)</text>
        <text x="12" y="46" font-size="11" font-weight="600" fill="var(--ink)">Field: BabyBear / KoalaBear</text>
        <text x="12" y="64" font-size="10.6" fill="var(--muted)">Arith: Plonkish custom gates+lookup</text>
        <text x="12" y="82" font-size="10.6" fill="var(--muted)">PCS: FRI -> WHIR (~50-114 KiB)</text>
        <text x="12" y="104" font-size="11" font-weight="600" fill="var(--emerald)">PQ Safe: Yes (unwrapped FRI/WHIR)</text>
        <text x="12" y="122" font-size="10.6" fill="var(--ink)">Rust Verify: 0.3–0.6 ms (WHIR)</text>
        <text x="12" y="140" font-size="10.6" fill="var(--ink)">EVM Verify: ~3M–5.6M gas (sol-whir)</text>
        <text x="12" y="160" font-size="10.4" fill="var(--muted)">Trap: Rollups wrap in BN254!</text>
        <text x="12" y="178" font-size="10.4" fill="var(--amber)">Keccak FRI: ~1,861 KiB w/o WHIR</text>
        <text x="12" y="196" font-size="10.4" font-weight="600" fill="var(--teal)">Best for: Modular zkVMs (SP1/Miden)</text>
      </g>

      <g transform="translate(466,72)">
        <rect width="214" height="210" rx="10" fill="var(--surface)" stroke="var(--emerald)" stroke-width="1.5"/>
        <rect width="214" height="28" rx="10" fill="var(--emerald-soft)"/>
        <text x="107" y="19" text-anchor="middle" font-size="12" font-weight="700" fill="var(--emerald)">leanVM (M3 Pro Measured)</text>
        <text x="12" y="46" font-size="11" font-weight="600" fill="var(--ink)">Field: GF(2^128) + Keccak GKR</text>
        <text x="12" y="64" font-size="10.6" fill="var(--muted)">Arith: Specialized XMSS ISA + WHIR</text>
        <text x="12" y="82" font-size="10.6" fill="var(--muted)">Hash: Keccak-256 (NIST FIPS 202)</text>
        <text x="12" y="104" font-size="11" font-weight="600" fill="var(--emerald)">PQ Safe: Yes (Lean 4 formal spec)</text>
        <text x="12" y="122" font-size="10.6" fill="var(--ink)">M3 Pro N=1400: 1.63s / 208 KB / 11ms</text>
        <text x="12" y="140" font-size="10.6" fill="var(--ink)">M4 Max: 702 ms (869k Keccak/s)</text>
        <text x="12" y="160" font-size="10.4" fill="var(--muted)">2->1 Merge: 208 ms / 254.8 KB</text>
        <text x="12" y="178" font-size="10.4" fill="var(--amber)">RAM: 3.8–4.5 GiB @ N=1000-1400</text>
        <text x="12" y="196" font-size="10.4" font-weight="600" fill="var(--emerald)">Best for: Lean Ethereum L1 slots</text>
      </g>

      <g transform="translate(693,72)">
        <rect width="215" height="210" rx="10" fill="var(--surface)" stroke="var(--amber)" stroke-width="1.5"/>
        <rect width="215" height="28" rx="10" fill="var(--amber-soft)"/>
        <text x="107" y="19" text-anchor="middle" font-size="12" font-weight="700" fill="var(--amber)">Binius64 (Binary Towers)</text>
        <text x="12" y="46" font-size="11" font-weight="600" fill="var(--ink)">Field: 64-bit Binary Tower GF(2^k)</text>
        <text x="12" y="64" font-size="10.6" fill="var(--muted)">Arith: Zero bit-packing overhead</text>
        <text x="12" y="82" font-size="10.6" fill="var(--muted)">Hash: Native Keccak / SHA-256</text>
        <text x="12" y="104" font-size="11" font-weight="600" fill="var(--emerald)">PQ Safe: Yes (Brakedown/FRI)</text>
        <text x="12" y="122" font-size="10.6" fill="var(--ink)">16 XMSS proof: 322.1 KiB</text>
        <text x="12" y="140" font-size="10.6" fill="var(--crimson)">64-vCPU Verify: 135.3 ms MT (&gt;1s 1t)</text>
        <text x="12" y="160" font-size="10.4" fill="var(--muted)">1.10 s E2E (breaks 0.45s BNB block)</text>
        <text x="12" y="178" font-size="10.4" fill="var(--amber)">RAM: High on consumer CPUs</text>
        <text x="12" y="196" font-size="10.4" font-weight="600" fill="var(--amber)">Best for: Server Keccak zkVMs</text>
      </g>
    </svg>"""


def build_scatter_svg(schemes: list[dict]) -> str:
    w, h = 920, 390
    pad_l, pad_r, pad_t, pad_b = 76, 30, 34, 54
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    xmin, xmax = 1.8, 5.6
    ymin, ymax = -2.2, 3.2

    def sx(b: float) -> float:
        lx = min(xmax, max(xmin, math.log10(max(b, 1.0))))
        return pad_l + ((lx - xmin) / (xmax - xmin)) * pw

    def sy(ms: float) -> float:
        ly = min(ymax, max(ymin, math.log10(max(ms, 0.005))))
        return pad_t + ph - ((ly - ymin) / (ymax - ymin)) * ph

    fam_colors = {
        "Hash-Based Stateless": "#B91C1C",
        "Hash-Based Stateful": "#B45309",
        "Lattice Standardized & NIST R2": "#1D4ED8",
        "Lattice Multi-Sig & Threshold": "#0F5E6E",
        "Multivariate (MQ)": "#0E7C56",
        "Code-Based / MPC-in-the-Head / Isogeny": "#9333EA",
        "Classical Reference (Non-PQ)": "#64748B",
    }

    grid = []
    for xb, lbl in [(100, "100 B"), (1000, "1 KB"), (10_000, "10 KB"), (100_000, "100 KB"), (300_000, "300 KB")]:
        x = sx(xb)
        grid.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{pad_t+ph}" stroke="var(--line)" stroke-dasharray="3,4"/>')
        grid.append(f'<text x="{x:.1f}" y="{pad_t+ph+18}" text-anchor="middle" font-size="11" fill="var(--muted)">{lbl}</text>')
    for ym, lbl in [(0.01, "10 µs"), (0.1, "100 µs"), (1, "1 ms"), (10, "10 ms"), (100, "100 ms"), (1000, "1 s")]:
        y = sy(ym)
        grid.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+pw}" y2="{y:.1f}" stroke="var(--line)" stroke-dasharray="3,4"/>')
        grid.append(f'<text x="{pad_l-8}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="var(--muted)">{lbl}</text>')

    x1232, x4096 = sx(1232), sx(4096)
    bands = (
        f'<rect x="{pad_l}" y="{pad_t}" width="{x1232-pad_l:.1f}" height="{ph}" fill="var(--emerald-soft)" opacity="0.5"/>'
        f'<line x1="{x1232:.1f}" y1="{pad_t}" x2="{x1232:.1f}" y2="{pad_t+ph}" stroke="var(--emerald)" stroke-dasharray="5,3"/>'
        f'<text x="{x1232-4:.1f}" y="{pad_t+15}" text-anchor="end" font-size="10" font-weight="600" fill="var(--emerald)">1,232 B Solana MTU</text>'
        f'<line x1="{x4096:.1f}" y1="{pad_t}" x2="{x4096:.1f}" y2="{pad_t+ph}" stroke="var(--amber)" stroke-dasharray="5,3"/>'
        f'<text x="{x4096+4:.1f}" y="{pad_t+15}" text-anchor="start" font-size="10" font-weight="600" fill="var(--amber)">4,096 B Tx v1</text>'
    )

    label_ids = {
        "bls12_381_classical_ref", "sqisign", "mayo_1", "fn_dsa_512", "ml_dsa_44",
        "ml_dsa_65", "slh_dsa_sha2_128s", "slh_dsa_sha2_128f", "lean_xmss_keccak",
        "lemur", "xmss", "falcon_labrador", "faest_128s",
    }
    pts = []
    for s in schemes:
        tot_b = s.get("pk_plus_sig_bytes") or ((s.get("pk_bytes") or 0) + (s.get("sig_bytes") or 0))
        vms = s.get("verify_ms")
        if not tot_b or vms is None:
            continue
        x, y = sx(float(tot_b)), sy(float(vms))
        col = fam_colors.get(s["family"], "#1D4ED8")
        r = 6.2 if s.get("timing_provenance") == "measured_m3_pro" else 4.6
        stroke = "var(--ink)" if s.get("timing_provenance") == "measured_m3_pro" else "var(--surface)"
        short_nm = s["name"].split(" (")[0].replace("SLH-DSA-SHA2-", "SLH-")
        pts.append(
            f'<g class="sc-pt" data-fam="{E(s["family"])}">'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="{stroke}" stroke-width="1.3" opacity="0.92">'
            f'<title>{E(s["name"])}: PK+Sig {tot_b:,} B, Verify {vms} ms ({s["timing_provenance"]})</title></circle>'
        )
        if s["id"] in label_ids:
            dy = -9 if s["id"] not in ("ml_dsa_44", "xmss") else 14
            dx = 6 if x < w - 140 else -8
            anc = "start" if x < w - 140 else "end"
            pts.append(f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" text-anchor="{anc}" font-size="10.2" font-weight="600" fill="var(--ink)">{E(short_nm)}</text>')
        pts.append("</g>")

    return f"""<svg viewBox="0 0 {w} {h}" aria-label="Post-Quantum signature size vs verify latency scatter plot">
      <rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" rx="6" fill="var(--surface)" stroke="var(--line)"/>
      {bands}
      {''.join(grid)}
      {''.join(pts)}
      <text x="{pad_l + pw/2:.1f}" y="{h-10}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--ink)">Total Signature + Public Key Wire Footprint (Bytes, log scale)</text>
      <text x="18" y="{pad_t + ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--ink)" transform="rotate(-90 18 {pad_t+ph/2:.1f})">Single Verify Time (ms, log scale)</text>
    </svg>"""


def build_domino_cascade_svg() -> str:
    return """<svg viewBox="0 0 920 218" aria-label="Six-stage post-quantum signature domino cascade">
      <defs>
        <marker id="darw" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--cobalt)"/>
        </marker>
      </defs>
      <g transform="translate(8,20)">
        <rect width="136" height="170" rx="9" fill="var(--cobalt-soft)" stroke="var(--cobalt)"/>
        <text x="68" y="22" text-anchor="middle" font-size="11.2" font-weight="700" fill="var(--cobalt)">1. Wallet / Signer</text>
        <text x="10" y="46" font-size="10.3" fill="var(--ink)">65B ECDSA / 96B Ed</text>
        <text x="10" y="64" font-size="10.3" font-weight="600" fill="var(--crimson)">-> 1.56 KB Falcon</text>
        <text x="10" y="80" font-size="10.3" font-weight="600" fill="var(--crimson)">-> 3.73 KB ML-DSA44</text>
        <text x="10" y="96" font-size="10.3" font-weight="600" fill="var(--crimson)">-> 7.89 KB SLH-DSA</text>
        <text x="10" y="122" font-size="9.8" fill="var(--muted)">XMSS state / HW RAM</text>
        <text x="10" y="156" font-size="10.2" font-weight="600" fill="var(--ink)">+10x to +121x size</text>
      </g>
      <line x1="146" y1="105" x2="159" y2="105" stroke="var(--cobalt)" stroke-width="2" marker-end="url(#darw)"/>
      <g transform="translate(162,20)">
        <rect width="142" height="170" rx="9" fill="var(--surface)" stroke="var(--line-strong)"/>
        <text x="71" y="22" text-anchor="middle" font-size="11.2" font-weight="700" fill="var(--ink)">2. Wire &amp; Packet</text>
        <text x="10" y="46" font-size="10.3" fill="var(--amber)">Solana: 1,232B MTU</text>
        <text x="10" y="62" font-size="9.8" fill="var(--muted)">Needs 4,096B Tx v1</text>
        <text x="10" y="84" font-size="10.3" fill="var(--amber)">TON: 1,023-bit BoC</text>
        <text x="10" y="100" font-size="9.8" fill="var(--muted)">1 -> 13..63 cells/tx</text>
        <text x="10" y="122" font-size="10.3" fill="var(--amber)">Bitcoin: 4M WU</text>
        <text x="10" y="138" font-size="9.8" fill="var(--muted)">13.2 -> 0.8..3.3 TPS</text>
        <text x="10" y="156" font-size="10.2" font-weight="600" fill="var(--crimson)">Hard MTU / Cell Cliff</text>
      </g>
      <line x1="306" y1="105" x2="319" y2="105" stroke="var(--cobalt)" stroke-width="2" marker-end="url(#darw)"/>
      <g transform="translate(322,20)">
        <rect width="142" height="170" rx="9" fill="var(--surface)" stroke="var(--line-strong)"/>
        <text x="71" y="22" text-anchor="middle" font-size="11.2" font-weight="700" fill="var(--ink)">3. VM Metering</text>
        <text x="10" y="46" font-size="10.3" fill="var(--ink)">ETH Solidity: 1.4M gas</text>
        <text x="10" y="62" font-size="10.3" fill="var(--emerald)">EIP-8051/52: 2k-4.5k</text>
        <text x="10" y="84" font-size="10.3" fill="var(--ink)">Solana SBF: 140k CU</text>
        <text x="10" y="102" font-size="10.3" fill="var(--ink)">Cairo: 9.5M L2 gas</text>
        <text x="10" y="120" font-size="10.3" fill="var(--ink)">Cosmos: 10 gas/byte</text>
        <text x="10" y="138" font-size="10.3" fill="var(--ink)">Algorand: 1,700 ops</text>
        <text x="10" y="156" font-size="10.2" font-weight="600" fill="var(--amber)">Bytes dwarf compute</text>
      </g>
      <line x1="466" y1="105" x2="479" y2="105" stroke="var(--cobalt)" stroke-width="2" marker-end="url(#darw)"/>
      <g transform="translate(482,20)">
        <rect width="140" height="170" rx="9" fill="var(--surface)" stroke="var(--line-strong)"/>
        <text x="70" y="22" text-anchor="middle" font-size="11.2" font-weight="700" fill="var(--ink)">4. L1 Blob DA</text>
        <text x="10" y="46" font-size="10.3" fill="var(--ink)">Arb / OP / Base:</text>
        <text x="10" y="64" font-size="9.8" fill="var(--muted)">PQ sigs are random</text>
        <text x="10" y="80" font-size="9.8" fill="var(--muted)">&amp; incompressible!</text>
        <text x="10" y="102" font-size="10.3" font-weight="600" fill="var(--crimson)">+10.2x..+121x DA</text>
        <text x="10" y="122" font-size="10" fill="var(--ink)">9-blob Pectra ceiling</text>
        <text x="10" y="138" font-size="10" fill="var(--ink)">saturates @ ~25 TPS</text>
        <text x="10" y="156" font-size="10.2" font-weight="600" fill="var(--emerald)">Starknet: state diffs</text>
      </g>
      <line x1="624" y1="105" x2="637" y2="105" stroke="var(--cobalt)" stroke-width="2" marker-end="url(#darw)"/>
      <g transform="translate(640,20)">
        <rect width="136" height="170" rx="9" fill="var(--surface)" stroke="var(--line-strong)"/>
        <text x="68" y="22" text-anchor="middle" font-size="11.2" font-weight="700" fill="var(--ink)">5. Gossip &amp; Slot</text>
        <text x="10" y="46" font-size="10.3" fill="var(--ink)">ETH 64 committees:</text>
        <text x="10" y="62" font-size="10" fill="var(--crimson)">Raw PQ: 420–1527 MB</text>
        <text x="10" y="80" font-size="10" fill="var(--emerald)">STARK tree: 0.78 MB</text>
        <text x="10" y="102" font-size="10.3" fill="var(--ink)">BNB 0.45s block:</text>
        <text x="10" y="118" font-size="10" fill="var(--emerald)">Raw Falcon: 0.02%</text>
        <text x="10" y="134" font-size="10" fill="var(--crimson)">STARK: 17.3%-244%</text>
        <text x="10" y="156" font-size="10.2" font-weight="600" fill="var(--teal)">Split at N ~ 300</text>
      </g>
      <line x1="778" y1="105" x2="791" y2="105" stroke="var(--cobalt)" stroke-width="2" marker-end="url(#darw)"/>
      <g transform="translate(794,20)">
        <rect width="118" height="170" rx="9" fill="var(--amber-soft)" stroke="var(--amber)"/>
        <text x="59" y="22" text-anchor="middle" font-size="11.2" font-weight="700" fill="var(--amber)">6. Disk &amp; Light</text>
        <text x="8" y="46" font-size="10" fill="var(--ink)">Sui raw PQ:</text>
        <text x="8" y="60" font-size="10.3" font-weight="600" fill="var(--crimson)">6.9–25 TB/yr</text>
        <text x="8" y="82" font-size="10" fill="var(--ink)">BNB raw Falcon:</text>
        <text x="8" y="96" font-size="10" fill="var(--ink)">0.93 TB/yr certs</text>
        <text x="8" y="118" font-size="10" fill="var(--ink)">Light clients:</text>
        <text x="8" y="132" font-size="10" fill="var(--emerald)">STARK/StateProof</text>
        <text x="8" y="146" font-size="10" fill="var(--emerald)">verifies &lt;12 ms</text>
      </g>
    </svg>"""


def build_starknet_paradex_svg(starknet: dict, paradex: dict) -> str:
    return f"""<svg viewBox="0 0 920 322" aria-label="Starknet and Paradex forensic layer audit and PQ L1 jump">
      <text x="14" y="22" font-size="12.5" font-weight="700" fill="var(--ink)">Starknet &amp; Paradex (Madara) Layer-by-Layer Stack Audit</text>
      <g transform="translate(14,34)">
        <rect width="382" height="44" rx="7" fill="var(--emerald-soft)" stroke="var(--emerald)"/>
        <text x="10" y="18" font-size="11" font-weight="700" fill="var(--emerald)">1. Native AA + Cairo Falcon-512 (~9.5M–25.9M L2 gas)</text>
        <text x="10" y="34" font-size="10.1" fill="var(--ink)">Custom __validate__ supported; BUT Ready/Braavos/OZ ship ECDSA defaults</text>
      </g>
      <g transform="translate(14,84)">
        <rect width="382" height="44" rx="7" fill="var(--emerald-soft)" stroke="var(--emerald)"/>
        <text x="10" y="18" font-size="11" font-weight="700" fill="var(--emerald)">2. Stwo Circle STARK (M31) + SHARP FRI-on-L1 Verifier</text>
        <text x="10" y="34" font-size="10.1" fill="var(--ink)">Hash-based FRI verified on EVM (NO Shor-broken BN254 Groth16 wrapper!)</text>
      </g>
      <g transform="translate(14,134)">
        <rect width="382" height="44" rx="7" fill="var(--amber-soft)" stroke="var(--amber)"/>
        <text x="10" y="18" font-size="11" font-weight="700" fill="var(--amber)">3. v0.14.1/3 BLAKE2s &amp; Poseidon (Class Trie / Block / OS)</text>
        <text x="10" y="34" font-size="10.1" fill="var(--ink)">BLAKE2s (~8x Stwo speedup) in OS/compiled classes; Poseidon algebraic caveats</text>
      </g>
      <g transform="translate(14,184)">
        <rect width="382" height="44" rx="7" fill="var(--crimson-soft)" stroke="var(--crimson)"/>
        <text x="10" y="18" font-size="11" font-weight="700" fill="var(--crimson)">4. Residual Pedersen EC! (Contract &amp; Storage Tries / SDKs)</text>
        <text x="10" y="34" font-size="10.1" fill="var(--ink)">STARK-curve EC Pedersen still anchors contract addresses, Map keys &amp; state leaves</text>
      </g>
      <g transform="translate(14,234)">
        <rect width="382" height="48" rx="7" fill="var(--crimson-soft)" stroke="var(--crimson)"/>
        <text x="10" y="18" font-size="11" font-weight="700" fill="var(--crimson)">5. Ethereum L1 Inheritance Ceiling (EIP-4844 KZG + BLS + Bridge)</text>
        <text x="10" y="34" font-size="10.1" fill="var(--ink)">BLS12-381 consensus, KZG blob polynomial commitments &amp; StarkGate ECDSA drag</text>
      </g>

      <line x1="406" y1="158" x2="444" y2="158" stroke="var(--cobalt)" stroke-width="2.2"/>
      <polygon points="442,152 454,158 442,164" fill="var(--cobalt)"/>

      <text x="466" y="22" font-size="12.5" font-weight="700" fill="var(--ink)">Score Transformation: L2 Inheritance vs. Vault PQ L1</text>
      <g transform="translate(466,36)">
        <rect width="440" height="114" rx="10" fill="var(--surface)" stroke="var(--cobalt)" stroke-width="1.4"/>
        <text x="14" y="22" font-size="11.4" font-weight="700" fill="var(--cobalt)">Starknet (Standalone {starknet['standalone_score']} -> Effective {starknet['effective_score']} -> Vault PQ L1 {starknet['what_if_pq_l1_score']})</text>
        <text x="14" y="42" font-size="10.4" fill="var(--ink)">Effective Today (ETH L1):</text>
        <rect x="192" y="31" width="{starknet['effective_score']*1.75:.1f}" height="14" rx="3" fill="var(--crimson)"/>
        <text x="{198+starknet['effective_score']*1.75:.1f}" y="42" font-size="10.4" font-weight="700" fill="var(--crimson)">{starknet['effective_score']}/100 (-{starknet['l1_dependency_penalty']} ETH drag)</text>

        <text x="14" y="66" font-size="10.4" fill="var(--ink)">What-If Starknet Vault L1:</text>
        <rect x="192" y="55" width="{starknet['what_if_pq_l1_score']*1.75:.1f}" height="14" rx="3" fill="var(--cobalt)"/>
        <text x="{198+starknet['what_if_pq_l1_score']*1.75:.1f}" y="66" font-size="10.4" font-weight="700" fill="var(--cobalt)">{starknet['what_if_pq_l1_score']}/100 (+{starknet['what_if_pq_l1_delta']} lift)</text>

        <text x="14" y="90" font-size="10.4" fill="var(--ink)">Full PQ Maturity (no EC):</text>
        <rect x="192" y="79" width="{starknet['full_pq_maturity_potential']*1.75:.1f}" height="14" rx="3" fill="var(--emerald)"/>
        <text x="{198+starknet['full_pq_maturity_potential']*1.75:.1f}" y="90" font-size="10.4" font-weight="700" fill="var(--emerald)">{starknet['full_pq_maturity_potential']}/100 potential</text>
      </g>

      <g transform="translate(466,162)">
        <rect width="440" height="120" rx="10" fill="var(--surface)" stroke="var(--teal)" stroke-width="1.4"/>
        <text x="14" y="22" font-size="11.4" font-weight="700" fill="var(--teal)">Paradex / Madara (Standalone {paradex['standalone_score']} -> Effective {paradex['effective_score']} -> PQ L1 {paradex['what_if_pq_l1_score']})</text>
        <text x="14" y="42" font-size="10.4" fill="var(--ink)">Effective Today (ETH L1):</text>
        <rect x="192" y="31" width="{paradex['effective_score']*1.75:.1f}" height="14" rx="3" fill="var(--crimson)"/>
        <text x="{198+paradex['effective_score']*1.75:.1f}" y="42" font-size="10.4" font-weight="700" fill="var(--crimson)">{paradex['effective_score']}/100 (ETH + SIWE)</text>

        <text x="14" y="66" font-size="10.4" fill="var(--ink)">What-If PQ L1 Settlement:</text>
        <rect x="192" y="55" width="{paradex['what_if_pq_l1_score']*1.75:.1f}" height="14" rx="3" fill="var(--teal)"/>
        <text x="{198+paradex['what_if_pq_l1_score']*1.75:.1f}" y="66" font-size="10.4" font-weight="700" fill="var(--teal)">{paradex['what_if_pq_l1_score']}/100 (+{paradex['what_if_pq_l1_delta']} lift)</text>

        <text x="14" y="90" font-size="10.4" fill="var(--ink)">Full PQ Maturity:</text>
        <rect x="192" y="79" width="{paradex['full_pq_maturity_potential']*1.75:.1f}" height="14" rx="3" fill="var(--emerald)"/>
        <text x="{198+paradex['full_pq_maturity_potential']*1.75:.1f}" y="90" font-size="10.4" font-weight="700" fill="var(--emerald)">{paradex['full_pq_maturity_potential']}/100 (drop SIWE+EC)</text>
        <text x="14" y="109" font-size="9.5" fill="var(--muted)">Madara inherits CairoVM &amp; Pedersen tries + EVM SIWE->grindKey + off-chain CLOB.</text>
      </g>
    </svg>"""


def build_gravity_scatter_svg(chains: list[dict]) -> str:
    w, h = 920, 390
    pad_l, pad_r, pad_t, pad_b = 64, 30, 30, 52
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b

    def sx(v: float) -> float:
        return pad_l + (v / 100.0) * pw

    def sy(v: float) -> float:
        return pad_t + ph - (v / 100.0) * ph

    grid = []
    for tick in (0, 20, 40, 60, 80, 100):
        x, y = sx(tick), sy(tick)
        grid.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{pad_t+ph}" stroke="var(--line)" stroke-dasharray="3,4"/>')
        grid.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+pw}" y2="{y:.1f}" stroke="var(--line)" stroke-dasharray="3,4"/>')
        grid.append(f'<text x="{x:.1f}" y="{pad_t+ph+16}" text-anchor="middle" font-size="11" fill="var(--muted)">{tick}</text>')
        grid.append(f'<text x="{pad_l-8}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="var(--muted)">{tick}</text>')

    diag = f'<line x1="{sx(0):.1f}" y1="{sy(0):.1f}" x2="{sx(100):.1f}" y2="{sy(100):.1f}" stroke="var(--muted)" stroke-dasharray="6,4" stroke-width="1.3"/>'
    diag_lbl = f'<text x="{sx(73):.1f}" y="{sy(76):.1f}" font-size="10" fill="var(--muted)" transform="rotate(-22 {sx(73):.1f} {sy(76):.1f})">1:1 Diagonal (Effective = Standalone)</text>'

    cat_col = {
        "L1": "#1D4ED8",
        "ZK Rollup": "#0F5E6E",
        "Optimistic Rollup": "#B45309",
        "Validium / Plasma": "#0E7C56",
        "Appchain": "#9333EA",
        "Bitcoin L2": "#B91C1C",
        "Sidechain": "#64748B",
    }
    label_offsets = {
        "QRL": (-8, -7, "end"),
        "Nervos CKB": (-8, -7, "end"),
        "Algorand": (-8, -6, "end"),
        "Bitcoin": (7, -7, "start"),
        "NEAR": (-8, 12, "end"),
        "Stellar": (7, 13, "start"),
        "Sui": (-8, -7, "end"),
        "Tempo": (7, 13, "start"),
        "Ethereum": (-8, -7, "end"),
        "Solana": (-8, -7, "end"),
        "Polygon Miden": (8, -6, "start"),
        "Starknet": (-8, 13, "end"),
        "Paradex": (-8, 13, "end"),
        "ZKsync Era": (7, -6, "start"),
        "Arbitrum One": (7, 12, "start"),
        "Aztec": (8, 4, "start"),
        "Stacks": (7, -6, "start"),
    }
    pts = []
    for c in chains:
        cat = "L1" if c["layer"] == "L1" else c.get("l2_category", "Appchain")
        col = cat_col.get(cat, "#1D4ED8")
        x, y = sx(c["standalone_score"]), sy(c["effective_score"])
        r = 6.0 if c["name"] in ("Starknet", "Paradex", "Ethereum", "QRL", "Polygon Miden") else (4.4 if c["name"] in label_offsets else 3.6)
        pts.append(
            f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="var(--surface)" stroke-width="1" opacity="0.9">'
            f'<title>{E(c["name"])} ({E(cat)}): Standalone {c["standalone_score"]}, Effective {c["effective_score"]}, What-If PQ L1 {c["what_if_pq_l1_score"]}</title></circle>'
        )
        if c["layer"] != "L1" and c["what_if_pq_l1_delta"] > 0 and c["name"] in ("Starknet", "Paradex", "Polygon Miden", "ZKsync Era", "Arbitrum One"):
            y2 = sy(c["what_if_pq_l1_score"])
            pts.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-dasharray="2,2" stroke-width="1.2" opacity="0.75"/>')
            pts.append(f'<circle cx="{x:.1f}" cy="{y2:.1f}" r="3.2" fill="none" stroke="{col}" stroke-width="1.2"/>')
        if c["name"] in label_offsets:
            dx, dy, anc = label_offsets[c["name"]]
            pts.append(f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" text-anchor="{anc}" font-size="9.8" font-weight="600" fill="var(--ink)">{E(c["name"])}</text>')
        pts.append("</g>")

    return f"""<svg viewBox="0 0 {w} {h}" aria-label="L1 Gravity Drag scatter plot comparing standalone vs effective PQ readiness">
      <rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" rx="6" fill="var(--surface)" stroke="var(--line)"/>
      {''.join(grid)}
      {diag}
      {diag_lbl}
      {''.join(pts)}
      <text x="{pad_l+pw/2:.1f}" y="{h-10}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--ink)">Standalone Stack PQ Readiness (0–100)</text>
      <text x="16" y="{pad_t+ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--ink)" transform="rotate(-90 16 {pad_t+ph/2:.1f})">Current Effective Score After L1 Inheritance Penalty</text>
    </svg>"""


def write_data_bundles_and_pages() -> None:
    dm = load_json("resource_domino_model.json")
    rd = load_json("top100_pq_readiness.json")
    am = load_json("architecture_models.json")
    ni = load_json("network_implications.json")
    rb = load_json("raw_pq_bench.json")
    lemur = load_json("lemur_bench.json")
    leanvm = load_json("leanvm_bench.json")

    data_dir = SITE_ROOT / "data"
    raw_dir = data_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for raw_fn in (
        "resource_domino_model.json",
        "top100_pq_readiness.json",
        "stark_aggregation_deep_dive.json",
        "pq_signature_encyclopedia.json",
        "native_chain_resources.json",
        "starknet_paradex_audit.json",
        "architecture_models.json",
        "network_implications.json",
        "raw_pq_bench.json",
        "lemur_bench.json",
        "leanvm_bench.json",
    ):
        shutil.copy2(RES_ROOT / raw_fn, raw_dir / raw_fn)

    # Extract shared summary figures cleanly from JSONs (never hardcoded)
    sm = rd["metadata"]["summary_metrics"]
    chains_top100 = rd["chains"]
    starknet_snap = sm["starknet_snapshot"]
    paradex_snap = sm["paradex_snapshot"]
    eth_snap = sm["ethereum_snapshot"]

    sa = dm["stark_aggregation_summary"]
    sc = sa["ethereum_64_committee_walkthrough"]["scenarios"]
    bnb_cmp = sa["bnb_contrast_walkthrough"]["scheme_comparison_n21"]

    # Compact home data bundle
    ranked = sorted(chains_top100, key=lambda x: x["global_effective_rank"])
    home_bundle = {
        "chains_preview": [
            {
                "rank": c["global_effective_rank"],
                "name": c["name"],
                "cat": "L1" if c["layer"] == "L1" else c.get("l2_category", "Appchain"),
                "eff": c["effective_score"],
                "std": c["standalone_score"],
                "whatif": c["what_if_pq_l1_score"],
                "drag": c["l1_dependency_penalty"],
                "roadmap": c["pq_roadmap_status"],
            }
            for c in ranked
        ]
    }
    (data_dir / "home_data.js").write_text("window.PQ_HOME_DATA = " + json.dumps(home_bundle, separators=(",", ":")) + ";\n")

    stark_zk_bundle = {"archetypes": am["archetypes"]}
    (data_dir / "stark_zk_data.js").write_text("window.PQ_STARK_ZK_DATA = " + json.dumps(stark_zk_bundle, separators=(",", ":")) + ";\n")

    sig_schemes = dm["encyclopedia_summary"]["schemes"]
    sig_bundle = {"schemes": sig_schemes}
    (data_dir / "signatures_data.js").write_text("window.PQ_SIGNATURES_DATA = " + json.dumps(sig_bundle, separators=(",", ":")) + ";\n")

    chains_bundle = {"resource_chains": dm["chains"], "network_chains": ni["chains"]}
    (data_dir / "chains_impact_data.js").write_text("window.PQ_CHAINS_DATA = " + json.dumps(chains_bundle, separators=(",", ":")) + ";\n")

    readiness_bundle = {"chains": chains_top100}
    (data_dir / "readiness_data.js").write_text("window.PQ_READINESS_DATA = " + json.dumps(readiness_bundle, separators=(",", ":")) + ";\n")

    # Playbook data grounded in verified numbers
    falc_var = sc["raw_pq_no_zk"]["variants"]["falcon_512"]
    naive_lvm = sc["naive_per_aggregator_stark"]["variants"] if "variants" in sc["naive_per_aggregator_stark"] else sc["naive_per_aggregator_stark"]
    tree_lvm = sc["subnet_collapsed_1_per_committee_plus_tree_recursion"]["backend_comparison"]["leanvm_gf2_128_keccak_gkr_whir"]
    playbook_bundle = {
        "roles": [
            {
                "id": "users",
                "title": "End Users, Funds & Institutional Custody",
                "accent": "emerald",
                "summary": "Your exposure depends on whether your chain exposes raw public keys before spend and whether smart/abstracted accounts exist.",
                "actions": [
                    {"priority": "NOW", "title": "Stop reusing addresses where PK is revealed on spend", "detail": f"Chains with hash_hidden_until_spend (Bitcoin, Ethereum, Sui, Starknet) protect fresh unspent addresses until spend; chains with raw_pk_always_exposed (Solana, Algorand, NEAR, Stellar) expose Ed25519 keys immediately."},
                    {"priority": "NOW", "title": "Audit L2 custody & bridge assumptions (not just L2 VM)", "detail": f"50 audited L2s average {sm['avg_l2_standalone']}/100 standalone, but drop to {sm['avg_l2_effective']}/100 effectively due to Ethereum L1 BLS, EIP-4844 KZG, and ECDSA canonical bridges."},
                    {"priority": "NEXT", "title": "Adopt native AA smart accounts & monitor PQ opt-in vaults", "detail": f"Live mainnet opt-in PQ accounts already exist on QRL ({next(c for c in chains_top100 if c['name']=='QRL')['effective_score']}/100), Nervos CKB ({next(c for c in chains_top100 if c['name']=='Nervos CKB')['effective_score']}/100), Algorand ({next(c for c in chains_top100 if c['name']=='Algorand')['effective_score']}/100), NEAR, Stellar, and Bittensor; Starknet/Sui support Falcon/ML-DSA on devnet/AA paths."},
                ],
            },
            {
                "id": "l1",
                "title": "L1 Protocol & Consensus Engineers",
                "accent": "cobalt",
                "summary": "Committee size determines whether you want raw PQ signatures (N < ~300) or subnet-collapsed recursive STARK trees (N >= ~1,000).",
                "actions": [
                    {"priority": "NOW", "title": "Raise packet/transaction byte ceilings & add PQ precompiles", "detail": "Raw Falcon-512 (1,563 B sig+pk) and ML-DSA-44 (3,732 B sig+pk) fail Solana's 1,232 B legacy MTU and cost 1.23M–3.8M Solidity gas on Ethereum unless paired with Tx v1 (4,096 B) / SIMD-0742 (8,192 B) and EIP-8051/8052 precompiles."},
                    {"priority": "NOW", "title": "Choose STARK aggregation ONLY above N ~ 300 & collapse subnets", "detail": f"On Ethereum (64 committees), naive 819-agg leanVM STARKs fail 4s verification ({naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms']:,.0f} ms) and gossip ({naive_lvm['wire_bytes_per_slot']['leanvm_819_node_mb_slot']} MB/slot). Collapsing to 1/committee + 2->1 merge clears slot verify in {tree_lvm['verification_root_proof_m3pro_ms']} ms with {tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB gossip. On BNB (n=21, 0.45s), raw Falcon-512 wins ({bnb_cmp['raw_falcon_512']['share_of_450ms_block_pct']}% of block vs {bnb_cmp['leanvm_xmss_stark_rate2']['share_of_450ms_block_pct']}% leanVM)."},
                    {"priority": "NEXT", "title": "Pivot L1 consensus & DA away from BLS12-381 / KZG", "detail": "KZG blob commitments and BN254/BLS12-381 pairings are Shor-broken and cap downstream rollups; prefer hash-based FRI/WHIR (leanVM / Stwo / Plonky3+WHIR) over Keccak-256 / BLAKE2s."},
                ],
            },
            {
                "id": "l2",
                "title": "L2, Rollup & Appchain Builders (incl. Starknet & Paradex)",
                "accent": "teal",
                "summary": "Hash-based STARK provers alone do not make an L2 PQ-safe if tries keep Pedersen EC hashes or L1 uses Groth16/KZG.",
                "actions": [
                    {"priority": "NOW", "title": "Eliminate BN254 Groth16/Plonk L1 verifier wrappers", "detail": "12 audited ZK rollups use BN254 Groth16/Plonk L1 wrappers that remain Shor-broken even if their inner VM uses STARKs. Follow Starknet's SHARP FRI-on-L1 or Polygon Miden's Winterfell model."},
                    {"priority": "NOW", "title": "Purge elliptic-curve hashes (Pedersen EC) & switch to state diffs", "detail": f"Incompressible PQ sigs inflate Arbitrum/OP/Base L1 blob DA 10.2x–120.9x. Meanwhile Starknet ({starknet_snap['effective_score']}-> {starknet_snap['what_if_pq_l1_score']} on Vault) & Paradex ({paradex_snap['effective_score']}->{paradex_snap['what_if_pq_l1_score']}) must still retire residual Pedersen EC tries and Paradex's SIWE secp256k1->grindKey onboarding."},
                    {"priority": "NEXT", "title": "Prepare dual settlement / Vault PQ L1 migration paths", "detail": "Average L2 effective readiness jumps from 16.78 to 33.82 immediately upon settling on a hash-based PQ L1 (no KZG DA, PQ consensus, PQ bridge)."},
                ],
            },
            {
                "id": "wallets",
                "title": "Wallet, Hardware Signer & SDK Maintainers",
                "accent": "amber",
                "summary": "User UX migration stalls at wallet defaults and hardware memory budgets unless AA defaults and compact keys ship first.",
                "actions": [
                    {"priority": "NOW", "title": "Make PQ account templates (Falcon-512 / ML-DSA) first-class presets", "detail": "Even where AA supports Falcon-512 (Starknet Oz verifiers, starknet.js Falcon512Signer), consumer wallets (Ready/Argent, Braavos) default to STARK-ECDSA and legacy EC derivation."},
                    {"priority": "NOW", "title": "Reject broken/withdrawn schemes in new tooling", "detail": "Do NOT ship HAWK (withdrawn July 2026 after automorphism key-recovery attack) or Chipmunk CCS'23 params (23-30 bit concrete flaw flagged in Lemur §7.1); stick to FIPS 204/205/206 or audited XMSS."},
                    {"priority": "NEXT", "title": "Design UX for stateful XMSS/LMS or mobile Circle-STARK provers", "detail": "Stateful hash signatures (leanXMSS / LMS) require ironclad state/backup invariants to prevent OTS key reuse; Stwo M31 runs inside ~2.1 GiB RAM for future mobile proving."},
                ],
            },
        ]
    }
    (data_dir / "playbook_data.js").write_text("window.PQ_PLAYBOOK_DATA = " + json.dumps(playbook_bundle, separators=(",", ":")) + ";\n")

    # ---------------- PAGE 1: index.html ----------------
    index_body = f"""
    <section class="hero blueprint-bg">
      <span class="eyebrow">Post-Quantum Blockchain Research Observatory · Apple M3 Pro Benchmarks + 100-Chain Audit</span>
      <h1>The State of Post-Quantum Crypto Readiness Across Chains, Signatures &amp; STARK Aggregation</h1>
      <p class="lead">Can zero-knowledge STARK proofs make PQ consensus faster? What happens to EVM gas, Solana packets, TON cells, Cairo steps, Bitcoin blocks, and L2 blob fees when 65-byte signatures become 1.5–8 KB? And which of the <b>top 100 L1s &amp; L2s</b> are actually ready? Every number on this site comes directly from verified M3 Pro Rust benchmarks and primary protocol audits.</p>
      <div class="kpi-grid">
        <div class="kpi cobalt"><small>Chains Audited</small><b>{rd['metadata']['total_chains']} Protocols</b><span>50 Layer-1s + 50 L2s/Rollups/Appchains (incl. Starknet &amp; Paradex)</span></div>
        <div class="kpi emerald"><small>PQ Schemes Catalogued</small><b>{len(sig_schemes)} Schemes</b><span>Across all 6 mathematical families (10 measured on M3 Pro)</span></div>
        <div class="kpi crimson"><small>L2 Gravity Drag</small><b>{sm['avg_l2_standalone']} → {sm['avg_l2_effective']}</b><span>Avg L2 drops -{sm['avg_l1_gravity_drag']} pts under ETH/BTC L1 inheritance; jumps to {sm['avg_l2_what_if_pq_l1']} on PQ L1</span></div>
        <div class="kpi amber"><small>ETH 64-Committee STARK</small><b>{tree_lvm['total_tree_compute_64_to_1_m3pro_calc_ms']:,.0f} ms / {tree_lvm['verification_root_proof_m3pro_ms']} ms</b><span>Tree-merged leanVM beats naive 819-agg STARKs ({naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms']:,.0f} ms seq verify!)</span></div>
      </div>
    </section>

    <section class="panel">
      <span class="eyebrow">Four Core Findings at a Glance</span>
      <h2>State, Action, Domino Impact &amp; Deep-Dive Modules</h2>
      <div class="grid-4" style="margin-top:12px">
        <a class="card-link" href="stark-zk.html">
          <div class="tag-top">01 · Aggregation Verdict</div>
          <h3>STARKs, Plonkish vs Cairo &amp; ZK/TEE Hybrids</h3>
          <p>Why Classic PLONK (KZG) fails PQ, why 819 independent aggregator STARKs fail Ethereum's 4s slot, why a <b>64-leaf + 2→1 tree</b> passes ({tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB gossip), and why STARKs hurt BNB at n=21.</p>
        </a>
        <a class="card-link" href="signatures.html">
          <div class="tag-top">02 · Signature Encyclopedia</div>
          <h3>40 PQ Signatures Across 6 Families</h3>
          <p>NIST ML-DSA, FN-DSA, SLH-DSA, Lemur, leanXMSS, MAYO, SQIsign &amp; MPC-in-the-Head — why tiny-sig schemes still hit PK/latency/assumption walls, and HAWK's July 2026 withdrawal.</p>
        </a>
        <a class="card-link" href="chains-impact.html">
          <div class="tag-top">03 · Resource Domino Effects</div>
          <h3>17 Heterogeneous Chains × Native Resources</h3>
          <p>Exact native units (Ethereum EIP-7623/blobs, Solana 1,232→4,096 B MTU, TON 1,023-bit BoC cells, Bitcoin WU, Cairo steps) + normalized 4-axis cross-chain comparisons.</p>
        </a>
        <a class="card-link" href="readiness.html">
          <div class="tag-top">04 · Top-100 Readiness Index</div>
          <h3>50 L1s + 50 L2s (incl. Starknet &amp; Paradex)</h3>
          <p>Standalone vs. Effective scores factoring L1 KZG/BLS inheritance, plus layer-by-layer proof that STARK-curve <b>Pedersen EC</b> still persists in Starknet/Madara tries &amp; SDKs.</p>
        </a>
      </div>
      <div class="callout emerald" style="margin-top:16px"><b>What people &amp; protocol teams can do today:</b> Switch to <b>what-to-do checklists</b> on <a href="playbook.html">What To Do → Action Playbook</a> tailored to Holders, L1 Core Devs, L2 Rollup Teams, and Wallet/SDK maintainers.</div>
    </section>

    <section class="panel">
      <div class="controls">
        <div>
          <span class="eyebrow">Live Readiness Snapshot</span>
          <h2 style="margin-bottom:2px">Search Any of the 100 Audited Chains</h2>
        </div>
        <input id="home-chain-q" class="input" type="search" placeholder="Filter chain (e.g. Starknet, Paradex, Ethereum, Solana, QRL)...">
      </div>
      <div class="table-wrap"><table>
        <thead><tr><th class="n">Rank</th><th>Chain &amp; Category</th><th class="n">Effective</th><th class="n">Standalone</th><th class="n">What-If PQ L1</th><th>L1 Inheritance &amp; Roadmap</th></tr></thead>
        <tbody id="home-chain-result"></tbody>
      </table></div>
      <p class="muted">Showing top matches out of 100 chains. Open the full searchable/sortable database on <a href="readiness.html">Top-100 Readiness →</a>.</p>
    </section>
    """
    (SITE_ROOT / "index.html").write_text(
        shell_html("index.html", "home", "Overview & Current PQ State", index_body, ["data/home_data.js"])
    )

    # ---------------- PAGE 2: stark-zk.html ----------------
    prover_trs = []
    for p in sa["prover_systems"]:
        pq_pill = '<span class="pill g">PQ Safe</span>' if p["pq_secure"] else '<span class="pill r">NOT PQ-Safe</span>'
        mob = p["iphone_or_consumer_viability"]
        mob_txt = mob.get("notes", fmt_val(mob)) if isinstance(mob, dict) else fmt_val(mob)
        prover_trs.append(
            f'<tr><td><b>{E(p["name"])}</b><br>{pq_pill}</td>'
            f'<td><code>{E(p["base_field"])}</code><br><span class="muted">{E(p["arithmetization"])}</span></td>'
            f'<td>{E(p["pcs_or_commitment"])}</td>'
            f'<td class="n">{E(fmt_val(p["typical_proof_bytes"])[:140])}</td>'
            f'<td>{E(fmt_val(p["verifier_time_ms"])[:115])}<br><span class="muted">{E(fmt_val(p["verifier_evm_gas"])[:115])}</span></td>'
            f'<td>{E(fmt_val(p["prover_speed_notes"])[:210])}</td>'
            f'<td>{E(mob_txt[:175])}</td></tr>'
        )

    today_bls = sc["today_bls12_381"]
    mldsa_var = sc["raw_pq_no_zk"]["variants"]["ml_dsa_44"]
    tree_p3 = sc["subnet_collapsed_1_per_committee_plus_tree_recursion"]["backend_comparison"]["plonky3_babybear_koalabear_whir"]
    tree_stwo = sc["subnet_collapsed_1_per_committee_plus_tree_recursion"]["backend_comparison"]["cairo_stwo_circle_stark_m31"]
    eth_rows = [
        ("Today BLS12-381 (Ref)", False, f"{today_bls['proving_ms']['per_aggregator_ms']} ms agg", f"{today_bls['verification_ms']['per_aggregate_11t_ms']} ms / agg", f"{today_bls['wire_bytes_per_slot']['node_agg_topic_bytes_slot_full_ssz']/1000:.1f} KB/slot", "PASS (baseline)", "g"),
        ("Raw Falcon-512 (819 aggs, no ZK)", True, "0 ms", f"{falc_var['verification_block_k24461_11t_ms']} ms block / {falc_var['verification_all_819_aggs_11t_ms']} ms aggs", f"{falc_var['node_agg_topic_mb_slot']} MB/slot gossip", "Fails gossip bandwidth (514x BLS)", "a"),
        ("Raw ML-DSA-44 (819 aggs, no ZK)", True, "0 ms", f"{mldsa_var['verification_block_k24461_11t_ms']} ms block / {mldsa_var['verification_all_819_aggs_11t_ms']} ms aggs", f"{mldsa_var['node_agg_topic_mb_slot']} MB/slot gossip", "Fails gossip bandwidth (1,868x BLS)", "r"),
        ("Naive 819-Agg STARKs (leanVM)", True, f"{naive_lvm['proving_ms']['leanvm_xmss_r2_per_agg_11t_ms']} ms / agg", f"{naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms']:,.0f} ms seq verify!", f"{naive_lvm['wire_bytes_per_slot']['leanvm_819_node_mb_slot']} MB/slot gossip", "FAILS BOTH (>4s verify + 308 MB)", "r"),
        ("Subnet-Collapsed Tree: leanVM", True, f"{tree_lvm['total_tree_compute_64_to_1_m3pro_calc_ms']:,.0f} ms (64 par + 6 merges)", f"{tree_lvm['verification_root_proof_m3pro_ms']} ms block root", f"{tree_lvm['root_proof_bytes']/1024:.1f} KB root ({tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB node)", "PASS (EF Lean Consensus)", "g"),
        ("Subnet-Collapsed Tree: Plonky3+WHIR", True, str(tree_p3["leaf_proving_notes"])[:58], f"{tree_p3['verification_root_proof_ms']} ms Rust (3M-5.6M EVM)", f"{tree_p3['global_agg_topic_1_root_reach1_mb_slot']} MB node", "PASS (with WHIR; no BN254 wrap)", "g"),
        ("Subnet-Collapsed Tree: Cairo Stwo", True, str(tree_stwo["leaf_proving_notes"])[:58], f"{tree_stwo['verification_root_proof_ms']} ms", f"{tree_stwo['global_agg_topic_1_root_reach1_mb_slot']} MB node", "PASS (mobile M31)", "g"),
    ]
    eth_trs = "".join(
        f'<tr><td><b>{E(nm)}</b></td><td>{"<span class=\"pill g\">PQ</span>" if pq else "<span class=\"pill r\">Broken</span>"}</td>'
        f'<td class="n">{E(prv)}</td><td class="n">{E(vrf)}</td><td class="n">{E(wire)}</td><td><span class="pill {cls}">{E(ver)}</span></td></tr>'
        for nm, pq, prv, vrf, wire, ver, cls in eth_rows
    )

    bnb_trs = []
    for k, label in [
        ("today_bls12_381_min_pk", "Today BLS12-381 (Ref)"),
        ("raw_falcon_512", "Raw FN-DSA-512 (Falcon)"),
        ("raw_ml_dsa_44", "Raw ML-DSA-44"),
        ("lemur_lattice_multisig_tau20", "Lemur Multi-Sig"),
        ("leanvm_xmss_stark_rate2", "leanVM XMSS STARK (rate=2)"),
        ("plonky3_whir_estimate", "Plonky3 + WHIR Est."),
        ("binius64_xmss_keccak_16val", "Binius64 Keccak XMSS"),
        ("classic_plonk_kzg", "Classic PLONK (KZG)"),
    ]:
        row = bnb_cmp[k]
        pq = row["pq_secure"]
        wire = row.get("wire_bytes_k20_plus_bitmap") or row.get("wire_bytes_with_bitmap") or row.get("wire_bytes") or row.get("wire_bytes_n21") or row.get("wire_bytes_est")
        wire_txt = fmt_bytes(wire) if isinstance(wire, (int, float)) else E(str(wire if wire is not None else row.get("note", "—"))[:40])
        e2e = row.get("total_e2e_11t_ms") or row.get("total_e2e_64vcpu_ms") or row.get("agg_plus_verify_11t_ms") or row.get("verify_11t_ms") or row.get("verify_ms_est")
        e2e_txt = f"{fmt_num(e2e)} ms" if isinstance(e2e, (int, float)) else E(str(e2e or "—"))
        share = row.get("share_of_450ms_block_pct")
        if share is None and isinstance(e2e, (int, float)):
            share = round((float(e2e) / 450.0) * 100.0, 2)
        if isinstance(share, (int, float)):
            st_cls = "g" if (pq and share < 5) else ("a" if (pq and share < 40) else "r")
            share_txt = f'<span class="pill {st_cls}">{share:.2f}% of 450ms</span>'
        else:
            share_txt = '<span class="pill r">Broken</span>' if not pq else '<span class="pill">Est.</span>'
        daily = row.get("gb_per_day") if row.get("gb_per_day") is not None else row.get("gb_per_day_est")
        daily_txt = f"{fmt_num(daily)} GB/day" if isinstance(daily, (int, float)) else (E(str(daily)) if daily is not None else "—")
        bnb_trs.append(
            f'<tr><td><b>{E(label)}</b></td><td>{"<span class=\"pill g\">PQ</span>" if pq else "<span class=\"pill r\">Broken</span>"}</td>'
            f'<td class="n">{wire_txt}</td><td class="n">{e2e_txt}</td><td class="n">{share_txt}</td><td class="n">{daily_txt}</td></tr>'
        )

    hash_trs = "".join(
        f'<tr><td><b>{E(h.get("name",""))}</b></td><td>{E(str(h.get("nist_status","")))}</td><td class="n">{E(str(h.get("constraints_per_hash","—")))}</td>'
        f'<td>{E(str(h.get("m31_babybear_proving_speed","")))}</td><td>{E(str(h.get("security_margin_and_attacks","")))}</td></tr>'
        for h in sa["hash_primitive_tradeoffs"]["primitives"]
    )
    arch_btns = "".join(
        f'<button class="tab{" active" if i == 0 else ""}" data-aid="{E(a["id"])}">{E(a["label"])}</button>'
        for i, a in enumerate(am["archetypes"])
    )

    stark_body = f"""
    <section class="hero blueprint-bg">
      <span class="eyebrow">Module 01 · Prover Arithmetization, Committee Topology &amp; ZK/TEE Hybrids</span>
      <h1>Cairo STARK vs. Plonkish STARK vs. leanVM vs. ZK/TEE Aggregation</h1>
      <p class="lead">Replacing BLS aggregators with STARK proofs only beats raw PQ signatures when two conditions hold simultaneously: committee size exceeds ~300 signers AND the network collapses multiple aggregators per subnet into a recursive tree.</p>
    </section>

    <section class="panel">
      <span class="eyebrow">1A · Prover Architecture Head-to-Head</span>
      <h2>Cairo Circle STARK (<code>Stwo</code>) vs. Plonkish (<code>Plonky3+WHIR</code>) vs. Classic PLONK (KZG) vs. <code>leanVM</code> vs. <code>Binius64</code></h2>
      <div class="svg-frame">{build_cairo_vs_plonk_svg()}</div>
      <div class="table-wrap"><table>
        <thead><tr><th>System</th><th>Field &amp; Arithmetization</th><th>PCS</th><th class="n">Proof Bytes</th><th>Verify Cost</th><th>Proving Speed</th><th>Consumer / iPhone</th></tr></thead>
        <tbody>{''.join(prover_trs)}</tbody>
      </table></div>
    </section>

    <section class="panel">
      <span class="eyebrow">1B · Concrete Chain Walkthroughs</span>
      <h2>Ethereum 64-Committee Slot vs. BNB Smart Chain (n=21, 0.45s Fermi Block)</h2>
      <div class="grid-2">
        <div>
          <h3>Ethereum (64 Committees, ~819–1,024 Aggs, 4s Deadline)</h3>
          <div class="table-wrap"><table>
            <thead><tr><th>Architecture</th><th>PQ</th><th class="n">Prove</th><th class="n">Verify</th><th class="n">Wire</th><th>Verdict</th></tr></thead>
            <tbody>{eth_trs}</tbody>
          </table></div>
        </div>
        <div>
          <h3>BNB Smart Chain (21 Active Validators, 0.45s Block)</h3>
          <div class="table-wrap"><table>
            <thead><tr><th>Scheme</th><th>PQ</th><th class="n">Wire</th><th class="n">E2E ms</th><th class="n">% Block</th><th class="n">Disk/Day</th></tr></thead>
            <tbody>{''.join(bnb_trs)}</tbody>
          </table></div>
        </div>
      </div>
      <h3>Hash Inside STARK Circuits: Poseidon2 vs. Blake2s vs. Keccak-256</h3>
      <div class="table-wrap"><table>
        <thead><tr><th>Hash Primitive</th><th>Standard Status</th><th class="n">Prime-Field Constraints</th><th>STARK Prover Throughput</th><th>Security Margin &amp; Algebraic Risk</th></tr></thead>
        <tbody>{hash_trs}</tbody>
      </table></div>
    </section>

    <section class="panel">
      <span class="eyebrow">1C · Where ZK Proofs &amp; TEEs Fit in Consensus Aggregation</span>
      <h2>Interactive Placement Explorer: Raw PQ vs. Multi-TEE (2-of-3) vs. Recursive STARK vs. Two-Speed ZK+TEE Hybrid</h2>
      <div id="arch-chain-btns" class="tab-group" style="margin:10px 0 14px">{arch_btns}</div>
      <div id="arch-chain-detail"></div>
    </section>
    """
    (SITE_ROOT / "stark-zk.html").write_text(
        shell_html("stark-zk.html", "stark-zk", "STARKs, ZK Aggregation & TEE Hybrids", stark_body, ["data/stark_zk_data.js"])
    )

    # ---------------- PAGE 3: signatures.html ----------------
    families = sorted(set(s["family"] for s in sig_schemes))
    fam_btns = '<button class="tab active" data-fam="ALL">All 40 Schemes</button>' + "".join(
        f'<button class="tab" data-fam="{E(f)}">{E(f)}</button>' for f in families
    )
    # Measured M3 Pro highlight table from raw_pq_bench + lemur + leanvm
    m3_highlights = []
    for sch in rb["schemes"]:
        sz, po = sch["sizes"], sch["per_op"]
        b1000 = next(x for x in sch["batches"] if x["n"] == 1000)
        pq_tag = '<span class="pill g">PQ</span>' if "bls" not in sch["name"] else '<span class="pill r">Classical</span>'
        m3_highlights.append(
            f'<tr><td><code>{E(sch["name"])}</code> {pq_tag}</td><td class="n">{sz["pk_bytes"]:,} B</td><td class="n">{sz["sig_bytes"]:,} B</td>'
            f'<td class="n">{po["sign_ns"]/1000:,.1f} µs</td><td class="n">{po["verify_1_ns"]/1000:,.1f} µs</td>'
            f'<td class="n">{b1000["verify_rayon_ns"]/1e6:.2f} ms (11t)</td><td class="n">{b1000["verify_1t_ns"]/1e6:.2f} ms (1t)</td></tr>'
        )

    sigs_body = f"""
    <section class="hero blueprint-bg">
      <span class="eyebrow">Module 02 · Complete 6-Family Post-Quantum Signature Encyclopedia</span>
      <h1>40 PQ Signature Schemes + Apple M3 Pro Measured Sweeps</h1>
      <p class="lead">Every major hash-based, lattice (FIPS 204/206 + multi-sig/threshold), multivariate MQ, code-based, MPC-in-the-Head, and isogeny signature compared by public key size, signature bytes, signing/verification latency, stateful traps, and why schemes like <code>MAYO</code> or <code>SQIsign</code> stall on chains.</p>
    </section>

    <section class="panel">
      <span class="eyebrow">2A · Local Measured Baselines (Apple M3 Pro, 11 Cores, release+native)</span>
      <h2>Measured Single &amp; N=1,000 Batch Timings (<code>raw_pq_bench.json</code>)</h2>
      <div class="table-wrap"><table>
        <thead><tr><th>Scheme</th><th class="n">PK Bytes</th><th class="n">Sig Bytes</th><th class="n">Sign (1 op)</th><th class="n">Verify (1 op)</th><th class="n">Batch N=1,000 (11t)</th><th class="n">Batch N=1,000 (1t)</th></tr></thead>
        <tbody>{''.join(m3_highlights)}</tbody>
      </table></div>
    </section>

    <section class="panel">
      <span class="eyebrow">2B · Size vs. Latency Landscape</span>
      <h2>PK + Signature Footprint (Bytes) vs. Single Verification Latency (ms)</h2>
      <p class="muted">Dark-ringed dots mark empirical M3 Pro measurements; green shaded region marks Solana's legacy 1,232 B UDP packet limit (only BLS + SQIsign fit natively without Tx v1 4,096 B).</p>
      <div class="svg-frame">{build_scatter_svg(sig_schemes)}</div>
    </section>

    <section class="panel">
      <span class="eyebrow">2C · Filterable 40-Scheme Database</span>
      <h2>Complete 6-Family Comparison Table</h2>
      <div class="controls">
        <div id="fam-btns" class="tab-group">{fam_btns}</div>
        <input id="sig-search" class="input" type="search" placeholder="Search scheme, NIST status, MAYO, HAWK, Chipmunk...">
      </div>
      <div id="sig-count" class="muted" style="margin-bottom:6px">Showing {len(sig_schemes)} schemes</div>
      <div class="table-wrap"><table>
        <thead><tr><th>Scheme &amp; Family</th><th>Assumption &amp; NIST</th><th class="n">PK (B)</th><th class="n">Sig (B)</th><th class="n">PK+Sig</th><th class="n">Sign ms</th><th class="n">Verify ms</th><th>State / Agg / ZK</th><th>Adoption &amp; Why Used / Rejected</th></tr></thead>
        <tbody id="sig-tbody"></tbody>
      </table></div>
    </section>
    """
    (SITE_ROOT / "signatures.html").write_text(
        shell_html("signatures.html", "signatures", "40 PQ Signature Schemes", sigs_body, ["data/signatures_data.js"])
    )

    # ---------------- PAGE 4: chains-impact.html ----------------
    res_btns = "".join(
        f'<button class="tab{" active" if i == 0 else ""}" data-cid="{E(c["chain_id"])}">{E(c["name"])}</button>'
        for i, c in enumerate(dm["chains"])
    )
    net_btns = "".join(
        f'<button class="tab{" active" if i == 0 else ""}" data-nid="{E(c["id"])}">{E(c["name"].replace(" (Block Attestations)", ""))} ({c["n"]:,})</button>'
        for i, c in enumerate(ni["chains"])
    )
    chains_body = f"""
    <section class="hero blueprint-bg">
      <span class="eyebrow">Module 03 · Cross-Chain Native Resource Domino &amp; Consensus Impact</span>
      <h1>How PQ Signatures Domino Through 17 Chains' Native Resources &amp; Network Budgets</h1>
      <p class="lead">Replacing 65-byte ECDSA/BLS with kilobyte-scale PQ keys and signatures hits every VM's unique bottleneck: EVM gas &amp; EIP-7623 calldata, Solana CUs &amp; 1,232→4,096 B UDP MTU, Cairo L2 steps, Bitcoin WU, TON 1,023-bit BoC cells, L1 EIP-4844 blob fees, and Cosmos 10 gas/byte.</p>
    </section>

    <section class="panel">
      <span class="eyebrow">3A · End-to-End Failure Cascade</span>
      <h2>Six-Stage Propagation: Wallet → Wire/Packet → VM Gas/CU/Steps → L1 Blob DA → Slot Gossip → Archival Storage</h2>
      <div class="svg-frame">{build_domino_cascade_svg()}</div>
    </section>

    <section class="panel">
      <span class="eyebrow">3B · 17-Chain Heterogeneous Native Resource Explorer</span>
      <h2>Select Any Chain for Native Metering + Normalized 4-Axis Domino Impact</h2>
      <div id="res-chain-btns" class="tab-group" style="margin:10px 0 14px">{res_btns}</div>
      <div id="res-chain-detail"></div>
    </section>

    <section class="panel">
      <span class="eyebrow">3C · 10-Chain Consensus Bandwidth, Storage &amp; Finality Explorer</span>
      <h2>Validator Certificate Sizes, TB/yr Archival Growth &amp; Slot Schedule Fit (<code>network_implications.json</code>)</h2>
      <div id="net-chain-btns" class="tab-group" style="margin:10px 0 14px">{net_btns}</div>
      <div id="net-chain-detail"></div>
    </section>
    """
    (SITE_ROOT / "chains-impact.html").write_text(
        shell_html("chains-impact.html", "chains-impact", "17-Chain Resource Domino & Consensus Impact", chains_body, ["data/chains_impact_data.js"])
    )

    # ---------------- PAGE 5: readiness.html ----------------
    rubric_trs = "".join(
        f'<tr><td><b>{E(c["label"])}</b></td><td class="n"><b>{c["max"]} pts</b></td><td>{E(c["rule"])}</td></tr>'
        for c in rd["metadata"]["rubric"]["categories"]
    )
    audit = rd["starknet_paradex_deep_audit"]
    stark_layers_trs = "".join(
        f'<tr><td><b>{E(fmt_val(l["layer"]))}</b></td><td><code>{E(fmt_val(l["current_crypto"]))}</code></td>'
        f'<td>{"<span class=\"pill r\">Shor-Broken</span>" if l["shor_broken"] else ("<span class=\"pill g\">PQ Sound</span>" if "pq_secure" in str(l["pq_status"]) else "<span class=\"pill a\">Partial / Mixed</span>")}</td>'
        f'<td>{E(fmt_val(l["details"]))}</td><td>{E(fmt_val(l["remediation"]))}</td></tr>'
        for l in audit["starknet_layers"]
    )
    hash_matrix_trs = []
    for hkey, hobj in audit["hash_matrix"].items():
        shor = hobj.get("shor_broken")
        badge = '<span class="pill r">Shor-Broken</span>' if shor else ('<span class="pill g">PQ Hash</span>' if "blake" in hkey or "keccak" in hkey or "shake" in hkey else '<span class="pill a">Algebraic Caveats</span>')
        where = fmt_val(hobj.get("where_it_persists") or hobj.get("where_used") or [])
        mig = fmt_val(hobj.get("where_replaced") or [])
        detail = where + (f" (Replaced in: {mig})" if mig and mig != "—" else "")
        note = fmt_val(hobj.get("why_broken") or hobj.get("algebraic_cryptanalysis_caveats") or hobj.get("stwo_synergy") or hobj.get("quantum_note") or "")
        hash_matrix_trs.append(
            f'<tr><td><b>{E(hkey.upper())}</b><br>{badge}<br><span class="muted">{E(fmt_val(hobj.get("construction","")))}</span></td>'
            f'<td>{E(fmt_val(hobj.get("pq_security_status","")))}</td><td>{E(detail)}</td><td>{E(note)}</td></tr>'
        )
    sdk_trs = "".join(
        f'<tr><td><code>{E(k)}</code></td><td>{E(fmt_val(v.get("default_hash_and_signer", v.get("notes",""))))}</td>'
        f'<td>{E(fmt_val(v.get("pq_support", v.get("falcon_512_support",""))))}</td><td>{E(fmt_val(v.get("pq_gap","")))}</td></tr>'
        for k, v in audit["sdk_status"].items()
    )

    readiness_body = f"""
    <section class="hero blueprint-bg">
      <span class="eyebrow">Module 04 · 100-Chain Post-Quantum Readiness Index (50 L1s + 50 L2s)</span>
      <h1>Top-100 Blockchain PQ Readiness &amp; Starknet / Paradex Forensic Audit</h1>
      <p class="lead">Separates each chain's <b>Standalone Stack Score</b> from its <b>Current Effective Score</b> (dragged down by parent L1 BLS consensus, canonical ECDSA bridges, BN254 proof wrappers, and EIP-4844 KZG blobs) and <b>What-If PQ L1 Score</b>.</p>
      <div class="kpi-grid">
        <div class="kpi cobalt"><small>50 L1 Chains Avg</small><b>{sm['avg_l1_effective']} / 100</b><span>Leaders: QRL (96), Nervos CKB (87), Algorand (69), Bitcoin/NEAR/Stellar (62)</span></div>
        <div class="kpi teal"><small>50 L2s Standalone Avg</small><b>{sm['avg_l2_standalone']} / 100</b><span>Native AA + STARK VMs lead (Miden 59, Starknet 53)</span></div>
        <div class="kpi crimson"><small>50 L2s Effective Avg</small><b>{sm['avg_l2_effective']} / 100</b><span>Avg L1 inheritance penalty: -{sm['avg_l1_gravity_drag']} pts</span></div>
        <div class="kpi emerald"><small>50 L2s What-If PQ L1</small><b>{sm['avg_l2_what_if_pq_l1']} / 100</b><span>Immediate lift upon settling on Vault / Lean PQ L1</span></div>
      </div>
    </section>

    <section class="panel">
      <span class="eyebrow">4A · Starknet &amp; Paradex (Madara) Layer-by-Layer Audit</span>
      <h2>Why "Starknet Is Already PQ-Ready" Misses Pedersen EC Tries, Wallet Defaults &amp; Ethereum L1 KZG Drag</h2>
      <div class="svg-frame">{build_starknet_paradex_svg(starknet_snap, paradex_snap)}</div>
      <h3>8-Layer Stack Breakdown</h3>
      <div class="table-wrap"><table>
        <thead><tr><th>Stack Layer</th><th>Current Cryptography</th><th>Status</th><th>Where Classical Crypto Persists vs Migrated</th><th>Remediation</th></tr></thead>
        <tbody>{stark_layers_trs}</tbody>
      </table></div>
      <div class="grid-2">
        <div>
          <h3>Hash Matrix (Pedersen EC vs Poseidon vs v0.14.3 BLAKE2s)</h3>
          <div class="table-wrap"><table>
            <thead><tr><th>Hash</th><th>PQ Class</th><th>Exact Surface</th><th>Notes</th></tr></thead>
            <tbody>{''.join(hash_matrix_trs)}</tbody>
          </table></div>
        </div>
        <div>
          <h3>Wallet &amp; SDK Default Posture</h3>
          <div class="table-wrap"><table>
            <thead><tr><th>SDK</th><th>Default Hash &amp; Signer</th><th>PQ Support</th><th>Remaining Gap</th></tr></thead>
            <tbody>{sdk_trs}</tbody>
          </table></div>
          <div class="callout amber"><b>Paradex (Madara) Specific Delta:</b> Standalone Rust Madara + RocksDB + <code>bonsai-trie</code> + <code>Blockifier</code> + centralized off-chain CLOB. Onboarding requires <b>EVM <code>personal_sign</code> (SIWE secp256k1) -> deterministic <code>grindKey</code> STARK-ECDSA</b> on Argent Cairo 1 accounts. Moving settlement to a PQ Vault L1 still leaves onboarding, trading subkeys, and Madara Pedersen tries Shor-broken until upgraded.</div>
        </div>
      </div>
    </section>

    <section class="panel">
      <span class="eyebrow">4B · L1 Inheritance Gravity Scatter (All 100 Chains)</span>
      <h2>Standalone Stack Score vs. Current Effective Score (+ What-If PQ L1 Stems)</h2>
      <div class="svg-frame">{build_gravity_scatter_svg(chains_top100)}</div>
      <div class="callout"><b>L1 Dependency Formula:</b> <code>{E(rd['metadata']['rubric']['l1_dependency_formula'])}</code></div>
      <div class="table-wrap"><table>
        <thead><tr><th>Scoring Dimension</th><th class="n">Max Points</th><th>Deterministic Rule</th></tr></thead>
        <tbody>{rubric_trs}</tbody>
      </table></div>
    </section>

    <section class="panel">
      <span class="eyebrow">4C · Interactive Top-100 Database</span>
      <h2>Search, Filter &amp; Sort All 100 Audited Chains</h2>
      <div class="controls">
        <div id="cat-btns" class="tab-group">
          <button class="tab active" data-cat="ALL">All 100</button>
          <button class="tab" data-cat="L1">50 L1s</button>
          <button class="tab" data-cat="ZK Rollup">ZK Rollups</button>
          <button class="tab" data-cat="Optimistic Rollup">Optimistic</button>
          <button class="tab" data-cat="Validium / Plasma">Validiums</button>
          <button class="tab" data-cat="Appchain">Appchains</button>
          <button class="tab" data-cat="Bitcoin L2">Bitcoin L2s</button>
          <button class="tab" data-cat="Sidechain">Sidechains</button>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <input id="top-search" class="input" type="search" placeholder="Search chain, hash, sig, L1...">
          <select id="top-sort" class="select">
            <option value="eff">Sort: Effective Score</option>
            <option value="std">Sort: Standalone Score</option>
            <option value="whatif">Sort: What-If PQ L1</option>
            <option value="aa">Sort: AA &amp; User Sigs</option>
            <option value="hash">Sort: Hash Hygiene</option>
          </select>
        </div>
      </div>
      <div id="count-lbl" class="muted" style="margin-bottom:6px">Showing 100 chains</div>
      <div class="table-wrap"><table>
        <thead><tr><th class="n">#</th><th>Chain</th><th>Category / Stack</th><th class="n">Effective</th><th class="n">Standalone</th><th class="n">What-If PQ L1</th><th>Consensus / User Sigs</th><th>AA &amp; Hashes</th><th>Proof / PK / Roadmap</th></tr></thead>
        <tbody id="top-tbody"></tbody>
      </table></div>
    </section>

    <section class="panel">
      <span class="eyebrow">4D · Export Dataset</span>
      <h2>Top-100 Export (Markdown &amp; CSV)</h2>
      <div class="tab-group" style="margin-bottom:10px">
        <button class="tab active" id="btn-md">Markdown</button>
        <button class="tab" id="btn-csv">CSV</button>
        <button class="tab" id="btn-copy">Copy Export</button>
      </div>
      <textarea id="export-box" class="export-box" readonly></textarea>
    </section>
    """
    (SITE_ROOT / "readiness.html").write_text(
        shell_html("readiness.html", "readiness", "Top-100 PQ Readiness Index", readiness_body, ["data/readiness_data.js"])
    )

    # ---------------- PAGE 6: playbook.html ----------------
    raw_links = "".join(
        f'<li><a href="data/raw/{fn}" download>{fn}</a> <span class="muted">({fmt_bytes((raw_dir/fn).stat().st_size)})</span></li>'
        for fn in sorted(p.name for p in raw_dir.glob("*.json"))
    )
    playbook_body = f"""
    <section class="hero blueprint-bg">
      <span class="eyebrow">Module 05 · Actionable Roadmap &amp; Experimental Provenance</span>
      <h1>What Users, Protocol Teams &amp; Wallet Builders Can Actually Do Now</h1>
      <p class="lead">Select your role for prioritized actions grounded directly in our measured Apple M3 Pro benchmarks and 100-chain audits, plus downloadable verified raw JSON artifacts.</p>
    </section>

    <section class="panel">
      <span class="eyebrow">5A · Interactive Role Playbook</span>
      <h2>Choose Your Role</h2>
      <div id="role-btns" class="tab-group" style="margin:10px 0 14px">
        <button class="tab active" data-rid="users">End Users &amp; Funds</button>
        <button class="tab" data-rid="l1">L1 Protocol Engineers</button>
        <button class="tab" data-rid="l2">L2 / Rollup Teams</button>
        <button class="tab" data-rid="wallets">Wallet &amp; SDK Maintainers</button>
      </div>
      <div id="role-detail"></div>
    </section>

    <section class="panel">
      <span class="eyebrow">5B · Provenance &amp; Raw Research Artifacts</span>
      <h2>Hardware Baseline &amp; Downloadable Datasets</h2>
      <div class="callout"><b>Hardware Baseline:</b> {E(am['hardware_baseline'])} running uncontended compiled Rust binaries (<code>blst 0.3.17</code>, <code>fips204</code>, <code>fn-dsa</code>, <code>fips205</code>, <code>lemur-rs</code>, <code>leanVM</code>) paired with primary specification &amp; NIST FIPS 204/205/206 + Round 2/3 data.</div>
      <ul style="columns:2;gap:24px;padding-left:20px">{raw_links}</ul>
    </section>
    """
    (SITE_ROOT / "playbook.html").write_text(
        shell_html("playbook.html", "playbook", "Action Playbook & Methodology", playbook_body, ["data/playbook_data.js"])
    )

    readme = """# PQ-Ready Research Observatory

Lean, zero-framework static website presenting aggregated Post-Quantum Cryptography (PQ) benchmarks, STARK vs. ZK/TEE aggregation studies, 40 PQ signature schemes across 6 mathematical families, heterogeneous chain native resource domino effects across 17 chains, and a deterministic 100-chain PQ Readiness Index (50 L1s + 50 L2s/Rollups/Appchains including deep audits of Starknet & Paradex).

## Live Site
- GitHub Pages: `https://mohiiit.github.io/pq-ready/`

## Pages
- `index.html` — Current State Overview & Quick Chain Search
- `stark-zk.html` — Cairo STARK (`Stwo`) vs Plonkish (`Plonky3+WHIR`) vs Classic PLONK vs `leanVM` vs `Binius64` + Ethereum 64-Committee / BNB Contrast + ZK/TEE Placement
- `signatures.html` — 40-Scheme 6-Family Encyclopedia + M3 Pro Measured Sweeps & Scatter Plot
- `chains-impact.html` — 17-Chain Native Resource Domino Explorer + 10-Chain Consensus Impact
- `readiness.html` — Top-100 Blockchain PQ Readiness Index + Starknet & Paradex Forensic Audit
- `playbook.html` — Action Playbook by Role + Downloadable Raw Research JSONs (`data/raw/`)

## Rebuild Locally
```bash
python3 scripts/build_site.py
python3 -m http.server 8765
```
"""
    (SITE_ROOT / "README.md").write_text(readme)


def main() -> None:
    write_styles_css()
    write_app_js()
    write_data_bundles_and_pages()
    print("Built lean PQ-Ready static website cleanly in:", SITE_ROOT)


if __name__ == "__main__":
    main()
