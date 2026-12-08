#!/usr/bin/env python3
"""Build the Swiss Cryptographic Editorial PQ-Ready Research Observatory site.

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
    ("index.html", "Observatory", "Live Observatory & Current State"),
    ("readiness.html", "Top-100 Index", "Top-100 Blockchain PQ Readiness"),
    ("stark-zk.html", "STARK & ZK Lab", "STARK Aggregation & ZK/TEE Placement"),
    ("signatures.html", "40 Signatures", "40 PQ Schemes & M3 Pro Sweeps"),
    ("chains-impact.html", "Chain Impact", "17 Resource Models & 10-Chain Network"),
    ("playbook.html", "Playbook", "Action Playbook & Open Data"),
]

PK_LABELS = {
    "hash_hidden_until_spend": "Hash-Hidden PK",
    "raw_pk_always_exposed": "Exposed PK",
    "pq_safe": "PQ-Safe PK",
}

PROOF_LABELS = {
    "stark_hash": "Hash STARK",
    "snark_pairing": "Pairing SNARK",
    "snark_ipa_or_bulletproofs": "IPA / Bulletproofs",
    "optimistic": "Optimistic",
    "none": "No ZK",
}

ROADMAP_LABELS = {
    "live_mainnet": "Live Mainnet",
    "testnet_or_active_spec": "Active Spec / Testnet",
    "research_only": "Research",
    "none": "None",
}

AA_LABELS = {
    "native": "Native AA",
    "partial_eip7702_4337": "EIP-7702 / 4337",
    "script_or_multisig": "Script / Multisig",
    "none": "EOA Only",
}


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


def short_words(text: str, max_words: int = 6) -> str:
    words = str(text or "").split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "…"


def humanize_enums(text: str) -> str:
    replacements = {
        **PK_LABELS,
        **PROOF_LABELS,
        **ROADMAP_LABELS,
        **AA_LABELS,
        "consensus_pq_safe=true": "PQ consensus enabled",
        "native=": "Native AA=",
        "none=": "EOA Only=",
    }
    out = str(text or "")
    for raw, clean in sorted(replacements.items(), key=lambda x: -len(x[0])):
        out = out.replace(raw, clean)
    return out


def write_styles_css() -> None:
    css = r"""/* PQ-Ready — Swiss Cryptographic Editorial Design System */
:root {
  --bg: #FAF9F6;
  --surface: #FFFFFF;
  --surface-2: #F3F1EC;
  --ink: #111315;
  --muted: #5C646D;
  --border: #E2DFD7;
  --border-strong: #C9C4B8;

  --cobalt: #1447E6;
  --cobalt-soft: rgba(20, 71, 230, 0.08);
  --emerald: #0D7A5F;
  --emerald-soft: rgba(13, 122, 95, 0.09);
  --amber: #B45309;
  --amber-soft: rgba(180, 83, 9, 0.09);
  --crimson: #D9381E;
  --crimson-soft: rgba(217, 56, 30, 0.09);

  --radius: 6px;
  --radius-sm: 4px;
  --font-serif: "Instrument Serif", Georgia, "Times New Roman", serif;
  --font-sans: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
}

html {
  background: #FAF9F6;
  color: #111315;
  scroll-behavior: smooth;
  overflow-x: hidden;
}

html[data-theme="dark"],
:root[data-theme="dark"] {
  background: #0C0F14;
  color: #EDEFF2;
  --bg: #0C0F14;
  --surface: #12171F;
  --surface-2: #18202B;
  --ink: #EDEFF2;
  --muted: #8E98A4;
  --border: #232C3A;
  --border-strong: #344154;

  --cobalt: #60A5FA;
  --cobalt-soft: rgba(96, 165, 250, 0.13);
  --emerald: #34D399;
  --emerald-soft: rgba(52, 211, 153, 0.13);
  --amber: #FBBF24;
  --amber-soft: rgba(251, 191, 36, 0.13);
  --crimson: #F87171;
  --crimson-soft: rgba(248, 113, 113, 0.14);
}

*, *::before, *::after { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.58;
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
}

a { color: var(--cobalt); text-decoration: none; }
a:hover { text-decoration: underline; }

/* Header & Navigation */
.site-header {
  position: sticky;
  top: 0;
  z-index: 50;
  background: var(--bg);
  border-bottom: 1px solid var(--border);
}

.nav-inner {
  max-width: 1220px;
  margin: 0 auto;
  padding: 12px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.brand {
  display: inline-flex;
  align-items: baseline;
  gap: 10px;
  color: var(--ink);
  text-decoration: none;
  white-space: nowrap;
}
.brand:hover { text-decoration: none; }

.brand-mark {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  padding: 3px 7px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--ink);
  color: var(--ink);
}

.brand-name {
  font-family: var(--font-serif);
  font-size: 1.32rem;
  letter-spacing: -0.01em;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.nav-links a {
  color: var(--muted);
  font-size: 0.84rem;
  font-weight: 500;
  padding: 6px 11px;
  border-radius: var(--radius-sm);
  white-space: nowrap;
}
.nav-links a:hover {
  color: var(--ink);
  background: var(--surface-2);
  text-decoration: none;
}
.nav-links a.active {
  color: var(--ink);
  font-weight: 600;
  background: var(--surface);
  border: 1px solid var(--border-strong);
}

.theme-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  padding: 6px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--ink);
  cursor: pointer;
}
.theme-btn:hover { border-color: var(--cobalt); color: var(--cobalt); }

/* Editorial Container & Bands */
.container {
  width: 100%;
  max-width: 1220px;
  margin: 0 auto;
  padding: 0 24px 72px;
}

.band {
  padding: 40px 0;
  border-top: 1px solid var(--border);
  scroll-margin-top: 68px;
}
.band--first {
  border-top: none;
  padding-top: 36px;
}

.eyebrow {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.71rem;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--cobalt);
  margin-bottom: 10px;
}

h1 {
  font-family: var(--font-serif);
  font-weight: 400;
  font-size: clamp(2.1rem, 3.6vw, 3.05rem);
  line-height: 1.07;
  letter-spacing: -0.02em;
  margin: 0 0 14px;
}
.masthead h1 {
  font-size: clamp(2.2rem, 4.2vw, 3.4rem);
}

h2 {
  font-family: var(--font-serif);
  font-weight: 400;
  font-size: clamp(1.5rem, 2.3vw, 2.05rem);
  line-height: 1.14;
  letter-spacing: -0.015em;
  margin: 0 0 10px;
}

h3 {
  font-family: var(--font-sans);
  font-weight: 600;
  font-size: 1.02rem;
  line-height: 1.3;
  letter-spacing: -0.01em;
  margin: 0 0 8px;
}

em.serif-ital { font-style: italic; color: var(--cobalt); }
p { margin: 8px 0; max-width: 74ch; }
.lead { color: var(--muted); font-size: 1rem; max-width: 64ch; margin: 0 0 20px; line-height: 1.62; }
.muted { color: var(--muted); font-size: 0.84rem; }
.mono { font-family: var(--font-mono); }
.num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }

code {
  font-family: var(--font-mono);
  font-size: 0.83em;
  background: var(--surface-2);
  border: 1px solid var(--border);
  padding: 1px 5px;
  border-radius: var(--radius-sm);
}

/* Masthead & Grids */
.masthead-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: 36px;
  align-items: center;
}

.cta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 20px;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-family: var(--font-sans);
  font-size: 0.86rem;
  font-weight: 600;
  padding: 9px 16px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--ink);
  cursor: pointer;
  text-decoration: none;
}
.btn:hover { border-color: var(--cobalt); color: var(--cobalt); text-decoration: none; }
.btn--primary {
  background: var(--ink);
  color: var(--bg);
  border-color: var(--ink);
}
.btn--primary:hover {
  background: var(--cobalt);
  border-color: var(--cobalt);
  color: #FFFFFF;
}

/* Crisp Hairline Stat Strip (NO rainbow KPI tiles) */
.stat-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  margin-top: 28px;
}

.stat-cell {
  padding: 16px 18px 16px 0;
  border-right: 1px solid var(--border);
}
.stat-cell:not(:first-child) { padding-left: 18px; }
.stat-cell:last-child { border-right: none; padding-right: 0; }

.stat-cell__label {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.69rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--muted);
  margin-bottom: 4px;
}
.stat-cell__val {
  display: block;
  font-family: var(--font-serif);
  font-size: 1.95rem;
  line-height: 1.05;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
  margin-bottom: 4px;
}
.stat-cell__sub {
  display: block;
  font-size: 0.8rem;
  color: var(--muted);
  line-height: 1.35;
}

/* Grids & Clean Surfaces */
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
.grid-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; }
.grid-5 { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px; }
.grid-asymmetric { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(0, 0.85fr); gap: 24px; align-items: start; }
.grid-2 > *, .grid-3 > *, .grid-4 > *, .grid-5 > *, .grid-asymmetric > * { min-width: 0; }

.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px 20px;
}
.card--subtle { background: var(--surface-2); }
.card--accent-left { border-left: 3px solid var(--cobalt); }
.card--emerald { border-left: 3px solid var(--emerald); }
.card--amber { border-left: 3px solid var(--amber); }
.card--crimson { border-left: 3px solid var(--crimson); }

.callout-line {
  border-left: 2px solid var(--cobalt);
  padding: 8px 0 8px 14px;
  margin: 14px 0;
  font-size: 0.9rem;
  color: var(--ink);
}
.callout-line.amber { border-left-color: var(--amber); }
.callout-line.emerald { border-left-color: var(--emerald); }
.callout-line.crimson { border-left-color: var(--crimson); }

/* Controls, Tabs & Inputs */
.toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin: 16px 0;
}

.tab-group { display: flex; flex-wrap: wrap; gap: 6px; }
.tab {
  font-family: var(--font-sans);
  font-size: 0.81rem;
  font-weight: 500;
  padding: 6px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  cursor: pointer;
}
.tab:hover { border-color: var(--border-strong); color: var(--ink); }
.tab.active {
  background: var(--ink);
  color: var(--bg);
  border-color: var(--ink);
  font-weight: 600;
}

.segmented {
  display: inline-flex;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface-2);
  padding: 2px;
  gap: 2px;
}
.segmented button {
  font-family: var(--font-sans);
  font-size: 0.78rem;
  font-weight: 600;
  padding: 5px 11px;
  border: none;
  border-radius: 3px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}
.segmented button.active {
  background: var(--surface);
  color: var(--ink);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

.input, .select {
  padding: 7px 11px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 0.84rem;
}
.input { min-width: 230px; max-width: 100%; }
.input:focus, .select:focus { outline: 2px solid var(--cobalt); outline-offset: -1px; }

/* Hairline Tables */
.table-wrap {
  overflow-x: auto;
  border-top: 1px solid var(--border-strong);
  border-bottom: 1px solid var(--border-strong);
  margin: 12px 0;
}
table {
  border-collapse: collapse;
  width: 100%;
  font-size: 0.84rem;
}
th, td {
  border-bottom: 1px solid var(--border);
  padding: 10px 10px;
  text-align: left;
  vertical-align: middle;
}
th {
  font-family: var(--font-mono);
  font-size: 0.69rem;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--muted);
  font-weight: 600;
  background: var(--surface-2);
  white-space: nowrap;
}
tbody tr:last-child td { border-bottom: none; }
tbody tr.clickable { cursor: pointer; }
tbody tr.clickable:hover td { background: var(--surface-2); }
td.n, th.n {
  text-align: right;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

/* Badges (clean typographic tags) */
.badge {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 3px;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 500;
  white-space: nowrap;
  background: var(--surface-2);
  color: var(--muted);
  border: 1px solid var(--border);
}
.badge.g { background: var(--emerald-soft); color: var(--emerald); border-color: transparent; }
.badge.b { background: var(--cobalt-soft); color: var(--cobalt); border-color: transparent; }
.badge.a { background: var(--amber-soft); color: var(--amber); border-color: transparent; }
.badge.r { background: var(--crimson-soft); color: var(--crimson); border-color: transparent; }

/* Visual Horizontal Bars */
.score-cell {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}
.score-track {
  width: 68px;
  height: 6px;
  border-radius: 3px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  overflow: hidden;
  flex-shrink: 0;
}
.score-track > i {
  display: block;
  height: 100%;
  border-radius: 2px;
  background: var(--c, var(--cobalt));
}

.bar-list { display: grid; gap: 9px; margin: 12px 0; }
.bar-row {
  display: grid;
  grid-template-columns: 180px 1fr 110px;
  align-items: center;
  gap: 12px;
  font-size: 0.83rem;
}
.bar-track {
  height: 10px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 3px;
  overflow: hidden;
  position: relative;
}
.bar-track > i {
  display: block;
  height: 100%;
  border-radius: 2px;
  background: var(--c, var(--cobalt));
}

/* Expandable Drawer */
.drawer-row td {
  background: var(--surface-2);
  padding: 16px 18px;
  border-left: 2px solid var(--cobalt);
}
.drawer-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr);
  gap: 20px;
  align-items: start;
}
.subscore-bars { display: grid; gap: 7px; }
.subscore-row {
  display: grid;
  grid-template-columns: 130px 1fr 48px;
  align-items: center;
  gap: 8px;
  font-size: 0.77rem;
}
.drawer-bullets {
  margin: 0;
  padding-left: 16px;
  display: grid;
  gap: 6px;
  font-size: 0.82rem;
}

/* SVG Frames */
.svg-wrap {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  padding: 14px;
  overflow-x: auto;
}
.svg-wrap svg { display: block; width: 100%; height: auto; }

/* Action Cards */
.action-list { display: grid; gap: 10px; margin-top: 14px; }
.action-item {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  padding: 14px 18px;
  display: grid;
  grid-template-columns: 76px 1fr;
  gap: 14px;
  align-items: start;
}

.site-footer {
  border-top: 1px solid var(--border);
  padding: 24px;
  text-align: center;
  color: var(--muted);
  font-size: 0.8rem;
}

@media (max-width: 960px) {
  .masthead-grid, .grid-asymmetric, .grid-2, .grid-3, .grid-4, .grid-5, .drawer-grid {
    grid-template-columns: 1fr;
  }
  .stat-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .stat-cell { border-right: none; border-bottom: 1px solid var(--border); padding: 14px 0 !important; }
  .stat-cell:last-child { border-bottom: none; }
  .bar-row { grid-template-columns: 130px 1fr 84px; }
  .action-item { grid-template-columns: 1fr; gap: 8px; }
}
"""
    (SITE_ROOT / "assets").mkdir(parents=True, exist_ok=True)
    (SITE_ROOT / "assets" / "styles.css").write_text(css)


def write_app_js() -> None:
    js = r"""/* PQ-Ready Interactive Controllers — Zero Framework, Strictly JSON-Backed */
(function () {
  "use strict";

  const E = (s) =>
    String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const PK_MAP = {
    hash_hidden_until_spend: "Hash-Hidden PK",
    raw_pk_always_exposed: "Exposed PK",
    pq_safe: "PQ-Safe PK",
  };
  const PROOF_MAP = {
    stark_hash: "Hash STARK",
    snark_pairing: "Pairing SNARK",
    snark_ipa_or_bulletproofs: "IPA / Bulletproofs",
    optimistic: "Optimistic",
    none: "No ZK",
  };
  const ROADMAP_MAP = {
    live_mainnet: "Live Mainnet",
    testnet_or_active_spec: "Active Spec / Testnet",
    research_only: "Research",
    none: "None",
  };
  const AA_MAP = {
    native: "Native AA",
    partial_eip7702_4337: "EIP-7702 / 4337",
    script_or_multisig: "Script / Multisig",
    none: "EOA Only",
  };
  const PROV_MAP = {
    measured_m3_pro: "M3 Pro",
    measured: "M3 Pro",
    measured_and_calc: "M3 Pro + Model",
    literature_and_calc: "Lit + Model",
    literature: "Literature",
    calc: "Model",
  };
  const SCHED_MAP = {
    fits: "Fits",
    tight: "Tight",
    breaks: "Over Budget",
  };

  const fmtPk = (k) => PK_MAP[k] || String(k || "—");
  const fmtProof = (k) => PROOF_MAP[k] || String(k || "—");
  const fmtRoadmap = (k) => ROADMAP_MAP[k] || String(k || "—");
  const fmtAa = (k) => AA_MAP[k] || String(k || "—");
  const fmtProv = (k) => PROV_MAP[k] || String(k || "—").replace(/_/g, " ");
  const fmtSched = (k) => SCHED_MAP[k] || String(k || "—");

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

  const shortWords = (s, maxW = 5) => {
    const w = String(s || "").trim().split(/\s+/);
    return w.length <= maxW ? w.join(" ") : w.slice(0, maxW).join(" ") + "…";
  };

  const scoreColor = (v) => (v >= 65 ? "var(--emerald)" : v >= 40 ? "var(--amber)" : "var(--crimson)");
  const scoreBadgeCls = (v) => (v >= 65 ? "g" : v >= 40 ? "a" : "r");

  function initTheme() {
    const btn = document.getElementById("theme-toggle");
    if (!btn) return;
    const sync = () => {
      const dark = document.documentElement.dataset.theme === "dark";
      btn.textContent = dark ? "☀ Alabaster" : "◐ Deep Ink";
    };
    sync();
    btn.addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      document.documentElement.style.colorScheme = next;
      localStorage.setItem("pq-theme", next);
      sync();
    });
  }

  /* ==========================================================================
     PAGE 1: index.html (Masthead Dial + 4-Pillar Tabs + Top-10 Preview)
     ========================================================================== */
  window.initHome = function () {
    const d = window.PQ_HOME_DATA;
    if (!d) return;

    // 1. Interactive Spectrum Dial Hover/Click
    const dial = document.getElementById("spectrum-svg");
    const dialNote = document.getElementById("spectrum-note");
    if (dial && dialNote) {
      const selectBucket = (idx) => {
        const b = d.buckets[idx];
        if (!b) return;
        dial.querySelectorAll(".spec-bar").forEach((el) => {
          el.style.opacity = Number(el.dataset.idx) === idx ? "1" : "0.42";
        });
        dialNote.innerHTML = `<strong>${E(b.label)} pts:</strong> ${b.count} chains (${b.l1} L1 · ${b.l2} L2) — e.g. ${E(b.examples.join(", "))}`;
      };
      dial.addEventListener("mouseover", (ev) => {
        const g = ev.target.closest(".spec-bar");
        if (g) selectBucket(Number(g.dataset.idx));
      });
      dial.addEventListener("click", (ev) => {
        const g = ev.target.closest(".spec-bar");
        if (g) selectBucket(Number(g.dataset.idx));
      });
      selectBucket(0);
    }

    // 2. Interactive 4-Pillar Editorial Tabs
    const pBtns = document.getElementById("pillar-tabs");
    const pBody = document.getElementById("pillar-body");
    if (pBtns && pBody && d.pillars) {
      function renderPillar(pid) {
        const p = d.pillars.find((x) => x.id === pid) || d.pillars[0];
        const barsHtml = p.bars
          .map(
            (b) => `<div class="bar-row">
              <span>${E(b.label)}</span>
              <div class="bar-track"><i style="width:${Math.min(100, Math.max(3, b.pct))}%;--c:${b.color}"></i></div>
              <span class="n num"><b>${E(b.value)}</b></span>
            </div>`
          )
          .join("");
        const ptsHtml = p.points.map((pt) => `<li>${E(pt)}</li>`).join("");
        pBody.innerHTML = `<div class="grid-asymmetric">
          <div>
            <span class="eyebrow">${E(p.eyebrow)}</span>
            <h3>${E(p.title)}</h3>
            <p class="muted">${E(p.summary)}</p>
            <ul class="drawer-bullets" style="margin:14px 0 18px">${ptsHtml}</ul>
            <a class="btn" href="${E(p.href)}">${E(p.cta)} →</a>
          </div>
          <div class="card card--subtle">
            <span class="eyebrow" style="margin-bottom:8px">${E(p.chart_title)}</span>
            <div class="bar-list">${barsHtml}</div>
            <p class="muted" style="margin-top:10px;font-size:0.78rem">${E(p.chart_note)}</p>
          </div>
        </div>`;
      }
      pBtns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-pid]");
        if (!b) return;
        pBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
        renderPillar(b.dataset.pid);
      });
      renderPillar(d.pillars[0].id);
    }

    // 3. Visual Top-10 Readiness Preview + Quick Search
    const inp = document.getElementById("home-chain-q");
    const out = document.getElementById("home-chain-result");
    const cnt = document.getElementById("home-chain-count");
    if (inp && out) {
      function render(q) {
        const term = (q || "").trim().toLowerCase();
        const matches = d.chains_preview
          .filter((c) => !term || c.name.toLowerCase().includes(term) || c.cat.toLowerCase().includes(term))
          .slice(0, 10);
        if (cnt) {
          cnt.textContent = term ? `Top ${matches.length} matches for "${q.trim()}"` : "Showing Top 10 of 100 chains by Effective Score";
        }
        out.innerHTML = matches
          .map((c) => {
            const col = scoreColor(c.eff);
            const drag = c.drag > 0 ? `<span class="badge r">-${c.drag} L1</span>` : `<span class="badge">L1</span>`;
            const roadCls = c.roadmap === "live_mainnet" ? "g" : c.roadmap === "testnet_or_active_spec" ? "b" : "";
            return `<tr>
              <td class="n">#${c.rank}</td>
              <td><b>${E(c.name)}</b></td>
              <td><span class="badge">${E(c.cat)}</span></td>
              <td class="n">
                <div class="score-cell">
                  <div class="score-track"><i style="width:${c.eff}%;--c:${col}"></i></div>
                  <b>${c.eff}</b>
                </div>
              </td>
              <td class="n">${c.std}</td>
              <td class="n">${c.whatif}</td>
              <td>${drag} <span class="badge ${roadCls}">${E(fmtRoadmap(c.roadmap))}</span></td>
            </tr>`;
          })
          .join("");
      }
      inp.addEventListener("input", () => render(inp.value));
      render("");
    }
  };

  /* ==========================================================================
     PAGE 2: readiness.html (Leaderboard FIRST + Scatter Tooltip + L2 Transition)
     ========================================================================== */
  window.initReadiness = function () {
    const d = window.PQ_READINESS_DATA;
    if (!d) return;

    const catBtns = document.getElementById("cat-btns");
    const metricToggle = document.getElementById("score-metric-toggle");
    const inp = document.getElementById("top-search");
    const sel = document.getElementById("top-sort");
    const tbody = document.getElementById("top-tbody");
    const cnt = document.getElementById("count-lbl");
    const scoreHdr = document.getElementById("score-col-hdr");
    if (!catBtns || !inp || !sel || !tbody) return;

    let activeCat = "ALL";
    let activeMetric = "eff"; // eff | std | whatif
    const expanded = new Set(); // All collapsed by default
    const catOf = (c) => (c.layer === "L1" ? "L1" : c.l2_category || "Appchain");

    function metricVal(c) {
      if (activeMetric === "std") return c.standalone_score;
      if (activeMetric === "whatif") return c.what_if_pq_l1_score;
      return c.effective_score;
    }

    function metricTag(c) {
      if (activeMetric === "eff" && c.l1_dependency_penalty > 0) return `-${c.l1_dependency_penalty} L1`;
      if (activeMetric === "whatif" && c.what_if_pq_l1_delta > 0) return `+${c.what_if_pq_l1_delta}`;
      return "";
    }

    function getFiltered() {
      const q = inp.value.trim().toLowerCase();
      const sortK = sel.value;
      const arr = d.chains.filter((c) => {
        if (activeCat !== "ALL" && catOf(c) !== activeCat) return false;
        if (!q) return true;
        return [
          c.name,
          catOf(c),
          c.stack_framework,
          c.settlement_l1,
          c.consensus_sig_scheme,
          c.user_tx_sig_scheme,
          ...(c.state_merkle_hashes || []),
          fmtRoadmap(c.pq_roadmap_status),
        ]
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
      if (cnt) cnt.textContent = `${rows.length} of ${d.chains.length} chains · Click any row for 7-dimension breakdown`;
      if (scoreHdr) {
        scoreHdr.textContent = activeMetric === "std" ? "Standalone" : activeMetric === "whatif" ? "What-If PQ L1" : "Effective";
      }

      const out = [];
      for (const c of rows) {
        const cat = catOf(c);
        const val = metricVal(c);
        const col = scoreColor(val);
        const tag = metricTag(c);
        const tagHtml = tag ? `<span class="badge ${tag.startsWith("+") ? "g" : "r"}" style="margin-left:6px">${tag}</span>` : "";
        const stackSub = c.layer === "L1" ? (c.tvl_or_mcap_tier || "Layer 1").split(" (")[0] : `${cat} · ${c.settlement_l1 || "ETH"}`;

        const consShort = shortWords(c.consensus_sig_scheme.split("(")[0], 3);
        const txShort = shortWords(c.user_tx_sig_scheme.split("(")[0].split(";")[0], 3);
        const roadCls = c.pq_roadmap_status === "live_mainnet" ? "g" : c.pq_roadmap_status === "testnet_or_active_spec" ? "b" : c.pq_roadmap_status === "research_only" ? "a" : "";
        const pkCls = c.pk_exposure === "pq_safe" ? "g" : c.pk_exposure === "raw_pk_always_exposed" ? "r" : "";
        const isOpen = expanded.has(c.name);

        out.push(`<tr class="clickable chain-row" data-nm="${E(c.name)}">
          <td class="n">#${c.global_effective_rank}</td>
          <td><b>${E(c.name)}</b><br><span class="muted" style="font-size:0.77rem">${E(stackSub)}</span></td>
          <td class="n">
            <div class="score-cell">
              <div class="score-track"><i style="width:${val}%;--c:${col}"></i></div>
              <b>${val}</b>${tagHtml}
            </div>
          </td>
          <td class="n muted">${c.standalone_score} / ${c.what_if_pq_l1_score}</td>
          <td><span style="font-size:0.8rem">${E(consShort)}</span><br><span class="muted" style="font-size:0.76rem">${E(txShort)}</span></td>
          <td><span class="badge">${E(fmtAa(c.account_abstraction))}</span> <span class="badge">${E(fmtProof(c.proof_system))}</span></td>
          <td><span class="badge ${pkCls}">${E(fmtPk(c.pk_exposure))}</span> <span class="badge ${roadCls}">${E(fmtRoadmap(c.pq_roadmap_status))}</span></td>
          <td class="n muted">${isOpen ? "▾" : "▸"}</td>
        </tr>`);

        if (isOpen) {
          const s = c.subscores;
          const dims = [
            ["User Sigs / AA", s.user_sigs_aa, 20],
            ["Consensus", s.consensus_sigs, 20],
            ["Hash Hygiene", s.state_hash_hygiene, 15],
            ["Proof System", s.proof_system, 10],
            ["PK Exposure", s.key_exposure, 10],
            ["SDK / Gov", s.sdk_governance, 10],
            ["PQ Roadmap", s.pq_roadmap_shipped, 15],
          ];
          const barsHtml = dims
            .map(([lbl, pt, mx]) => {
              const pct = Math.round((pt / mx) * 100);
              const bCol = pct >= 70 ? "var(--emerald)" : pct >= 40 ? "var(--amber)" : "var(--crimson)";
              return `<div class="subscore-row">
                <span>${E(lbl)}</span>
                <div class="bar-track" style="height:7px"><i style="width:${pct}%;--c:${bCol}"></i></div>
                <span class="n num">${pt}/${mx}</span>
              </div>`;
            })
            .join("");

          const strLine = (c.strengths || []).slice(0, 2).join(" ");
          const gapLine = (c.key_gaps || []).slice(0, 2).join(" ");
          const l1Note = c.l1_dependency_penalty > 0
            ? `${(c.l1_dependency_reasons || []).join("; ")} — ${c.what_if_pq_l1_note}`
            : `Sovereign L1 · Full PQ maturity potential: ${c.full_pq_maturity_potential}/100`;

          out.push(`<tr class="drawer-row"><td colspan="8">
            <div class="drawer-grid">
              <div>
                <div style="font-weight:600;font-size:0.8rem;margin-bottom:8px">7-Dimension Score Breakdown (Total Standalone ${c.standalone_score}/100 → Effective ${c.effective_score}/100)</div>
                <div class="subscore-bars">${barsHtml}</div>
              </div>
              <div>
                <ul class="drawer-bullets">
                  <li><b>L1 Context &amp; Potential:</b> ${E(l1Note)}</li>
                  <li><b>Strengths:</b> ${E(strLine || "—")} <span class="muted">(Hashes: ${E((c.state_merkle_hashes || []).join(", "))})</span></li>
                  <li><b>Primary Gaps:</b> ${E(gapLine || "—")} <span class="muted">(Cons: ${E(c.consensus_sig_scheme)} · Tx: ${E(c.user_tx_sig_scheme)})</span></li>
                </ul>
              </div>
            </div>
          </td></tr>`);
        }
      }
      tbody.innerHTML = out.join("");
    }

    if (metricToggle) {
      metricToggle.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-metric]");
        if (!b) return;
        activeMetric = b.dataset.metric;
        metricToggle.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
        sel.value = activeMetric;
        render();
      });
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

    // Clean Export Buttons (NO textarea dump!)
    const btnCopyMd = document.getElementById("btn-copy-md");
    const btnDlCsv = document.getElementById("btn-dl-csv");
    const sortedAll = [...d.chains].sort((a, b) => a.global_effective_rank - b.global_effective_rank);
    if (btnCopyMd) {
      btnCopyMd.addEventListener("click", async () => {
        const lines = [
          "| Rank | Chain | Category | Effective | Standalone | What-If PQ L1 | AA | Proof | PK Exposure | Roadmap |",
          "|---:|---|---|---:|---:|---:|---|---|---|---|",
        ];
        for (const c of sortedAll) {
          lines.push(`| ${c.global_effective_rank} | ${c.name} | ${catOf(c)} | ${c.effective_score} | ${c.standalone_score} | ${c.what_if_pq_l1_score} | ${fmtAa(c.account_abstraction)} | ${fmtProof(c.proof_system)} | ${fmtPk(c.pk_exposure)} | ${fmtRoadmap(c.pq_roadmap_status)} |`);
        }
        if (navigator.clipboard) await navigator.clipboard.writeText(lines.join("\n"));
        btnCopyMd.textContent = "Copied Markdown ✓";
        setTimeout(() => (btnCopyMd.textContent = "Copy Markdown"), 1600);
      });
    }
    if (btnDlCsv) {
      btnDlCsv.addEventListener("click", () => {
        const lines = ["rank,name,category,settlement_l1,effective_score,standalone_score,what_if_pq_l1_score,l1_penalty,account_abstraction,proof_system,pk_exposure,roadmap_status"];
        for (const c of sortedAll) {
          lines.push([c.global_effective_rank, `"${c.name}"`, `"${catOf(c)}"`, `"${c.settlement_l1 || "self"}"`, c.effective_score, c.standalone_score, c.what_if_pq_l1_score, c.l1_dependency_penalty, `"${fmtAa(c.account_abstraction)}"`, `"${fmtProof(c.proof_system)}"`, `"${fmtPk(c.pk_exposure)}"`, `"${fmtRoadmap(c.pq_roadmap_status)}"`].join(","));
        }
        const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "pq-readiness-top100.csv";
        a.click();
        URL.revokeObjectURL(a.href);
      });
    }

    // Interactive L1 Inheritance Lift Scatter Plot Inspector
    const scSvg = document.getElementById("gravity-svg");
    const scInsp = document.getElementById("gravity-inspector");
    if (scSvg && scInsp) {
      const byName = new Map(d.chains.map((c) => [c.name, c]));
      function showChain(name) {
        const c = byName.get(name);
        if (!c) return;
        const cat = catOf(c);
        const lift = c.what_if_pq_l1_delta > 0 ? `+${c.what_if_pq_l1_delta} pts on PQ L1` : "Sovereign L1 (no L1 drag)";
        scInsp.innerHTML = `
          <span class="eyebrow" style="margin-bottom:4px">Selected Protocol</span>
          <h3 style="margin-bottom:2px">${E(c.name)} <span class="badge" style="margin-left:6px">${E(cat)}</span></h3>
          <p class="muted" style="margin-bottom:14px">${E(c.settlement_l1 ? `Settles on ${c.settlement_l1}` : "Sovereign Layer 1")} · ${E(fmtRoadmap(c.pq_roadmap_status))}</p>
          <div class="bar-list" style="margin:0 0 12px">
            <div class="bar-row" style="grid-template-columns:110px 1fr 48px">
              <span>Effective</span>
              <div class="bar-track"><i style="width:${c.effective_score}%;--c:${scoreColor(c.effective_score)}"></i></div>
              <span class="n num"><b>${c.effective_score}</b></span>
            </div>
            <div class="bar-row" style="grid-template-columns:110px 1fr 48px">
              <span>Standalone</span>
              <div class="bar-track"><i style="width:${c.standalone_score}%;--c:var(--cobalt)"></i></div>
              <span class="n num"><b>${c.standalone_score}</b></span>
            </div>
            <div class="bar-row" style="grid-template-columns:110px 1fr 48px">
              <span>What-If PQ L1</span>
              <div class="bar-track"><i style="width:${c.what_if_pq_l1_score}%;--c:var(--emerald)"></i></div>
              <span class="n num"><b>${c.what_if_pq_l1_score}</b></span>
            </div>
          </div>
          <div style="font-size:0.82rem"><b>Inheritance Lift:</b> ${E(lift)}</div>
          <div class="muted" style="font-size:0.79rem;margin-top:6px">${E(c.what_if_pq_l1_note)}</div>
        `;
      }
      scSvg.addEventListener("mouseover", (ev) => {
        const pt = ev.target.closest(".gr-pt");
        if (pt) showChain(pt.dataset.name);
      });
      scSvg.addEventListener("click", (ev) => {
        const pt = ev.target.closest(".gr-pt");
        if (pt) showChain(pt.dataset.name);
      });
      showChain("Starknet");
    }
  };

  /* ==========================================================================
     PAGE 3: stark-zk.html (Slot Budget Simulator + ZK/TEE Placement)
     ========================================================================== */
  window.initStarkZk = function () {
    const d = window.PQ_STARK_ZK_DATA;
    if (!d) return;

    // 1. Interactive Slot Budget Simulator (ETH vs BNB)
    const simBtns = document.getElementById("sim-chain-btns");
    const simHost = document.getElementById("sim-body");
    if (simBtns && simHost && d.slot_sim) {
      function renderSim(key) {
        const s = d.slot_sim[key] || d.slot_sim.ethereum;
        const deadline = s.deadline_ms;
        const maxMs = Math.max(deadline * 1.4, ...s.rows.map((r) => r.plot_ms || 0));
        const maxLogWire = Math.log10(Math.max(...s.rows.map((r) => r.wire_bytes || 100), 1000));
        const minLogWire = 1.8;

        const latBars = s.rows
          .map((r) => {
            const pct = r.plot_ms == null ? 0 : Math.min(100, Math.max(2, (r.plot_ms / maxMs) * 100));
            const cls = r.status === "PASS" ? "var(--emerald)" : r.status === "FAIL" ? "var(--crimson)" : "var(--amber)";
            const badge = r.status === "PASS" ? "g" : r.status === "FAIL" ? "r" : "a";
            return `<div class="bar-row" style="grid-template-columns:195px 1fr 130px">
              <span><b>${E(r.label)}</b></span>
              <div class="bar-track" style="height:12px">
                <i style="width:${pct.toFixed(1)}%;--c:${cls}"></i>
              </div>
              <span class="n num">${E(r.latency_label)} <span class="badge ${badge}">${E(r.status)}</span></span>
            </div>`;
          })
          .join("");

        const wireBars = s.rows
          .map((r) => {
            const lw = r.wire_bytes ? Math.log10(Math.max(r.wire_bytes, 64)) : minLogWire;
            const pct = r.wire_bytes ? Math.min(100, Math.max(3, ((lw - minLogWire) / (maxLogWire - minLogWire)) * 100)) : 0;
            return `<div class="bar-row" style="grid-template-columns:195px 1fr 120px">
              <span>${E(r.label)}</span>
              <div class="bar-track" style="height:10px">
                <i style="width:${pct.toFixed(1)}%;--c:${r.pq_safe ? "var(--cobalt)" : "var(--muted)"}"></i>
              </div>
              <span class="n num">${E(r.wire_label)}</span>
            </div>`;
          })
          .join("");

        simHost.innerHTML = `
          <div class="callout-line" style="margin-bottom:18px">
            <b>${E(s.title)}:</b> ${E(s.summary)} <span class="badge b" style="margin-left:6px">Deadline: ${fmtNum(deadline)} ms</span>
          </div>
          <div class="grid-2">
            <div class="card">
              <span class="eyebrow">Latency vs. ${fmtNum(deadline)} ms Deadline</span>
              <div class="bar-list">${latBars}</div>
            </div>
            <div class="card">
              <span class="eyebrow">Wire Footprint (Log Scale)</span>
              <div class="bar-list">${wireBars}</div>
            </div>
          </div>`;
      }
      simBtns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-sim]");
        if (!b) return;
        simBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
        renderSim(b.dataset.sim);
      });
      renderSim("ethereum");
    }

    // 2. ZK / TEE / Hybrid Placement Explorer
    const btns = document.getElementById("arch-chain-btns");
    const host = document.getElementById("arch-chain-detail");
    if (btns && host) {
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
              <td><span class="badge ${pqCls}">${E(r.pq_status)}</span><br><span class="muted" style="font-size:0.75rem">${E(r.trust)}</span></td>
              <td style="font-size:0.8rem">${E(r.note)}</td>
            </tr>`;
          })
          .join("");
        host.innerHTML = `<p class="muted" style="margin-bottom:10px"><b>${E(a.label)}</b> — ${E(a.subtitle)}</p>
          <div class="table-wrap"><table>
            <thead><tr><th>Architecture</th><th class="n">Hot Path</th><th class="n">Finality</th><th class="n">Cert / Block</th><th class="n">Slot Gossip</th><th class="n">Peak RAM</th><th>PQ &amp; Trust</th><th>Engineering Tradeoff</th></tr></thead>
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
    }
  };

  /* ==========================================================================
     PAGE 4: signatures.html (Scatter + Inspector + M3 Pro Sweeps + 40 Table)
     ========================================================================== */
  window.initSignatures = function () {
    const d = window.PQ_SIGNATURES_DATA;
    if (!d) return;

    // 1. Scatter Inspector
    const scSvg = document.getElementById("sig-scatter-svg");
    const scInsp = document.getElementById("sig-inspector");
    if (scSvg && scInsp) {
      const byId = new Map(d.schemes.map((s) => [s.id, s]));
      function showScheme(id) {
        const s = byId.get(id);
        if (!s) return;
        const tot = s.pk_plus_sig_bytes ?? (s.pk_bytes || 0) + (s.sig_bytes || 0);
        const pqBadge = s.pq_secure ? '<span class="badge g">PQ Safe</span>' : '<span class="badge r">Broken / Withdrawn</span>';
        const provBadge = `<span class="badge ${s.timing_provenance === "measured_m3_pro" ? "b" : ""}">${E(fmtProv(s.timing_provenance))}</span>`;
        scInsp.innerHTML = `
          <span class="eyebrow" style="margin-bottom:4px">Scheme Inspector</span>
          <h3 style="margin-bottom:4px">${E(s.name)}</h3>
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px">
            ${pqBadge} ${provBadge}
            <span class="badge ${s.stateful ? "a" : ""}">${s.stateful ? "Stateful" : "Stateless"}</span>
          </div>
          <div class="stat-strip" style="grid-template-columns:repeat(2,1fr);margin-top:0;margin-bottom:14px">
            <div class="stat-cell" style="padding:10px 10px 10px 0"><span class="stat-cell__label">PK Bytes</span><span class="stat-cell__val" style="font-size:1.35rem">${fmtNum(s.pk_bytes)}</span></div>
            <div class="stat-cell" style="padding:10px 0 10px 12px;border-right:none"><span class="stat-cell__label">Sig Bytes</span><span class="stat-cell__val" style="font-size:1.35rem">${fmtNum(s.sig_bytes)}</span></div>
            <div class="stat-cell" style="padding:10px 10px 10px 0;border-top:1px solid var(--border)"><span class="stat-cell__label">Sign</span><span class="stat-cell__val" style="font-size:1.35rem">${s.sign_ms == null ? "—" : fmtMs(s.sign_ms)}</span></div>
            <div class="stat-cell" style="padding:10px 0 10px 12px;border-right:none;border-top:1px solid var(--border)"><span class="stat-cell__label">Verify</span><span class="stat-cell__val" style="font-size:1.35rem">${s.verify_ms == null ? "—" : fmtMs(s.verify_ms)}</span></div>
          </div>
          <div style="font-size:0.82rem;display:grid;gap:6px">
            <div><b>Total Wire:</b> ${fmtBytes(tot)} · <b>NIST:</b> ${E(s.nist_status)}</div>
            <div><b>ZK / Agg:</b> ${E(s.zk_friendliness)} · Agg: ${E(s.native_aggregation)}</div>
            <div><b>Adoption:</b> ${E(s.blockchain_adoption_or_viability)}</div>
            <div class="muted">${E(s.why_used_or_rejected)}</div>
          </div>`;
      }
      scSvg.addEventListener("mouseover", (ev) => {
        const pt = ev.target.closest(".sc-pt");
        if (pt) showScheme(pt.dataset.id);
      });
      scSvg.addEventListener("click", (ev) => {
        const pt = ev.target.closest(".sc-pt");
        if (pt) showScheme(pt.dataset.id);
      });
      showScheme("fn_dsa_512");
    }

    // 2. Apple M3 Pro Measured Sweeps Visual Bar Chart
    const m3Btns = document.getElementById("m3-metric-btns");
    const m3Host = document.getElementById("m3-bars-host");
    if (m3Btns && m3Host && d.m3_sweeps) {
      function renderM3(metric) {
        const valid = d.m3_sweeps.filter((r) => r[metric] !== null && r[metric] !== undefined);
        const maxLog = Math.log10(Math.max(...valid.map((r) => r[metric]), 10));
        const unit = metric === "verify_us" || metric === "sign_us" ? "µs" : metric === "batch1000_11t_ms" ? "ms" : "B";
        m3Host.innerHTML = d.m3_sweeps
          .map((r) => {
            const v = r[metric];
            const pct = v == null ? 0 : Math.min(100, Math.max(4, (Math.log10(Math.max(v, 1)) / maxLog) * 100));
            const labelVal = v == null ? "N/A (see note)" : metric === "wire_bytes" ? fmtBytes(v) : `${fmtNum(v)} ${unit}`;
            const col = !r.pq ? "var(--muted)" : pct > 80 ? "var(--amber)" : "var(--cobalt)";
            return `<div class="bar-row" style="grid-template-columns:195px 1fr 125px">
              <span><code>${E(r.label)}</code> ${r.pq ? "" : '<span class="badge r">Classical</span>'}</span>
              <div class="bar-track" style="height:12px"><i style="width:${pct.toFixed(1)}%;--c:${col}"></i></div>
              <span class="n num"><b>${E(labelVal)}</b></span>
            </div>`;
          })
          .join("");
      }
      m3Btns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-m3]");
        if (!b) return;
        m3Btns.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
        renderM3(b.dataset.m3);
      });
      renderM3("verify_us");
    }

    // 3. Clean 40-Scheme Table with Expandable Rationale Drawer
    const btns = document.getElementById("fam-btns");
    const inp = document.getElementById("sig-search");
    const tbody = document.getElementById("sig-tbody");
    const cnt = document.getElementById("sig-count");
    if (!btns || !inp || !tbody) return;

    let activeFam = "ALL";
    const expanded = new Set();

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
      if (cnt) cnt.textContent = `${rows.length} of ${d.schemes.length} schemes · Click any row to read full rationale`;

      const out = [];
      for (const s of rows) {
        const tot = s.pk_plus_sig_bytes ?? (s.pk_bytes || 0) + (s.sig_bytes || 0);
        const pq = s.pq_secure ? '<span class="badge g">PQ Safe</span>' : '<span class="badge r">Broken</span>';
        const st = s.stateful ? '<span class="badge a">Stateful</span>' : '<span class="badge">Stateless</span>';
        const prov = `<span class="badge ${s.timing_provenance === "measured_m3_pro" ? "b" : ""}">${E(fmtProv(s.timing_provenance))}</span>`;
        const isOpen = expanded.has(s.id);
        out.push(`<tr class="clickable sig-row" data-sid="${E(s.id)}">
          <td><b>${E(s.name)}</b></td>
          <td class="muted">${E(shortWords(s.family, 3))}</td>
          <td>${E(shortWords(s.nist_status, 3))}</td>
          <td class="n">${fmtNum(s.pk_bytes)}</td>
          <td class="n">${fmtNum(s.sig_bytes)}</td>
          <td class="n"><b>${fmtBytes(tot)}</b></td>
          <td class="n">${s.sign_ms == null ? "—" : fmtMs(s.sign_ms)}</td>
          <td class="n">${s.verify_ms == null ? "—" : fmtMs(s.verify_ms)}</td>
          <td>${pq} ${st} ${prov}</td>
        </tr>`);
        if (isOpen) {
          out.push(`<tr class="drawer-row"><td colspan="9">
            <div style="display:grid;gap:6px;font-size:0.83rem">
              <div><b>Assumption:</b> ${E(s.assumption)} · <b>Native Aggregation:</b> ${E(s.native_aggregation)} · <b>ZK Friendliness:</b> ${E(s.zk_friendliness)}</div>
              <div><b>Blockchain Adoption / Viability:</b> ${E(s.blockchain_adoption_or_viability)}</div>
              <div class="muted"><b>Engineering Rationale:</b> ${E(s.why_used_or_rejected)}</div>
            </div>
          </td></tr>`);
        }
      }
      tbody.innerHTML = out.join("");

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
    tbody.addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr.sig-row");
      if (!tr) return;
      const id = tr.dataset.sid;
      if (expanded.has(id)) expanded.delete(id);
      else expanded.add(id);
      render();
    });
    render();
  };

  /* ==========================================================================
     PAGE 5: chains-impact.html (17-Chain Workbench + 10-Chain Network Impact)
     ========================================================================== */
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
            const mtuWarn = s.packet_or_mtu_blocked_note ? `<br><span class="badge r">${E(s.packet_or_mtu_blocked_note)}</span>` : "";
            return `<tr>
              <td><b>${E(s.scheme_label)}</b><br><span class="muted" style="font-size:0.75rem">${E(fmtProv(s.provenance))}</span></td>
              <td class="n" style="white-space:normal;max-width:320px"><b>${fmtNum(s.native_verify_cost)}</b><br><span class="muted" style="font-size:0.75rem">${E(s.native_breakdown)}${mtuWarn}</span></td>
              <td class="n">${s.tx_footprint_x.toFixed(2)}×</td>
              <td class="n">${s.block_compute_pct.toFixed(1)}%</td>
              <td class="n">${s.effective_tps_multiplier.toFixed(2)}×</td>
              <td class="n">${s.consensus_bw_storage_x.toFixed(1)}×</td>
              <td class="n"><span class="badge ${sevCls}">${s.composite_domino_severity}</span></td>
            </tr>`;
          })
          .join("");

        const bars = keys
          .map((k) => {
            const s = c.schemes[k];
            if (!s) return "";
            const col = s.composite_domino_severity >= 65 ? "var(--crimson)" : s.composite_domino_severity >= 40 ? "var(--amber)" : "var(--emerald)";
            return `<div class="bar-row" style="grid-template-columns:150px 1fr 64px">
              <span>${E(s.scheme_label)}</span>
              <div class="bar-track" style="height:10px"><i style="width:${s.composite_domino_severity}%;--c:${col}"></i></div>
              <span class="n num"><b>${s.composite_domino_severity}</b>/100</span>
            </div>`;
          })
          .join("");

        rHost.innerHTML = `
          <div class="stat-strip" style="margin-top:0;margin-bottom:20px">
            <div class="stat-cell"><span class="stat-cell__label">Native Unit</span><span class="stat-cell__val" style="font-size:1.35rem">${E(c.native_resource_unit.split("+")[0])}</span><span class="stat-cell__sub">${E(c.native_resource_unit)}</span></div>
            <div class="stat-cell"><span class="stat-cell__label">Block Ceiling</span><span class="stat-cell__val" style="font-size:1.35rem">${c.block_time_s} s</span><span class="stat-cell__sub">${E(c.block_resource_ceiling_label)}</span></div>
            <div class="stat-cell"><span class="stat-cell__label">Classical Baseline</span><span class="stat-cell__val" style="font-size:1.35rem">${fmtBytes(c.current_sig_bytes)}</span><span class="stat-cell__sub">${E(c.current_sig_scheme)}</span></div>
            <div class="stat-cell"><span class="stat-cell__label">Binding Ceiling</span><span class="stat-cell__val" style="font-size:1.35rem">Hard Limit</span><span class="stat-cell__sub">${E(c.packet_or_cell_constraint)}</span></div>
          </div>
          <div class="callout-line amber"><b>${E(c.name)} Bottleneck:</b> ${E(c.domino_bottleneck_summary)}</div>
          <div class="grid-asymmetric" style="margin-top:18px">
            <div class="card">
              <span class="eyebrow">Domino Severity (0 Benign → 100 Saturated)</span>
              <div class="bar-list">${bars}</div>
            </div>
            <div class="card card--subtle">
              <span class="eyebrow">4-Axis Normalization Key</span>
              <ul class="drawer-bullets" style="margin-top:8px">
                <li><b>Footprint ×:</b> Wire bytes (Sig+PK) vs classical tx auth.</li>
                <li><b>Block %:</b> Block capacity used by 100 PQ verifications.</li>
                <li><b>TPS Mult:</b> Sustainable throughput vs baseline (1.00× = parity).</li>
                <li><b>Cons BW ×:</b> Daily vote &amp; archival growth vs baseline.</li>
              </ul>
            </div>
          </div>
          <div class="table-wrap" style="margin-top:18px"><table>
            <thead><tr><th>PQ Scheme</th><th class="n">Native Verification Cost</th><th class="n">Footprint ×</th><th class="n">Block %</th><th class="n">TPS Mult</th><th class="n">Cons BW ×</th><th class="n">Severity</th></tr></thead>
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
              <td><b>${E(m.label)}</b><br><span class="muted" style="font-size:0.76rem">${E(m.category)} · ${E(m.pq_rating)}</span></td>
              <td class="n">${fmtBytes(m.cert_bytes)}<br><span class="muted" style="font-size:0.75rem">${fmtNum(m.vs_today_cert_x)}×</span></td>
              <td class="n">${fmtNum(m.node_bw_gb_day)} GB/d<br><span class="muted" style="font-size:0.75rem">${fmtNum(m.node_bw_tb_year)} TB/yr</span></td>
              <td class="n">${fmtNum(m.raw_cert_storage_gb_year)} GB/yr<br><span class="muted" style="font-size:0.75rem">pruned: ${fmtNum(m.pruned_epoch_storage_gb_year)} GB</span></td>
              <td class="n">${fmtMs(m.hot_path_ms)}<br><span class="muted" style="font-size:0.75rem">${fmtNum(m.hot_pct_of_budget)}% budget</span></td>
              <td><span class="badge ${stCls}">${E(fmtSched(m.schedule_status))}</span></td>
              <td style="font-size:0.8rem">${E(m.note)}</td>
            </tr>`;
          })
          .join("");
        nHost.innerHTML = `<p class="muted" style="margin-bottom:10px"><b>${E(c.name)}</b> (${E(c.family)} · n=${c.n.toLocaleString()}, k=${c.k.toLocaleString()} · budget: ${E(c.budget_label)} · baseline cert: ${fmtBytes(c.today_cert_bytes)})</p>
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

  /* ==========================================================================
     PAGE 6: playbook.html (4-Role Action Playbook)
     ========================================================================== */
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
          return `<div class="action-item">
            <div><span class="badge ${priCls}">${E(a.priority)}</span></div>
            <div>
              <h3 style="margin-bottom:4px">${E(a.title)}</h3>
              <p class="muted" style="margin:0">${E(a.detail)}</p>
            </div>
          </div>`;
        })
        .join("");
      host.innerHTML = `<div class="callout-line ${r.accent}"><b>${E(r.title)}:</b> ${E(r.summary)}</div><div class="action-list">${items}</div>`;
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
    if (page === "readiness" && window.initReadiness) window.initReadiness();
    if (page === "stark-zk" && window.initStarkZk) window.initStarkZk();
    if (page === "signatures" && window.initSignatures) window.initSignatures();
    if (page === "chains-impact" && window.initChainsImpact) window.initChainsImpact();
    if (page === "playbook" && window.initPlaybook) window.initPlaybook();
  });
})();
"""
    (SITE_ROOT / "assets" / "app.js").write_text(js)


def shell_html(filename: str, page_id: str, title: str, body_html: str, data_scripts: list[str]) -> str:
    nav_links = "\n        ".join(
        f'<a class="{"active" if fn == filename else ""}" href="{fn}">{E(lbl)}</a>'
        for fn, lbl, _ in PAGES
    )
    script_tags = "\n  ".join(f'<script src="{s}"></script>' for s in data_scripts)
    return f"""<!doctype html>
<html lang="en">
<head>
  <script>(function(){{var t=localStorage.getItem('pq-theme')||'light';document.documentElement.dataset.theme=t;document.documentElement.style.colorScheme=t;}})();</script>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{E(title)} — PQ-Ready Research Observatory</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400..700;1,9..40,400..600&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/styles.css">
</head>
<body data-page="{E(page_id)}">
  <header class="site-header">
    <div class="nav-inner">
      <a class="brand" href="index.html">
        <span class="brand-mark">PQ</span>
        <span class="brand-name">PQ-Ready Observatory</span>
      </a>
      <nav class="nav-links" aria-label="Primary">
        {nav_links}
      </nav>
      <button id="theme-toggle" class="theme-btn" type="button">◐ Deep Ink</button>
    </div>
  </header>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    PQ-Ready Research Observatory · Measured on Apple M3 Pro (11 cores / 18 GiB) · Verified NIST FIPS 204/205/206 &amp; Top-100 Protocol Audits · <a href="playbook.html#open-data">Open JSON Data</a>
  </footer>
  {script_tags}
  <script src="assets/app.js"></script>
</body>
</html>
"""


def build_spectrum_svg(buckets: list[dict]) -> str:
    w, h = 500, 250
    pad_l, pad_r, pad_t, pad_b = 62, 128, 24, 28
    pw = w - pad_l - pad_r
    max_cnt = max(b["count"] for b in buckets) or 1
    colors = ["var(--emerald)", "var(--emerald)", "var(--amber)", "var(--crimson)", "var(--crimson)"]
    bars = []
    for i, b in enumerate(buckets):
        y = pad_t + i * 38
        bw = (b["count"] / max_cnt) * pw
        col = colors[i]
        bars.append(
            f'<g class="spec-bar" data-idx="{i}" style="cursor:pointer">'
            f'<rect x="{pad_l}" y="{y}" width="{pw}" height="24" rx="3" fill="var(--surface-2)" stroke="var(--border)"/>'
            f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="24" rx="3" fill="{col}" opacity="0.88"/>'
            f'<text x="{pad_l-8}" y="{y+16}" text-anchor="end" font-family="var(--font-mono)" font-size="11" fill="var(--ink)">{E(b["label"])}</text>'
            f'<text x="{pad_l+bw+8:.1f}" y="{y+16}" font-family="var(--font-mono)" font-size="11" font-weight="600" fill="var(--ink)">{b["count"]} ({b["l1"]} L1 · {b["l2"]} L2)</text>'
            f'</g>'
        )
    return f"""<svg id="spectrum-svg" viewBox="0 0 {w} {h}" aria-label="Distribution of Effective PQ Readiness scores across 100 chains">
      <text x="0" y="13" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">EFFECTIVE PQ READINESS DISTRIBUTION (N = 100 CHAINS)</text>
      {''.join(bars)}
      <text x="{pad_l}" y="{h-6}" font-family="var(--font-mono)" font-size="10" fill="var(--muted)">Hover or click any score tier to inspect representative chains</text>
    </svg>"""


def build_gravity_scatter_svg(chains: list[dict]) -> str:
    w, h = 680, 420
    pad_l, pad_r, pad_t, pad_b = 54, 24, 24, 44
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b

    def sx(v: float) -> float:
        return pad_l + (v / 100.0) * pw

    def sy(v: float) -> float:
        return pad_t + ph - (v / 100.0) * ph

    grid = []
    for tick in (0, 20, 40, 60, 80, 100):
        x, y = sx(tick), sy(tick)
        grid.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{pad_t+ph}" stroke="var(--border)" stroke-dasharray="3,4"/>')
        grid.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+pw}" y2="{y:.1f}" stroke="var(--border)" stroke-dasharray="3,4"/>')
        grid.append(f'<text x="{x:.1f}" y="{pad_t+ph+16}" text-anchor="middle" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">{tick}</text>')
        grid.append(f'<text x="{pad_l-8}" y="{y+4:.1f}" text-anchor="end" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">{tick}</text>')

    diag = (
        f'<line x1="{sx(0):.1f}" y1="{sy(0):.1f}" x2="{sx(100):.1f}" y2="{sy(100):.1f}" stroke="var(--border-strong)" stroke-dasharray="5,4" stroke-width="1.4"/>'
        f'<text x="{sx(6):.1f}" y="{sy(9):.1f}" font-family="var(--font-mono)" font-size="9.5" fill="var(--muted)" transform="rotate(-31 {sx(6):.1f} {sy(9):.1f})">1:1 Sovereign Parity</text>'
    )

    cat_col = {
        "L1": "#1447E6",
        "ZK Rollup": "#0D7A5F",
        "Optimistic Rollup": "#B45309",
        "Validium / Plasma": "#0E7C56",
        "Appchain": "#7C3AED",
        "Bitcoin L2": "#D9381E",
        "Sidechain": "#5C646D",
    }
    landmarks = {
        "QRL": (-10, 4, "end"),
        "Nervos CKB": (-10, 4, "end"),
        "Algorand": (-10, 4, "end"),
        "Bitcoin": (8, -6, "start"),
        "Ethereum": (-9, -7, "end"),
        "Solana": (-9, -7, "end"),
        "Polygon Miden": (9, -5, "start"),
        "Starknet": (9, 11, "start"),
    }
    pts = []
    for c in chains:
        cat = "L1" if c["layer"] == "L1" else c.get("l2_category", "Appchain")
        col = cat_col.get(cat, "#1447E6")
        x, y = sx(c["standalone_score"]), sy(c["effective_score"])
        r = 5.6 if c["name"] in landmarks else 3.8
        pts.append(f'<g class="gr-pt" data-name="{E(c["name"])}" style="cursor:pointer">')
        if c["layer"] != "L1" and c["what_if_pq_l1_delta"] > 0 and c["name"] in ("Starknet", "Polygon Miden", "ZKsync Era", "Arbitrum One"):
            y2 = sy(c["what_if_pq_l1_score"])
            pts.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-dasharray="2,2" stroke-width="1.2" opacity="0.65"/>')
            pts.append(f'<circle cx="{x:.1f}" cy="{y2:.1f}" r="3" fill="none" stroke="{col}" stroke-width="1.2"/>')
        pts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="var(--surface)" stroke-width="1.1" opacity="0.9"/>')
        if c["name"] in landmarks:
            dx, dy, anc = landmarks[c["name"]]
            pts.append(f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" text-anchor="{anc}" font-family="var(--font-sans)" font-size="10.5" font-weight="600" fill="var(--ink)">{E(c["name"])}</text>')
        pts.append("</g>")

    return f"""<svg id="gravity-svg" viewBox="0 0 {w} {h}" aria-label="Standalone vs Effective PQ Readiness Scatter Plot">
      <rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" rx="3" fill="var(--bg)" stroke="var(--border)"/>
      {''.join(grid)}
      {diag}
      {''.join(pts)}
      <text x="{pad_l + pw/2:.1f}" y="{h-8}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" fill="var(--ink)">Standalone Protocol Score (0–100)</text>
      <text x="15" y="{pad_t + ph/2:.1f}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" fill="var(--ink)" transform="rotate(-90 15 {pad_t+ph/2:.1f})">Current Effective Score (0–100)</text>
    </svg>"""


def build_scatter_svg(schemes: list[dict]) -> str:
    w, h = 680, 410
    pad_l, pad_r, pad_t, pad_b = 64, 24, 24, 46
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
        "Hash-Based Stateless": "#D9381E",
        "Hash-Based Stateful": "#B45309",
        "Lattice Standardized & NIST R2": "#1447E6",
        "Lattice Multi-Sig & Threshold": "#0D7A5F",
        "Multivariate (MQ)": "#059669",
        "Code-Based / MPC-in-the-Head / Isogeny": "#7C3AED",
        "Classical Reference (Non-PQ)": "#5C646D",
    }

    grid = []
    for xb, lbl in [(100, "100 B"), (1000, "1 KB"), (10_000, "10 KB"), (100_000, "100 KB"), (300_000, "300 KB")]:
        x = sx(xb)
        grid.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{pad_t+ph}" stroke="var(--border)" stroke-dasharray="3,4"/>')
        grid.append(f'<text x="{x:.1f}" y="{pad_t+ph+16}" text-anchor="middle" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">{lbl}</text>')
    for ym, lbl in [(0.01, "10 µs"), (0.1, "100 µs"), (1, "1 ms"), (10, "10 ms"), (100, "100 ms"), (1000, "1 s")]:
        y = sy(ym)
        grid.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+pw}" y2="{y:.1f}" stroke="var(--border)" stroke-dasharray="3,4"/>')
        grid.append(f'<text x="{pad_l-8}" y="{y+4:.1f}" text-anchor="end" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">{lbl}</text>')

    x1232, x4096 = sx(1232), sx(4096)
    bands = (
        f'<rect x="{pad_l}" y="{pad_t}" width="{x1232-pad_l:.1f}" height="{ph}" fill="var(--emerald-soft)"/>'
        f'<line x1="{x1232:.1f}" y1="{pad_t}" x2="{x1232:.1f}" y2="{pad_t+ph}" stroke="var(--emerald)" stroke-dasharray="4,3"/>'
        f'<text x="{x1232-5:.1f}" y="{pad_t+14}" text-anchor="end" font-family="var(--font-mono)" font-size="9.5" font-weight="600" fill="var(--emerald)">1,232 B MTU</text>'
        f'<line x1="{x4096:.1f}" y1="{pad_t}" x2="{x4096:.1f}" y2="{pad_t+ph}" stroke="var(--amber)" stroke-dasharray="4,3"/>'
        f'<text x="{x4096+5:.1f}" y="{pad_t+14}" text-anchor="start" font-family="var(--font-mono)" font-size="9.5" font-weight="600" fill="var(--amber)">4,096 B Tx v1</text>'
    )

    anchors = {
        "bls12_381_classical_ref": ("BLS12-381", 8, 4, "start"),
        "sqisign": ("SQIsign", 8, -5, "start"),
        "mayo_1": ("MAYO-1", -8, -6, "end"),
        "fn_dsa_512": ("FN-DSA-512", 8, 12, "start"),
        "ml_dsa_44": ("ML-DSA-44", 8, -5, "start"),
        "slh_dsa_sha2_128s": ("SLH-128s", 8, 4, "start"),
        "lean_xmss_keccak": ("leanXMSS", 8, -6, "start"),
    }

    pts = []
    for s in schemes:
        tot_b = s.get("pk_plus_sig_bytes") or ((s.get("pk_bytes") or 0) + (s.get("sig_bytes") or 0))
        vms = s.get("verify_ms")
        if not tot_b or vms is None:
            continue
        x, y = sx(float(tot_b)), sy(float(vms))
        col = fam_colors.get(s["family"], "#1447E6")
        r = 5.8 if s.get("timing_provenance") == "measured_m3_pro" else 4.2
        stroke = "var(--ink)" if s.get("timing_provenance") == "measured_m3_pro" else "var(--surface)"
        pts.append(
            f'<g class="sc-pt" data-id="{E(s["id"])}" data-fam="{E(s["family"])}" style="cursor:pointer">'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="{stroke}" stroke-width="1.2" opacity="0.92"/>'
        )
        if s["id"] in anchors:
            lbl, dx, dy, anc = anchors[s["id"]]
            pts.append(f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" text-anchor="{anc}" font-family="var(--font-sans)" font-size="10.5" font-weight="600" fill="var(--ink)">{E(lbl)}</text>')
        pts.append("</g>")

    return f"""<svg id="sig-scatter-svg" viewBox="0 0 {w} {h}" aria-label="PQ signature size vs verification latency scatter plot">
      <rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" rx="3" fill="var(--bg)" stroke="var(--border)"/>
      {bands}
      {''.join(grid)}
      {''.join(pts)}
      <text x="{pad_l + pw/2:.1f}" y="{h-8}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" fill="var(--ink)">Signature + Public Key Wire Footprint (Bytes, log scale)</text>
      <text x="16" y="{pad_t + ph/2:.1f}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" fill="var(--ink)" transform="rotate(-90 16 {pad_t+ph/2:.1f})">Single Verify Time (ms, log scale)</text>
    </svg>"""


def build_domino_cascade_svg() -> str:
    stages = [
        ("1. WALLET & SIGNER", "var(--cobalt)", [
            "65 B ECDSA -> 1.56 KB Falcon",
            "3.73 KB ML-DSA-44",
            "7.89 KB SLH-DSA-128s",
            "+10x to +121x key+sig",
        ]),
        ("2. WIRE & PACKET", "var(--amber)", [
            "Solana: 1,232 B MTU cliff",
            "Needs 4,096 B Tx v1",
            "TON: 1 -> 13..63 BoC cells",
            "Bitcoin: 13.2 -> 0.8..3.3 TPS",
        ]),
        ("3. VM METERING", "var(--ink)", [
            "ETH Solidity: ~1.4M gas",
            "EIP-8051/52: 2k–4.5k gas",
            "Solana SBF: ~140k CU",
            "Cosmos: 10 gas / byte",
        ]),
        ("4. L1 BLOB DA", "var(--crimson)", [
            "PQ sigs are incompressible",
            "Arb / OP / Base: 10x–121x DA",
            "9-blob cap @ ~25 TPS",
            "State-diff ZKVs mitigate",
        ]),
        ("5. SLOT GOSSIP", "var(--emerald)", [
            "ETH 64 raw: 420–1,527 MB",
            "STARK tree: 0.78 MB root",
            "BNB n=21 raw Falcon: 0.02%",
            "Crossover at N ~ 300",
        ]),
        ("6. DISK & LIGHT", "var(--amber)", [
            "Sui raw PQ: 6.9–25 TB/yr",
            "BNB Falcon: 0.93 TB/yr",
            "STARK/StateProof light",
            "verifies in <12 ms",
        ]),
    ]
    w, h = 1192, 210
    card_w, gap = 178, 22
    parts = [
        '<defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="var(--border-strong)"/></marker></defs>'
    ]
    for i, (title, accent, lines) in enumerate(stages):
        x = 8 + i * (card_w + gap)
        parts.append(
            f'<g transform="translate({x},14)">'
            f'<rect width="{card_w}" height="182" rx="4" fill="var(--surface)" stroke="var(--border-strong)"/>'
            f'<line x1="0" y1="36" x2="{card_w}" y2="36" stroke="var(--border)"/>'
            f'<text x="12" y="23" font-family="var(--font-mono)" font-size="11.5" font-weight="600" fill="{accent}">{E(title)}</text>'
        )
        for j, ln in enumerate(lines):
            parts.append(f'<text x="12" y="{62 + j * 30}" font-family="var(--font-sans)" font-size="11.2" fill="var(--ink)">{E(ln)}</text>')
        parts.append("</g>")
        if i < len(stages) - 1:
            ax1 = x + card_w + 2
            ax2 = x + card_w + gap - 4
            parts.append(f'<line x1="{ax1}" y1="105" x2="{ax2}" y2="105" stroke="var(--border-strong)" stroke-width="1.6" marker-end="url(#arr)"/>')
    return f'<svg viewBox="0 0 {w} {h}" style="min-width:860px" aria-label="Six-stage post-quantum signature domino cascade">{"".join(parts)}</svg>'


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

    sm = rd["metadata"]["summary_metrics"]
    chains_top100 = rd["chains"]
    starknet_snap = sm["starknet_snapshot"]
    paradex_snap = sm["paradex_snapshot"]
    sa = dm["stark_aggregation_summary"]
    sc = sa["ethereum_64_committee_walkthrough"]["scenarios"]
    bnb_cmp = sa["bnb_contrast_walkthrough"]["scheme_comparison_n21"]
    sig_schemes = dm["encyclopedia_summary"]["schemes"]

    today_bls = sc["today_bls12_381"]
    falc_var = sc["raw_pq_no_zk"]["variants"]["falcon_512"]
    mldsa_var = sc["raw_pq_no_zk"]["variants"]["ml_dsa_44"]
    naive_lvm = sc["naive_per_aggregator_stark"]
    tree_lvm = sc["subnet_collapsed_1_per_committee_plus_tree_recursion"]["backend_comparison"]["leanvm_gf2_128_keccak_gkr_whir"]
    tree_p3 = sc["subnet_collapsed_1_per_committee_plus_tree_recursion"]["backend_comparison"]["plonky3_babybear_koalabear_whir"]
    tree_stwo = sc["subnet_collapsed_1_per_committee_plus_tree_recursion"]["backend_comparison"]["cairo_stwo_circle_stark_m31"]

    # Helper to find any chain in top100
    by_name = {c["name"]: c for c in chains_top100}
    miden_snap = by_name["Polygon Miden"]
    eth_snap = by_name["Ethereum"]
    sol_snap = by_name["Solana"]

    # ---------------- HOME DATA & PAGE 1 (index.html) ----------------
    tier_defs = [
        ("80–100", 80, 100),
        ("60–79", 60, 79),
        ("40–59", 40, 59),
        ("20–39", 20, 39),
        ("0–19", 0, 19),
    ]
    buckets = []
    for lbl, lo, hi in tier_defs:
        grp = [c for c in chains_top100 if lo <= c["effective_score"] <= hi]
        grp_sorted = sorted(grp, key=lambda x: -x["effective_score"])
        buckets.append({
            "label": lbl,
            "count": len(grp),
            "l1": sum(1 for c in grp if c["layer"] == "L1"),
            "l2": sum(1 for c in grp if c["layer"] != "L1"),
            "examples": [c["name"] for c in grp_sorted[:4]],
        })

    ranked = sorted(chains_top100, key=lambda x: x["global_effective_rank"])
    pillars = [
        {
            "id": "state",
            "eyebrow": "Pillar 01 · Current Global Posture",
            "title": "L1s Average 45.8 while L2 Effective Scores Drop to 16.8 Under L1 Inheritance",
            "summary": "Only two audited networks currently clear 80/100 (QRL 96, Nervos CKB 87). Across 50 L2s, native AA and STARK execution average 36.4 standalone, then shed 19.6 points under L1 BLS, KZG blobs, and ECDSA bridges.",
            "points": [
                f"50 L1 average: {sm['avg_l1_effective']}/100 (led by QRL {by_name['QRL']['effective_score']}, Nervos CKB {by_name['Nervos CKB']['effective_score']}, Algorand {by_name['Algorand']['effective_score']}).",
                f"50 L2 average: {sm['avg_l2_standalone']}/100 standalone → {sm['avg_l2_effective']}/100 effective (-{sm['avg_l1_gravity_drag']} avg L1 penalty).",
                f"Immediate PQ L1 settlement lifts average L2 readiness from {sm['avg_l2_effective']} to {sm['avg_l2_what_if_pq_l1']}/100.",
            ],
            "href": "readiness.html",
            "cta": "Explore Top-100 Index",
            "chart_title": "Readiness Averages (0–100 Scale)",
            "chart_note": "Sourced directly from top100_pq_readiness.json summary metrics.",
            "bars": [
                {"label": "50 L1 Effective Avg", "pct": sm["avg_l1_effective"], "value": f"{sm['avg_l1_effective']} / 100", "color": "var(--cobalt)"},
                {"label": "50 L2 Standalone Avg", "pct": sm["avg_l2_standalone"], "value": f"{sm['avg_l2_standalone']} / 100", "color": "var(--emerald)"},
                {"label": "50 L2 Effective Avg", "pct": sm["avg_l2_effective"], "value": f"{sm['avg_l2_effective']} / 100", "color": "var(--crimson)"},
                {"label": "50 L2 What-If PQ L1", "pct": sm["avg_l2_what_if_pq_l1"], "value": f"{sm['avg_l2_what_if_pq_l1']} / 100", "color": "var(--amber)"},
            ],
        },
        {
            "id": "crossover",
            "eyebrow": "Pillar 02 · The STARK Aggregation Crossover",
            "title": "STARKs Win at Ethereum Scale (N ≥ 1,000) Only with Recursive Tree Merging",
            "summary": "Broadcasting 819 independent aggregator STARKs fails Ethereum's 4,000 ms deadline. Collapsing to 1 proof per committee + 2→1 recursion cuts gossip to 0.78 MB/slot and verifies in 11.2 ms — whereas at BNB's n=21, raw Falcon-512 clears in 0.09 ms.",
            "points": [
                f"ETH Naive 819-Agg leanVM: {naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms']:,.0f} ms verify + {naive_lvm['wire_bytes_per_slot']['leanvm_819_node_mb_slot']} MB/slot (FAILS).",
                f"ETH 64-Leaf + Tree leanVM: {tree_lvm['total_tree_compute_64_to_1_m3pro_calc_ms']:,.0f} ms prove, {tree_lvm['verification_root_proof_m3pro_ms']} ms root verify, {tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB gossip (PASS).",
                f"BNB n=21 (450 ms block): Raw Falcon-512 takes {bnb_cmp['raw_falcon_512']['share_of_450ms_block_pct']}% of block vs {bnb_cmp['leanvm_xmss_stark_rate2']['share_of_450ms_block_pct']}% leanVM.",
            ],
            "href": "stark-zk.html",
            "cta": "Open STARK & ZK Lab",
            "chart_title": "Ethereum 4,000 ms Slot Budget Comparison",
            "chart_note": "Measured on Apple M3 Pro (11 cores); Classic PLONK (KZG) excluded as non-PQ.",
            "bars": [
                {"label": "ETH Naive 819 STARKs", "pct": 100, "value": f"{naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms']:,.0f} ms [FAIL]", "color": "var(--crimson)"},
                {"label": "ETH 64-Tree leanVM Prove", "pct": (tree_lvm["total_tree_compute_64_to_1_m3pro_calc_ms"] / 4000.0) * 100, "value": f"{tree_lvm['total_tree_compute_64_to_1_m3pro_calc_ms']:,.0f} ms [PASS]", "color": "var(--emerald)"},
                {"label": "ETH Root Verify (M3 Pro)", "pct": 3, "value": f"{tree_lvm['verification_root_proof_m3pro_ms']} ms", "color": "var(--cobalt)"},
                {"label": "BNB Raw Falcon (0.45s)", "pct": 2, "value": f"{bnb_cmp['raw_falcon_512']['verify_11t_ms']} ms (0.02%)", "color": "var(--emerald)"},
            ],
        },
        {
            "id": "domino",
            "eyebrow": "Pillar 03 · Chain Resource Domino Effects",
            "title": "Kilobyte Wire Footprints — Not CPU Verification — Break Legacy Chain Ceilings",
            "summary": "Fast lattice schemes verify in 12–43 µs on M3 Pro, yet random 1.5–8 KB keys and signatures shatter Solana's 1,232 B UDP MTU, inflate TON cells 13–63×, saturate Bitcoin's 4M WU blocks, and multiply incompressible L1 blob DA 10×–121×.",
            "points": [
                "Solana: Raw Falcon-512 (1,563 B) & ML-DSA-44 (3,732 B) exceed 1,232 B legacy UDP MTU without Tx v1 (4,096 B).",
                "Ethereum Rollups (Arb/OP/Base): Random PQ signatures do not zlib-compress, inflating L1 blob DA 10.2×–120.9×.",
                "Sui Checkpoints: Raw PQ signatures generate 6.9–25 TB/yr of archival certificates unless compressed via STARK/TEE.",
            ],
            "href": "chains-impact.html",
            "cta": "Inspect 17-Chain Workbench",
            "chart_title": "Composite Domino Severity for ML-DSA-44 (0–100)",
            "chart_note": "Normalized across wire footprint, block compute %, TPS loss, and consensus bandwidth.",
            "bars": [
                {"label": c["name"], "pct": c["schemes"]["ml_dsa_44"]["composite_domino_severity"], "value": f"{c['schemes']['ml_dsa_44']['composite_domino_severity']} / 100", "color": "var(--amber)" if c["schemes"]["ml_dsa_44"]["composite_domino_severity"] < 65 else "var(--crimson)"}
                for c in dm["chains"][:5]
            ],
        },
        {
            "id": "action",
            "eyebrow": "Pillar 04 · What You Can Do Now",
            "title": "Concrete Moves for Holders, L1 Core Devs, Rollup Teams & Wallets",
            "summary": "PQ migration is phased: address hygiene and AA readiness start today, protocol precompiles and hash-based STARK verifiers follow, and L1 consensus + blob commitments transition off BLS/KZG.",
            "points": [
                "Holders & Funds: Avoid address reuse on Hash-Hidden PK chains; treat Exposed PK accounts as higher migration priority.",
                "L1 Core Devs: Ship PQ precompiles (EIP-8051/8052), raise packet/tx caps (4,096 B+), and use STARK trees only above N ~ 300.",
                "L2 & Wallets: Replace BN254 Groth16 wrappers with hash FRI/WHIR, phase out EC Pedersen tries, and ship Falcon/ML-DSA AA presets.",
            ],
            "href": "playbook.html",
            "cta": "Open Role Playbook",
            "chart_title": "Fastest Measured M3 Pro Sign+Verify Schemes",
            "chart_note": "Single-operation verification latency from raw_pq_bench.json.",
            "bars": [
                {"label": "FN-DSA-512 (Falcon)", "pct": 5, "value": f"{round(rb['schemes'][4]['per_op']['verify_1_ns']/1000, 1)} µs · 1.53 KB", "color": "var(--emerald)"},
                {"label": "FN-DSA-1024", "pct": 9, "value": f"{round(rb['schemes'][5]['per_op']['verify_1_ns']/1000, 1)} µs · 3.00 KB", "color": "var(--emerald)"},
                {"label": "ML-DSA-44", "pct": 16, "value": f"{round(rb['schemes'][2]['per_op']['verify_1_ns']/1000, 1)} µs · 3.64 KB", "color": "var(--cobalt)"},
                {"label": "SLH-DSA-SHA2-128s", "pct": 92, "value": f"{round(rb['schemes'][6]['per_op']['verify_1_ns']/1000, 1)} µs · 7.70 KB", "color": "var(--amber)"},
            ],
        },
    ]

    home_bundle = {
        "buckets": buckets,
        "pillars": pillars,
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
        ],
    }
    (data_dir / "home_data.js").write_text("window.PQ_HOME_DATA = " + json.dumps(home_bundle, separators=(",", ":")) + ";\n")

    index_body = f"""
    <section class="band band--first masthead">
      <div class="masthead-grid">
        <div>
          <span class="eyebrow">Post-Quantum Blockchain Research Observatory · Apple M3 Pro + 100-Chain Audit</span>
          <h1>Post-Quantum Readiness Across <em class="serif-ital">Chains, Signatures</em> &amp; STARK Aggregation</h1>
          <p class="lead">Empirical Apple M3 Pro Rust benchmarks paired with a deterministic 100-protocol audit show why kilobyte signature wire size — not CPU verify speed — dominates blockchain migration, and when recursive STARK trees flip consensus economics.</p>
          <div class="cta-row">
            <a class="btn btn--primary" href="readiness.html">Explore Top-100 Leaderboard →</a>
            <a class="btn" href="playbook.html">View Action Playbook</a>
          </div>
        </div>
        <div class="card">
          {build_spectrum_svg(buckets)}
          <div id="spectrum-note" class="muted" style="margin-top:8px;padding-top:8px;border-top:1px solid var(--border);font-size:0.8rem"></div>
        </div>
      </div>

      <div class="stat-strip">
        <div class="stat-cell">
          <span class="stat-cell__label">Protocols Audited</span>
          <span class="stat-cell__val">{rd['metadata']['total_chains']}</span>
          <span class="stat-cell__sub">50 Layer-1s + 50 L2s &amp; Rollups</span>
        </div>
        <div class="stat-cell">
          <span class="stat-cell__label">Signature Schemes</span>
          <span class="stat-cell__val">{len(sig_schemes)}</span>
          <span class="stat-cell__sub">6 math families · 10 M3 Pro measured</span>
        </div>
        <div class="stat-cell">
          <span class="stat-cell__label">L1 Avg vs L2 Effective</span>
          <span class="stat-cell__val">{sm['avg_l1_effective']} / {sm['avg_l2_effective']}</span>
          <span class="stat-cell__sub">L2 standalone {sm['avg_l2_standalone']} (-{sm['avg_l1_gravity_drag']} L1 drag)</span>
        </div>
        <div class="stat-cell">
          <span class="stat-cell__label">ETH 64-Tree Prove</span>
          <span class="stat-cell__val">{tree_lvm['total_tree_compute_64_to_1_m3pro_calc_ms']:,.0f} ms</span>
          <span class="stat-cell__sub">{tree_lvm['verification_root_proof_m3pro_ms']} ms root verify · {tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB gossip</span>
        </div>
      </div>
    </section>

    <section class="band">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">Four Core Research Pillars</span>
          <h2>Interactive Synthesis</h2>
        </div>
        <div id="pillar-tabs" class="tab-group">
          <button class="tab active" data-pid="state">1. Current State</button>
          <button class="tab" data-pid="crossover">2. STARK Aggregation Crossover</button>
          <button class="tab" data-pid="domino">3. Chain Resource Domino</button>
          <button class="tab" data-pid="action">4. What You Can Do Now</button>
        </div>
      </div>
      <div id="pillar-body" style="margin-top:16px"></div>
    </section>

    <section class="band">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">Live Readiness Preview</span>
          <h2>Top-10 Leaderboard &amp; Quick Search</h2>
        </div>
        <input id="home-chain-q" class="input" type="search" placeholder="Filter 100 chains (e.g. Ethereum, Starknet, QRL, Solana)...">
      </div>
      <div id="home-chain-count" class="muted" style="margin-bottom:8px"></div>
      <div class="table-wrap"><table>
        <thead><tr><th class="n">#</th><th>Chain</th><th>Layer</th><th class="n">Effective Score</th><th class="n">Standalone</th><th class="n">What-If PQ L1</th><th>Inheritance &amp; Roadmap</th></tr></thead>
        <tbody id="home-chain-result"></tbody>
      </table></div>
      <p class="muted" style="margin-top:10px">Open all 100 audited protocols with 7-dimension breakdowns and CSV/Markdown exports on <a href="readiness.html">Top-100 Index →</a></p>
    </section>
    """
    (SITE_ROOT / "index.html").write_text(
        shell_html("index.html", "home", "PQ-Ready Observatory", index_body, ["data/home_data.js"])
    )

    # ---------------- READINESS DATA & PAGE 2 (readiness.html) ----------------
    readiness_bundle = {"chains": chains_top100}
    (data_dir / "readiness_data.js").write_text("window.PQ_READINESS_DATA = " + json.dumps(readiness_bundle, separators=(",", ":")) + ";\n")

    rubric_bars = "".join(
        f'<div class="bar-row" style="grid-template-columns:210px 140px 1fr">'
        f'<span><b>{E(c["label"])}</b> <span class="muted num">({c["max"]} pts)</span></span>'
        f'<div class="bar-track" style="height:10px"><i style="width:{c["max"]}%;--c:var(--cobalt)"></i></div>'
        f'<span class="muted" style="font-size:0.8rem">{E(humanize_enums(c["rule"]))}</span>'
        f'</div>'
        for c in rd["metadata"]["rubric"]["categories"]
    )

    readiness_body = f"""
    <section class="band band--first">
      <span class="eyebrow">Module 01 · Deterministic 100-Protocol Audit (50 L1s + 50 L2s)</span>
      <h1>Top-100 Blockchain <em class="serif-ital">Post-Quantum</em> Readiness Index</h1>
      <p class="lead">Measures each network's Standalone Protocol Score alongside its Current Effective Score (reflecting shared L1 consensus, data-availability commitments, and bridge inheritance) and What-If PQ L1 Score.</p>

      <div class="stat-strip">
        <div class="stat-cell">
          <span class="stat-cell__label">50 L1 Effective Avg</span>
          <span class="stat-cell__val">{sm['avg_l1_effective']}</span>
          <span class="stat-cell__sub">Leaders: QRL ({by_name['QRL']['effective_score']}), CKB ({by_name['Nervos CKB']['effective_score']}), Algorand ({by_name['Algorand']['effective_score']})</span>
        </div>
        <div class="stat-cell">
          <span class="stat-cell__label">50 L2 Standalone Avg</span>
          <span class="stat-cell__val">{sm['avg_l2_standalone']}</span>
          <span class="stat-cell__sub">Miden ({miden_snap['standalone_score']}), Starknet ({starknet_snap['standalone_score']}), ZKsync ({by_name['ZKsync Era']['standalone_score']})</span>
        </div>
        <div class="stat-cell">
          <span class="stat-cell__label">50 L2 Effective Avg</span>
          <span class="stat-cell__val">{sm['avg_l2_effective']}</span>
          <span class="stat-cell__sub">Avg L1 inheritance gap: -{sm['avg_l1_gravity_drag']} pts</span>
        </div>
        <div class="stat-cell">
          <span class="stat-cell__label">50 L2 What-If PQ L1</span>
          <span class="stat-cell__val">{sm['avg_l2_what_if_pq_l1']}</span>
          <span class="stat-cell__sub">Immediate settlement lift on PQ L1</span>
        </div>
      </div>
    </section>

    <section class="band" id="leaderboard">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">Interactive Leaderboard</span>
          <h2>All 100 Audited Chains</h2>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
          <div id="score-metric-toggle" class="segmented" role="group" aria-label="Score Metric">
            <button type="button" class="active" data-metric="eff">Effective Score</button>
            <button type="button" data-metric="std">Standalone Score</button>
            <button type="button" data-metric="whatif">What-If PQ L1</button>
          </div>
          <button id="btn-copy-md" class="btn" type="button">Copy Markdown</button>
          <button id="btn-dl-csv" class="btn" type="button">Download CSV</button>
        </div>
      </div>

      <div class="toolbar">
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
            <option value="eff">Sort: Effective</option>
            <option value="std">Sort: Standalone</option>
            <option value="whatif">Sort: What-If PQ L1</option>
            <option value="aa">Sort: AA &amp; User Sigs</option>
            <option value="hash">Sort: Hash Hygiene</option>
          </select>
        </div>
      </div>

      <div id="count-lbl" class="muted" style="margin-bottom:8px"></div>
      <div class="table-wrap"><table>
        <thead><tr>
          <th class="n">#</th>
          <th>Chain &amp; Stack</th>
          <th class="n" id="score-col-hdr">Effective</th>
          <th class="n">Std / PQ L1</th>
          <th>Consensus &amp; Tx Auth</th>
          <th>AA &amp; Proof</th>
          <th>PK &amp; Roadmap</th>
          <th class="n"></th>
        </tr></thead>
        <tbody id="top-tbody"></tbody>
      </table></div>
    </section>

    <section class="band" id="inheritance-scatter">
      <span class="eyebrow">L1 Inheritance Lift &amp; Methodology</span>
      <h2>Standalone Stack Score vs. Current Effective Score</h2>
      <p class="lead">Hover or click any point to inspect its exact Standalone, Effective, and What-If PQ L1 lift. Dashed vertical stems show immediate gains when L2s settle on a hash-based PQ L1.</p>

      <div class="grid-asymmetric" style="margin-top:16px">
        <div class="svg-wrap">{build_gravity_scatter_svg(chains_top100)}</div>
        <div id="gravity-inspector" class="card"></div>
      </div>

      <div style="margin-top:28px">
        <span class="eyebrow">100-Point Deterministic Rubric</span>
        <h3>7 Weighted Scoring Tracks</h3>
        <p class="muted" style="margin-bottom:14px">L1 Inheritance Cap: <code>{E(rd['metadata']['rubric']['l1_dependency_formula'])}</code></p>
        <div class="bar-list">{rubric_bars}</div>
      </div>
    </section>

    <section class="band" id="l2-transition">
      <span class="eyebrow">L2 Architectural Transition Path</span>
      <h2>How Modern L2 Stacks Transition to Post-Quantum Security</h2>
      <p class="lead">Account-abstracted, hash-STARK rollups already hold the strongest protocol foundations among Layer-2s — and clarify the exact engineering milestones separating standalone design from full end-to-end PQ settlement.</p>

      <div class="grid-4" style="margin-top:18px">
        <div class="card card--emerald">
          <span class="eyebrow">01 · Hash-Based Proof Stacks</span>
          <h3>STARK &amp; FRI Without Pairing Wrappers</h3>
          <p class="muted">Polygon Miden (<code>{miden_snap['standalone_score']}</code> standalone / <code>{miden_snap['effective_score']}</code> effective) and Starknet (<code>{starknet_snap['standalone_score']}</code> standalone / <code>{starknet_snap['effective_score']}</code> effective) verify hash-based FRI STARKs directly on EVM via <code>SHARP</code> and <code>Winterfell</code>, avoiding Shor-broken BN254 Groth16 wrappers.</p>
        </div>
        <div class="card card--accent-left">
          <span class="eyebrow">02 · Native AA &amp; Signer Agility</span>
          <h3>Protocol-Level PQ Verification</h3>
          <p class="muted">Native account abstraction lets Starknet and CairoVM appchains like Paradex (<code>{paradex_snap['standalone_score']}</code> standalone / <code>{paradex_snap['effective_score']}</code> effective) support Falcon-512 verification in <code>__validate__</code> without an L2 hard fork once wallets adopt PQ presets.</p>
        </div>
        <div class="card card--amber">
          <span class="eyebrow">03 · Progressive Hash Upgrades</span>
          <h3>v0.14.1/3 BLAKE2s &amp; Trie Migration</h3>
          <p class="muted">Starknet's <code>Stwo</code> Circle STARK prover and v0.14.1/3 BLAKE2s migration accelerate proving while steadily retiring legacy elliptic-curve Pedersen state commitments and EVM onboarding key derivations (e.g., SIWE <code>grindKey</code>).</p>
        </div>
        <div class="card card--emerald">
          <span class="eyebrow">04 · PQ L1 / Vault Settlement</span>
          <h3>Immediate +{starknet_snap['what_if_pq_l1_delta']} Pt Inheritance Lift</h3>
          <p class="muted">Because Ethereum BLS consensus, EIP-4844 KZG blobs, and canonical ECDSA bridges impose a {starknet_snap['l1_dependency_penalty']}-point cap today, settling on a hash-based PQ L1 or Vault immediately unlocks Starknet ({starknet_snap['effective_score']} → {starknet_snap['what_if_pq_l1_score']}), Miden ({miden_snap['effective_score']} → {miden_snap['what_if_pq_l1_score']}), and Paradex ({paradex_snap['effective_score']} → {paradex_snap['what_if_pq_l1_score']}).</p>
        </div>
      </div>
    </section>
    """
    (SITE_ROOT / "readiness.html").write_text(
        shell_html("readiness.html", "readiness", "Top-100 Blockchain PQ Readiness Index", readiness_body, ["data/readiness_data.js"])
    )

    # ---------------- STARK-ZK DATA & PAGE 3 (stark-zk.html) ----------------
    slot_sim = {
        "ethereum": {
            "title": "Ethereum Mainnet (64 Committees · ~819–1,024 Aggs · 4,000 ms Deadline)",
            "deadline_ms": 4000,
            "summary": "Naive per-aggregator STARKs fail both the 4,000 ms verify deadline and gossip bandwidth. Collapsing to 1 proof/committee + 2→1 recursion clears slot limits cleanly.",
            "rows": [
                {
                    "label": "Today BLS12-381 (Ref)",
                    "pq_safe": False,
                    "plot_ms": today_bls["verification_ms"]["all_819_unique_aggs_sequential_ms"],
                    "latency_label": f"{fmt_num(today_bls['verification_ms']['all_819_unique_aggs_sequential_ms'])} ms seq",
                    "wire_bytes": today_bls["wire_bytes_per_slot"]["node_agg_topic_bytes_slot_full_ssz"],
                    "wire_label": f"{today_bls['wire_bytes_per_slot']['node_agg_topic_bytes_slot_full_ssz']/1024:.1f} KB/slot",
                    "status": "PASS",
                },
                {
                    "label": "Raw Falcon-512 (819 aggs)",
                    "pq_safe": True,
                    "plot_ms": falc_var["verification_all_819_aggs_11t_ms"],
                    "latency_label": f"{fmt_num(falc_var['verification_all_819_aggs_11t_ms'])} ms aggs",
                    "wire_bytes": falc_var["node_agg_topic_mb_slot"] * 1024 * 1024,
                    "wire_label": f"{falc_var['node_agg_topic_mb_slot']} MB/slot",
                    "status": "FAIL",
                },
                {
                    "label": "Raw ML-DSA-44 (819 aggs)",
                    "pq_safe": True,
                    "plot_ms": mldsa_var["verification_all_819_aggs_11t_ms"],
                    "latency_label": f"{fmt_num(mldsa_var['verification_all_819_aggs_11t_ms'])} ms aggs",
                    "wire_bytes": mldsa_var["node_agg_topic_mb_slot"] * 1024 * 1024,
                    "wire_label": f"{mldsa_var['node_agg_topic_mb_slot']} MB/slot",
                    "status": "FAIL",
                },
                {
                    "label": "Naive 819-Agg STARKs",
                    "pq_safe": True,
                    "plot_ms": naive_lvm["verification_ms"]["leanvm_819_unique_aggs_sequential_ms"],
                    "latency_label": f"{fmt_num(naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms'])} ms seq",
                    "wire_bytes": naive_lvm["wire_bytes_per_slot"]["leanvm_819_node_mb_slot"] * 1024 * 1024,
                    "wire_label": f"{naive_lvm['wire_bytes_per_slot']['leanvm_819_node_mb_slot']} MB/slot",
                    "status": "FAIL",
                },
                {
                    "label": "leanVM Tree (64→1)",
                    "pq_safe": True,
                    "plot_ms": tree_lvm["total_tree_compute_64_to_1_m3pro_calc_ms"],
                    "latency_label": f"{tree_lvm['total_tree_compute_64_to_1_m3pro_calc_ms']:,.0f} ms / {tree_lvm['verification_root_proof_m3pro_ms']} ms",
                    "wire_bytes": tree_lvm["global_agg_topic_1_root_reach1_mb_slot"] * 1024 * 1024,
                    "wire_label": f"{tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB/slot",
                    "status": "PASS",
                },
                {
                    "label": "Plonky3 + WHIR Tree",
                    "pq_safe": True,
                    "plot_ms": 0.6,
                    "latency_label": f"{tree_p3['verification_root_proof_ms']} ms verify",
                    "wire_bytes": 0.36 * 1024 * 1024,
                    "wire_label": "0.16–0.36 MB",
                    "status": "PASS",
                },
                {
                    "label": "Cairo Stwo Tree",
                    "pq_safe": True,
                    "plot_ms": 20.0,
                    "latency_label": f"{tree_stwo['verification_root_proof_ms']} ms verify",
                    "wire_bytes": 0.63 * 1024 * 1024,
                    "wire_label": "0.16–0.63 MB",
                    "status": "PASS",
                },
                {
                    "label": "Binius64 (16-val XMSS)",
                    "pq_safe": True,
                    "plot_ms": bnb_cmp["binius64_xmss_keccak_16val"]["total_e2e_64vcpu_ms"],
                    "latency_label": f"{bnb_cmp['binius64_xmss_keccak_16val']['verify_64vcpu_ms']} ms MT verify",
                    "wire_bytes": bnb_cmp["binius64_xmss_keccak_16val"]["wire_bytes"],
                    "wire_label": fmt_bytes(bnb_cmp["binius64_xmss_keccak_16val"]["wire_bytes"]) + " proof",
                    "status": "TIGHT",
                },
            ],
        },
        "bnb": {
            "title": "BNB Smart Chain (n=21 Active Validators · 450 ms Fermi Block)",
            "deadline_ms": 450,
            "summary": "For small committees (n < ~300), raw lattice verification beats STARK proving in both latency and compute budget: Falcon-512 takes 0.02% of the 450 ms block.",
            "rows": [
                {
                    "label": "Today BLS12-381 (Ref)",
                    "pq_safe": False,
                    "plot_ms": bnb_cmp["today_bls12_381_min_pk"]["agg_plus_verify_11t_ms"],
                    "latency_label": f"{bnb_cmp['today_bls12_381_min_pk']['agg_plus_verify_11t_ms']:.2f} ms",
                    "wire_bytes": bnb_cmp["today_bls12_381_min_pk"]["wire_bytes"],
                    "wire_label": fmt_bytes(bnb_cmp["today_bls12_381_min_pk"]["wire_bytes"]),
                    "status": "PASS",
                },
                {
                    "label": "Raw Falcon-512",
                    "pq_safe": True,
                    "plot_ms": bnb_cmp["raw_falcon_512"]["verify_11t_ms"],
                    "latency_label": f"{bnb_cmp['raw_falcon_512']['verify_11t_ms']:.3f} ms ({bnb_cmp['raw_falcon_512']['share_of_450ms_block_pct']}%)",
                    "wire_bytes": bnb_cmp["raw_falcon_512"]["wire_bytes_k20_plus_bitmap"],
                    "wire_label": fmt_bytes(bnb_cmp["raw_falcon_512"]["wire_bytes_k20_plus_bitmap"]),
                    "status": "PASS",
                },
                {
                    "label": "Raw ML-DSA-44",
                    "pq_safe": True,
                    "plot_ms": bnb_cmp["raw_ml_dsa_44"]["verify_11t_ms"],
                    "latency_label": f"{bnb_cmp['raw_ml_dsa_44']['verify_11t_ms']:.3f} ms ({bnb_cmp['raw_ml_dsa_44']['share_of_450ms_block_pct']}%)",
                    "wire_bytes": bnb_cmp["raw_ml_dsa_44"]["wire_bytes_k20_plus_bitmap"],
                    "wire_label": fmt_bytes(bnb_cmp["raw_ml_dsa_44"]["wire_bytes_k20_plus_bitmap"]),
                    "status": "PASS",
                },
                {
                    "label": "Lemur Multi-Sig (tau=20)",
                    "pq_safe": True,
                    "plot_ms": bnb_cmp["lemur_lattice_multisig_tau20"]["agg_plus_verify_11t_ms"],
                    "latency_label": f"{bnb_cmp['lemur_lattice_multisig_tau20']['agg_plus_verify_11t_ms']:.1f} ms ({bnb_cmp['lemur_lattice_multisig_tau20']['share_of_450ms_block_pct']}%)",
                    "wire_bytes": bnb_cmp["lemur_lattice_multisig_tau20"]["wire_bytes"],
                    "wire_label": fmt_bytes(bnb_cmp["lemur_lattice_multisig_tau20"]["wire_bytes"]),
                    "status": "TIGHT",
                },
                {
                    "label": "leanVM XMSS STARK",
                    "pq_safe": True,
                    "plot_ms": bnb_cmp["leanvm_xmss_stark_rate2"]["total_e2e_11t_ms"],
                    "latency_label": f"{bnb_cmp['leanvm_xmss_stark_rate2']['total_e2e_11t_ms']:.1f} ms ({bnb_cmp['leanvm_xmss_stark_rate2']['share_of_450ms_block_pct']}%)",
                    "wire_bytes": bnb_cmp["leanvm_xmss_stark_rate2"]["wire_bytes_with_bitmap"],
                    "wire_label": fmt_bytes(bnb_cmp["leanvm_xmss_stark_rate2"]["wire_bytes_with_bitmap"]),
                    "status": "TIGHT",
                },
                {
                    "label": "Plonky3 + WHIR Est.",
                    "pq_safe": True,
                    "plot_ms": 0.6,
                    "latency_label": "0.3–0.6 ms verify (+prove)",
                    "wire_bytes": 116736,
                    "wire_label": "50–114 KiB",
                    "status": "TIGHT",
                },
                {
                    "label": "Binius64 (64-vCPU)",
                    "pq_safe": True,
                    "plot_ms": bnb_cmp["binius64_xmss_keccak_16val"]["total_e2e_64vcpu_ms"],
                    "latency_label": f"{bnb_cmp['binius64_xmss_keccak_16val']['total_e2e_64vcpu_ms']:,.0f} ms ({bnb_cmp['binius64_xmss_keccak_16val']['share_of_450ms_block_pct']}%)",
                    "wire_bytes": bnb_cmp["binius64_xmss_keccak_16val"]["wire_bytes"],
                    "wire_label": fmt_bytes(bnb_cmp["binius64_xmss_keccak_16val"]["wire_bytes"]),
                    "status": "FAIL",
                },
            ],
        },
    }
    stark_zk_bundle = {"archetypes": am["archetypes"], "slot_sim": slot_sim}
    (data_dir / "stark_zk_data.js").write_text("window.PQ_STARK_ZK_DATA = " + json.dumps(stark_zk_bundle, separators=(",", ":")) + ";\n")

    prover_meta = {
        "cairo_stwo_circle_stark_m31": {
            "short": "Cairo Stwo",
            "field": "Circle M31 (2³¹−1)",
            "proof": "50–200 KiB compact",
            "verify": "10–20 ms · 6M–20M+ gas",
            "mobile": "Strong (2.1 GiB RAM, NEON)",
            "role": "Starknet & Cairo Appchains",
        },
        "plonkish_plonky3_fri_whir": {
            "short": "Plonky3 + WHIR",
            "field": "BabyBear / KoalaBear",
            "proof": "50–114 KiB (WHIR)",
            "verify": "0.3–0.6 ms · 3M–5.6M gas",
            "mobile": "Strong for small circuits",
            "role": "Modular zkVMs (Miden / SP1)",
        },
        "leanvm_gf2_128_keccak_gkr_whir": {
            "short": "leanVM",
            "field": "GF(2¹²⁸) + Keccak GKR",
            "proof": "159–249 KiB (M3 Pro)",
            "verify": "6.4–11.3 ms Rust native",
            "mobile": "0.31 GiB (n=21) · 3.8+ GiB (n=1k)",
            "role": "Lean Ethereum L1 Slots",
        },
        "binius64": {
            "short": "Binius64",
            "field": "Binary Tower GF(2ᵏ)",
            "proof": "322.1 KiB (16 XMSS)",
            "verify": "135.3 ms MT (64-vCPU)",
            "mobile": "Low (4–42s 1t server)",
            "role": "Server Keccak zkVMs",
        },
        "classic_plonk_kzg": {
            "short": "Classic PLONK",
            "field": "BN254 / BLS12-381",
            "proof": "0.4–1.5 KB",
            "verify": "5–15 ms · ~300k EVM gas",
            "mobile": "Tiny circuits only",
            "role": "Non-PQ (Shor-broken KZG)",
        },
    }
    prover_cards = []
    for p in sa["prover_systems"]:
        pm = prover_meta[p["id"]]
        pq_badge = '<span class="badge g">PQ Safe</span>' if p["pq_secure"] else '<span class="badge r">Not PQ-Safe</span>'
        border_cls = "card--crimson" if not p["pq_secure"] else "card--accent-left"
        prover_cards.append(f"""
        <div class="card {border_cls}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:8px">
            <h3 style="margin:0">{E(pm['short'])}</h3>
            {pq_badge}
          </div>
          <div style="display:grid;gap:6px;font-size:0.8rem">
            <div><span class="muted">Field:</span><br><b>{E(pm['field'])}</b></div>
            <div><span class="muted">Proof Size:</span><br><b class="num">{E(pm['proof'])}</b></div>
            <div><span class="muted">Verify:</span><br><b>{E(pm['verify'])}</b></div>
            <div><span class="muted">Mobile Fit:</span><br>{E(pm['mobile'])}</div>
            <div style="padding-top:6px;border-top:1px solid var(--border)"><span class="muted">Best Role:</span> <b>{E(pm['role'])}</b></div>
          </div>
        </div>""")

    hash_trs = "".join(
        f'<tr><td><b>{E(h["name"])}</b></td><td>{E(short_words(h["nist_status"].split("(")[0], 5))}</td>'
        f'<td class="n">{E(short_words(h["constraints_per_hash"].split("(")[0], 6))}</td>'
        f'<td>{E(short_words(h["m31_babybear_proving_speed"].split("(")[0], 8))}</td>'
        f'<td class="muted">{E(short_words(h["security_margin_and_attacks"].split("(")[0], 11))}</td></tr>'
        for h in sa["hash_primitive_tradeoffs"]["primitives"]
    )
    arch_btns = "".join(
        f'<button class="tab{" active" if i == 0 else ""}" data-aid="{E(a["id"])}">{E(a["label"])}</button>'
        for i, a in enumerate(am["archetypes"])
    )

    stark_body = f"""
    <section class="band band--first">
      <span class="eyebrow">Module 02 · Committee Topology, Arithmetization &amp; ZK/TEE Hybrids</span>
      <h1>STARK Aggregation, <em class="serif-ital">Slot Budgets</em> &amp; Placement Lab</h1>
      <p class="lead">STARK signature aggregation beats raw PQ signatures only when committees exceed ~300 signers and per-subnet aggregators collapse into a recursive tree. Toggle chains below to see exact latency and wire budgets.</p>
    </section>

    <section class="band">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">Interactive Slot Budget Simulator</span>
          <h2>Ethereum Mainnet vs. BNB Smart Chain</h2>
        </div>
        <div id="sim-chain-btns" class="segmented">
          <button type="button" class="active" data-sim="ethereum">Ethereum Mainnet (64 Committees · 4,000 ms)</button>
          <button type="button" data-sim="bnb">BNB Smart Chain (21 Validators · 450 ms)</button>
        </div>
      </div>
      <div id="sim-body" style="margin-top:12px"></div>
    </section>

    <section class="band">
      <span class="eyebrow">5-Prover Architecture Comparison</span>
      <h2>Cairo Stwo vs. Plonky3+WHIR vs. leanVM vs. Binius64 vs. Classic PLONK</h2>
      <div class="grid-5" style="margin-top:16px">{''.join(prover_cards)}</div>

      <h3 style="margin-top:28px">In-Circuit Hash Tradeoffs: Poseidon2 vs. Blake2s vs. Keccak-256</h3>
      <div class="table-wrap"><table>
        <thead><tr><th>Primitive</th><th>NIST Status</th><th class="n">Constraints / Hash</th><th>Prover Throughput</th><th>Algebraic / Security Notes</th></tr></thead>
        <tbody>{hash_trs}</tbody>
      </table></div>
    </section>

    <section class="band">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">ZK / TEE / Hybrid Placement Explorer</span>
          <h2>Raw PQ vs. Multi-TEE (2-of-3) vs. Recursive STARK vs. Two-Speed Hybrid</h2>
        </div>
        <div id="arch-chain-btns" class="tab-group">{arch_btns}</div>
      </div>
      <div id="arch-chain-detail" style="margin-top:10px"></div>
    </section>
    """
    (SITE_ROOT / "stark-zk.html").write_text(
        shell_html("stark-zk.html", "stark-zk", "STARK & ZK/TEE Placement Lab", stark_body, ["data/stark_zk_data.js"])
    )

    # ---------------- SIGNATURES DATA & PAGE 4 (signatures.html) ----------------
    lem_1000 = next(r for r in lemur["tau_20_11_threads"]["results"] if r["n_signers"] == 1000)
    lvm_1000 = next(r for r in leanvm["xmss_sweep_11t"] if r["n"] == 1000)

    m3_sweeps = []
    for sch in rb["schemes"]:
        sz, po = sch["sizes"], sch["per_op"]
        b1000 = next(x for x in sch["batches"] if x["n"] == 1000)
        m3_sweeps.append({
            "label": sch["name"],
            "pq": "bls" not in sch["name"],
            "verify_us": round(po["verify_1_ns"] / 1000.0, 1),
            "sign_us": round(po["sign_ns"] / 1000.0, 1),
            "batch1000_11t_ms": round(b1000["verify_rayon_ns"] / 1e6, 2),
            "wire_bytes": sz["pk_bytes"] + sz["sig_bytes"],
        })
    m3_sweeps.append({
        "label": "lemur_tau20",
        "pq": True,
        "verify_us": round(lem_1000["preagg_verify_ms"] * 1000.0, 1),
        "sign_us": round(lemur["tau_20_11_threads"]["sign"]["bds08_stateful_ms"] * 1000.0, 1),
        "batch1000_11t_ms": round(lem_1000["batch_verify_ms"], 2),
        "wire_bytes": lem_1000["pk_bytes"] + lem_1000["sig_bytes"],
    })
    m3_sweeps.append({
        "label": "leanvm_xmss_r2",
        "pq": True,
        "verify_us": round(lvm_1000["verifying_ms"] * 1000.0, 1),
        "sign_us": None,
        "batch1000_11t_ms": round(lvm_1000["verifying_ms"], 2),
        "wire_bytes": lvm_1000["proof_size_bytes"],
    })

    sig_bundle = {"schemes": sig_schemes, "m3_sweeps": m3_sweeps}
    (data_dir / "signatures_data.js").write_text("window.PQ_SIGNATURES_DATA = " + json.dumps(sig_bundle, separators=(",", ":")) + ";\n")

    families = sorted(set(s["family"] for s in sig_schemes))
    fam_btns = '<button class="tab active" data-fam="ALL">All 40 Schemes</button>' + "".join(
        f'<button class="tab" data-fam="{E(f)}">{E(short_words(f, 3))}</button>' for f in families
    )

    sigs_body = f"""
    <section class="band band--first">
      <span class="eyebrow">Module 03 · 6-Family Post-Quantum Signature Encyclopedia</span>
      <h1>40 Signature Schemes &amp; <em class="serif-ital">Apple M3 Pro</em> Sweeps</h1>
      <p class="lead">Compares every major hash-based, lattice (FIPS 204/206 + threshold), multivariate MQ, code-based, MPC-in-the-Head, and isogeny signature by wire footprint, latency, statefulness, and deployment blockers.</p>
    </section>

    <section class="band">
      <span class="eyebrow">Interactive Size vs. Verification Landscape</span>
      <h2>Wire Footprint vs. Single Verify Latency (Log-Log)</h2>
      <p class="muted" style="margin-bottom:14px">Hover or click any scheme dot to populate the inspector. Dark-ringed dots indicate empirical Apple M3 Pro measurements.</p>
      <div class="grid-asymmetric">
        <div class="svg-wrap">{build_scatter_svg(sig_schemes)}</div>
        <div id="sig-inspector" class="card"></div>
      </div>
    </section>

    <section class="band">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">Measured Apple M3 Pro Sweeps (11 Cores, release+native)</span>
          <h2>8 Core Schemes + Lemur &amp; leanXMSS</h2>
        </div>
        <div id="m3-metric-btns" class="segmented">
          <button type="button" class="active" data-m3="verify_us">Single Verify (µs)</button>
          <button type="button" data-m3="sign_us">Sign (µs)</button>
          <button type="button" data-m3="batch1000_11t_ms">Batch N=1,000 11t (ms)</button>
          <button type="button" data-m3="wire_bytes">PK + Sig Wire (B)</button>
        </div>
      </div>
      <div id="m3-bars-host" class="bar-list" style="margin-top:16px"></div>
    </section>

    <section class="band">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">Complete 40-Scheme Database</span>
          <h2>Filterable Comparison Table</h2>
        </div>
        <input id="sig-search" class="input" type="search" placeholder="Search scheme, NIST, MAYO, HAWK...">
      </div>
      <div id="fam-btns" class="tab-group" style="margin-bottom:10px">{fam_btns}</div>
      <div id="sig-count" class="muted" style="margin-bottom:8px"></div>
      <div class="table-wrap"><table>
        <thead><tr><th>Scheme</th><th>Family</th><th>NIST</th><th class="n">PK (B)</th><th class="n">Sig (B)</th><th class="n">Total Wire</th><th class="n">Sign</th><th class="n">Verify</th><th>Flags</th></tr></thead>
        <tbody id="sig-tbody"></tbody>
      </table></div>
    </section>
    """
    (SITE_ROOT / "signatures.html").write_text(
        shell_html("signatures.html", "signatures", "40 PQ Signature Schemes", sigs_body, ["data/signatures_data.js"])
    )

    # ---------------- CHAINS IMPACT DATA & PAGE 5 (chains-impact.html) ----------------
    chains_bundle = {"resource_chains": dm["chains"], "network_chains": ni["chains"]}
    (data_dir / "chains_impact_data.js").write_text("window.PQ_CHAINS_DATA = " + json.dumps(chains_bundle, separators=(",", ":")) + ";\n")

    res_btns = "".join(
        f'<button class="tab{" active" if i == 0 else ""}" data-cid="{E(c["chain_id"])}">{E(c["name"].replace(" L1", "").replace(" Smart Chain", "").replace(" (Madara)", ""))}</button>'
        for i, c in enumerate(dm["chains"])
    )
    net_btns = "".join(
        f'<button class="tab{" active" if i == 0 else ""}" data-nid="{E(c["id"])}">{E(c["name"].replace(" (Block Attestations)", ""))} ({c["n"]:,})</button>'
        for i, c in enumerate(ni["chains"])
    )

    chains_body = f"""
    <section class="band band--first">
      <span class="eyebrow">Module 04 · 17 Heterogeneous Chains × 10 Consensus Networks</span>
      <h1>Native Resource <em class="serif-ital">Domino Workbench</em></h1>
      <p class="lead">Switching from 65-byte ECDSA/BLS to kilobyte PQ keys propagates through every layer's native meter: EVM gas, Solana UDP MTUs, TON BoC cells, Cairo steps, Bitcoin weight units, and L1 blob DA.</p>
    </section>

    <section class="band">
      <span class="eyebrow">Interactive 17-Chain Resource Workbench</span>
      <h2>Select a Chain for Native Metering &amp; 4-Axis Impact</h2>
      <div id="res-chain-btns" class="tab-group" style="margin:12px 0 18px">{res_btns}</div>
      <div id="res-chain-detail"></div>
    </section>

    <section class="band">
      <span class="eyebrow">Six-Stage Propagation Cascade</span>
      <h2>From Signer Payload to Archival Disk &amp; Light Clients</h2>
      <div class="svg-wrap" style="margin-top:14px">{build_domino_cascade_svg()}</div>
    </section>

    <section class="band">
      <span class="eyebrow">10-Chain Consensus Bandwidth &amp; Disk Explorer</span>
      <h2>Validator Certificate Sizes &amp; Schedule Fit</h2>
      <div id="net-chain-btns" class="tab-group" style="margin:12px 0 16px">{net_btns}</div>
      <div id="net-chain-detail"></div>
    </section>
    """
    (SITE_ROOT / "chains-impact.html").write_text(
        shell_html("chains-impact.html", "chains-impact", "17-Chain Resource Workbench", chains_body, ["data/chains_impact_data.js"])
    )

    # ---------------- PLAYBOOK DATA & PAGE 6 (playbook.html) ----------------
    playbook_bundle = {
        "roles": [
            {
                "id": "users",
                "title": "Holders, Funds & Institutional Custody",
                "accent": "emerald",
                "summary": "Exposure depends on whether an address reveals its raw public key before spend and whether smart/abstracted accounts exist.",
                "actions": [
                    {"priority": "NOW", "title": "Stop reusing addresses on Hash-Hidden PK chains", "detail": "Bitcoin, Ethereum, Sui, and Starknet shield fresh unspent addresses behind address hashes until first spend. Chains with Exposed PK defaults (Solana, Algorand, NEAR, Stellar) expose Ed25519 keys immediately."},
                    {"priority": "NOW", "title": "Audit L2 custody & bridge assumptions end to end", "detail": f"Across 50 audited L2s, standalone readiness averages {sm['avg_l2_standalone']}/100, while effective readiness averages {sm['avg_l2_effective']}/100 due to Ethereum L1 BLS consensus, EIP-4844 KZG blobs, and ECDSA canonical bridges."},
                    {"priority": "NEXT", "title": "Adopt native AA accounts and monitor PQ opt-in vaults", "detail": f"Live mainnet PQ accounts exist on QRL ({by_name['QRL']['effective_score']}/100), Nervos CKB ({by_name['Nervos CKB']['effective_score']}/100), Algorand ({by_name['Algorand']['effective_score']}/100), NEAR, Stellar, and Bittensor; Starknet and Sui support Falcon/ML-DSA via AA/devnet paths."},
                ],
            },
            {
                "id": "l1",
                "title": "L1 Protocol & Consensus Engineers",
                "accent": "cobalt",
                "summary": "Committee scale dictates the optimal design: raw PQ signatures below N ~ 300, subnet-collapsed STARK trees at N ≥ 1,000.",
                "actions": [
                    {"priority": "NOW", "title": "Raise packet/transaction byte caps & ship PQ precompiles", "detail": "Raw Falcon-512 (1,563 B wire) and ML-DSA-44 (3,732 B wire) exceed Solana's 1,232 B legacy UDP MTU and cost 1.23M–3.8M Solidity gas on Ethereum without Tx v1 (4,096 B) / SIMD-0742 (8,192 B) and EIP-8051/8052 precompiles."},
                    {"priority": "NOW", "title": "Deploy STARK aggregation only above N ~ 300 with tree merging", "detail": f"On Ethereum (64 committees), naive 819-agg leanVM STARKs fail 4,000 ms verification ({naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms']:,.0f} ms) and gossip ({naive_lvm['wire_bytes_per_slot']['leanvm_819_node_mb_slot']} MB/slot). Collapsing to 1/committee + 2→1 merge verifies in {tree_lvm['verification_root_proof_m3pro_ms']} ms with {tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB gossip. On BNB (n=21, 0.45s), raw Falcon-512 takes {bnb_cmp['raw_falcon_512']['share_of_450ms_block_pct']}% of block vs {bnb_cmp['leanvm_xmss_stark_rate2']['share_of_450ms_block_pct']}% leanVM."},
                    {"priority": "ROADMAP", "title": "Migrate L1 consensus & DA away from BLS12-381 / KZG", "detail": "KZG blob commitments and BN254/BLS12-381 pairings are Shor-broken and cap downstream rollups; replace them with hash-based FRI/WHIR over Keccak-256 or BLAKE2s."},
                ],
            },
            {
                "id": "l2",
                "title": "L2 & Rollup Engineering Teams",
                "accent": "emerald",
                "summary": "Hash-based STARK provers lead L2 readiness, but end-to-end PQ guarantees require retiring pairing wrappers, EC tries, and ECDSA bridges.",
                "actions": [
                    {"priority": "NOW", "title": "Replace BN254 Groth16/Plonk L1 verifier wrappers", "detail": "12 audited ZK rollups wrap STARK/VM proofs in BN254 Groth16/Plonk L1 verifiers that remain Shor-broken. Follow Starknet's SHARP FRI-on-L1 or Polygon Miden's Winterfell model."},
                    {"priority": "NOW", "title": "Complete EC-trie migrations and use state diffs for DA", "detail": f"Incompressible PQ signatures inflate Arbitrum/OP/Base L1 blob DA 10.2×–120.9×. Rollups with state diffs avoid per-sig DA blowup while retiring legacy Pedersen EC tries and EVM onboarding key derivations."},
                    {"priority": "NEXT", "title": "Prepare dual settlement or PQ L1 / Vault migration paths", "detail": f"Settling on a hash-based PQ L1 lifts average L2 effective readiness immediately from {sm['avg_l2_effective']} to {sm['avg_l2_what_if_pq_l1']}/100 (Starknet {starknet_snap['effective_score']}→{starknet_snap['what_if_pq_l1_score']}, Miden {miden_snap['effective_score']}→{miden_snap['what_if_pq_l1_score']}, Paradex {paradex_snap['effective_score']}→{paradex_snap['what_if_pq_l1_score']})."},
                ],
            },
            {
                "id": "wallets",
                "title": "Wallet, Hardware Signer & SDK Maintainers",
                "accent": "amber",
                "summary": "User adoption depends on making PQ smart-account signers default presets and respecting strict hardware backup and RAM constraints.",
                "actions": [
                    {"priority": "NOW", "title": "Promote Falcon-512 / ML-DSA AA presets to first-class defaults", "detail": "Even where native AA already supports Falcon-512 verification (e.g. Starknet OpenZeppelin templates and starknet.js Falcon512Signer), consumer wallets still default to classical ECDSA."},
                    {"priority": "NOW", "title": "Exclude withdrawn or parameter-flawed schemes from SDKs", "detail": "Do not ship HAWK (withdrawn July 2026) or Chipmunk CCS'23 parameter sets; standardize on NIST FIPS 204/205/206 or audited XMSS profiles."},
                    {"priority": "ROADMAP", "title": "Engineer fail-safe state UX for XMSS and mobile Circle STARKs", "detail": "Stateful hash signatures (leanXMSS / LMS) require monotonic counter invariants to avoid one-time key reuse; Stwo M31 runs inside ~2.1 GiB RAM for client-side proving."},
                ],
            },
        ]
    }
    (data_dir / "playbook_data.js").write_text("window.PQ_PLAYBOOK_DATA = " + json.dumps(playbook_bundle, separators=(",", ":")) + ";\n")

    raw_links = "".join(
        f'<div class="card" style="padding:12px 14px;display:flex;justify-content:space-between;align-items:center">'
        f'<a href="data/raw/{fn}" download class="mono" style="font-size:0.82rem;font-weight:600">{fn}</a>'
        f'<span class="muted num">{fmt_bytes((raw_dir/fn).stat().st_size)}</span>'
        f'</div>'
        for fn in sorted(p.name for p in raw_dir.glob("*.json"))
    )

    playbook_body = f"""
    <section class="band band--first">
      <span class="eyebrow">Module 05 · Role-Based Action Plan &amp; Open Data</span>
      <h1>What People &amp; Teams <em class="serif-ital">Can Do Now</em></h1>
      <p class="lead">Prioritized transition checklists grounded directly in our Apple M3 Pro Rust benchmarks and 100-chain protocol audits, plus downloadable raw research JSON artifacts.</p>
    </section>

    <section class="band">
      <div class="toolbar" style="margin-top:0">
        <div>
          <span class="eyebrow">Interactive Role Playbook</span>
          <h2>Select Your Engineering or Custody Role</h2>
        </div>
        <div id="role-btns" class="tab-group">
          <button class="tab active" data-rid="users">Holders &amp; Funds</button>
          <button class="tab" data-rid="l1">L1 Protocol Engineers</button>
          <button class="tab" data-rid="l2">L2 / Rollup Teams</button>
          <button class="tab" data-rid="wallets">Wallet &amp; SDK Maintainers</button>
        </div>
      </div>
      <div id="role-detail" style="margin-top:16px"></div>
    </section>

    <section class="band" id="open-data">
      <span class="eyebrow">Experimental Provenance &amp; Open Data</span>
      <h2>Hardware Baseline &amp; Raw JSON Datasets</h2>
      <div class="callout-line" style="margin-bottom:18px"><b>Hardware Baseline:</b> {E(am['hardware_baseline'])} running uncontended compiled Rust binaries (<code>blst 0.3.17</code>, <code>fips204</code>, <code>fn-dsa</code>, <code>fips205</code>, <code>lemur-rs</code>, <code>leanVM</code>) paired with NIST FIPS 204/205/206 &amp; Top-100 protocol audits.</div>
      <div class="grid-3">{raw_links}</div>
    </section>
    """
    (SITE_ROOT / "playbook.html").write_text(
        shell_html("playbook.html", "playbook", "Action Playbook & Open Data", playbook_body, ["data/playbook_data.js"])
    )

    readme = """# PQ-Ready Research Observatory

Static research observatory presenting verified Post-Quantum Cryptography (PQ) benchmarks on Apple M3 Pro, STARK vs. ZK/TEE consensus aggregation studies, 40 PQ signature schemes across 6 mathematical families, 17-chain native resource domino models, and a deterministic Top-100 blockchain PQ Readiness Index.

## Pages
- `index.html` — Masthead, Readiness Spectrum Dial, 4-Pillar Synthesis & Top-10 Preview
- `readiness.html` — Top-100 PQ Readiness Leaderboard, Inheritance Scatter & L2 Transition Path
- `stark-zk.html` — ETH vs BNB Slot Budget Simulator, 5-Prover Comparison & ZK/TEE Placement Lab
- `signatures.html` — 40-Scheme Log-Log Explorer, M3 Pro Sweeps & Filterable Database
- `chains-impact.html` — 17-Chain Resource Workbench, 6-Stage Domino Cascade & 10-Chain Network Impact
- `playbook.html` — 4-Role Action Playbook & Downloadable Raw JSON Artifacts (`data/raw/`)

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
    print("Built Swiss Cryptographic Editorial PQ-Ready static website in:", SITE_ROOT)


if __name__ == "__main__":
    main()
