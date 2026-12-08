#!/usr/bin/env python3
"""Build the PQ-Ready Research Observatory static website.

Faithful, zero-framework HTML5 + CSS3 + vanilla JS implementation of the archival
observatory design backed strictly by empirical M3 Pro Rust benchmarks and protocol
audits in /Users/mohit/Desktop/personal_projects/ntu-research/pq-bls-benchmark/results/.

Preserves all 11 data/raw/*.json artifacts intact.
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path
from typing import Any

SITE_ROOT = Path("/Users/mohit/Desktop/personal_projects/ntu-research/pq-ready")
RES_ROOT = Path("/Users/mohit/Desktop/personal_projects/ntu-research/pq-bls-benchmark/results")
E = html.escape

NAV = [
    ("overview", "Overview", "index.html", "00"),
    ("starks", "STARKs & ZK/TEE", "stark-zk.html", "01"),
    ("signatures", "PQ Signatures", "signatures.html", "02"),
    ("impact", "Chain Impact", "chains-impact.html", "03"),
    ("readiness", "Top-100 Readiness", "readiness.html", "04"),
    ("playbook", "What To Do", "playbook.html", "05"),
]

RAW_FILES = [
    "architecture_models.json",
    "leanvm_bench.json",
    "lemur_bench.json",
    "native_chain_resources.json",
    "network_implications.json",
    "pq_signature_encyclopedia.json",
    "raw_pq_bench.json",
    "resource_domino_model.json",
    "stark_aggregation_deep_dive.json",
    "starknet_paradex_audit.json",
    "top100_pq_readiness.json",
]

RUBRIC = [
    {
        "key": "user_sigs_aa",
        "label": "User Sigs & Account Abstraction",
        "short": "User sigs & AA",
        "max": 25,
        "color": "#141413",
        "rule": "25 if default PQ user sigs (QRL); else capped at 22: AA base (native=8, EIP-7702/4337=5, fixed-UTXO=1, other script=2, none=0) + shipped PQ user-sig bonus (live mainnet +11 / Stellar +9 / live testnet +6 / draft spec +2) + in-place rotation (+2/+1).",
    },
    {
        "key": "key_exposure",
        "label": "Key Exposure & Mempool Window",
        "short": "PK & mempool",
        "max": 12,
        "color": "#2A2925",
        "rule": "12 if PQ-safe address keys; 8 hash-hidden + fast finality (<=15s); 7 Cardano (~20s); 4 slower/mixed (Zcash, Stacks, Babylon); 2 Bitcoin (Taproot P2TR raw PKs + legacy P2PK + ~10-min mempool window); 1 if raw PK always exposed.",
    },
    {
        "key": "consensus_sigs",
        "label": "Consensus & Finality Security",
        "short": "Consensus sigs",
        "max": 15,
        "color": "#45433D",
        "rule": "15 if PQ consensus + PQ default user sigs (QRL); 9 if hash-based PoW (headers resist Shor, but txs inside blocks stay forgeable); 8 live mainnet PQ State Proofs (Algorand); 6 live multi-client PQ consensus devnet/testnet; 3 formal consensus spec; 0 otherwise.",
    },
    {
        "key": "state_hash_hygiene",
        "label": "State, Trie & DA Hash Hygiene",
        "short": "Hash hygiene",
        "max": 10,
        "color": "#615E55",
        "rule": "10 baseline for pure symmetric hash trees (SHA-256/Keccak-256/BLAKE2b/3); -6 if Shor-vulnerable EC/Pedersen/Sinsemilla hash; -3 if Ethereum L1 EIP-4844 KZG blob DA; -1 if Poseidon algebraic hash in persistent tries.",
    },
    {
        "key": "proof_system",
        "label": "Proof System & Aggregation Readiness",
        "short": "Proof system",
        "max": 8,
        "color": "#7D7A70",
        "rule": "8 pure hash STARK (FRI/WHIR); 2 programmable VM without pairing trap or optimistic fault proofs; 1 non-programmable UTXO (no verifier layer) or IPA/Bulletproofs; 0 pairing SNARK (BN254/Groth16/Plonk/KZG: Shor-broken + EF Dec 6 classical downgrade).",
    },
    {
        "key": "wire_headroom",
        "label": "Wire & Block-Space Headroom",
        "short": "Wire headroom",
        "max": 8,
        "color": "#969388",
        "rule": "8 high headroom (Starknet, Paradex, Miden, CKB, Sui, Aptos, NEAR); 7 Ethereum L2s; 6 standard L1s; 4 moderate packet/cell limits (Solana MTU, TON BoC, Algorand, QRL); 2 fixed PoW/storage; 1 Bitcoin 4M WU bottleneck & Bitcoin L2s.",
    },
    {
        "key": "sdk_governance",
        "label": "Upgrade Governance, Wallets & SDKs",
        "short": "SDK & governance",
        "max": 10,
        "color": "#B3B0A4",
        "rule": "10 if high readiness + live mainnet PQ; 8 if high readiness or agile multi-client devnet ecosystem; 5 if medium or active L1/L2 tooling; 2 if low or ossified.",
    },
    {
        "key": "pq_execution",
        "label": "Verified PQ Execution & Deployment",
        "short": "PQ execution",
        "max": 12,
        "color": "#D1CEC3",
        "rule": "12 if live mainnet PQ default (QRL); 10 if live mainnet opt-in PQ accounts/proofs; 7 if live running PQ devnets/testnets; 4 if formal spec/BIP/roadmap only; 1 if research only; 0 if none.",
    },
]

FEATURED_SIG_IDS = {
    "bls12_381_classical_ref",
    "fn_dsa_512",
    "fn_dsa_1024",
    "ml_dsa_44",
    "ml_dsa_65",
    "hawk_512",
    "lemur",
    "slh_dsa_sha2_128s",
    "slh_dsa_sha2_128f",
    "lean_sphincs",
    "lean_xmss_keccak",
    "mayo_1",
    "faest_128f",
    "sqisign2d_west_l1",
}

SCATTER_LABEL_NAMES = {
    "BLS12-381",
    "FN-DSA-512",
    "ML-DSA-44",
    "SLH-DSA-128s",
    "SLH-DSA-128f",
    "SQIsign",
    "Lemur",
    "leanXMSS-Keccak",
    "MAYO-1",
    "LESS",
    "Falcon-512 + LaBRADOR",
}


def load_json(name: str) -> Any:
    raw_copy = SITE_ROOT / "data" / "raw" / name
    if raw_copy.exists():
        return json.loads(raw_copy.read_text())
    return json.loads((RES_ROOT / name).read_text())


def fmt_bytes(b: float | int | None) -> str:
    if b is None:
        return "—"
    v = float(b)
    if v < 1024:
        return f"{v:,.0f} B"
    if v < 1024 * 1024:
        return f"{v / 1024:,.1f} KB"
    return f"{v / (1024 * 1024):,.2f} MB"


def fmt_sig_bytes(b: float | int) -> str:
    v = float(b)
    if v >= 1000:
        return f"{v / 1000:.1f} KB" if v >= 10000 else f"{v / 1000:.2f} KB"
    return f"{int(round(v))} B"


def fmt_ms_short(m: float | None) -> str:
    if m is None:
        return "—"
    v = float(m)
    if v < 1:
        return f"{round(v * 1000)} µs"
    if v >= 100:
        return f"{round(v):,} ms"
    return f"{v:.2f} ms"


def log_pct(v: float, lo: float, hi: float, floor: float = 2.0) -> str:
    val = max(float(v), lo)
    pct = (math.log10(val) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * 100.0
    return f"{max(floor, min(100.0, pct)):.2f}%"


def map_sig_family(raw_family: str) -> str:
    if raw_family.startswith("Lattice"):
        return "Lattice"
    if raw_family.startswith("Hash-Based"):
        return "Hash-based"
    if raw_family.startswith("Multivariate"):
        return "Multivariate"
    if raw_family.startswith("Code-Based"):
        return "Code / MPCitH / Isogeny"
    return "Classical"


def short_sig_name(name: str) -> str:
    aliases = {
        "SLH-DSA-SHA2-128s": ("SLH-DSA-128s", "SHA2 · stateless"),
        "SLH-DSA-SHA2-128f": ("SLH-DSA-128f", "SHA2 · stateless"),
        "SLH-DSA-SHA2-192s": ("SLH-DSA-192s", "SHA2 · stateless"),
        "SLH-DSA-SHA2-256s": ("SLH-DSA-256s", "SHA2 · stateless"),
        "SPHINCS+C (128s)": ("SPHINCS+C", "128s · compressed"),
        "XMSS (XMSS-SHA2_10_256)": ("XMSS", "SHA2_10_256 · stateful"),
        "XMSS^MT (XMSSMT-SHA2_20/2_256)": ("XMSS^MT", "SHA2_20/2_256 · stateful"),
        "LMS / HSS (LMS_SHA256_M32_H10 + LMOTS_W4)": ("LMS / HSS", "SHA256_M32_H10 · stateful"),
        "leanXMSS-Poseidon2 (leanSig)": ("leanXMSS-Poseidon2", "leanSig · stateful"),
        "leanXMSS-Keccak (leanVM baseline)": ("leanXMSS-Keccak", "stateful · leanVM baseline"),
        "ML-DSA-44 (Dilithium2)": ("ML-DSA-44", "Dilithium2"),
        "ML-DSA-65 (Dilithium3)": ("ML-DSA-65", "Dilithium3"),
        "ML-DSA-87 (Dilithium5)": ("ML-DSA-87", "Dilithium5"),
        "FN-DSA-512 (Falcon-512)": ("FN-DSA-512", "Falcon-512"),
        "FN-DSA-1024 (Falcon-1024)": ("FN-DSA-1024", "Falcon-1024"),
        "HAWK-512": ("HAWK-512", "withdrawn July 2026"),
        "HAWK-1024": ("HAWK-1024", "withdrawn July 2026"),
        "Raccoon (Raccoon-128)": ("Raccoon-128", "masking-friendly"),
        "Lemur (d256_k4, tau=20)": ("Lemur", "d256_k4, τ=20 · multi-sig"),
        "Chipmunk (CCS 2023)": ("Chipmunk", "CCS 2023 · superseded"),
        "Squirrel (CCS 2022)": ("Squirrel", "CCS 2022 · multi-sig"),
        "TRaccoon (Threshold Raccoon)": ("TRaccoon", "threshold Raccoon"),
        "UOV (OV-Ip-pkc)": ("UOV", "OV-Ip-pkc"),
        "SNOVA (SNOVA-24-5-4)": ("SNOVA", "SNOVA-24-5-4"),
        "QR-UOV (qruov1q127L3v156m54)": ("QR-UOV", "qruov1q127L3v156m54"),
        "CROSS (RSDP-128-small)": ("CROSS", "RSDP-128-small"),
        "LESS (LESS-252-45)": ("LESS", "LESS-252-45"),
        "SDitH (SDitH3-L1-gf2-short)": ("SDitH", "SDitH3-L1-gf2-short"),
        "MQOM (MQOM2-L1-gf2-short)": ("MQOM", "MQOM2-L1-gf2-short"),
        "SQIsign / SQIsign2D-West (Level 1)": ("SQIsign", "SQIsign2D-West L1"),
        "SLH-DSA-SHAKE-128-24 (SP 800-230)": ("SLH-DSA-128-24", "SP 800-230 · 2^24 sig cap"),
        "SPHINCS+C (128f)": ("SPHINCS+C-128f", "Fast compressed · WOTS+C/FORS+C"),
        "SPHINCS-α (SHAKE-128s)": ("SPHINCS-α-128s", "CS-WOTS+ rank encoding"),
        "CAPSS (F64 Anemoi)": ("CAPSS-Anemoi", "SmallWood PSS · ePrint 2025/061"),
        "MAYO-2": ("MAYO-2", "Compact 239 B sig · Level 1"),
        "BLS12-381 (Classical Reference, min_pk)": ("BLS12-381", "min_pk · classical reference"),
    }
    if name in aliases:
        return aliases[name]
    return (name, "")


def short_status_badge(s: dict[str, Any]) -> str:
    st = str(s.get("nist_status", ""))
    if not s.get("pq_secure", True):
        return "Shor-broken"
    if "Withdrawn" in st:
        return "Withdrawn"
    if "Eliminated" in st:
        return "Eliminated"
    if "FIPS 204" in st:
        return "FIPS 204"
    if "FIPS 205" in st:
        return "FIPS 205"
    if "FIPS 206" in st:
        return "FIPS 206"
    if "SP 800-208" in st:
        return "SP 800-208"
    if "SP 800-230" in st:
        return "SP 800-230"
    if "Round 3" in st:
        return "NIST R3"
    if "Round 2" in st:
        return "NIST R2"
    return "Research"


def info_btn(topic: str, label: str = "Explain term") -> str:
    return (
        f'<button type="button" class="info-btn" data-info="{E(topic)}" '
        f'aria-label="{E(label)}: {E(topic)}">i</button>'
    )


def sec_tab(num: str, text: str, extra_html: str = "") -> str:
    return (
        f'<span class="section-kicker-v2">'
        f'<span class="sec-tab">{E(num)}</span>'
        f'<span>{E(text)}</span>'
        f'{extra_html}</span>'
    )


def build_ticker() -> str:
    items = [
        ("!", "BN254 · broken classically (EF, Dec 6)", "alert"),
        ("✕", "ECDSA", "bad"),
        ("✕", "Ed25519", "bad"),
        ("✕", "BLS12-381", "bad"),
        ("✕", "KZG", "bad"),
        ("✕", "Pedersen", "bad"),
        ("✓", "SHA-256", "ok"),
        ("✓", "Keccak-256", "ok"),
        ("✓", "BLAKE2s", "ok"),
        ("✓", "FRI / WHIR", "ok"),
        ("✓", "SLH-DSA", "ok"),
        ("✓", "XMSS", "ok"),
        ("?", "ML-DSA", "warn"),
        ("?", "FN-DSA", "warn"),
        ("?", "Poseidon", "warn"),
    ]
    run_parts = ['<span class="tk-hd">VS. SHOR’S ALGORITHM →</span>']
    for glyph, text, kind in items:
        if kind == "alert":
            run_parts.append(
                f'<span class="tk-item"><span class="tk-mark tk-mark--alert">{E(glyph)}</span>'
                f'<span class="tk-alert-txt">{E(text)}</span></span>'
            )
        else:
            run_parts.append(
                f'<span class="tk-item"><span class="tk-mark tk-mark--{kind}">{E(glyph)}</span>'
                f'<span>{E(text)}</span></span>'
            )
    run_html = "".join(run_parts)
    return f"""<div class="ticker-wrap" aria-label="Post-quantum cryptographic status ticker">
  <div class="ticker-track">
    <div class="ticker-run">{run_html}</div>
    <div class="ticker-run" aria-hidden="true">{run_html}</div>
  </div>
</div>"""


def build_header(active_key: str) -> str:
    active_label = next((lbl for k, lbl, _, _ in NAV if k == active_key), "Overview")
    desktop_links = "\n        ".join(
        f'<a class="nav-link{" is-active" if k == active_key else ""}" href="{href}">{E(lbl)}</a>'
        for k, lbl, href, _ in NAV
    )
    drawer_links = "\n        ".join(
        f'<a class="mob-nav-row{" is-active" if k == active_key else ""}" href="{href}">'
        f'<span>{E(lbl)}</span><span class="mob-idx">{idx}</span></a>'
        for k, lbl, href, idx in NAV
    )
    return f"""<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="index.html">
      <span class="brand-pq">PQ</span>
      <span class="brand-ready">READY</span>
    </a>
    <nav class="nav-wide" aria-label="Primary navigation">
      {desktop_links}
    </nav>
    <div class="header-meta-wide">
      <span class="date-pill"><span class="orange-sq"></span>DEC 2026</span>
      <button type="button" class="toolkit-trigger" data-open-toolkit aria-label="Open Help Kit Drawer">? Toolkit</button>
    </div>
    <div class="header-narrow">
      <span class="active-mob-label">{E(active_label)}</span>
      <button type="button" class="toolkit-trigger toolkit-trigger--sm" data-open-toolkit aria-label="Open Help Kit Drawer">?</button>
      <button type="button" id="mob-menu-btn" class="mob-menu-btn" aria-expanded="false" aria-controls="mob-drawer" aria-label="Toggle navigation menu">≡</button>
    </div>
  </div>
  <nav id="mob-drawer" class="mob-drawer" hidden aria-label="Mobile navigation">
    {drawer_links}
  </nav>
  {build_ticker()}
</header>"""


def build_footer(extra: str = "") -> str:
    note = (
        "PQ-Ready Research Observatory · Empirical benchmarks on Apple M3 Pro (11 cores / 18 GiB) "
        "+ verified NIST FIPS 204/205/206 &amp; Top-100 protocol audits"
    )
    right = extra or "Stateless archival build"
    return f"""<footer class="site-footer">
  <div class="footer-inner">
    <span>{note}</span>
    <span>{right}</span>
  </div>
</footer>"""


def build_toolkit_shell() -> str:
    raw_links = "".join(
        f'<a class="tk-raw-link" href="data/raw/{E(fn)}" download>'
        f'<span>{E(fn)}</span><span class="tk-raw-size">{E(fmt_bytes((SITE_ROOT / "data" / "raw" / fn).stat().st_size))} ↓</span></a>'
        for fn in RAW_FILES
        if (SITE_ROOT / "data" / "raw" / fn).exists()
    )
    nav_links = "".join(
        f'<a class="tk-jump-link" href="{href}"><span>{E(lbl)}</span><span class="mono muted">{idx}</span></a>'
        for _, lbl, href, idx in NAV
    )
    return f"""<div id="toolkit-backdrop" class="tk-backdrop" hidden></div>
<aside id="toolkit-drawer" class="tk-drawer" hidden role="dialog" aria-modal="true" aria-labelledby="tk-title">
  <div class="tk-head">
    <div>
      <div class="mono-kicker">USER HELP KIT</div>
      <h2 id="tk-title" class="tk-title">Field Guide &amp; Visual Key</h2>
    </div>
    <button type="button" id="tk-close" class="tk-close" aria-label="Close Toolkit">×</button>
  </div>
  <div class="tk-pref-bar">
    <div class="tk-pref-meta">
      <span class="mono-kicker">CANVAS LAYER</span>
      <span class="tk-pref-sub">Lattice · Interference · Avalanche</span>
    </div>
    <button type="button" id="tk-backdrop-toggle" class="tk-toggle-btn" aria-pressed="true">Math Backdrop: ON</button>
  </div>
  <div class="tk-tabs" role="tablist">
    <button type="button" class="tk-tab is-active" data-tk-tab="visuals" role="tab" aria-selected="true">Visual Key</button>
    <button type="button" class="tk-tab" data-tk-tab="glossary" role="tab" aria-selected="false">Glossary (18)</button>
    <button type="button" class="tk-tab" data-tk-tab="jump" role="tab" aria-selected="false">Jump &amp; Raw</button>
  </div>
  <div class="tk-body">
    <section class="tk-pane is-active" data-tk-pane="visuals">
      <p class="tk-intro">Every bar, tick, and badge follows one visual grammar across all six modules.</p>
      <div class="tk-key-list">
        <div class="tk-key-item">
          <div class="tk-swatch-bar"><span class="sw-eff"></span></div>
          <div>
            <strong>■ Solid Ink Bar — Effective Score</strong>
            <p>Actual post-quantum score today after parent L1 penalties (consensus BLS, KZG blobs, ECDSA bridges).</p>
          </div>
        </div>
        <div class="tk-key-item">
          <div class="tk-swatch-bar"><span class="sw-eff-half"></span><span class="sw-drag"></span></div>
          <div>
            <strong>▨ Orange Hatched Stripe — L1 Gravity Drag</strong>
            <p>Points lost by an L2 due to parent L1 cryptography. For sovereign L1s, drag is zero.</p>
          </div>
        </div>
        <div class="tk-key-item">
          <div class="tk-swatch-bar"><span class="sw-eff-half"></span><span class="sw-tick"></span></div>
          <div>
            <strong>┃ Emerald 2px Tick — What-If PQ L1</strong>
            <p>Projected L2 score if settled on a hash-based PQ L1 (e.g., Vault or Lean Ethereum).</p>
          </div>
        </div>
        <div class="tk-key-item">
          <div class="tk-squares"><span class="sq-blk"></span><span class="sq-org"></span><span class="sq-org"></span></div>
          <div>
            <strong>■ = 64 Bytes — Wire Footprint Unit</strong>
            <p>Each square in Fig. 0 represents 64 B of PK + signature payload; 65 B ECDSA = 2 squares vs. 124 for SLH-DSA.</p>
          </div>
        </div>
        <div class="tk-key-item">
          <div class="tk-swatch-bar"><span class="sw-mtu"></span><span class="sw-mtu-line"></span></div>
          <div>
            <strong>┃ 1,232 B — Solana Legacy UDP MTU</strong>
            <p>Green bars fit inside 1,232 B UDP packets; orange bars exceed it and require Tx v1 (4,096 B) or SIMD-0742.</p>
          </div>
        </div>
        <div class="tk-key-item">
          <div class="tk-badges-row"><span class="mono-tag-dk">M3 PRO</span><span class="mono-tag-lt">LIT</span></div>
          <div>
            <strong>M3 PRO vs. LIT Provenance</strong>
            <p><code>M3 PRO</code> = measured directly on uncontended Apple M3 Pro (11 cores, 18 GiB). <code>LIT</code> = peer-reviewed NIST / IACR baseline.</p>
          </div>
        </div>
      </div>
    </section>

    <section class="tk-pane" data-tk-pane="glossary" hidden>
      <input id="tk-glossary-search" class="arch-input tk-search" type="search" placeholder="Filter 16 terms (Shor, XMSS, MTU, FRI…)">
      <div id="tk-glossary-list" class="tk-glossary-list"></div>
    </section>

    <section class="tk-pane" data-tk-pane="jump" hidden>
      <div class="mono-kicker" style="margin-bottom:8px">MODULES (00–05)</div>
      <div class="tk-jump-list">{nav_links}</div>
      <div class="mono-kicker" style="margin:20px 0 8px">RAW JSON ARTIFACTS (11)</div>
      <div class="tk-raw-list">{raw_links}</div>
    </section>
  </div>
</aside>
<div id="info-popover" class="info-popover" hidden role="dialog" aria-live="polite">
  <div class="ip-head">
    <span id="ip-title" class="ip-title"></span>
    <button type="button" id="ip-close" class="ip-close" aria-label="Close explanation">×</button>
  </div>
  <p id="ip-body" class="ip-body"></p>
  <div id="ip-why" class="ip-why"></div>
</div>"""


def shell_html(
    active_key: str,
    title: str,
    body_html: str,
    data_scripts: list[str],
    backdrop_mode: str = "lattice-static",
    footer_extra: str = "",
) -> str:
    scripts = "\n  ".join(f'<script src="{E(s)}"></script>' for s in data_scripts)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{E(title)} — PQ-Ready Research Observatory</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Geist:wght@300..700&family=Geist+Mono:wght@400..600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/styles.css">
</head>
<body data-page="{E(active_key)}" data-backdrop="{E(backdrop_mode)}">
  <canvas id="pq-backdrop" aria-hidden="true"></canvas>
  <div class="page-shell">
    {build_header(active_key)}
    <main class="main-wrap">
      {body_html}
    </main>
    {build_footer(footer_extra)}
  </div>
  {build_toolkit_shell()}
  {scripts}
  <script src="assets/app.js"></script>
</body>
</html>
"""


def render_score_method_html(
    show_rules_open: bool = False,
    suffix: str = "",
    starknet_snap: dict[str, Any] | None = None,
) -> str:
    st_std = int(starknet_snap["standalone_score"]) if starknet_snap else 58
    st_eff = int(starknet_snap["effective_score"]) if starknet_snap else 42
    st_wif = int(starknet_snap["what_if_pq_l1_score"]) if starknet_snap else st_std
    st_drag = st_std - st_eff
    st_sub = starknet_snap.get("subscores", {}) if starknet_snap else {}
    sub_expr = "+".join(str(st_sub.get(r["key"], 0)) for r in RUBRIC) if st_sub else "16+8+0+3+8+8+8+7"
    segs = "".join(
        f'<div class="rubric-seg" style="width:{r["max"]}%;background:{r["color"]}" title="{E(r["label"])}: {r["max"]} pts"></div>'
        for r in RUBRIC
    )
    rows = []
    for r in RUBRIC:
        rows.append(
            f"""<div class="rubric-row">
              <div class="rubric-row-head">
                <span class="rubric-swatch" style="background:{r['color']}"></span>
                <span class="rubric-name">{E(r['label'])}</span>
                <span class="rubric-pts">{r['max']}</span>
              </div>
              <p class="rubric-rule" data-rule-text>{E(r['rule'])}</p>
            </div>"""
        )
    cls_open = " is-rules-open" if show_rules_open else ""
    btn_txt = "Hide scoring rules" if show_rules_open else "Show exact scoring rules"
    return f"""<div class="score-method{cls_open}" id="score-method{E(suffix)}">
  <div class="sm-cards">
    <div class="sm-card">
      <span class="mono-kicker">A · STANDALONE</span>
      <div class="sm-bar"><div class="sm-bar-fill" style="width:{st_std}%"></div></div>
      <p>The chain's <strong>own stack</strong>, scored on 8 dimensions out of 100 (capped at 38/100 if users lack both PQ sigs and programmable AA). For an L2 this excludes parent L1 consensus, blobs, and bridges.</p>
    </div>
    <div class="sm-card">
      <span class="mono-kicker">B · EFFECTIVE (TODAY)</span>
      <div class="sm-bar sm-bar--split">
        <div class="sm-bar-fill" style="width:{st_eff}%"></div>
        <div class="sm-bar-hatch" style="width:{st_drag}%"></div>
      </div>
      <p>Standalone <strong>minus an L1 dependency penalty</strong> for what the L2 inherits: Shor-broken parent consensus, KZG blob DA, ECDSA bridges. Capped at parent L1 effective + 5. For sovereign L1s, Effective = Standalone.</p>
    </div>
    <div class="sm-card">
      <span class="mono-kicker">C · WHAT-IF PQ L1 {info_btn('What-If PQ L1')}</span>
      <div class="sm-bar sm-bar--rel">
        <div class="sm-bar-fill" style="width:{st_wif}%"></div>
        <div class="sm-bar-tick" style="left:{st_wif}%"></div>
      </div>
      <p>The score if the parent L1 were <strong>fully post-quantum</strong> (a Vault / Lean-PQ L1): L1 inheritance drag drops to zero so What-If = Standalone across all 50 L2s.</p>
    </div>
  </div>

  <div class="sm-grid">
    <div class="sm-rubric">
      <div class="sm-rubric-head">
        <span>THE 100-POINT RUBRIC (v2.0)</span>
        <button type="button" class="sm-rules-toggle" data-toggle-rules>{btn_txt}</button>
        <span>MAX PTS</span>
      </div>
      <div class="rubric-stack">{segs}</div>
      <div class="rubric-list">{''.join(rows)}</div>
    </div>

    <div class="sm-worked">
      <span class="mono-kicker">WORKED EXAMPLE · STARKNET</span>
      <div class="dark-card">
        <div class="dark-kv"><span>Standalone ({sub_expr})</span><span>{st_std}</span></div>
        <div class="dark-kv is-orange"><span>− Ethereum BLS consensus</span><span>−7</span></div>
        <div class="dark-kv is-orange"><span>− EIP-4844 KZG blob DA</span><span>−6</span></div>
        <div class="dark-kv is-orange"><span>− L1 bridge / escape hatch ECDSA</span><span>−3</span></div>
        <div class="dark-kv dark-kv--total"><span>Effective today</span><span>{st_eff}</span></div>
        <div class="dark-kv is-emerald"><span>What-if PQ L1 (penalty → 0)</span><span>{st_wif}</span></div>
      </div>
      <code class="formula-code">effective = max(0, min(standalone − l1_penalty, round(parent_l1_effective + 5)))</code>
      <div class="sandstone-note">
        <span class="sand-kicker">ANTI-GAMING · WEAKEST-LINK &amp; POW CAP</span>
        <p>Proof-of-Work headers resist Shor, so PoW consensus scores 9/15 max—not 20/20—because blocks still confirm forgeable ECDSA/Schnorr spends. Chains without PQ user sigs or programmable AA are capped at 38/100, and What-If PQ L1 cleanly equals Standalone for all 50 L2s.</p>
      </div>
      <div class="dark-issue-note">
        <span class="dark-issue-kicker">⚠ BN254 SCORED 0/8 · CLASSICAL + QUANTUM RISK</span>
        <p>Pairing SNARKs (BN254 Groth16, Plonk, and KZG wrappers) now score 0/8 directly inside proof_system, reflecting both Shor's algorithm and the Ethereum Foundation's Dec 6, 2026 classical security downgrade.</p>
      </div>
    </div>
  </div>
</div>"""


def render_chain_table_shell(limit: int = 12, show_export: bool = False) -> str:
    export_html = (
        """<div class="export-actions">
        <button type="button" id="ct-copy-md" class="arch-btn">Copy Markdown</button>
        <button type="button" id="ct-dl-csv" class="arch-btn">Download CSV</button>
      </div>"""
        if show_export
        else ""
    )
    return f"""<div class="chain-table-wrap" id="chain-table" data-limit="{limit}">
  <div class="ct-toolbar">
    <div class="ct-controls-left">
      <input id="ct-search" class="arch-input" type="search" placeholder="Search chain…">
      <div class="seg-group" id="ct-layer-chips">
        <button type="button" class="seg-btn is-active" data-layer="all">All</button>
        <button type="button" class="seg-btn" data-layer="L1">L1s</button>
        <button type="button" class="seg-btn" data-layer="L2">L2s</button>
        <button type="button" class="seg-btn" data-layer="risk">⚠ Pairing</button>
      </div>
    </div>
    <div class="ct-controls-right">
      <span class="mono-kicker">SORT</span>
      <div class="seg-group" id="ct-sort-chips">
        <button type="button" class="seg-btn is-active" data-sort="E">Effective</button>
        <button type="button" class="seg-btn" data-sort="S">Standalone</button>
        <button type="button" class="seg-btn" data-sort="W">What-if</button>
      </div>
      {export_html}
    </div>
  </div>
  <div class="ct-head">
    <span>#</span>
    <span>Chain</span>
    <span>Effective ▮ · L1 drag ▨ · What-if ┃ {info_btn('L2 Gravity Drag')}</span>
    <span class="r">Effective</span>
    <span class="r">Standalone</span>
    <span class="r">What-if</span>
    <span class="r">Drag</span>
    <span></span>
  </div>
  <div id="ct-rows" class="ct-rows"></div>
  <div class="ct-footer">
    <span id="ct-count" class="mono muted"></span>
    <button type="button" id="ct-toggle-all" class="arch-btn" hidden></button>
  </div>
</div>"""


def render_sig_table_shell(featured: bool = False, show_search: bool = False) -> str:
    search_html = (
        '<input id="st-search" class="arch-input" type="search" placeholder="Search scheme, FIPS, MAYO, HAWK…">'
        if show_search
        else ""
    )
    return f"""<div class="sig-table-wrap" id="sig-table" data-featured="{'1' if featured else '0'}">
  <div class="st-toolbar">
    <div class="chip-row" id="st-fam-chips"></div>
    {search_html}
  </div>
  <div class="st-head">
    <span>Scheme</span>
    <span>Family</span>
    <span>Status</span>
    <span>PK + Sig (log, 100 B–100 KB) {info_btn('Solana 1,232 B MTU')}</span>
    <span>Verify, 1 op (log)</span>
    <span class="r">Source {info_btn('M3 Pro Provenance')}</span>
  </div>
  <div id="st-rows" class="st-rows"></div>
  <div class="st-footnote">┃ 1,232 B = Solana legacy UDP packet limit · orange = over the limit · <span class="sig-q-badge sig-q-badge--inline">?</span> lattice under scrutiny · hover for verdict, click for rationale</div>
</div>"""


def write_styles_css() -> None:
    css = r"""/* PQ-Ready Research Observatory — Archival Monograph System (Zero Theme Flash) */
:root {
  --bg: #F1EFE8;
  --surface: #FBFAF6;
  --track: #E8E5DB;
  --bar-bg: #E3E0D6;
  --hairline: #E1DDD2;
  --grid: #CFCBBF;
  --rule-dashed: #9C998E;

  --ink: #141413;
  --ink-soft: #3A3934;
  --muted: #55534C;
  --faint: #8A877E;

  --orange: #FF5A1F;
  --orange-dark: #C2410C;
  --orange-light: #FF8A5C;
  --orange-wash: #FFE3D6;
  --emerald: #1E7A4F;
  --emerald-light: #6FCF97;
  --sand: #F6E7C8;
  --amber: #E9C46A;
  --shaky: #F29E4C;
  --amber-bar: #C99A1A;
  --amber-text: #8A5A00;
  --purple: #6B5BD6;

  --font-sans: 'Geist', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

*, *::before, *::after {
  box-sizing: border-box;
  border-radius: 0;
}

html {
  background: var(--bg);
  color: var(--ink);
  scroll-behavior: smooth;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  -webkit-font-smoothing: antialiased;
  overflow-x: clip;
}

a {
  color: var(--ink);
  text-decoration-color: var(--orange);
  text-underline-offset: 3px;
}
a:hover { color: var(--orange-dark); }

input::placeholder { color: var(--faint); }
button { font-family: inherit; }

.mono { font-family: var(--font-mono); }
.muted { color: var(--muted); }
.r { text-align: right; }

#pq-backdrop {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  display: block;
}
#pq-backdrop[hidden] { display: none; }

.page-shell {
  position: relative;
  z-index: 1;
  min-height: 100vh;
  overflow-x: clip;
}

/* Sticky Blurred Header + 32px Marquee Ticker (SiteHeader.dc.html v2) */
.site-header {
  position: sticky;
  top: 0;
  z-index: 40;
  background: rgba(241, 239, 232, 0.94);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--grid);
}

.header-inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 clamp(16px, 4vw, 40px);
  height: 56px;
  display: flex;
  align-items: center;
  gap: 24px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  flex: none;
  color: var(--ink);
}
.brand:hover { color: var(--ink); }

.brand-pq {
  font: 600 12px var(--font-mono);
  background: var(--ink);
  color: var(--bg);
  padding: 4px 6px;
  letter-spacing: 0.02em;
}
.brand-ready {
  font: 600 13px var(--font-mono);
  letter-spacing: 0.08em;
}

.nav-wide {
  display: flex;
  flex: 1;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: none;
}
.nav-wide::-webkit-scrollbar { display: none; }

.nav-link {
  font: 500 13px var(--font-sans);
  padding: 6px 10px;
  text-decoration: none;
  white-space: nowrap;
  color: var(--muted);
  background: transparent;
}
.nav-link:hover { color: var(--ink); }
.nav-link.is-active {
  background: var(--ink);
  color: var(--bg);
}

.header-meta-wide {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: none;
}
.date-pill {
  font: 500 11px var(--font-mono);
  color: var(--muted);
  display: flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
}
.orange-sq {
  width: 7px;
  height: 7px;
  background: var(--orange);
  display: inline-block;
}

.toolkit-trigger {
  font: 500 11px var(--font-mono);
  border: 1px solid var(--ink);
  background: var(--surface);
  color: var(--ink);
  padding: 5px 10px;
  cursor: pointer;
  white-space: nowrap;
}
.toolkit-trigger:hover {
  background: var(--ink);
  color: var(--bg);
}
.toolkit-trigger--sm {
  height: 44px;
  min-width: 40px;
  padding: 0 10px;
  font-size: 14px;
}

.header-narrow {
  display: none;
  flex: 1;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
}
.active-mob-label {
  font: 500 12px var(--font-mono);
  color: var(--muted);
}
.mob-menu-btn {
  width: 44px;
  height: 44px;
  border: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  font: 500 18px var(--font-mono);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}
.mob-menu-btn.is-open {
  background: var(--ink);
  color: var(--bg);
}

.mob-drawer {
  border-top: 1px solid var(--grid);
  background: var(--bg);
  display: flex;
  flex-direction: column;
  padding: 8px clamp(16px, 4vw, 40px) 16px;
}
.mob-drawer[hidden] { display: none; }
.mob-nav-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 52px;
  border-bottom: 1px solid var(--hairline);
  text-decoration: none;
  font: 500 18px var(--font-sans);
  color: var(--ink);
}
.mob-idx {
  font: 500 11px var(--font-mono);
  color: var(--faint);
}
.mob-nav-row.is-active .mob-idx { color: var(--orange-dark); }

/* 32px Crypto-Status Marquee Ticker */
.ticker-wrap {
  background: var(--ink);
  color: var(--bg);
  overflow: hidden;
  height: 32px;
  width: 100%;
  max-width: 100%;
  display: flex;
  align-items: center;
  font: 500 12px var(--font-mono);
  letter-spacing: 0.03em;
  white-space: nowrap;
}
.ticker-track {
  display: flex;
  width: max-content;
  animation: tickerScroll 45s linear infinite;
  will-change: transform;
}
.ticker-wrap:hover .ticker-track {
  animation-play-state: paused;
}
.ticker-run {
  display: flex;
  align-items: center;
}
.tk-hd {
  padding-right: 28px;
  color: #B9B6AC;
}
.tk-item {
  display: inline-flex;
  gap: 8px;
  align-items: center;
  padding-right: 28px;
}
.tk-mark { font-weight: 600; }
.tk-mark--alert {
  background: var(--orange);
  color: var(--ink);
  font-weight: 700;
  padding: 0 6px;
}
.tk-alert-txt { color: var(--orange-light); }
.tk-mark--bad { color: var(--orange); }
.tk-mark--ok { color: var(--emerald-light); }
.tk-mark--warn { color: var(--amber); }

@keyframes tickerScroll {
  from { transform: translateX(0); }
  to { transform: translateX(-50%); }
}

@media (max-width: 860px) {
  .nav-wide, .header-meta-wide { display: none; }
  .header-narrow { display: flex; }
}

/* Layout & Typography */
.main-wrap {
  position: relative;
  z-index: 1;
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 clamp(16px, 4vw, 40px);
}

.mono-kicker {
  font: 500 11px var(--font-mono);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
}

.section-kicker {
  font: 500 12px var(--font-mono);
  letter-spacing: 0.06em;
  color: var(--muted);
  text-transform: uppercase;
}

.section-kicker-v2 {
  display: inline-flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
  font: 600 12px var(--font-mono);
  letter-spacing: 0.06em;
  color: var(--ink);
  text-transform: uppercase;
}
.sec-tab {
  background: var(--ink);
  color: var(--bg);
  padding: 4px 7px;
  font-weight: 600;
}

.band {
  padding: 64px 0 24px;
  border-top: 1px solid var(--grid);
  scroll-margin-top: 96px;
}
.band--flush-top {
  border-top: 0;
  padding-top: 24px;
}
.band--last { padding-bottom: 72px; }

.band-head {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
  gap: 20px 48px;
  align-items: end;
  margin-bottom: 28px;
}
.band-head-title {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.band-head h2 {
  margin: 0;
  font: 500 clamp(26px, 3.2vw, 42px)/1.05 var(--font-sans);
  letter-spacing: -0.03em;
  text-wrap: balance;
}
.band-head p {
  margin: 0;
  font: 400 15px/1.55 var(--font-sans);
  color: var(--ink-soft);
  max-width: 62ch;
}

.page-hero {
  padding: clamp(40px, 7vw, 80px) 0 40px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-width: 940px;
}
.page-hero h1 {
  margin: 0;
  font: 500 clamp(40px, 6.5vw, 88px)/0.95 var(--font-sans);
  letter-spacing: -0.045em;
  text-wrap: balance;
}
.page-hero p {
  margin: 0;
  font: 400 18px/1.5 var(--font-sans);
  color: var(--ink-soft);
  max-width: 58ch;
  text-wrap: pretty;
}

.section-foot-link {
  display: flex;
  justify-content: flex-end;
  padding: 14px 0 4px;
  font: 400 12px var(--font-mono);
}

/* Tilted Highlight Words in Page Heroes */
.hero-hl {
  display: inline-block;
  background: var(--orange);
  color: var(--ink);
  padding: 0 0.12em;
  transform: rotate(-2.5deg);
  box-shadow: 6px 6px 0 var(--ink);
  transition: transform 0.25s cubic-bezier(0.3, 1.6, 0.5, 1), box-shadow 0.25s ease;
  vertical-align: baseline;
}
.hero-hl--sm {
  transform: rotate(-2deg);
  box-shadow: 5px 5px 0 var(--ink);
}
.hero-hl--qday {
  border: 0;
  font: inherit;
  line-height: inherit;
  letter-spacing: inherit;
  cursor: help;
}
.hero-hl:hover,
.hero-hl:focus-visible {
  transform: rotate(2deg) scale(1.04);
  box-shadow: 10px 10px 0 var(--ink);
  outline: none;
}

/* Home Hero */
.home-hero {
  padding: clamp(48px, 8vw, 96px) 0 56px;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 460px), 1fr));
  gap: clamp(32px, 5vw, 72px);
  align-items: end;
}
.home-hero-copy {
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.hero-tag-row {
  font: 500 12px var(--font-mono);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--muted);
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}
.ink-pill {
  background: var(--ink);
  color: var(--bg);
  padding: 3px 7px;
  font-weight: 600;
}
.orange-pill {
  background: var(--orange);
  color: var(--ink);
  padding: 3px 7px;
  font-weight: 600;
}
.home-hero h1 {
  margin: 0;
  font: 500 clamp(48px, 8vw, 112px)/0.92 var(--font-sans);
  letter-spacing: -0.05em;
  text-wrap: balance;
}
.home-hero p {
  margin: 0;
  max-width: 48ch;
  font: 400 18px/1.5 var(--font-sans);
  color: var(--ink-soft);
  text-wrap: pretty;
}
.cta-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.btn-solid {
  font: 500 14px var(--font-sans);
  background: var(--ink);
  color: var(--bg);
  padding: 12px 18px;
  text-decoration: none;
  border: 1px solid var(--ink);
}
.btn-solid:hover {
  background: var(--orange);
  border-color: var(--orange);
  color: var(--ink);
}
.btn-outline {
  font: 500 14px var(--font-sans);
  border: 1px solid var(--ink);
  color: var(--ink);
  padding: 11px 18px;
  text-decoration: none;
  background: transparent;
}
.btn-outline:hover {
  background: var(--surface);
  color: var(--orange-dark);
}

/* Fig. 0 Interactive Footprint Matrix (v2 Lab Spec-Sheet) */
.fig0-card {
  position: relative;
  margin: 0;
  background: var(--surface);
  border: 1px solid var(--ink);
  box-shadow: 8px 8px 0 var(--ink);
  padding: 22px 22px 18px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.fig0-stamp {
  position: absolute;
  right: -14px;
  top: -16px;
  transform: rotate(6deg);
  transition: transform 0.25s cubic-bezier(0.3, 1.6, 0.5, 1);
  cursor: default;
  font: 600 12px var(--font-mono);
  letter-spacing: 0.06em;
  color: var(--orange-dark);
  border: 2px solid var(--orange-dark);
  background: var(--surface);
  padding: 6px 10px;
  z-index: 2;
}
.fig0-stamp:hover {
  transform: rotate(-3deg) scale(1.08);
}
@media (max-width: 520px) {
  .fig0-stamp { right: 6px; top: -15px; }
}
.fig0-cap {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font: 500 11px var(--font-mono);
  color: var(--muted);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.fig0-row {
  display: grid;
  grid-template-columns: minmax(100px, 124px) minmax(0, 1fr);
  gap: 12px;
  align-items: start;
  border-top: 1px dashed var(--grid);
  padding: 11px 6px 4px;
  cursor: pointer;
  transition: background 0.15s ease;
}
.fig0-row:hover, .fig0-row.is-selected {
  background: var(--bg);
}
.fig0-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.fig0-name { font: 600 12px var(--font-mono); }
.fig0-bytes { font: 400 11px var(--font-mono); color: var(--muted); }
.fig0-note {
  font: 500 10px var(--font-mono);
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.fig0-cells {
  display: flex;
  flex-wrap: wrap;
  gap: 2px;
  max-width: 322px;
}
.fig0-sq {
  width: 8px;
  height: 8px;
  display: block;
}
.fig0-foot {
  font: 400 11.5px/1.5 var(--font-mono);
  color: var(--muted);
  border-top: 1px solid var(--grid);
  padding-top: 10px;
  display: flex;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

/* 4-Column Hairline Strip */
.headline-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr));
  border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--grid);
  margin-bottom: 24px;
}
.hl-cell {
  padding: 22px 20px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  border-right: 1px solid var(--grid);
}
.hl-cell:last-child { border-right: 0; }
.hl-val {
  font: 500 38px/1.05 var(--font-sans);
  letter-spacing: -0.03em;
}
.hl-arrow { color: var(--orange-dark); }
.hl-sub-unit { font-size: 17px; color: var(--muted); }
.hl-desc {
  font: 400 13px/1.45 var(--font-sans);
  color: var(--ink-soft);
}
@media (max-width: 860px) {
  .hl-cell { border-right: 0; border-bottom: 1px solid var(--grid); }
  .hl-cell:last-child { border-bottom: 0; }
}

/* Threat Board · Dec 2026 */
.threat-board {
  padding: 48px 0 24px;
}
.tb-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 22px;
}
.tb-header-left {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.tb-kicker {
  font: 600 12px var(--font-mono);
  color: var(--ink);
  letter-spacing: 0.06em;
  display: flex;
  gap: 10px;
  align-items: center;
}
.pulse-sq {
  width: 10px;
  height: 10px;
  background: var(--orange);
  display: inline-block;
  animation: pulseSq 900ms ease-in-out infinite alternate;
}
@keyframes pulseSq {
  from { opacity: 1; transform: scale(1); }
  to { opacity: 0.25; transform: scale(0.6); }
}
.tb-header h2 {
  margin: 0;
  font: 500 clamp(28px, 3.4vw, 44px)/1.05 var(--font-sans);
  letter-spacing: -0.03em;
}
.tb-lede {
  margin: 0;
  font: 400 15px/1.5 var(--font-sans);
  color: var(--ink-soft);
  max-width: 44ch;
}
.tb-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 290px), 1fr));
  gap: 20px;
}
.tb-card {
  background: var(--surface);
  border: 1px solid var(--ink);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.tb-card:hover {
  transform: translate(-3px, -3px);
  box-shadow: 6px 6px 0 var(--ink);
}
.tb-card-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}
.tb-title {
  font: 600 20px var(--font-mono);
  letter-spacing: -0.01em;
}
.tb-stamp {
  font: 700 11px var(--font-mono);
  letter-spacing: 0.05em;
  padding: 4px 8px;
  transform: rotate(3deg);
  color: var(--ink);
  white-space: nowrap;
}
.tb-stamp--cooked { background: var(--orange); }
.tb-stamp--shaky { background: var(--shaky); }
.tb-stamp--watch { background: var(--amber); }
.tb-meter {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 3px;
}
.tb-meter-step {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.tb-meter-bar {
  height: 6px;
  background: var(--bar-bg);
}
.tb-meter-lbl {
  font: 500 9.5px var(--font-mono);
  color: var(--muted);
}
.tb-meter-lbl.is-active {
  color: var(--ink);
  font-weight: 600;
}
.tb-lead {
  margin: 0;
  font: 500 15px/1.4 var(--font-sans);
  text-wrap: pretty;
}
.tb-body {
  margin: 0;
  font: 400 13.5px/1.5 var(--font-sans);
  color: var(--ink-soft);
  text-wrap: pretty;
}
.tb-foot {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-top: 1px dashed var(--grid);
  padding-top: 12px;
}
.tb-do {
  font: 400 13px/1.45 var(--font-sans);
}
.tb-do-tag {
  font: 600 11px var(--font-mono);
  color: var(--emerald);
}
.tb-source {
  font: 400 11.5px var(--font-mono);
  color: var(--muted);
}
.tb-safe-strip {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: var(--ink);
  color: var(--bg);
  font: 500 13px var(--font-mono);
  flex-wrap: wrap;
}
.tb-safe-ok { color: var(--emerald-light); }
.tb-safe-sub { color: #B9B6AC; margin-left: auto; }

/* 4-Tile Summary Grid */
.summary-tiles {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr));
  gap: 1px;
  background: var(--grid);
  border: 1px solid var(--grid);
  margin-bottom: 28px;
}
.summary-tiles--shadow {
  background: var(--ink);
  border: 1px solid var(--ink);
  box-shadow: 8px 8px 0 var(--ink);
}
.sum-tile {
  background: var(--surface);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.sum-val {
  font: 500 30px/1 var(--font-sans);
  letter-spacing: -0.02em;
}
.sum-val--orange { color: var(--orange-dark); }
.sum-val-max { font-size: 14px; color: var(--muted); }
.sum-bar-track {
  height: 4px;
  background: var(--bar-bg);
  display: flex;
}
.sum-bar-black { height: 4px; background: var(--ink); }
.sum-bar-hatch {
  height: 4px;
  background: repeating-linear-gradient(135deg, var(--orange) 0 3px, transparent 3px 5px);
}
.sum-note { font: 400 12px/1.45 var(--font-sans); color: var(--ink-soft); }

/* Details & ScoreMethod */
.arch-details {
  margin: 0 0 28px;
  border: 1px solid var(--ink);
  background: var(--bg);
}
.arch-details summary {
  cursor: pointer;
  list-style: none;
  padding: 16px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  font: 500 15px var(--font-sans);
}
.arch-details summary::-webkit-details-marker { display: none; }
.arch-details-body { padding: 4px 18px 22px; }

.score-method { display: flex; flex-direction: column; gap: 28px; }
.sm-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr));
  gap: 1px;
  background: var(--grid);
  border: 1px solid var(--grid);
}
.sm-card {
  background: var(--surface);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.sm-card p {
  margin: 0;
  font: 400 14px/1.5 var(--font-sans);
  color: var(--ink-soft);
}
.sm-card strong { font-weight: 600; color: var(--ink); }
.sm-bar {
  height: 10px;
  background: var(--track);
  display: flex;
  position: relative;
}
.sm-bar-fill { height: 10px; background: var(--ink); }
.sm-bar-hatch {
  height: 10px;
  background: repeating-linear-gradient(135deg, var(--orange) 0 3px, transparent 3px 6px);
}
.sm-bar-tick {
  position: absolute;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: var(--emerald);
}

.sm-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 360px), 1fr));
  gap: 24px 48px;
}
.sm-rubric { display: flex; flex-direction: column; gap: 14px; }
.sm-rubric-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  font: 500 11px var(--font-mono);
  color: var(--muted);
  letter-spacing: 0.05em;
}
.sm-rules-toggle {
  font: 500 11px var(--font-mono);
  border: 1px solid var(--grid);
  background: var(--surface);
  color: var(--ink);
  padding: 4px 8px;
  cursor: pointer;
}
.sm-rules-toggle:hover { border-color: var(--ink); }
.rubric-stack { display: flex; height: 18px; }
.rubric-seg { height: 18px; border-right: 2px solid var(--bg); }
.rubric-seg:last-child { border-right: 0; }
.rubric-row {
  padding: 9px 0;
  border-bottom: 1px solid var(--hairline);
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.rubric-row:last-child { border-bottom: 0; }
.rubric-row-head {
  display: grid;
  grid-template-columns: 10px 1fr auto;
  gap: 10px;
  align-items: center;
}
.rubric-swatch { width: 10px; height: 10px; display: block; }
.rubric-name { font: 400 14px var(--font-sans); }
.rubric-pts { font: 500 13px var(--font-mono); }
.rubric-rule {
  display: none;
  margin: 0 0 0 20px;
  font: 400 12px/1.5 var(--font-mono);
  color: var(--muted);
}
.score-method.is-rules-open .rubric-rule { display: block; }

.sm-worked { display: flex; flex-direction: column; gap: 16px; }
.dark-card {
  background: var(--ink);
  color: var(--bg);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  font: 400 13px/1.6 var(--font-mono);
}
.dark-kv {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
.dark-kv.is-orange { color: var(--orange-light); }
.dark-kv.is-emerald { color: var(--emerald-light); }
.dark-kv--total {
  border-top: 1px solid var(--ink-soft);
  padding-top: 10px;
  font-weight: 600;
}
.formula-code {
  font: 400 12px/1.6 var(--font-mono);
  background: var(--track);
  padding: 12px 14px;
  overflow-wrap: anywhere;
  color: var(--ink);
  display: block;
}
.sandstone-note {
  background: var(--sand);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.sand-kicker {
  font: 600 11px var(--font-mono);
  letter-spacing: 0.05em;
  color: var(--ink);
}
.sandstone-note p {
  margin: 0;
  font: 400 13.5px/1.5 var(--font-sans);
  color: var(--ink);
}
.dark-issue-note {
  background: var(--ink);
  color: var(--bg);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.dark-issue-kicker {
  font: 600 11px var(--font-mono);
  letter-spacing: 0.05em;
  color: var(--orange-light);
}
.dark-issue-note p {
  margin: 0;
  font: 400 13.5px/1.5 var(--font-sans);
  color: var(--bg);
}

/* Controls & Buttons */
.arch-input {
  font: 400 14px var(--font-mono);
  background: var(--surface);
  border: 1px solid var(--grid);
  padding: 9px 12px;
  flex: 1 1 180px;
  max-width: 280px;
  min-width: 0;
  outline: none;
  color: var(--ink);
}
.arch-input:focus { border-color: var(--ink); }

.seg-group {
  display: inline-flex;
  border: 1px solid var(--grid);
}
.seg-btn {
  font: 500 12px var(--font-mono);
  border: 0;
  padding: 9px 12px;
  cursor: pointer;
  background: var(--surface);
  color: var(--ink-soft);
}
.seg-btn:hover { color: var(--ink); }
.seg-btn.is-active {
  background: var(--ink);
  color: var(--bg);
}

.chip-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.chip-btn {
  font: 500 12px var(--font-mono);
  border: 1px solid var(--grid);
  padding: 9px 11px;
  cursor: pointer;
  background: var(--surface);
  color: var(--ink-soft);
}
.chip-btn:hover { border-color: var(--ink); color: var(--ink); }
.chip-btn.is-active {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--bg);
}

.arch-btn {
  font: 500 12px var(--font-mono);
  background: transparent;
  border: 1px solid var(--ink);
  padding: 9px 14px;
  cursor: pointer;
  color: var(--ink);
}
.arch-btn:hover {
  background: var(--ink);
  color: var(--bg);
}

/* ChainTable (ChainTable.dc.html) */
.chain-table-wrap { display: flex; flex-direction: column; }
.ct-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-top: 1px solid var(--ink);
}
.ct-controls-left, .ct-controls-right {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
}
.export-actions { display: flex; gap: 6px; flex-wrap: wrap; }

.ct-head {
  display: grid;
  grid-template-columns: 40px minmax(150px, 1.1fr) minmax(160px, 2.2fr) 64px 64px 64px 56px 24px;
  gap: 14px;
  padding: 10px 0;
  border-bottom: 1px solid var(--grid);
  border-top: 1px solid var(--grid);
  font: 500 10.5px var(--font-mono);
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  align-items: center;
}

.ct-row { border-bottom: 1px solid var(--hairline); }
.ct-row-main {
  display: grid;
  grid-template-columns: 40px minmax(150px, 1.1fr) minmax(160px, 2.2fr) 64px 64px 64px 56px 24px;
  gap: 14px;
  padding: 12px 0;
  align-items: center;
  cursor: pointer;
}
.ct-row-main:hover, .ct-row.is-open .ct-row-main { background: var(--surface); }
.ct-rank { font: 400 12px var(--font-mono); color: var(--muted); }
.ct-name-col { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.ct-name {
  font: 500 14px var(--font-sans);
  display: flex;
  gap: 7px;
  align-items: center;
  flex-wrap: wrap;
}
.ct-pairing-flag {
  font: 600 9.5px var(--font-mono);
  letter-spacing: 0.04em;
  color: var(--orange-dark);
  border: 1px solid var(--orange-dark);
  background: var(--surface);
  padding: 1px 5px;
  white-space: nowrap;
  text-transform: uppercase;
}
.ct-cat { font: 400 11px var(--font-mono); color: var(--muted); }
.ct-bn254-alert {
  font: 400 12.5px/1.5 var(--font-sans);
  color: var(--bg);
  background: var(--ink);
  padding: 10px 12px;
  display: flex;
  gap: 10px;
}
.ct-bn254-alert-mark {
  color: var(--orange-light);
  font-weight: 600;
  flex: none;
}

/* Right-Push Animated Bar */
.ct-bar-track {
  position: relative;
  height: 14px;
  background: var(--track);
}
.ct-bar-eff {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 0%;
  background: var(--ink);
  transition: width 1.2s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.ct-bar-drag {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 0%;
  width: 0%;
  background: repeating-linear-gradient(135deg, var(--orange) 0 3px, transparent 3px 6px);
  transition: left 1.2s cubic-bezier(0.2, 0.7, 0.2, 1), width 1.2s cubic-bezier(0.2, 0.7, 0.2, 1) 0.25s;
}
.ct-bar-tick {
  position: absolute;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: var(--emerald);
  opacity: 0;
  transition: opacity 0.4s ease 1s;
}
.ct-row.is-visible .ct-bar-eff { width: var(--eff-w); }
.ct-row.is-visible .ct-bar-drag { left: var(--eff-w); width: var(--drag-w); }
.ct-row.is-visible .ct-bar-tick { opacity: var(--tick-op, 1); }

.ct-eff-num { text-align: right; font: 600 15px var(--font-mono); }
.ct-eff-num.is-good { color: var(--emerald); }
.ct-eff-num.is-mid { color: var(--ink); }
.ct-eff-num.is-low { color: var(--orange-dark); }
.ct-num-sub { text-align: right; font: 400 13px var(--font-mono); color: var(--ink-soft); }
.ct-num-sub.is-warn { color: var(--amber-text); }
.ct-drag-num { text-align: right; font: 500 12px var(--font-mono); color: var(--faint); }
.ct-drag-num.has-drag { color: var(--orange-dark); }
.ct-chev { text-align: right; font: 500 14px var(--font-mono); color: var(--muted); }

/* Mobile Card View (<= 700px) */
.ct-row-mobile { display: none; }
@media (max-width: 700px) {
  .ct-head, .ct-row-main { display: none; }
  .ct-row-mobile {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 14px 0;
    cursor: pointer;
  }
  .ct-mob-top {
    display: grid;
    grid-template-columns: 28px minmax(0, 1fr) auto 20px;
    gap: 10px;
    align-items: baseline;
  }
  .ct-mob-top .ct-name { font-size: 16px; }
  .ct-mob-top .ct-eff-num { font-size: 22px; }
  .ct-row-mobile .ct-bar-track { height: 12px; }
  .ct-mob-meta {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
    font: 400 11.5px var(--font-mono);
    color: var(--muted);
  }
  .ct-mob-meta b { color: var(--ink); font-weight: 600; }
}

.ct-drawer {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr));
  gap: 20px 40px;
  padding: 18px clamp(8px, 3vw, 54px) 26px;
  background: var(--surface);
  border-top: 1px dashed var(--grid);
}
.ct-drawer[hidden] { display: none; }
.ct-sub-col, .ct-detail-col { display: flex; flex-direction: column; gap: 12px; }
.ct-sub-head {
  display: flex;
  justify-content: space-between;
  font: 500 11px var(--font-mono);
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.ct-sub-stack { display: flex; height: 14px; background: var(--track); }
.ct-sub-seg { height: 14px; border-right: 1px solid var(--surface); }
.ct-dim-row {
  display: grid;
  grid-template-columns: 10px minmax(0, 1fr) 46px;
  gap: 10px;
  align-items: center;
}
.ct-dim-bar-track { height: 4px; background: var(--track); }
.ct-dim-bar-fill { height: 4px; }
.ct-math { font: 500 13px/1.5 var(--font-mono); }
.ct-bullet {
  display: flex;
  gap: 8px;
  font: 400 13px/1.45 var(--font-sans);
  color: var(--ink-soft);
}
.ct-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 16px 0;
  font: 400 12px var(--font-mono);
  color: var(--muted);
}

/* SigTable (SigTable.dc.html) */
.sig-table-wrap { display: flex; flex-direction: column; }
.st-toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.st-head {
  display: grid;
  grid-template-columns: minmax(140px, 1.2fr) 110px 100px minmax(150px, 2fr) minmax(120px, 1.4fr) 56px;
  gap: 14px;
  padding: 10px 0;
  border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--grid);
  font: 500 10.5px var(--font-mono);
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  align-items: center;
}
.st-row { border-bottom: 1px solid var(--hairline); }
.st-row-main {
  display: grid;
  grid-template-columns: minmax(140px, 1.2fr) 110px 100px minmax(150px, 2fr) minmax(120px, 1.4fr) 56px;
  gap: 14px;
  padding: 12px 0;
  align-items: center;
  cursor: pointer;
}
.st-row-main:hover, .st-row.is-open .st-row-main { background: var(--surface); }
.st-row.is-bad-scheme .st-row-main:hover {
  background: repeating-linear-gradient(135deg, rgba(255, 90, 31, 0.10) 0 6px, transparent 6px 12px);
}
.st-row.is-bad-scheme .st-row-main:hover .st-name,
.st-row.is-open.is-bad-scheme .st-mob-top .st-name {
  text-decoration: line-through;
  text-decoration-color: var(--orange);
  text-decoration-thickness: 2px;
}
.st-name { font: 600 13px var(--font-mono); }
.st-alias { font: 400 11px var(--font-sans); color: var(--muted); }
.st-alias-quip { display: none; font: 600 11px var(--font-sans); }
.st-alias-quip.is-bad { color: var(--orange-dark); }
.st-alias-quip.is-lat { color: var(--amber-text); }
.st-alias-quip.is-safe { color: var(--emerald); }
.st-row-main:hover .st-alias-default,
.st-row.is-open .st-alias-default { display: none; }
.st-row-main:hover .st-alias-quip,
.st-row.is-open .st-alias-quip { display: inline; }
.st-fam {
  font: 400 12px var(--font-sans);
  color: var(--ink-soft);
  display: flex;
  gap: 6px;
  align-items: center;
}
.sig-q-badge {
  font: 700 11px var(--font-mono);
  background: var(--amber);
  color: var(--ink);
  width: 16px;
  height: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  flex: none;
  cursor: help;
}
.sig-q-badge--inline {
  width: auto;
  height: auto;
  padding: 0 5px;
  border-radius: 8px;
}
.st-badge {
  font: 500 10.5px var(--font-mono);
  justify-self: start;
  padding: 3px 6px;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  white-space: nowrap;
}
.st-badge.is-bad { background: var(--orange); color: var(--ink); }
.st-badge.is-std { background: var(--ink); color: var(--bg); }
.st-badge.is-res { background: var(--bar-bg); color: var(--ink-soft); }

.st-bar-cell { display: flex; align-items: center; gap: 10px; }
.st-bar-track { flex: 1; height: 10px; background: var(--track); position: relative; }
.st-bar-size {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 0%;
  transition: width 1.1s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.st-bar-verify {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 0%;
  background: var(--muted);
  transition: width 1.1s cubic-bezier(0.2, 0.7, 0.2, 1) 0.15s;
}
.st-row.is-visible .st-bar-size { width: var(--sz-w); }
.st-row.is-visible .st-bar-verify { width: var(--vf-w); }
.st-mtu-line {
  position: absolute;
  left: 36.4%;
  top: -3px;
  bottom: -3px;
  width: 1px;
  background: var(--ink);
  opacity: 0.5;
}
.st-val { font: 500 12px var(--font-mono); width: 64px; text-align: right; }
.st-src { text-align: right; font: 500 10.5px var(--font-mono); color: var(--muted); }

.st-row-mobile { display: none; }
@media (max-width: 700px) {
  .st-head, .st-row-main { display: none; }
  .st-rows { border-top: 1px solid var(--ink); }
  .st-row-mobile {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 14px 0;
    cursor: pointer;
  }
  .st-mob-top {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    align-items: flex-start;
  }
  .st-mob-bars {
    display: grid;
    grid-template-columns: 52px minmax(0, 1fr) 66px;
    gap: 8px 10px;
    align-items: center;
    font: 400 11px var(--font-mono);
    color: var(--muted);
  }
  .st-mob-bars .st-bar-track { height: 8px; }
}

.st-drawer {
  padding: 16px 20px 20px;
  background: var(--surface);
  border-top: 1px dashed var(--grid);
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr));
  gap: 16px 28px;
}
.st-drawer[hidden] { display: none; }
.st-footnote {
  padding: 14px 0;
  font: 400 12px/1.5 var(--font-mono);
  color: var(--muted);
}

/* Home Domino 6-stage grid + ETH dark + Hash matrix */
.domino-grid-6 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 190px), 1fr));
  border: 1px solid var(--ink);
  background: var(--surface);
  box-shadow: 8px 8px 0 var(--ink);
}
.domino-stage-cell {
  padding: 18px 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  border-right: 1px solid var(--grid);
  border-bottom: 1px solid var(--grid);
}
.domino-stage-big { font: 500 26px/1 var(--font-sans); letter-spacing: -0.02em; }
.domino-stage-big span { color: var(--orange-dark); }

.split-2 {
  margin-top: 24px;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr));
  gap: 24px;
}
.dark-gossip-box {
  background: var(--ink);
  color: var(--bg);
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.dark-gossip-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font: 500 11px var(--font-mono);
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: #B9B6AC;
}
.gossip-bar-row { display: flex; flex-direction: column; gap: 6px; }
.gossip-bar-label {
  display: flex;
  justify-content: space-between;
  font: 400 13px var(--font-sans);
}
.gossip-bar-track { height: 12px; background: #2A2A27; }
.gossip-bar-fill {
  height: 12px;
  width: 0%;
  transition: width 1.1s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.is-visible .gossip-bar-fill, .gossip-bar-fill.is-visible { width: var(--bar-w); }

.hash-matrix-box {
  border: 1px solid var(--grid);
  background: var(--surface);
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.hash-matrix-row {
  display: grid;
  grid-template-columns: 112px 1fr;
  gap: 14px;
  align-items: start;
  padding-top: 12px;
  border-top: 1px dashed var(--grid);
}

/* Home Role Cards */
.role-grid-4 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
  gap: 1px;
  background: var(--ink);
  border: 1px solid var(--ink);
}
.role-card-link {
  background: var(--bg);
  padding: 22px;
  text-decoration: none;
  display: flex;
  flex-direction: column;
  gap: 28px;
  min-height: 150px;
  color: var(--ink);
  transition: background 0.15s ease;
}
.role-card-link:hover {
  background: var(--orange-wash);
  color: var(--ink);
}
.role-card-title {
  font: 500 22px/1.15 var(--font-sans);
  letter-spacing: -0.02em;
  margin-top: auto;
}

/* STARKs & ZK/TEE (Starks.dc.html) */
.prover-grid-5 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 230px), 1fr));
  gap: 1px;
  background: var(--ink);
  border: 1px solid var(--ink);
  box-shadow: 8px 8px 0 var(--ink);
}
.prover-card {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  background: var(--surface);
  color: var(--ink);
  transition: transform 0.2s ease;
}
.prover-card:hover {
  transform: translateY(-4px);
}
.prover-card.is-dark {
  background: var(--ink);
  color: var(--bg);
}
.prover-kv {
  display: grid;
  grid-template-columns: 64px 1fr;
  gap: 8px;
  border-top: 1px dashed var(--grid);
  padding-top: 6px;
  font: 400 12px/1.4 var(--font-mono);
}
.prover-card.is-dark .prover-kv { border-top-color: var(--ink-soft); }

.eth-gossip-list { border-top: 1px solid var(--ink); }
.eth-gossip-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
  gap: 10px 28px;
  padding: 14px 0;
  border-bottom: 1px solid var(--hairline);
  align-items: center;
}
.eth-bar-track { height: 10px; background: var(--track); }
.eth-bar-fill {
  height: 10px;
  width: 0%;
  transition: width 1.1s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.eth-gossip-row.is-visible .eth-bar-fill { width: var(--bar-w); }

.bnb-list { border-top: 1px solid var(--ink); }
.bnb-row {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(60px, 2fr) 72px;
  gap: 14px;
  padding: 13px 0;
  border-bottom: 1px solid var(--hairline);
  align-items: center;
}
.bnb-bar-track {
  height: 12px;
  background: var(--track);
  position: relative;
}
.bnb-bar-fill {
  height: 12px;
  width: 0%;
  transition: width 1.1s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.bnb-row.is-visible .bnb-bar-fill { width: var(--bar-w); }
.bnb-limit-line {
  position: absolute;
  left: 100%;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: var(--ink);
  margin-left: -2px;
}

/* Committee Crossover Slider */
.crossover-panel {
  margin-top: 28px;
  border: 1px solid var(--ink);
  background: var(--surface);
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.crossover-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 14px;
  flex-wrap: wrap;
}
.crossover-n-val {
  font: 600 28px/1 var(--font-mono);
  letter-spacing: -0.02em;
}
.crossover-slider {
  width: 100%;
  accent-color: var(--orange);
  cursor: pointer;
}
.crossover-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
  gap: 1px;
  background: var(--grid);
  border: 1px solid var(--grid);
}
.crossover-card {
  background: var(--bg);
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.crossover-bar-track { height: 8px; background: var(--track); }
.crossover-bar-fill {
  height: 8px;
  transition: width 0.25s ease;
}

.hash-4-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr));
  gap: 24px;
}
.hash-4-card {
  border-top: 2px solid var(--ink);
  padding-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

/* Placement / Arch Cards */
.arch-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr));
  gap: 1px;
  background: var(--grid);
  border: 1px solid var(--grid);
  margin-top: 16px;
}
.arch-card {
  background: var(--surface);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  transition: background 0.15s ease;
}
.arch-card:hover { background: var(--bg); }
.arch-hot-track {
  height: 10px;
  background: var(--track);
  position: relative;
}
.arch-hot-fill {
  height: 10px;
}
.arch-budget-tick {
  position: absolute;
  top: -4px;
  bottom: -4px;
  width: 2px;
  background: var(--ink);
}
.status-stamp {
  font: 700 10.5px var(--font-mono);
  padding: 3px 7px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  white-space: nowrap;
}
.status-stamp.is-fits { background: var(--emerald); color: var(--bg); }
.status-stamp.is-tight { background: var(--amber); color: var(--ink); }
.status-stamp.is-breaks { background: var(--orange); color: var(--ink); }
.pq-outline-tag {
  font: 500 10.5px var(--font-mono);
  padding: 3px 7px;
  border: 1px solid currentColor;
  text-transform: uppercase;
  white-space: nowrap;
}
.pq-outline-tag.is-full { color: var(--emerald); }
.pq-outline-tag.is-partial { color: var(--orange-dark); }
.pq-outline-tag.is-broken { color: var(--orange-dark); }
.legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}

/* Signatures Scatter & Inspector */
.sig-measured-wrap {
  overflow-x: auto;
  border-top: 1px solid var(--ink);
}
.sig-measured-grid { min-width: 820px; }
.sig-m-head, .sig-m-row {
  display: grid;
  grid-template-columns: minmax(170px, 1.4fr) repeat(6, minmax(84px, 1fr));
  gap: 12px;
  padding: 11px 0;
  align-items: center;
}
.sig-m-head {
  border-bottom: 1px solid var(--grid);
  font: 500 10.5px var(--font-mono);
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.sig-m-row {
  border-bottom: 1px solid var(--hairline);
  font: 400 13px var(--font-mono);
}
.sig-m-row:hover { background: var(--surface); }

.scatter-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.55fr) minmax(260px, 0.9fr);
  gap: 24px;
  align-items: start;
}
@media (max-width: 960px) {
  .scatter-layout { grid-template-columns: 1fr; }
}
.scatter-svg-box {
  background: var(--surface);
  border: 1px solid var(--grid);
  padding: 14px;
  overflow-x: auto;
}
.scatter-svg-box svg { display: block; width: 100%; height: auto; min-width: 560px; }
.scatter-dot { cursor: pointer; transition: transform 0.15s ease; }
.scatter-dot:hover { opacity: 0.85; }
.inspector-card {
  border: 1px solid var(--ink);
  background: var(--surface);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* Chain Impact (ChainImpact.dc.html) */
.cascade-spine {
  display: flex;
  flex-direction: column;
  border-left: 2px solid var(--ink);
  margin-left: 6px;
}
.cascade-step {
  position: relative;
  padding: 0 0 32px 28px;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
  gap: 12px 40px;
}
.cascade-step:last-child { padding-bottom: 8px; }
.cascade-node {
  position: absolute;
  left: -8px;
  top: 2px;
  width: 14px;
  height: 14px;
  background: var(--orange);
  border: 2px solid var(--bg);
}
.cascade-fact {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 7px 0;
  border-bottom: 1px dashed var(--grid);
  font: 400 13px var(--font-mono);
}

.workbench-panel {
  border: 1px solid var(--ink);
  background: var(--surface);
  padding: 22px;
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.wb-summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr));
  gap: 1px;
  background: var(--grid);
  border: 1px solid var(--grid);
}
.wb-stat {
  background: var(--bg);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: background 0.15s ease;
}
.wb-stat:hover { background: var(--orange-wash); }
.wb-pick-row {
  display: flex;
  gap: 8px 14px;
  flex-wrap: wrap;
  align-items: center;
  font: 400 12px var(--font-mono);
}
.wb-pick-trustless {
  background: var(--emerald);
  color: var(--bg);
  padding: 4px 8px;
  font-weight: 600;
}
.wb-pick-hybrid {
  border: 1px solid var(--ink);
  color: var(--ink);
  padding: 3px 8px;
}
.net-row-trustless {
  background: rgba(30, 122, 79, 0.07);
}
.wb-table-wrap { overflow-x: auto; border-top: 1px solid var(--ink); }
.wb-table {
  width: 100%;
  border-collapse: collapse;
  min-width: 780px;
}
.wb-table th, .wb-table td {
  padding: 11px 10px;
  border-bottom: 1px solid var(--hairline);
  text-align: left;
  vertical-align: middle;
}
.wb-table th {
  font: 500 10.5px var(--font-mono);
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  border-bottom-color: var(--grid);
}
.sev-track {
  width: 110px;
  height: 10px;
  background: var(--track);
  display: inline-block;
  vertical-align: middle;
  margin-right: 8px;
}
.sev-fill {
  height: 10px;
  width: 0%;
  transition: width 0.9s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.sev-fill.is-visible { width: var(--sev-w); }

/* Readiness Audit Layers */
.audit-layers { border-top: 1px solid var(--ink); }
.audit-layer-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr));
  gap: 10px 32px;
  padding: 16px 0;
  border-bottom: 1px solid var(--hairline);
}

/* Playbook (Playbook.dc.html) */
.pb-role-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr));
  gap: 1px;
  background: var(--ink);
  border: 1px solid var(--ink);
  box-shadow: 8px 8px 0 var(--ink);
}
.pb-role-btn {
  text-align: left;
  border: 0;
  cursor: pointer;
  padding: 20px;
  min-height: 120px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 20px;
  background: var(--bg);
  color: var(--ink);
  transition: background 0.15s ease;
}
.pb-role-btn:hover { background: var(--orange-wash); }
.pb-role-btn.is-active,
.pb-role-btn.is-active:hover { background: var(--orange); }
.pb-checklist-box {
  border: 1px solid var(--ink);
  border-top: 0;
  background: var(--surface);
  padding: clamp(18px, 3vw, 32px);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.pb-check-item {
  display: grid;
  grid-template-columns: 22px 1fr;
  gap: 12px;
  align-items: start;
  padding: 14px 0;
  border-bottom: 1px dashed var(--grid);
  cursor: pointer;
}
.pb-check-item input[type="checkbox"] {
  width: 18px;
  height: 18px;
  margin: 2px 0 0;
  accent-color: var(--ink);
}
.pb-check-item.is-done .pb-item-title {
  text-decoration: line-through;
  color: var(--muted);
}

.raw-file-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--hairline);
  text-decoration: none;
  font: 400 13px var(--font-mono);
}
.raw-file-row:hover { background: var(--surface); }

/* [i] Info Button & Popover */
.info-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  margin-left: 4px;
  vertical-align: middle;
  background: var(--bg);
  border: 1px solid var(--grid);
  color: var(--muted);
  font: 600 10.5px var(--font-mono);
  line-height: 1;
  cursor: pointer;
  padding: 0;
  text-transform: none;
}
.info-btn:hover, .info-btn.is-open {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--orange);
}

.info-popover {
  position: fixed;
  z-index: 90;
  width: min(340px, calc(100vw - 24px));
  background: var(--surface);
  border: 1px solid var(--ink);
  box-shadow: 4px 4px 0 var(--ink);
  padding: 14px 16px;
}
.info-popover[hidden] { display: none; }
.ip-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 8px;
}
.ip-title { font: 600 13px var(--font-mono); color: var(--ink); }
.ip-close {
  border: 1px solid var(--grid);
  background: var(--bg);
  color: var(--ink);
  width: 22px;
  height: 22px;
  cursor: pointer;
  font: 500 14px var(--font-mono);
  line-height: 1;
}
.ip-body {
  margin: 0 0 8px;
  font: 400 13px/1.5 var(--font-sans);
  color: var(--ink-soft);
}
.ip-why {
  font: 400 12px/1.45 var(--font-mono);
  background: var(--sand);
  padding: 8px 10px;
  color: var(--ink);
}

/* [? Toolkit] Slide-Over Drawer */
.tk-backdrop {
  position: fixed;
  inset: 0;
  z-index: 70;
  background: rgba(20, 20, 19, 0.36);
}
.tk-backdrop[hidden] { display: none; }
.tk-drawer {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  z-index: 80;
  width: min(420px, 100vw);
  background: var(--surface);
  border-left: 1px solid var(--ink);
  display: flex;
  flex-direction: column;
}
.tk-drawer[hidden] { display: none; }
.tk-head {
  padding: 18px 20px;
  border-bottom: 1px solid var(--grid);
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}
.tk-pref-bar {
  padding: 10px 20px;
  border-bottom: 1px solid var(--grid);
  background: var(--bg);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.tk-pref-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.tk-pref-sub {
  font: 400 11.5px var(--font-sans);
  color: var(--ink-soft);
}
.tk-toggle-btn {
  font: 600 11px var(--font-mono);
  border: 1px solid var(--ink);
  padding: 6px 10px;
  cursor: pointer;
  background: var(--ink);
  color: var(--bg);
  white-space: nowrap;
}
.tk-toggle-btn[aria-pressed="false"] {
  background: var(--surface);
  color: var(--ink);
}
.tk-title { margin: 4px 0 0; font: 500 20px/1.15 var(--font-sans); letter-spacing: -0.02em; }
.tk-close {
  width: 36px;
  height: 36px;
  border: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  font: 500 20px var(--font-mono);
  cursor: pointer;
}
.tk-close:hover { background: var(--ink); color: var(--bg); }
.tk-tabs {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  border-bottom: 1px solid var(--ink);
}
.tk-tab {
  border: 0;
  border-right: 1px solid var(--grid);
  background: var(--bg);
  color: var(--muted);
  padding: 11px 8px;
  font: 500 11.5px var(--font-mono);
  cursor: pointer;
}
.tk-tab:last-child { border-right: 0; }
.tk-tab.is-active { background: var(--ink); color: var(--bg); }
.tk-body {
  flex: 1;
  overflow-y: auto;
  padding: 18px 20px 28px;
}
.tk-pane[hidden] { display: none; }
.tk-intro { margin: 0 0 14px; font: 400 13.5px/1.5 var(--font-sans); color: var(--muted); }
.tk-key-list { display: flex; flex-direction: column; gap: 14px; }
.tk-key-item {
  border-top: 1px solid var(--hairline);
  padding-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.tk-key-item strong { font: 600 13px var(--font-sans); }
.tk-key-item p { margin: 0; font: 400 12.5px/1.45 var(--font-sans); color: var(--ink-soft); }
.tk-swatch-bar {
  height: 12px;
  width: 140px;
  background: var(--track);
  display: flex;
  position: relative;
}
.sw-eff { width: 55%; height: 12px; background: var(--ink); }
.sw-eff-half { width: 38%; height: 12px; background: var(--ink); }
.sw-drag {
  width: 24%;
  height: 12px;
  background: repeating-linear-gradient(135deg, var(--orange) 0 3px, transparent 3px 6px);
}
.sw-tick {
  position: absolute;
  left: 62%;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: var(--emerald);
}
.sw-mtu { width: 36.4%; height: 12px; background: var(--emerald); }
.sw-mtu-line {
  position: absolute;
  left: 36.4%;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: var(--ink);
}
.tk-squares { display: flex; gap: 3px; }
.sq-blk { width: 10px; height: 10px; background: var(--ink); }
.sq-org { width: 10px; height: 10px; background: var(--orange); }
.tk-badges-row { display: flex; gap: 8px; }
.mono-tag-dk {
  font: 500 10.5px var(--font-mono);
  background: var(--ink);
  color: var(--bg);
  padding: 3px 6px;
}
.mono-tag-lt {
  font: 500 10.5px var(--font-mono);
  background: var(--bar-bg);
  color: var(--ink);
  padding: 3px 6px;
}
.tk-search { width: 100%; max-width: none; margin-bottom: 12px; }
.tk-glossary-list { display: flex; flex-direction: column; gap: 10px; }
.tk-gl-item {
  border-bottom: 1px solid var(--hairline);
  padding-bottom: 10px;
}
.tk-gl-item strong { display: block; font: 600 12.5px var(--font-mono); margin-bottom: 3px; }
.tk-gl-item span { font: 400 12.5px/1.45 var(--font-sans); color: var(--ink-soft); }
.tk-jump-list, .tk-raw-list { display: flex; flex-direction: column; }
.tk-jump-link, .tk-raw-link {
  display: flex;
  justify-content: space-between;
  padding: 10px 0;
  border-bottom: 1px solid var(--hairline);
  text-decoration: none;
  font: 400 13px var(--font-sans);
}
.tk-raw-link { font-family: var(--font-mono); font-size: 12px; }
.tk-raw-size { color: var(--muted); white-space: nowrap; }

/* Footer */
.site-footer {
  position: relative;
  z-index: 1;
  background: var(--bg);
  border-top: 1px solid var(--ink);
}
.footer-inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 20px clamp(16px, 4vw, 40px);
  display: flex;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  font: 400 11.5px/1.5 var(--font-mono);
  color: var(--muted);
}

@media (prefers-reduced-motion: reduce) {
  .ct-bar-eff, .ct-bar-drag, .ct-bar-tick,
  .st-bar-size, .st-bar-verify,
  .gossip-bar-fill, .eth-bar-fill, .bnb-bar-fill, .sev-fill,
  .hero-hl, .fig0-stamp, .tb-card, .prover-card {
    transition: none !important;
  }
  .ticker-track, .pulse-sq {
    animation: none !important;
  }
}
"""
    (SITE_ROOT / "assets").mkdir(parents=True, exist_ok=True)
    (SITE_ROOT / "assets" / "styles.css").write_text(css)


def write_app_js() -> None:
    js = r"""/* PQ-Ready Research Observatory — Vanilla JS Controllers (Zero Framework) */
(function () {
  "use strict";

  const E = (s) =>
    String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const REDUCED_MOTION = () =>
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const fmtB = (b) => {
    if (b === null || b === undefined) return "—";
    const n = Number(b);
    if (!Number.isFinite(n)) return "—";
    if (n >= 1000) return (n / 1000).toFixed(n >= 10000 ? 1 : 2) + " KB";
    return Math.round(n) + " B";
  };

  const fmtMs = (m) => {
    if (m === null || m === undefined) return "—";
    const n = Number(m);
    if (!Number.isFinite(n)) return "—";
    if (n < 1) return Math.round(n * 1000) + " µs";
    if (n >= 100) return Math.round(n).toLocaleString() + " ms";
    return n.toFixed(2) + " ms";
  };

  const fmtNum = (v) => {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    if (Number.isInteger(n)) return n.toLocaleString();
    if (Math.abs(n) < 0.01) return n.toFixed(4);
    if (Math.abs(n) < 10) return n.toFixed(2);
    return n.toLocaleString(undefined, { maximumFractionDigits: 1 });
  };

  const logPct = (v, lo, hi, floor = 2) => {
    const val = Math.max(Number(v) || lo, lo);
    const p = ((Math.log10(val) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo))) * 100;
    return Math.max(floor, Math.min(100, p)).toFixed(2) + "%";
  };

  // ---------------- [i] INFO POPOVER & GLOSSARY DATA ----------------
  const INFO_TOPICS = {
    "Q-Day": {
      body: "The milestone when a fault-tolerant quantum computer runs Shor's algorithm at scale—breaking ECDSA, Ed25519, BLS12-381, BN254, and RSA in polynomial time.",
      why: "Even before Q-day, classical breaks (EF's Dec 6, 2026 BN254 advisory) and long-lived state/key migrations dictate which chains survive cleanly.",
    },
    "L2 Gravity Drag": {
      body: "Layer-2 rollups inherit the quantum vulnerability of their settlement L1. Even if an L2 runs hash-based STARKs, Shor-broken Ethereum BLS consensus, EIP-4844 KZG blobs, and ECDSA bridges pull its effective score down by up to 22 points.",
      why: "Across 50 L2s, standalone readiness averages 36.38/100, but effective readiness drops to 16.78/100 (-19.6 pts avg).",
    },
    "What-If PQ L1": {
      body: "Models an L2's score if its parent settlement L1 switched to post-quantum finality and hash-based data availability (such as Starknet Vault or Lean Ethereum). The L1 dependency penalty drops to zero.",
      why: "Average L2 score immediately jumps from 16.78 to 33.82/100 without changing the L2's own execution VM.",
    },
    "Shor vs. Grover": {
      body: "Shor's quantum algorithm breaks elliptic-curve and pairing signatures (ECDSA, Ed25519, BLS12-381, BN254, KZG) completely in polynomial time. Grover's algorithm only halves symmetric hash preimage security (256-bit -> 128-bit).",
      why: "SHA-256, BLAKE2s, Keccak-256, and hash-based STARKs survive Shor; EC curves and pairings do not.",
    },
    "Subnet-Collapsed Tree": {
      body: "Instead of 819 separate subnet aggregators broadcasting independent STARK proofs across Ethereum, each of the 64 committees produces 1 leaf STARK and merges them via 2->1 recursive proofs.",
      why: "Cuts gossip from 308.3 MB/slot (6,011 ms seq verify) to 0.78 MB/slot and 11.22 ms root verify on Apple M3 Pro.",
    },
    "Poseidon2 vs. Blake2s": {
      body: "Poseidon2 is an algebraic hash 50-100x faster inside STARK circuits (>600k hashes/s in Stwo), whereas BLAKE2s is a conservative ARX bit-oriented hash with decades of cryptanalysis.",
      why: "Starknet v0.14.3 moved OS commitments to BLAKE2s and plans a 2027 state-trie migration off Pedersen EC hashes.",
    },
    "Solana 1,232 B MTU": {
      body: "Solana's legacy QUIC/UDP transaction packet ceiling is 1,232 bytes. Including a 65 B Ed25519 signature leaves ~1,167 B, whereas even Falcon-512 (1,563 B PK+sig) exceeds it.",
      why: "ML-DSA-44 (3,732 B) and SLH-DSA-128s (7,888 B) require Solana Transaction v1 (4,096 B) or SIMD-0742 (8,192 B).",
    },
    "TON BoC Cells": {
      body: "TON serializes every transaction and contract payload into Bag-of-Cells (BoC) trees where each cell holds at most 1,023 bits (~127 bytes) and 4 child references.",
      why: "A 64 B Ed25519 signature fits in 1 cell; PQ signatures fragment across 13 to 63 cells, multiplying forward/storage fees.",
    },
    "EIP-4844 KZG Blobs": {
      body: "Ethereum's EIP-4844 data-availability blobs rely on KZG polynomial commitments over pairing-friendly BLS12-381, which Shor's algorithm breaks. Random PQ signatures are also incompressible.",
      why: "Optimistic rollups posting raw tx data see +10.2x to +121x DA growth and saturate the 9-blob Pectra ceiling near ~25 TPS.",
    },
    "FRI vs. Groth16": {
      body: "FRI and WHIR are hash-only polynomial commitment schemes (no elliptic curves, no trusted setup). Groth16 and KZG PLONK rely on BN254/BLS12-381 pairings that Shor breaks.",
      why: "12 audited ZK rollups currently wrap PQ-sound STARKs inside BN254 Groth16/Plonk L1 verifiers, forfeiting PQ soundness.",
    },
    "Stateful XMSS": {
      body: "XMSS and LMS/HSS build Merkle trees of one-time hash signatures (WOTS+). Signing requires advancing and persisting a strictly monotonic leaf index counter in non-volatile storage.",
      why: "Reusing a leaf index leaks the secret key immediately—dangerous in replicated cloud signers without hardware counters.",
    },
    "BDS08 State": {
      body: "Buchmann-Dahmen-Szydlo (BDS08) authentication-path traversal caches Merkle tree nodes in RAM so stateful XMSS / Lemur signers avoid recomputing the entire tree per signature.",
      why: "On M3 Pro, Lemur tau=20 uses BDS08 state to sign fast, but embeds strict state-sync requirements in hardware wallets.",
    },
    "M3 Pro Provenance": {
      body: "Denotes empirical measurements collected on an uncontended Apple M3 Pro (11 cores, 18 GiB RAM, aarch64-apple-darwin) running compiled Rust release+native binaries (blst, fips204, fn-dsa, fips205, lemur-rs, leanVM).",
      why: "Separates directly measured hardware timings (M3 PRO) from peer-reviewed NIST/IACR literature baselines (LIT).",
    },
  };

  const GLOSSARY_14 = [
    ["Shor's Algorithm", "Quantum algorithm that solves discrete log and factoring in polynomial time, breaking ECDSA, Ed25519, BLS12-381, BN254, and KZG commitments."],
    ["Grover's Algorithm", "Quantum search providing a quadratic speedup on unstructured search, halving symmetric hash collision/preimage bit strength (256-bit -> 128-bit PQ)."],
    ["L2 Gravity Drag", INFO_TOPICS["L2 Gravity Drag"].body],
    ["FRI / WHIR (Hash PCS)", INFO_TOPICS["FRI vs. Groth16"].body],
    ["BN254 / KZG Pairing Trap", "Wrapping a hash-based STARK in a BN254 Groth16/PLONK L1 verifier saves gas (~300k vs 3M+) but makes the end-to-end proof Shor-broken."],
    ["Native Account Abstraction (__validate__)", "Smart-contract accounts (e.g., Starknet Cairo, EIP-8141) that verify arbitrary signature logic on-chain without a network hard fork."],
    ["Stateful Hash Sig (XMSS / LMS)", INFO_TOPICS["Stateful XMSS"].body],
    ["BDS08 State Traversal", INFO_TOPICS["BDS08 State"].body],
    ["Circle STARK (M31)", "Stwo prover operating over the Mersenne-31 prime field (2^31 - 1), reaching >600k Poseidon2/s on Apple M3 Pro in ~2.1 GiB RAM."],
    ["Subnet-Collapsed Tree", INFO_TOPICS["Subnet-Collapsed Tree"].body],
    ["Solana 1,232 B MTU & Tx v1", INFO_TOPICS["Solana 1,232 B MTU"].body],
    ["TON BoC Cell (1,023 bits)", INFO_TOPICS["TON BoC Cells"].body],
    ["EIP-7623 Calldata Floor", "Ethereum calldata repricing (10/40 gas per zero/nonzero byte) that penalizes kilobyte-scale PQ keys and signatures even when precompile compute is cheap."],
    ["Poseidon2 vs. BLAKE2s", INFO_TOPICS["Poseidon2 vs. Blake2s"].body],
    ["Pedersen (EC Hash)", "Elliptic-curve Pedersen commitment over the STARK curve; collisions reduce to ECDLP (Shor-broken). Being phased out toward BLAKE2s/Poseidon across modern Starknet tries."],
    ["What-If PQ L1 Score", INFO_TOPICS["What-If PQ L1"].body],
    ["SP 800-230 (Constrained SLH-DSA)", "NIST draft limited-use stateless hash-based signature capping keys to 2^24 signatures; cuts SLH-DSA-128s signatures in half (7,856 B -> 3,856 B) while keeping pure hash security and zero leaf-state tracking."],
    ["CAPSS (SNARK-Based Signatures)", "SmallWood post-quantum signature framework (IACR ePrint 2025/061) built from arithmetization-oriented permutations like Anemoi; stateless and friendly to recursive ZK aggregation, though standalone verifier arithmetic is heavy."],
  ];

  // ---------------- HEADER MOBILE MENU ----------------
  function initHeader() {
    const btn = document.getElementById("mob-menu-btn");
    const drawer = document.getElementById("mob-drawer");
    if (!btn || !drawer) return;
    const setOpen = (open) => {
      drawer.hidden = !open;
      btn.classList.toggle("is-open", open);
      btn.textContent = open ? "×" : "≡";
      btn.setAttribute("aria-expanded", String(open));
    };
    btn.addEventListener("click", () => setOpen(drawer.hidden));
    window.matchMedia("(max-width: 860px)").addEventListener("change", (mq) => {
      if (!mq.matches) setOpen(false);
    });
  }

  // ---------------- [i] INFO POPOVER ----------------
  function initInfoPopovers() {
    const pop = document.getElementById("info-popover");
    const titleEl = document.getElementById("ip-title");
    const bodyEl = document.getElementById("ip-body");
    const whyEl = document.getElementById("ip-why");
    const closeBtn = document.getElementById("ip-close");
    if (!pop) return;

    let activeBtn = null;

    function closePop() {
      pop.hidden = true;
      if (activeBtn) {
        activeBtn.classList.remove("is-open");
        activeBtn = null;
      }
    }

    function openPop(btn) {
      const topic = btn.dataset.info;
      const entry = INFO_TOPICS[topic];
      if (!entry) return;
      if (activeBtn === btn && !pop.hidden) {
        closePop();
        return;
      }
      if (activeBtn) activeBtn.classList.remove("is-open");
      activeBtn = btn;
      btn.classList.add("is-open");

      titleEl.textContent = topic;
      bodyEl.textContent = entry.body;
      whyEl.textContent = "Why it matters: " + entry.why;
      pop.hidden = false;

      const r = btn.getBoundingClientRect();
      const pw = pop.offsetWidth || 320;
      const ph = pop.offsetHeight || 160;
      let left = r.left + r.width / 2 - pw / 2;
      left = Math.max(12, Math.min(window.innerWidth - pw - 12, left));
      let top = r.bottom + 8;
      if (top + ph > window.innerHeight - 12) {
        top = Math.max(12, r.top - ph - 8);
      }
      pop.style.left = left + "px";
      pop.style.top = top + "px";
    }

    document.addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-info]");
      if (btn) {
        ev.preventDefault();
        ev.stopPropagation();
        openPop(btn);
        return;
      }
      if (!pop.hidden && !ev.target.closest("#info-popover")) {
        closePop();
      }
    });
    closeBtn?.addEventListener("click", closePop);
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") closePop();
    });
    window.addEventListener("scroll", () => { if (!pop.hidden) closePop(); }, { passive: true });
  }

  // ---------------- SELECTIVE INTERACTIVE <canvas id="pq-backdrop"> ----------------
  function initBackdrop() {
    const cv = document.getElementById("pq-backdrop");
    if (!cv) return { setEnabled: () => {} };
    const ctx = cv.getContext("2d");
    if (!ctx) return { setEnabled: () => {} };

    const mode = document.body.dataset.backdrop || "lattice-static";
    const STORAGE_KEY = "pq-backdrop";
    const HEX = "0123456789abcdef";
    const isCoarsePointer = () =>
      window.matchMedia && window.matchMedia("(pointer: coarse)").matches;

    let enabled = true;
    try {
      enabled = localStorage.getItem(STORAGE_KEY) !== "off";
    } catch (_) {
      enabled = true;
    }

    let W = 0, H = 0, mx = -9999, my = -9999;
    let raf = 0, last = 0, cols = 0, rows = 0, chars = [], heat = new Float32Array(0);
    let activeLoop = false;

    function drawLattice(interactive) {
      const B1 = 64, BX = 26, BY = 52;
      ctx.clearRect(0, 0, W, H);
      const hasCursor = interactive && mx > -999;
      const nj = Math.round(my / BY);
      const ni = Math.round((mx - nj * BX) / B1);
      const nx = ni * B1 + nj * BX;
      const ny = nj * BY;

      for (let j = -1; j <= H / BY + 1; j++) {
        const y = j * BY;
        for (let x = ((j * BX) % B1) - B1; x < W + B1; x += B1) {
          let a = 0.14;
          if (hasCursor) {
            const d = Math.hypot(x - mx, y - my);
            if (d < 180) a = 0.14 + (1 - d / 180) * 0.51;
          }
          ctx.strokeStyle = `rgba(20,20,19,${a.toFixed(3)})`;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(x - 3, y);
          ctx.lineTo(x + 3, y);
          ctx.moveTo(x, y - 3);
          ctx.lineTo(x, y + 3);
          ctx.stroke();
        }
      }

      if (hasCursor) {
        ctx.strokeStyle = "#FF5A1F";
        ctx.fillStyle = "#FF5A1F";
        ctx.lineWidth = 2;
        const arrow = (x2, y2) => {
          ctx.beginPath();
          ctx.moveTo(nx, ny);
          ctx.lineTo(x2, y2);
          ctx.stroke();
          const an = Math.atan2(y2 - ny, x2 - nx);
          ctx.beginPath();
          ctx.moveTo(x2, y2);
          ctx.lineTo(x2 - 8 * Math.cos(an - 0.4), y2 - 8 * Math.sin(an - 0.4));
          ctx.lineTo(x2 - 8 * Math.cos(an + 0.4), y2 - 8 * Math.sin(an + 0.4));
          ctx.fill();
        };
        arrow(nx + B1, ny);
        arrow(nx + BX, ny + BY);

        ctx.setLineDash([3, 4]);
        ctx.lineWidth = 1;
        ctx.strokeStyle = "#141413";
        ctx.beginPath();
        ctx.moveTo(mx, my);
        ctx.lineTo(nx, ny);
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.beginPath();
        ctx.arc(nx, ny, 7, 0, Math.PI * 2);
        ctx.strokeStyle = "#FF5A1F";
        ctx.lineWidth = 2;
        ctx.stroke();

        ctx.font = '500 10px "Geist Mono", monospace';
        ctx.fillStyle = "#141413";
        ctx.fillText("closest vector · still hard?", nx + 12, ny - 10);
      }
    }

    function drawAvalanche(staticFrame) {
      ctx.clearRect(0, 0, W, H);
      ctx.font = '400 12px "Geist Mono", monospace';
      ctx.textBaseline = "top";
      if (!staticFrame) {
        const flips = Math.floor(cols * rows * 0.004);
        for (let k = 0; k < flips; k++) {
          chars[(Math.random() * chars.length) | 0] = HEX[(Math.random() * 16) | 0];
        }
      }
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const i = r * cols + c;
          const x = c * 13;
          const y = r * 19;
          if (!staticFrame && mx > -999) {
            const d = Math.hypot(x - mx, y - my);
            if (d < 105) {
              heat[i] = 1;
              chars[i] = HEX[(Math.random() * 16) | 0];
            } else {
              heat[i] *= 0.92;
            }
          } else {
            heat[i] *= 0.92;
          }
          ctx.fillStyle =
            heat[i] > 0.05
              ? `rgba(255,90,31,${(0.15 + heat[i] * 0.72).toFixed(3)})`
              : "rgba(20,20,19,0.085)";
          ctx.fillText(chars[i], x, y);
        }
      }
    }

    function drawInterference(t) {
      ctx.clearRect(0, 0, W, H);
      ctx.lineWidth = 1;
      ctx.strokeStyle = "rgba(20,20,19,0.075)";
      const srcA = [W * 0.25 + Math.sin(t * 0.0002) * 80, H * 0.35 + Math.cos(t * 0.00017) * 60];
      const srcB = mx > -999 ? [mx, my] : [W * 0.78, H * 0.6];
      const R = Math.hypot(W, H);
      [srcA, srcB].forEach(([sx, sy]) => {
        for (let r = 10; r < R; r += 11) {
          ctx.beginPath();
          ctx.arc(sx, sy, r, 0, Math.PI * 2);
          ctx.stroke();
        }
      });
    }

    function draw(t) {
      if (!enabled) return;
      if (mode === "avalanche") drawAvalanche(REDUCED_MOTION() || isCoarsePointer());
      else if (mode === "interference") drawInterference(t);
      else if (mode === "lattice") drawLattice(!REDUCED_MOTION() && !isCoarsePointer());
      else drawLattice(false);
    }

    function resize() {
      if (!enabled) return;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      W = window.innerWidth;
      H = window.innerHeight;
      cv.width = Math.floor(W * dpr);
      cv.height = Math.floor(H * dpr);
      cv.style.width = W + "px";
      cv.style.height = H + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      cols = Math.ceil(W / 13);
      rows = Math.ceil(H / 19);
      chars = Array.from({ length: cols * rows }, () => HEX[(Math.random() * 16) | 0]);
      heat = new Float32Array(cols * rows);
      draw(performance.now());
    }

    function stopLoop() {
      if (raf) {
        cancelAnimationFrame(raf);
        raf = 0;
      }
      activeLoop = false;
    }

    function loop(t) {
      if (!enabled || document.hidden || REDUCED_MOTION()) {
        stopLoop();
        return;
      }
      const interval = mode === "avalanche" ? 70 : 33;
      if (t - last > interval) {
        draw(t);
        last = t;
      }
      raf = requestAnimationFrame(loop);
    }

    function startLoopIfNeeded() {
      stopLoop();
      if (!enabled || document.hidden || REDUCED_MOTION() || isCoarsePointer()) return;
      if (mode === "interference" || mode === "avalanche") {
        activeLoop = true;
        raf = requestAnimationFrame(loop);
      }
    }

    function onPointerMove(ev) {
      if (!enabled || ev.pointerType === "touch" || REDUCED_MOTION()) return;
      mx = ev.clientX;
      my = ev.clientY;
      if (mode === "lattice") draw(performance.now());
    }

    function setEnabled(next) {
      enabled = !!next;
      try {
        localStorage.setItem(STORAGE_KEY, enabled ? "on" : "off");
      } catch (_) {}
      cv.hidden = !enabled;
      if (!enabled) {
        stopLoop();
        ctx.clearRect(0, 0, W, H);
      } else {
        resize();
        startLoopIfNeeded();
      }
    }

    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        stopLoop();
      } else if (enabled && !activeLoop) {
        startLoopIfNeeded();
      }
    });

    cv.hidden = !enabled;
    if (enabled) {
      resize();
      startLoopIfNeeded();
    }

    return {
      isEnabled: () => enabled,
      setEnabled,
    };
  }

  // ---------------- [? TOOLKIT] DRAWER ----------------
  function initToolkit(backdropCtrl) {
    const drawer = document.getElementById("toolkit-drawer");
    const backdrop = document.getElementById("toolkit-backdrop");
    const closeBtn = document.getElementById("tk-close");
    const glList = document.getElementById("tk-glossary-list");
    const glSearch = document.getElementById("tk-glossary-search");
    const bdToggle = document.getElementById("tk-backdrop-toggle");
    if (!drawer) return;

    function syncBackdropBtn() {
      if (!bdToggle || !backdropCtrl) return;
      const on = backdropCtrl.isEnabled();
      bdToggle.textContent = on ? "Math Backdrop: ON" : "Math Backdrop: OFF";
      bdToggle.setAttribute("aria-pressed", String(on));
    }
    syncBackdropBtn();
    bdToggle?.addEventListener("click", () => {
      if (!backdropCtrl) return;
      backdropCtrl.setEnabled(!backdropCtrl.isEnabled());
      syncBackdropBtn();
    });

    function renderGlossary(q = "") {
      if (!glList) return;
      const needle = q.trim().toLowerCase();
      const items = GLOSSARY_14.filter(
        ([t, d]) => !needle || t.toLowerCase().includes(needle) || d.toLowerCase().includes(needle)
      );
      glList.innerHTML = items.length
        ? items.map(([t, d]) => `<div class="tk-gl-item"><strong>${E(t)}</strong><span>${E(d)}</span></div>`).join("")
        : '<p class="muted mono">No matching terms.</p>';
    }
    renderGlossary();
    glSearch?.addEventListener("input", () => renderGlossary(glSearch.value));

    function setOpen(open) {
      drawer.hidden = !open;
      backdrop.hidden = !open;
      document.body.style.overflow = open ? "hidden" : "";
    }

    document.addEventListener("click", (ev) => {
      if (ev.target.closest("[data-open-toolkit]")) {
        setOpen(true);
      }
    });
    closeBtn?.addEventListener("click", () => setOpen(false));
    backdrop?.addEventListener("click", () => setOpen(false));
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && !drawer.hidden) setOpen(false);
    });

    drawer.querySelectorAll("[data-tk-tab]").forEach((tab) => {
      tab.addEventListener("click", () => {
        const k = tab.dataset.tkTab;
        drawer.querySelectorAll("[data-tk-tab]").forEach((t) => {
          const on = t.dataset.tkTab === k;
          t.classList.toggle("is-active", on);
          t.setAttribute("aria-selected", String(on));
        });
        drawer.querySelectorAll("[data-tk-pane]").forEach((p) => {
          p.hidden = p.dataset.tkPane !== k;
        });
      });
    });
  }

  // ---------------- SCORE METHOD TOGGLE ----------------
  function initScoreMethods() {
    document.querySelectorAll("[data-toggle-rules]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const root = btn.closest(".score-method");
        if (!root) return;
        const open = root.classList.toggle("is-rules-open");
        btn.textContent = open ? "Hide scoring rules" : "Show exact scoring rules";
      });
    });
  }

  // ---------------- COUNT-UP & INTERSECTION OBSERVER ----------------
  function runCountUp(el, target) {
    const to = Math.round(Number(target) || 0);
    if (REDUCED_MOTION()) {
      el.textContent = String(to);
      return;
    }
    let t0 = null;
    const step = (ts) => {
      if (t0 === null) t0 = ts;
      const p = Math.min(1, (ts - t0) / 1200);
      const val = Math.round(to * (1 - Math.pow(1 - p, 3)));
      el.textContent = String(val);
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  function observeReveal(selector, onEnter) {
    const els = Array.from(document.querySelectorAll(selector));
    if (!els.length) return;
    if (!("IntersectionObserver" in window) || REDUCED_MOTION()) {
      els.forEach((el) => {
        el.classList.add("is-visible");
        if (onEnter) onEnter(el);
      });
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const el = entry.target;
            el.classList.add("is-visible");
            if (onEnter) onEnter(el);
            io.unobserve(el);
          }
        });
      },
      { threshold: 0.25 }
    );
    els.forEach((el) => io.observe(el));
    return io;
  }

  // ---------------- CHAIN TABLE CONTROLLER ----------------
  function initChainTable(chains, rubric) {
    const root = document.getElementById("chain-table");
    if (!root || !chains || !chains.length) return;

    const rowsHost = document.getElementById("ct-rows");
    const searchEl = document.getElementById("ct-search");
    const countEl = document.getElementById("ct-count");
    const toggleBtn = document.getElementById("ct-toggle-all");
    const limit = Number(root.dataset.limit || "0");

    let q = "";
    let layer = "all";
    let sortKey = "E";
    let showAll = false;
    let openName = null;
    const seen = new Set();
    let io = null;

    function getFiltered() {
      const ranked = [...chains]
        .sort((a, b) => b[sortKey] - a[sortKey] || b.S - a.S || a.name.localeCompare(b.name))
        .map((c, i) => ({ ...c, rank: String(i + 1).padStart(2, "0") }));
      const needle = q.trim().toLowerCase();
      return ranked
        .filter((c) => layer === "all" || (layer === "risk" ? !!c.pairing : c.layer === layer))
        .filter((c) => !needle || c.name.toLowerCase().includes(needle) || c.cat.toLowerCase().includes(needle));
    }

    function renderDrawer(c) {
      const dims = rubric.map((r) => {
        const val = c.sub ? (c.sub[r.key] ?? 0) : 0;
        const pct = (val / r.max) * 100;
        const barCol = pct >= 70 ? "#1E7A4F" : pct >= 35 ? "#141413" : "#C2410C";
        return { ...r, val, pct: pct.toFixed(1) + "%", barCol };
      });
      const d = c.S - c.E;
      const cap = c.layer === "L2" && d > 0 && c.S - (c.penalty || d) !== c.E;
      const mathLine =
        c.layer === "L1"
          ? c.capped
            ? `Sovereign L1 · raw ${c.rawS} capped to ${c.S} (weakest-link user-fund gate)`
            : `Sovereign L1 · effective = standalone = ${c.S}`
          : `${c.S} standalone − ${c.penalty ?? d} L1 penalty${cap ? " (capped at parent L1 + 5)" : ""} = ${c.E} effective`;

      const stackSegs = dims
        .map((x) => `<div class="ct-sub-seg" title="${E(x.label)}" style="width:${x.val}%;background:${x.color}"></div>`)
        .join("");

      const dimRows = dims
        .map(
          (x) => `<div class="ct-dim-row" title="${E(x.rule)}">
            <span style="width:10px;height:10px;background:${x.color};display:block"></span>
            <div style="display:flex;flex-direction:column;gap:4px;min-width:0">
              <span style="font:400 13px var(--font-sans)">${E(x.label)}</span>
              <div class="ct-dim-bar-track"><div class="ct-dim-bar-fill" style="width:${x.pct};background:${x.barCol}"></div></div>
            </div>
            <span style="text-align:right;font:500 12px var(--font-mono)">${x.val}/${x.max}</span>
          </div>`
        )
        .join("");

      const reasonsHtml =
        c.layer === "L2" && c.reasons && c.reasons.length
          ? c.reasons.map((x) => `<div class="ct-bullet"><span style="color:var(--orange-dark)">▨</span><span>${E(x)}</span></div>`).join("")
          : "";

      const bn254Alert = c.pairing
        ? `<div class="ct-bn254-alert"><span class="ct-bn254-alert-mark">⚠</span><span>Uses a pairing-based SNARK (scored 0/8). On Dec 6, 2026 the Ethereum Foundation flagged BN254 as insecure even against classical attackers — a today-risk, not only a Q-day risk.</span></div>`
        : "";

      const whatIfFlag = c.capped
        ? `<div class="sandstone-note" style="padding:8px 10px"><span style="font-size:12.5px">Weakest-Link Cap: raw ${c.rawS}/100 capped to ${c.S}/100 — ${E(c.capReason)}</span></div>`
        : "";

      const gapsHtml = (c.gaps || [])
        .slice(0, 3)
        .map((x) => `<div class="ct-bullet"><span style="color:var(--orange-dark)">—</span><span>${E(x)}</span></div>`)
        .join("");

      const strHtml = (c.strengths || [])
        .slice(0, 2)
        .map((x) => `<div class="ct-bullet"><span style="color:var(--emerald)">+</span><span>${E(x)}</span></div>`)
        .join("");

      return `<div class="ct-drawer">
        <div class="ct-sub-col">
          <div class="ct-sub-head"><span>Standalone breakdown</span><span>${c.S} / 100</span></div>
          <div class="ct-sub-stack">${stackSegs}</div>
          ${dimRows}
        </div>
        <div class="ct-detail-col">
          <div style="display:flex;flex-direction:column;gap:8px">
            <span class="mono-kicker">From standalone to effective</span>
            <div class="ct-math">${E(mathLine)}</div>
            ${reasonsHtml}
            ${bn254Alert}
            ${whatIfFlag}
          </div>
          ${
            gapsHtml || strHtml
              ? `<div style="display:flex;flex-direction:column;gap:6px">
                  ${gapsHtml ? '<span class="mono-kicker">Key gaps</span>' + gapsHtml : ""}
                  ${strHtml ? '<span class="mono-kicker" style="margin-top:6px">Strengths</span>' + strHtml : ""}
                </div>`
              : ""
          }
        </div>
      </div>`;
    }

    function render() {
      if (io) { io.disconnect(); io = null; }
      const list = getFiltered();
      const shown = showAll || q.trim() || !limit ? list : list.slice(0, limit);

      rowsHost.innerHTML = shown
        .map((c) => {
          const d = Math.max(0, c.S - c.E);
          const isOpen = openName === c.name;
          const isSeen = seen.has(c.name) || REDUCED_MOTION();
          const tone = c.E >= 60 ? "is-good" : c.E >= 35 ? "is-mid" : "is-low";
          const dragTxt = d ? "−" + d : "—";
          const chev = isOpen ? "−" : "+";
          const initVal = isSeen ? String(c.E) : "0";
          const pairingBadge = c.pairing
            ? `<span class="ct-pairing-flag" title="Proofs verified with a pairing SNARK (BN254/KZG). EF flagged BN254 as insecure even classically (Dec 6, 2026).">⚠ Pairing</span>`
            : "";
          return `<div class="ct-row${isSeen ? " is-visible" : ""}${isOpen ? " is-open" : ""}" data-chain="${E(c.name)}" style="--eff-w:${c.E}%;--drag-w:${d}%;--tick-op:1">
            <div class="ct-row-main" data-toggle-chain="${E(c.name)}" role="button" tabindex="0" aria-expanded="${isOpen}">
              <span class="ct-rank">${c.rank}</span>
              <div class="ct-name-col"><span class="ct-name">${E(c.name)}${pairingBadge}</span><span class="ct-cat">${E(c.cat)}</span></div>
              <div class="ct-bar-track">
                <div class="ct-bar-eff"></div>
                <div class="ct-bar-drag"></div>
                <div class="ct-bar-tick" style="left:${c.W}%"></div>
              </div>
              <span class="ct-eff-num ${tone}" data-count="${c.E}">${initVal}</span>
              <span class="ct-num-sub">${c.S}</span>
              <span class="ct-num-sub${c.W < c.S ? " is-warn" : ""}">${c.W}</span>
              <span class="ct-drag-num${d ? " has-drag" : ""}">${dragTxt}</span>
              <span class="ct-chev">${chev}</span>
            </div>
            <div class="ct-row-mobile" data-toggle-chain="${E(c.name)}" role="button" tabindex="0" aria-expanded="${isOpen}">
              <div class="ct-mob-top">
                <span class="ct-rank">${c.rank}</span>
                <div class="ct-name-col"><span class="ct-name">${E(c.name)}${pairingBadge}</span><span class="ct-cat">${E(c.cat)}</span></div>
                <span class="ct-eff-num ${tone}" data-count="${c.E}">${initVal}</span>
                <span class="ct-chev">${chev}</span>
              </div>
              <div class="ct-bar-track">
                <div class="ct-bar-eff"></div>
                <div class="ct-bar-drag"></div>
                <div class="ct-bar-tick" style="left:${c.W}%"></div>
              </div>
              <div class="ct-mob-meta">
                <span>Standalone <b>${c.S}</b></span>
                <span>What-if <b>${c.W}</b></span>
                <span style="color:${d ? "var(--orange-dark)" : "var(--faint)"}">L1 drag ${dragTxt}</span>
              </div>
            </div>
            ${isOpen ? renderDrawer(c) : ""}
          </div>`;
        })
        .join("");

      countEl.textContent = `${shown.length} of ${list.length} chains · tap a row for its breakdown`;

      const canToggle = !!limit && !q.trim() && list.length > limit;
      toggleBtn.hidden = !canToggle;
      if (canToggle) {
        toggleBtn.textContent = showAll ? `Show top ${limit}` : `Show all ${list.length}`;
      }

      if (!REDUCED_MOTION() && "IntersectionObserver" in window) {
        io = new IntersectionObserver(
          (entries) => {
            entries.forEach((entry) => {
              if (!entry.isIntersecting) return;
              const row = entry.target;
              const nm = row.dataset.chain;
              if (!seen.has(nm)) {
                seen.add(nm);
                row.classList.add("is-visible");
                row.querySelectorAll("[data-count]").forEach((el) => runCountUp(el, el.dataset.count));
              }
              io.unobserve(row);
            });
          },
          { threshold: 0.25 }
        );
        rowsHost.querySelectorAll(".ct-row").forEach((r) => {
          if (!seen.has(r.dataset.chain)) io.observe(r);
        });
      }
    }

    searchEl?.addEventListener("input", () => {
      q = searchEl.value;
      render();
    });

    document.getElementById("ct-layer-chips")?.addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-layer]");
      if (!b) return;
      layer = b.dataset.layer;
      document.querySelectorAll("#ct-layer-chips button").forEach((x) => x.classList.toggle("is-active", x === b));
      render();
    });

    document.getElementById("ct-sort-chips")?.addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-sort]");
      if (!b) return;
      sortKey = b.dataset.sort;
      document.querySelectorAll("#ct-sort-chips button").forEach((x) => x.classList.toggle("is-active", x === b));
      render();
    });

    toggleBtn?.addEventListener("click", () => {
      showAll = !showAll;
      render();
    });

    rowsHost.addEventListener("click", (ev) => {
      const hit = ev.target.closest("[data-toggle-chain]");
      if (!hit) return;
      const nm = hit.dataset.toggleChain;
      openName = openName === nm ? null : nm;
      render();
    });
    rowsHost.addEventListener("keydown", (ev) => {
      if (ev.key !== "Enter" && ev.key !== " ") return;
      const hit = ev.target.closest("[data-toggle-chain]");
      if (!hit) return;
      ev.preventDefault();
      const nm = hit.dataset.toggleChain;
      openName = openName === nm ? null : nm;
      render();
    });

    document.getElementById("ct-copy-md")?.addEventListener("click", () => {
      const list = getFiltered();
      const md = [
        "| # | Chain | Category | Effective | Standalone | What-if PQ L1 | L1 Drag |",
        "|---:|---|---|---:|---:|---:|---:|",
        ...list.map((c) => `| ${c.rank} | ${c.name} | ${c.cat} | ${c.E} | ${c.S} | ${c.W} | ${c.S - c.E} |`),
      ].join("\n");
      navigator.clipboard?.writeText(md);
      const btn = document.getElementById("ct-copy-md");
      if (btn) {
        const old = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => { btn.textContent = old; }, 1400);
      }
    });

    document.getElementById("ct-dl-csv")?.addEventListener("click", () => {
      const list = getFiltered();
      const csv = [
        "rank,name,layer,category,effective,standalone,what_if_pq_l1,l1_drag",
        ...list.map((c) => `${c.rank},"${c.name.replace(/"/g, '""')}",${c.layer},"${c.cat.replace(/"/g, '""')}",${c.E},${c.S},${c.W},${c.S - c.E}`),
      ].join("\n");
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "top100_pq_readiness.csv";
      a.click();
      URL.revokeObjectURL(a.href);
    });

    render();
  }

  // ---------------- SIG TABLE CONTROLLER ----------------
  function initSigTable(sigs, families) {
    const root = document.getElementById("sig-table");
    if (!root || !sigs || !sigs.length) return;

    const rowsHost = document.getElementById("st-rows");
    const chipsHost = document.getElementById("st-fam-chips");
    const searchEl = document.getElementById("st-search");
    const featuredOnly = root.dataset.featured === "1";

    let fam = "All";
    let q = "";
    let openId = null;
    const seen = new Set();
    let io = null;

    if (chipsHost) {
      chipsHost.innerHTML = families
        .map(
          (f) => `<button type="button" class="chip-btn${f === fam ? " is-active" : ""}" data-fam="${E(f)}">${E(f)}</button>`
        )
        .join("");
      chipsHost.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-fam]");
        if (!b) return;
        fam = b.dataset.fam;
        chipsHost.querySelectorAll("button").forEach((x) => x.classList.toggle("is-active", x === b));
        render();
      });
    }

    searchEl?.addEventListener("input", () => {
      q = searchEl.value;
      render();
    });

    function renderDrawer(s) {
      return `<div class="st-drawer">
        <div>
          <div class="mono-kicker" style="margin-bottom:4px">ASSUMPTION &amp; STATUS</div>
          <div style="font:500 13px/1.45 var(--font-sans);margin-bottom:8px">${E(s.assumption)}</div>
          <div class="mono muted" style="font-size:11.5px">NIST: ${E(s.nist_status)} · Stateful: ${s.stateful ? "Yes (key-state invariant)" : "No"} · ZK: ${E(s.zk_friendliness)}</div>
        </div>
        <div>
          <div class="mono-kicker" style="margin-bottom:4px">MEASURED / LITERATURE METRICS</div>
          <div class="mono" style="font-size:12px;line-height:1.6">PK: ${fmtNum(s.pk_bytes)} B · Sig: ${fmtNum(s.sig_bytes)} B · Sign: ${fmtMs(s.sign_ms)} · Verify: ${fmtMs(s.verify_ms)}</div>
          <div style="font:400 12.5px/1.45 var(--font-sans);color:var(--ink-soft);margin-top:6px">${E(s.agg_note || "")}</div>
        </div>
        <div>
          <div class="mono-kicker" style="margin-bottom:4px">ADOPTION / WHY USED OR REJECTED</div>
          <div style="font:400 13px/1.45 var(--font-sans);color:var(--ink)">${E(s.why || "")}</div>
          <div style="font:400 12px/1.45 var(--font-sans);color:var(--muted);margin-top:6px">${E(s.adoption || "")}</div>
        </div>
      </div>`;
    }

    function render() {
      if (io) { io.disconnect(); io = null; }
      const needle = q.trim().toLowerCase();
      const list = sigs
        .filter((s) => !featuredOnly || s.featured)
        .filter((s) => fam === "All" || s.fam === fam)
        .filter(
          (s) =>
            !needle ||
            s.short.toLowerCase().includes(needle) ||
            s.name.toLowerCase().includes(needle) ||
            s.alias.toLowerCase().includes(needle) ||
            s.status.toLowerCase().includes(needle) ||
            s.why.toLowerCase().includes(needle)
        );

      rowsHost.innerHTML = list
        .map((s) => {
          const isOpen = openId === s.id;
          const isSeen = seen.has(s.id) || REDUCED_MOTION();
          const isBroken = s.status === "Shor-broken" || s.status === "Withdrawn";
          const stCls =
            isBroken || s.status === "Eliminated"
              ? "is-bad"
              : s.status.startsWith("FIPS") || s.status.startsWith("SP")
              ? "is-std"
              : "is-res";
          const isLat = s.fam === "Lattice";
          const quip =
            s.status === "Shor-broken"
              ? "Don't look at me. Shor already did."
              : s.status === "Withdrawn"
              ? "Withdrawn July 2026. Move along."
              : isLat
              ? "Structured lattice. AI found a (galactic) quantum attack, Nov 30."
              : s.fam === "Hash-based"
              ? "Just hashes. Sleeps fine at night."
              : s.fam === "Multivariate"
              ? "Small sigs, big keys, young math."
              : "NIST Round 2. Promising, not battle-tested.";
          const quipCls = isBroken ? "is-bad" : isLat ? "is-lat" : "is-safe";
          const latBadge = isLat
            ? `<span class="sig-q-badge" title="Structured-lattice assumption under fresh scrutiny (Nov 30, 2026)">?</span>`
            : "";
          const bytesNum = s.bytes ?? s.sig_bytes;
          const barColor = s.fam === "Classical" ? "#141413" : (bytesNum || 0) > 1232 ? "#FF5A1F" : "#1E7A4F";
          const szW = bytesNum != null ? logPct(bytesNum, 100, 100000) : "0%";
          const vfW = s.verify_ms != null ? logPct(s.verify_ms, 0.005, 500) : "0%";
          const bytesTxt = bytesNum != null ? fmtB(bytesNum) : "—";
          const srcTxt = s.src === "M3 PRO" ? "M3 PRO" : "LIT";
          return `<div class="st-row${isSeen ? " is-visible" : ""}${isOpen ? " is-open" : ""}${isBroken ? " is-bad-scheme" : ""}" data-sig="${E(s.id)}" style="--sz-w:${szW};--vf-w:${vfW}">
            <div class="st-row-main" data-toggle-sig="${E(s.id)}">
              <div style="display:flex;flex-direction:column;gap:2px;min-width:0">
                <span class="st-name">${E(s.short)}</span>
                <span class="st-alias st-alias-default">${E(s.alias)}</span>
                <span class="st-alias-quip ${quipCls}">${E(quip)}</span>
              </div>
              <span class="st-fam">${E(s.fam)}${latBadge}</span>
              <span class="st-badge ${stCls}">${E(s.status)}</span>
              <div class="st-bar-cell">
                <div class="st-bar-track">
                  <div class="st-bar-size" style="background:${barColor}"></div>
                  <div class="st-mtu-line"></div>
                </div>
                <span class="st-val">${bytesTxt}</span>
              </div>
              <div class="st-bar-cell">
                <div class="st-bar-track"><div class="st-bar-verify"></div></div>
                <span class="st-val">${fmtMs(s.verify_ms)}</span>
              </div>
              <span class="st-src">${srcTxt}</span>
            </div>
            <div class="st-row-mobile" data-toggle-sig="${E(s.id)}">
              <div class="st-mob-top">
                <div style="display:flex;flex-direction:column;gap:2px;min-width:0">
                  <span class="st-name" style="font-size:14px">${E(s.short)}</span>
                  <span class="st-alias st-alias-default" style="font-size:12px">${E(s.fam)} · ${E(s.alias)}</span>
                  <span class="st-alias-quip ${quipCls}" style="font-size:12px">${E(quip)}</span>
                </div>
                <span class="st-badge ${stCls}">${E(s.status)}</span>
              </div>
              <div class="st-mob-bars">
                <span>SIZE</span>
                <div class="st-bar-track"><div class="st-bar-size" style="background:${barColor}"></div></div>
                <span class="r" style="color:var(--ink);font-weight:500">${bytesTxt}</span>
                <span>VERIFY</span>
                <div class="st-bar-track"><div class="st-bar-verify"></div></div>
                <span class="r" style="color:var(--ink);font-weight:500">${fmtMs(s.verify_ms)}</span>
              </div>
            </div>
            ${isOpen ? renderDrawer(s) : ""}
          </div>`;
        })
        .join("");

      if (!REDUCED_MOTION() && "IntersectionObserver" in window) {
        io = new IntersectionObserver(
          (entries) => {
            entries.forEach((entry) => {
              if (!entry.isIntersecting) return;
              const row = entry.target;
              seen.add(row.dataset.sig);
              row.classList.add("is-visible");
              io.unobserve(row);
            });
          },
          { threshold: 0.25 }
        );
        rowsHost.querySelectorAll(".st-row").forEach((r) => {
          if (!seen.has(r.dataset.sig)) io.observe(r);
        });
      }
    }

    rowsHost.addEventListener("click", (ev) => {
      const hit = ev.target.closest("[data-toggle-sig]");
      if (!hit) return;
      const id = hit.dataset.toggleSig;
      openId = openId === id ? null : id;
      render();
    });

    render();
  }

  // ---------------- PAGE: HOME ----------------
  function initHome() {
    const d = window.PQ_HOME_DATA;
    const rd = window.PQ_READINESS_DATA;
    const sd = window.PQ_SIGNATURES_DATA;
    if (rd) initChainTable(rd.chains, rd.rubric);
    if (sd) initSigTable(sd.schemes, sd.families);

    // Fig 0 interactive footprint rows
    const figRows = document.querySelectorAll(".fig0-row");
    const figReadout = document.getElementById("fig0-readout");
    figRows.forEach((row) => {
      const activate = () => {
        figRows.forEach((r) => r.classList.remove("is-selected"));
        row.classList.add("is-selected");
        const bytes = Number(row.dataset.bytes);
        const mult = (bytes / 65).toFixed(1).replace(/\.0$/, "");
        const mtu = bytes <= 1232 ? "Fits inside 1,232 B Solana UDP MTU." : "Exceeds 1,232 B Solana MTU — requires Tx v1 (4,096 B) or SIMD-0742.";
        if (figReadout) {
          figReadout.textContent = `${row.dataset.label}: ${bytes.toLocaleString()} B (${mult}× ECDSA). ${mtu}`;
        }
      };
      row.addEventListener("click", activate);
      row.addEventListener("mouseenter", activate);
    });

    observeReveal(".gossip-bar-row");
  }

  // ---------------- PAGE: STARKS & ZK/TEE ----------------
  function initStarks() {
    const d = window.PQ_STARKS_DATA;
    if (!d) return;

    observeReveal(".eth-gossip-row");
    observeReveal(".bnb-row");

    // Committee Size Crossover Slider (N = 21 to 26,414)
    const slider = document.getElementById("xover-slider");
    const nValEl = document.getElementById("xover-n-val");
    const cardsHost = document.getElementById("xover-cards");
    const verdictEl = document.getElementById("xover-verdict");
    const presetBtns = document.querySelectorAll("[data-xover-n]");

    const sweep = d.leanvm_sweep || [];
    function interpLeanVm(n) {
      if (!sweep.length) return { proveMs: 1840, verifyMs: 11.22, proofKb: 254.8, mode: "tree" };
      if (n <= 1400) {
        if (n <= sweep[0].n) return { proveMs: sweep[0].prove_ms, verifyMs: sweep[0].verify_ms, proofKb: sweep[0].proof_kib, mode: "single leaf" };
        for (let i = 1; i < sweep.length; i++) {
          if (n <= sweep[i].n) {
            const a = sweep[i - 1], b = sweep[i];
            const t = (n - a.n) / (b.n - a.n);
            return {
              proveMs: a.prove_ms + t * (b.prove_ms - a.prove_ms),
              verifyMs: a.verify_ms + t * (b.verify_ms - a.verify_ms),
              proofKb: a.proof_kib + t * (b.proof_kib - a.proof_kib),
              mode: "single leaf STARK",
            };
          }
        }
      }
      // Subnet-collapsed 64-committee tree (6 merge levels @ 208 ms, root 248.8 KiB / 11.22 ms)
      const perLeaf = Math.ceil(n / 64);
      const leaf = interpLeanVm(perLeaf);
      return {
        proveMs: leaf.proveMs + 6 * 208,
        verifyMs: 11.22,
        proofKb: 248.8,
        mode: `64-committee tree (${perLeaf}/leaf)`,
      };
    }

    // Log slider 0..1000 mapped between 21 and 26414
    const N_MIN = 21, N_MAX = 26414;
    const posToN = (pos) => Math.round(Math.pow(10, Math.log10(N_MIN) + (pos / 1000) * (Math.log10(N_MAX) - Math.log10(N_MIN))));
    const nToPos = (n) => Math.round(((Math.log10(Math.max(N_MIN, Math.min(N_MAX, n))) - Math.log10(N_MIN)) / (Math.log10(N_MAX) - Math.log10(N_MIN))) * 1000);

    function renderCrossover(n) {
      if (!nValEl || !cardsHost) return;
      nValEl.textContent = `N = ${n.toLocaleString()} signers`;
      const bitsetB = Math.ceil(n / 8);
      const falcBytes = n * 666 + bitsetB;
      const mldsaBytes = n * 2420 + bitsetB;
      const stark = interpLeanVm(n);
      const starkBytes = stark.proofKb * 1024;
      const falcVerifyMs = (n * 0.0124) / 6; // 11-core scaled estimate vs raw 1t
      const maxBytes = Math.max(mldsaBytes, starkBytes, 260000);

      const items = [
        {
          name: "Raw FN-DSA-512 + Bitset",
          bytes: falcBytes,
          sub: `${fmtMs(n * 0.0124)} (1t) · ~${fmtMs(falcVerifyMs)} (11t)`,
          color: falcBytes <= starkBytes ? "#1E7A4F" : "#FF5A1F",
        },
        {
          name: "Raw ML-DSA-44 + Bitset",
          bytes: mldsaBytes,
          sub: `${fmtMs(n * 0.0429)} (1t) · ~${fmtMs((n * 0.0429) / 6)} (11t)`,
          color: "#FF5A1F",
        },
        {
          name: `leanVM STARK (${stark.mode})`,
          bytes: starkBytes,
          sub: `prove ${fmtMs(stark.proveMs)} · verify ${fmtMs(stark.verifyMs)}`,
          color: falcBytes > starkBytes ? "#1E7A4F" : "#55534C",
        },
      ];

      cardsHost.innerHTML = items
        .map((it) => {
          const w = Math.max(2, Math.min(100, (Math.log10(it.bytes) / Math.log10(maxBytes)) * 100)).toFixed(1);
          return `<div class="crossover-card">
            <span class="mono-kicker">${E(it.name)}</span>
            <span style="font:600 22px/1.1 var(--font-mono)">${fmtB(it.bytes)}</span>
            <div class="crossover-bar-track"><div class="crossover-bar-fill" style="width:${w}%;background:${it.color}"></div></div>
            <span class="mono muted" style="font-size:11.5px">${E(it.sub)}</span>
          </div>`;
        })
        .join("");

      if (verdictEl) {
        if (n < 280) {
          verdictEl.innerHTML = `<span class="orange-pill" style="background:var(--emerald);color:var(--bg)">RAW PQ WINS BELOW N ≈ 300</span> Raw Falcon-512 (${fmtB(falcBytes)}) is smaller and faster to verify than a ~${fmtB(starkBytes)} STARK proof (${fmtMs(stark.proveMs)} prove overhead).`;
        } else {
          verdictEl.innerHTML = `<span class="orange-pill">STARK CROSSOVER PASSED (N ≥ 300)</span> STARK proof (${fmtB(starkBytes)}) beats raw Falcon-512 (${fmtB(falcBytes)}) by <strong>${(falcBytes / starkBytes).toFixed(1)}×</strong> in wire bandwidth.`;
        }
      }
    }

    if (slider) {
      slider.addEventListener("input", () => {
        const n = posToN(Number(slider.value));
        presetBtns.forEach((b) => b.classList.toggle("is-active", Number(b.dataset.xoverN) === n));
        renderCrossover(n);
      });
      presetBtns.forEach((b) => {
        b.addEventListener("click", () => {
          const n = Number(b.dataset.xoverN);
          slider.value = String(nToPos(n));
          presetBtns.forEach((x) => x.classList.toggle("is-active", x === b));
          renderCrossover(n);
        });
      });
      renderCrossover(300);
    }

    // 1E Placement Explorer (architecture_models.json)
    const archBtns = document.getElementById("arch-btns");
    const archDetail = document.getElementById("arch-detail");
    if (archBtns && archDetail && d.archetypes) {
      function renderArch(id) {
        const a = d.archetypes.find((x) => x.id === id) || d.archetypes[0];
        const budget = Number(a.budget_hot_ms || 1000);
        const budgetPct = logPct(budget, 0.1, 100000, 1.5);
        const cards = a.architectures
          .map((m) => {
            const hot = Number(m.hot_path_ms || 0);
            const ok = hot <= budget;
            const tight = ok && hot > budget * 0.3;
            const stCls = ok ? (tight ? "is-tight" : "is-fits") : "is-breaks";
            const stTxt = ok ? (tight ? "TIGHT" : "FITS") : "BREAKS";
            const barCol = ok ? (tight ? "#E9A23B" : "#1E7A4F") : "#FF5A1F";
            const hw = logPct(Math.max(0.1, hot), 0.1, 100000, 1.5);
            const pqRaw = String(m.pq_status || "");
            const isPartial = pqRaw.toLowerCase().includes("partial");
            const isBroken = pqRaw.toLowerCase().includes("broken");
            const pqCls = isPartial ? "is-partial" : isBroken ? "is-broken" : "is-full";
            const pqTxt = isPartial ? "PARTIAL · ECDSA HW ROOT" : pqRaw.toUpperCase();
            return `<div class="arch-card">
              <div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start;flex-wrap:wrap">
                <strong style="font:600 14.5px/1.25 var(--font-sans)">${E(m.name)}</strong>
                <div style="display:flex;gap:6px;flex-wrap:wrap">
                  <span class="status-stamp ${stCls}">${stTxt}</span>
                  <span class="pq-outline-tag ${pqCls}">${E(pqTxt)}</span>
                </div>
              </div>
              <div class="mono muted" style="font-size:11.5px">${E(m.placement)}</div>
              <div style="display:flex;flex-direction:column;gap:5px;margin:2px 0">
                <div style="display:flex;justify-content:space-between;font:400 11px var(--font-mono);color:var(--muted)">
                  <span>HOT PATH (LOG)</span>
                  <span style="color:var(--ink);font-weight:600">${fmtMs(m.hot_path_ms)}</span>
                </div>
                <div class="arch-hot-track">
                  <div class="arch-hot-fill" style="width:${hw};background:${barCol}"></div>
                  <div class="arch-budget-tick" style="left:${budgetPct}" title="Hot budget: ${fmtMs(budget)}"></div>
                </div>
              </div>
              <div class="prover-kv"><span>Final</span><span>${fmtMs(m.finality_ms)}</span></div>
              <div class="prover-kv"><span>Wire</span><span>${fmtNum(m.cert_or_block_kb)} KB</span></div>
              <div class="prover-kv"><span>RAM</span><span>${fmtNum(m.peak_ram_mb)} MB</span></div>
              <div class="prover-kv"><span>Trust</span><span>${E(m.trust)}</span></div>
              <div class="prover-kv"><span>Slash</span><span>${E(m.slashing)}</span></div>
              <p style="margin:6px 0 0;font:400 12.5px/1.45 var(--font-sans);color:var(--ink-soft)">${E(m.note)}</p>
            </div>`;
          })
          .join("");
        archDetail.innerHTML = `<div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:14px">
          <span class="mono" style="font-size:12px">${E(a.subtitle)} · N=${a.n.toLocaleString()}, k=${a.k.toLocaleString()}</span>
          <span class="mono muted" style="font-size:12px">Hot budget ${a.budget_hot_ms.toLocaleString()} ms (┃) · Slot budget ${a.budget_slot_ms.toLocaleString()} ms</span>
        </div>
        <div class="arch-grid">${cards}</div>`;
      }

      archBtns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-aid]");
        if (!b) return;
        archBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("is-active", x === b));
        renderArch(b.dataset.aid);
      });
      renderArch(d.archetypes[0].id);
    }
  }

  // ---------------- PAGE: SIGNATURES ----------------
  function initSignatures() {
    const d = window.PQ_SIGNATURES_DATA;
    if (!d) return;

    initSigTable(d.schemes, d.families);

    // Scatter Inspector
    const inspector = document.getElementById("sig-inspector");
    const svg = document.getElementById("sig-scatter-svg");
    if (inspector && svg) {
      const byId = Object.fromEntries(d.schemes.map((s) => [s.id, s]));
      function showScheme(id) {
        const s = byId[id] || d.schemes[0];
        const stCls =
          s.status === "Shor-broken" || s.status === "Withdrawn" || s.status === "Eliminated"
            ? "is-bad"
            : s.status.startsWith("FIPS") || s.status.startsWith("SP")
            ? "is-std"
            : "is-res";
        inspector.innerHTML = `
          <div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start">
            <div>
              <div class="mono-kicker">SCHEME INSPECTOR</div>
              <h3 style="margin:4px 0 2px;font:600 18px var(--font-mono)">${E(s.short)}</h3>
              <div class="muted" style="font-size:12.5px">${E(s.name)}</div>
            </div>
            <span class="st-badge ${stCls}">${E(s.status)}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:8px;border-top:1px solid var(--grid);padding-top:10px;font:400 12px var(--font-mono)">
            <div><span class="muted">PK:</span> <b>${fmtNum(s.pk_bytes)} B</b></div>
            <div><span class="muted">Sig:</span> <b>${fmtNum(s.sig_bytes)} B</b></div>
            <div><span class="muted">PK+Sig:</span> <b>${fmtB(s.bytes)}</b></div>
            <div><span class="muted">Verify:</span> <b>${fmtMs(s.verify_ms)}</b></div>
            <div><span class="muted">Sign:</span> <b>${fmtMs(s.sign_ms)}</b></div>
            <div><span class="muted">Source:</span> <b>${E(s.src)}</b></div>
          </div>
          <div style="font:400 13px/1.5 var(--font-sans);color:var(--ink-soft)">${E(s.why)}</div>
          <div class="sandstone-note" style="padding:10px 12px;font-size:12.5px">${E(s.adoption)}</div>
          <div class="mono muted" style="font-size:11px">Click any dot on the chart to lock · ${s.bytes <= 1232 ? "Fits Solana 1,232 B MTU" : "Exceeds 1,232 B Solana MTU"}</div>
        `;
        svg.querySelectorAll(".scatter-dot").forEach((c) => {
          c.setAttribute("r", c.dataset.sid === s.id ? "8" : "5.5");
        });
      }

      svg.addEventListener("mouseover", (ev) => {
        const dot = ev.target.closest(".scatter-dot");
        if (dot) showScheme(dot.dataset.sid);
      });
      svg.addEventListener("click", (ev) => {
        const dot = ev.target.closest(".scatter-dot");
        if (dot) showScheme(dot.dataset.sid);
      });
      showScheme("fn_dsa_512");
    }
  }

  // ---------------- PAGE: CHAINS IMPACT ----------------
  function initChainsImpact() {
    const d = window.PQ_CHAINS_DATA;
    if (!d) return;

    const resBtns = document.getElementById("res-chain-btns");
    const resDetail = document.getElementById("res-chain-detail");
    const SCHEME_ORDER = [
      "falcon_512",
      "ml_dsa_44",
      "ml_dsa_65",
      "slh_dsa_128s",
      "lean_xmss",
      "mayo_1",
      "sqisign",
      "lemur",
      "stark_agg",
    ];

    function renderResChain(cid) {
      const c = d.resource_chains.find((x) => x.chain_id === cid) || d.resource_chains[0];
      const rows = SCHEME_ORDER.map((sk) => {
        const s = c.schemes[sk];
        if (!s) return "";
        const sev = Number(s.composite_domino_severity || 0);
        const sevCol = sev >= 75 ? "#FF5A1F" : sev >= 45 ? "#C99A1A" : "#1E7A4F";
        const mtuNote = s.packet_or_mtu_blocked_note
          ? `<div style="color:var(--orange-dark);font:500 11px var(--font-mono);margin-top:3px">▲ ${E(s.packet_or_mtu_blocked_note)}</div>`
          : "";
        return `<tr>
          <td>
            <div style="font:600 13px var(--font-mono)">${E(s.scheme_label)}</div>
            <div style="font:400 11.5px var(--font-sans);color:var(--muted)">${E(s.native_breakdown || "")}</div>
            ${mtuNote}
          </td>
          <td class="mono r">${fmtNum(s.native_verify_cost)}</td>
          <td class="mono r">${fmtNum(s.tx_footprint_x)}×</td>
          <td class="mono r">${fmtNum(s.block_compute_pct)}%</td>
          <td class="mono r">${fmtNum(s.effective_tps_multiplier)}×</td>
          <td class="mono r">${fmtNum(s.consensus_bw_storage_x)}×</td>
          <td>
            <div class="sev-track"><div class="sev-fill" style="--sev-w:${Math.min(100, sev)}%;background:${sevCol}"></div></div>
            <span class="mono" style="font-weight:600">${sev}</span>
          </td>
        </tr>`;
      }).join("");

      resDetail.innerHTML = `<div class="workbench-panel">
        <div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline">
          <h3 style="margin:0;font:600 22px var(--font-sans);letter-spacing:-0.02em">${E(c.name)} <span class="mono muted" style="font-size:13px">(${E(c.category)})</span></h3>
          <span class="mono muted" style="font-size:12px">Block time: ${c.block_time_s} s · Current: ${E(c.current_sig_scheme)} (${c.current_sig_bytes} B)</span>
        </div>
        <div class="wb-summary-grid">
          <div class="wb-stat"><span class="mono-kicker">Native Resource Unit</span><span style="font:500 13.5px/1.4 var(--font-sans)">${E(c.native_resource_unit)}</span></div>
          <div class="wb-stat"><span class="mono-kicker">Block / Tx Ceiling</span><span style="font:500 13.5px/1.4 var(--font-mono)">${E(c.block_resource_ceiling_label)}</span></div>
          <div class="wb-stat"><span class="mono-kicker">Packet / Cell Constraint</span><span style="font:500 13.5px/1.4 var(--font-sans)">${E(c.packet_or_cell_constraint)}</span></div>
        </div>
        <div class="sandstone-note" style="padding:12px 14px"><span class="sand-kicker">DOMINO BOTTLENECK SUMMARY</span><p>${E(c.domino_bottleneck_summary)}</p></div>
        <div class="wb-table-wrap">
          <table class="wb-table">
            <thead>
              <tr>
                <th>PQ Scheme &amp; Native Breakdown</th>
                <th class="r">Verify Cost</th>
                <th class="r">Tx Size ×</th>
                <th class="r">Block %</th>
                <th class="r">TPS Mult</th>
                <th class="r">Cons BW ×</th>
                <th>Severity (0–100)</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>`;

      // Animate severity bars
      requestAnimationFrame(() => {
        resDetail.querySelectorAll(".sev-fill").forEach((el) => el.classList.add("is-visible"));
      });
    }

    if (resBtns && resDetail) {
      resBtns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-cid]");
        if (!b) return;
        resBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("is-active", x === b));
        renderResChain(b.dataset.cid);
      });
      renderResChain(d.resource_chains[0].chain_id);
    }

    // 3C: 10-chain Network Implications Explorer
    const netBtns = document.getElementById("net-chain-btns");
    const netDetail = document.getElementById("net-chain-detail");
    const SCHED_LABELS = { fits: "FITS", tight: "TIGHT", breaks: "BREAKS" };

    function renderNetChain(nid) {
      const n = d.network_chains.find((x) => x.id === nid) || d.network_chains[0];
      const recT = String(n.recommended_trustless_pq || "").toLowerCase();
      const recH = String(n.recommended_hybrid || "").toLowerCase();
      const rows = n.methods
        .map((m) => {
          const lblLower = String(m.label || "").toLowerCase();
          const isTrustless =
            (recT.includes("leanvm") && lblLower.includes("leanvm")) ||
            (recT.includes("two-track") && lblLower.includes("two-track")) ||
            (recT.includes("lemur") && lblLower.includes("lemur")) ||
            (recT.includes("falcon") && lblLower.includes("raw falcon") && !recT.includes("two-track"));
          const isHybrid =
            (recH.includes("zk + tee") && lblLower.includes("zk + tee")) ||
            (recH.includes("multi-tee") && lblLower.includes("multi-tee"));
          const mark = isTrustless ? "★ " : isHybrid ? "◆ " : "";
          const rowCls = isTrustless ? "net-row-trustless" : "";

          if (m.applicable === false) {
            return `<tr class="${rowCls}">
              <td>
                <div style="font:600 13px var(--font-mono)">${mark}${E(m.label)}</div>
                <div style="font:400 11.5px var(--font-sans);color:var(--muted)">${E(m.note || "")}</div>
              </td>
              <td colspan="5" class="mono muted" style="font-size:12px">N/A · ${E(m.na_reason || "Not applicable at this validator count")}</td>
              <td style="font:400 12px var(--font-sans)">${E(m.pq_rating || "")}</td>
            </tr>`;
          }

          const st = m.schedule_status || "fits";
          const stCls = st === "fits" ? "is-fits" : st === "tight" ? "is-tight" : "is-breaks";
          const pqStr = String(m.pq_rating || "");
          const pqCol = pqStr.toLowerCase().includes("broken")
            ? "var(--orange-dark)"
            : pqStr.toLowerCase().includes("partial")
            ? "var(--amber-text)"
            : "var(--emerald)";
          return `<tr class="${rowCls}">
            <td>
              <div style="font:600 13px var(--font-mono)">${mark}${E(m.label)}</div>
              <div style="font:400 11.5px var(--font-sans);color:var(--muted)">${E(m.note || "")}</div>
            </td>
            <td class="mono r">${fmtB(m.cert_bytes)} <span class="muted">(${fmtNum(m.vs_today_cert_x)}×)</span></td>
            <td class="mono r">${fmtNum(m.node_bw_tb_year)} TB/yr</td>
            <td class="mono r">${fmtNum(m.raw_cert_storage_gb_year)} GB/yr</td>
            <td class="mono r">${fmtMs(m.hot_path_ms)} <span class="muted">(${fmtNum(m.hot_pct_of_budget)}%)</span></td>
            <td><span class="status-stamp ${stCls}">${E(SCHED_LABELS[st] || st)}</span></td>
            <td style="font:500 12px var(--font-sans);color:${pqCol}">${E(pqStr)}</td>
          </tr>`;
        })
        .join("");

      netDetail.innerHTML = `<div class="workbench-panel">
        <div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline">
          <h3 style="margin:0;font:600 22px var(--font-sans)">${E(n.name)} <span class="mono muted" style="font-size:13px">(${n.n.toLocaleString()} validators · k=${n.k.toLocaleString()})</span></h3>
          <span class="mono muted" style="font-size:12px">${E(n.budget_label)} · Today: ${E(n.today_scheme)}</span>
        </div>
        <div class="wb-pick-row">
          <span class="wb-pick-trustless">★ TRUSTLESS PICK · ${E(n.recommended_trustless_pq)}</span>
          <span class="wb-pick-hybrid">◆ HYBRID PICK · ${E(n.recommended_hybrid)}</span>
        </div>
        <div class="wb-summary-grid">
          <div class="wb-stat"><span class="mono-kicker">Recommended Trustless PQ</span><span style="font:500 13.5px/1.4 var(--font-sans)">${E(n.recommended_trustless_pq)}</span></div>
          <div class="wb-stat"><span class="mono-kicker">Recommended Hybrid</span><span style="font:500 13.5px/1.4 var(--font-sans)">${E(n.recommended_hybrid)}</span></div>
          <div class="wb-stat"><span class="mono-kicker">Baseline Cert &amp; Disk</span><span style="font:500 13.5px/1.4 var(--font-mono)">${fmtB(n.today_cert_bytes)} · ${fmtNum(n.today_annual_storage_gb)} GB/yr</span></div>
        </div>
        <div class="wb-table-wrap">
          <table class="wb-table">
            <thead>
              <tr>
                <th>Aggregation / Signature Method</th>
                <th class="r">Cert Size</th>
                <th class="r">Node BW</th>
                <th class="r">Cert Storage</th>
                <th class="r">Hot Latency</th>
                <th>Schedule</th>
                <th>PQ Rating</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>`;
    }

    if (netBtns && netDetail) {
      netBtns.addEventListener("click", (ev) => {
        const b = ev.target.closest("button[data-nid]");
        if (!b) return;
        netBtns.querySelectorAll("button").forEach((x) => x.classList.toggle("is-active", x === b));
        renderNetChain(b.dataset.nid);
      });
      renderNetChain(d.network_chains[0].id);
    }
  }

  // ---------------- PAGE: READINESS ----------------
  function initReadiness() {
    const rd = window.PQ_READINESS_DATA;
    if (rd) initChainTable(rd.chains, rd.rubric);
  }

  // ---------------- PAGE: PLAYBOOK ----------------
  function initPlaybook() {
    const d = window.PQ_PLAYBOOK_DATA;
    if (!d) return;

    const btnsHost = document.getElementById("pb-role-btns");
    const boxHost = document.getElementById("pb-checklist-box");
    const STORAGE_KEY = "pq-ready-checklist-v1";

    let checked = {};
    try {
      checked = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}") || {};
    } catch (_) {
      checked = {};
    }

    const params = new URLSearchParams(window.location.search);
    let activeRole = params.get("role") || d.roles[0].id;
    if (!d.roles.some((r) => r.id === activeRole)) activeRole = d.roles[0].id;

    function save() {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(checked));
      } catch (_) {}
    }

    function render() {
      const role = d.roles.find((r) => r.id === activeRole) || d.roles[0];
      btnsHost.querySelectorAll("button[data-rid]").forEach((b) => {
        b.classList.toggle("is-active", b.dataset.rid === role.id);
      });

      const doneCount = role.items.filter((it) => !!checked[it.id]).length;
      const itemsHtml = role.items
        .map((it) => {
          const isDone = !!checked[it.id];
          const priCls = it.priority === "NOW" ? "is-bad" : it.priority === "NEXT" ? "is-std" : "is-res";
          return `<label class="pb-check-item${isDone ? " is-done" : ""}" data-item-id="${E(it.id)}">
            <input type="checkbox" ${isDone ? "checked" : ""}>
            <div>
              <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:4px">
                <span class="st-badge ${priCls}">${E(it.priority)}</span>
                <span class="pb-item-title" style="font:500 15.5px/1.4 var(--font-sans)">${E(it.title)}</span>
                <span class="mono muted" style="font-size:11.5px">· ${E(it.src)}</span>
              </div>
              <div style="font:400 13.5px/1.5 var(--font-sans);color:var(--ink-soft)">${E(it.detail)}</div>
            </div>
          </label>`;
        })
        .join("");

      boxHost.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:8px">
          <span class="mono-kicker">${E(role.k)} · ${E(role.label)} · PRIORITIZED CHECKLIST</span>
          <div style="display:flex;gap:12px;align-items:center">
            <span class="mono" style="font-size:12px;font-weight:600">${doneCount} / ${role.items.length} completed</span>
            <button type="button" id="pb-reset" class="sm-rules-toggle">Reset checks</button>
          </div>
        </div>
        <p style="margin:0 0 8px;font:400 14px/1.5 var(--font-sans);color:var(--muted)">${E(role.summary)}</p>
        ${itemsHtml}
      `;
    }

    btnsHost?.addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-rid]");
      if (!b) return;
      activeRole = b.dataset.rid;
      render();
    });

    boxHost?.addEventListener("change", (ev) => {
      const lbl = ev.target.closest(".pb-check-item");
      if (!lbl) return;
      checked[lbl.dataset.itemId] = !!ev.target.checked;
      save();
      render();
    });

    boxHost?.addEventListener("click", (ev) => {
      if (ev.target.id === "pb-reset") {
        const role = d.roles.find((r) => r.id === activeRole);
        if (role) role.items.forEach((it) => delete checked[it.id]);
        save();
        render();
      }
    });

    render();
  }

  document.addEventListener("DOMContentLoaded", () => {
    const backdropCtrl = initBackdrop();
    initHeader();
    initInfoPopovers();
    initToolkit(backdropCtrl);
    initScoreMethods();

    const page = document.body.dataset.page;
    if (page === "overview") initHome();
    if (page === "starks") initStarks();
    if (page === "signatures") initSignatures();
    if (page === "impact") initChainsImpact();
    if (page === "readiness") initReadiness();
    if (page === "playbook") initPlaybook();
  });
})();
"""
    (SITE_ROOT / "assets" / "app.js").write_text(js)


def build_scatter_svg(sig_rows: list[dict[str, Any]]) -> str:
    # Log-log SVG: X = 100 B .. 300,000 B; Y = 0.005 ms (5 us) .. 1,000 ms (1 s)
    w, h = 760, 440
    pl, pr, pt, pb = 62, 24, 24, 48
    pw, ph = w - pl - pr, h - pt - pb
    x0, x1 = math.log10(100), math.log10(300000)
    y0, y1 = math.log10(0.005), math.log10(1000)

    def sx(b: float) -> float:
        return pl + (math.log10(max(100, b)) - x0) / (x1 - x0) * pw

    def sy(ms: float) -> float:
        return pt + ph - (math.log10(max(0.005, ms)) - y0) / (y1 - y0) * ph

    fc = {
        "Lattice": "#FF5A1F",
        "Hash-based": "#1E7A4F",
        "Multivariate": "#C99A1A",
        "Code / MPCitH / Isogeny": "#6B5BD6",
        "Classical": "#141413",
    }

    x_1232 = sx(1232)
    x_4096 = sx(4096)

    xticks = [(100, "100 B"), (1000, "1 KB"), (10000, "10 KB"), (100000, "100 KB")]
    yticks = [(0.01, "10µs"), (0.1, "100µs"), (1, "1ms"), (10, "10ms"), (100, "100ms"), (1000, "1s")]

    grid_lines = []
    for xv, xl in xticks:
        gx = sx(xv)
        grid_lines.append(f'<line x1="{gx:.1f}" y1="{pt}" x2="{gx:.1f}" y2="{pt+ph}" stroke="#E1DDD2" stroke-width="1"/>')
        grid_lines.append(f'<text x="{gx:.1f}" y="{pt+ph+18}" text-anchor="middle" font-family="Geist Mono, monospace" font-size="11" fill="#55534C">{xl}</text>')
    for yv, yl in yticks:
        gy = sy(yv)
        grid_lines.append(f'<line x1="{pl}" y1="{gy:.1f}" x2="{pl+pw}" y2="{gy:.1f}" stroke="#E1DDD2" stroke-width="1"/>')
        grid_lines.append(f'<text x="{pl-8}" y="{gy+4:.1f}" text-anchor="end" font-family="Geist Mono, monospace" font-size="11" fill="#55534C">{yl}</text>')

    dots = []
    labels = []
    for s in sig_rows:
        if s["bytes"] is None or s["verify_ms"] is None:
            continue
        cx, cy = sx(s["bytes"]), sy(s["verify_ms"])
        col = fc.get(s["fam"], "#141413")
        is_m3 = s["src"] == "M3 PRO"
        if is_m3:
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8.5" fill="none" stroke="#141413" stroke-width="1.5"/>')
        dots.append(
            f'<circle class="scatter-dot" data-sid="{E(s["id"])}" cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{col}" stroke="#FBFAF6" stroke-width="1.5"><title>{E(s["short"])} · {s["bytes"]:,} B · {s["verify_ms"]} ms</title></circle>'
        )
        if s["short"] in SCATTER_LABEL_NAMES:
            if s["short"] == "leanXMSS-Keccak":
                dx, dy, anch = -11, -10, "end"
            else:
                dx = -8 if cx > w - 130 else 10
                anch = "end" if cx > w - 130 else "start"
                dy = -9 if s["short"] in ("SLH-DSA-128f", "Lemur") else 4
            labels.append(
                f'<text x="{cx+dx:.1f}" y="{cy+dy:.1f}" text-anchor="{anch}" font-family="Geist Mono, monospace" font-size="10.5" font-weight="500" fill="#141413" pointer-events="none">{E(s["short"])}</text>'
            )

    return f"""<svg id="sig-scatter-svg" viewBox="0 0 {w} {h}" role="img" aria-label="Log-log scatter plot of PQ signature PK plus signature bytes versus single verify latency">
  <rect x="{pl}" y="{pt}" width="{x_1232 - pl:.1f}" height="{ph}" fill="rgba(30,122,79,0.08)"/>
  <rect x="{x_1232:.1f}" y="{pt}" width="{x_4096 - x_1232:.1f}" height="{ph}" fill="rgba(30,122,79,0.04)"/>
  <line x1="{x_1232:.1f}" y1="{pt}" x2="{x_1232:.1f}" y2="{pt+ph}" stroke="#1E7A4F" stroke-dasharray="4 3"/>
  <line x1="{x_4096:.1f}" y1="{pt}" x2="{x_4096:.1f}" y2="{pt+ph}" stroke="#9C998E" stroke-dasharray="4 3"/>
  <text x="{pl+6}" y="{pt+14}" font-family="Geist Mono, monospace" font-size="10" font-weight="500" fill="#1E7A4F">≤1,232 B SOLANA MTU</text>
  <text x="{x_1232+6:.1f}" y="{pt+14}" font-family="Geist Mono, monospace" font-size="10" font-weight="500" fill="#55534C">≤4,096 B TX v1</text>
  {''.join(grid_lines)}
  <line x1="{pl}" y1="{pt}" x2="{pl}" y2="{pt+ph}" stroke="#141413" stroke-width="1"/>
  <line x1="{pl}" y1="{pt+ph}" x2="{pl+pw}" y2="{pt+ph}" stroke="#141413" stroke-width="1"/>
  {''.join(dots)}
  {''.join(labels)}
  <text x="{pl+pw}" y="{h-6}" text-anchor="end" font-family="Geist Mono, monospace" font-size="10" fill="#55534C">PK + SIG BYTES (LOG) →</text>
  <text x="{pl}" y="14" font-family="Geist Mono, monospace" font-size="10" fill="#55534C">↑ VERIFY LATENCY (LOG)</text>
</svg>"""


def write_all() -> None:
    rd = load_json("top100_pq_readiness.json")
    dm = load_json("resource_domino_model.json")
    sa = load_json("stark_aggregation_deep_dive.json")
    enc = load_json("pq_signature_encyclopedia.json")
    rb = load_json("raw_pq_bench.json")
    leanvm = load_json("leanvm_bench.json")
    am = load_json("architecture_models.json")
    ni = load_json("network_implications.json")
    sp = load_json("starknet_paradex_audit.json")

    data_dir = SITE_ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    sm = rd["metadata"]["summary_metrics"]
    chains_norm = []
    for c in rd["chains"]:
        cat = "L1" if c["layer"] == "L1" else (c.get("l2_category") or "L2")
        chains_norm.append({
            "name": c["name"],
            "layer": c["layer"],
            "cat": cat,
            "S": c["standalone_score"],
            "rawS": c.get("raw_standalone_score", c["standalone_score"]),
            "capped": bool(c.get("weakest_link_capped")),
            "capReason": c.get("weakest_link_reason") or "",
            "E": c["effective_score"],
            "W": c["what_if_pq_l1_score"],
            "penalty": c.get("l1_dependency_penalty", 0),
            "reasons": c.get("l1_dependency_reasons", []),
            "sub": c.get("subscores"),
            "gaps": c.get("key_gaps", []),
            "strengths": c.get("strengths", []),
            "potential": c.get("full_pq_maturity_potential"),
            "pairing": c.get("proof_system") == "snark_pairing",
        })

    by_name = {c["name"]: c for c in rd["chains"]}

    readiness_bundle = {
        "chains": chains_norm,
        "rubric": RUBRIC,
        "summary": sm,
    }
    (data_dir / "readiness_data.js").write_text(
        "window.PQ_READINESS_DATA = " + json.dumps(readiness_bundle, separators=(",", ":")) + ";\n"
    )

    # Signatures bundle (45 schemes)
    sig_rows = []
    for s in enc["schemes"]:
        short, alias = short_sig_name(s["name"])
        sig_rows.append({
            "id": s["id"],
            "name": s["name"],
            "short": short,
            "alias": alias or s["family"],
            "fam": map_sig_family(s["family"]),
            "raw_fam": s["family"],
            "status": short_status_badge(s),
            "nist_status": s["nist_status"],
            "pk_bytes": s["pk_bytes"],
            "sig_bytes": s["sig_bytes"],
            "bytes": s["pk_plus_sig_bytes"],
            "sign_ms": s["sign_ms"],
            "verify_ms": s["verify_ms"],
            "src": "M3 PRO" if s["timing_provenance"] == "measured_m3_pro" else "LIT",
            "stateful": bool(s.get("stateful")),
            "zk_friendliness": s.get("zk_friendliness", "—"),
            "assumption": s.get("assumption", ""),
            "agg_note": s.get("agg_proof_bytes_note", ""),
            "adoption": s.get("blockchain_adoption_or_viability", ""),
            "why": s.get("why_used_or_rejected", ""),
            "featured": 1 if s["id"] in FEATURED_SIG_IDS else 0,
        })

    sig_families = ["All", "Lattice", "Hash-based", "Multivariate", "Code / MPCitH / Isogeny", "Classical"]
    sig_bundle = {"schemes": sig_rows, "families": sig_families}
    (data_dir / "signatures_data.js").write_text(
        "window.PQ_SIGNATURES_DATA = " + json.dumps(sig_bundle, separators=(",", ":")) + ";\n"
    )

    # Home bundle
    home_bundle = {"summary": sm}
    (data_dir / "home_data.js").write_text(
        "window.PQ_HOME_DATA = " + json.dumps(home_bundle, separators=(",", ":")) + ";\n"
    )

    # Stark & ZK bundle
    leanvm_sweep = [
        {
            "n": r["n"],
            "prove_ms": round(r["proving_time_ms"], 1),
            "verify_ms": round(r["verifying_ms"], 2),
            "proof_kib": round(r["proof_size_kib"], 1),
        }
        for r in leanvm["xmss_sweep_11t"]
    ]
    starks_bundle = {
        "leanvm_sweep": leanvm_sweep,
        "archetypes": am["archetypes"],
        "zk_insertion_points": am["zk_insertion_points"],
    }
    (data_dir / "stark_zk_data.js").write_text(
        "window.PQ_STARKS_DATA = " + json.dumps(starks_bundle, separators=(",", ":")) + ";\n"
    )

    # Chains Impact bundle (17 resource chains + 10 network chains)
    chains_bundle = {"resource_chains": dm["chains"], "network_chains": ni["chains"]}
    (data_dir / "chains_impact_data.js").write_text(
        "window.PQ_CHAINS_DATA = " + json.dumps(chains_bundle, separators=(",", ":")) + ";\n"
    )

    # Playbook bundle
    eth_sc = sa["ethereum_64_committee_walkthrough"]["scenarios"]
    naive_lvm = eth_sc["naive_per_aggregator_stark"]
    tree_lvm = eth_sc["subnet_collapsed_1_per_committee_plus_tree_recursion"]["backend_comparison"]["leanvm_gf2_128_keccak_gkr_whir"]
    bnb_cmp = sa["bnb_contrast_walkthrough"]["scheme_comparison_n21"]

    playbook_bundle = {
        "roles": [
            {
                "id": "users",
                "k": "A",
                "label": "Holders & Funds",
                "summary": "Exposure depends on whether your address reveals its raw public key before spend and whether smart/abstracted accounts exist.",
                "items": [
                    {
                        "id": "u1",
                        "priority": "NOW",
                        "title": "Stop reusing addresses on Hash-Hidden PK chains",
                        "detail": "Bitcoin, Ethereum, Sui, and Starknet shield fresh unspent addresses behind address hashes until first spend. Chains with Exposed PK defaults (Solana, Algorand, NEAR, Stellar) expose Ed25519 keys immediately.",
                        "src": "rubric · PK exposure",
                    },
                    {
                        "id": "u2",
                        "priority": "NOW",
                        "title": "Audit L2 custody and canonical bridge assumptions end to end",
                        "detail": f"Across 50 audited L2s, standalone readiness averages {sm['avg_l2_standalone']}/100, while effective readiness averages {sm['avg_l2_effective']}/100 due to Ethereum L1 BLS consensus, EIP-4844 KZG blobs, and ECDSA bridges.",
                        "src": "top-100 audit",
                    },
                    {
                        "id": "u3",
                        "priority": "NEXT",
                        "title": "Rotate to opt-in PQ accounts where live on mainnet",
                        "detail": f"Live mainnet PQ accounts exist on QRL ({by_name['QRL']['effective_score']}/100), Nervos CKB ({by_name['Nervos CKB']['effective_score']}/100), Algorand ({by_name['Algorand']['effective_score']}/100), NEAR, Stellar, and Bittensor; Starknet and Sui support Falcon/ML-DSA via AA/devnet paths.",
                        "src": "top-100 audit",
                    },
                    {
                        "id": "u4",
                        "priority": "NEXT",
                        "title": "Prefer smart/native AA vaults over static bare EOAs",
                        "detail": "Native AA wallets can rotate verification keys from ECDSA to Falcon-512 without changing contract identity or migrating assets.",
                        "src": "Module 04",
                    },
                    {
                        "id": "u5",
                        "priority": "NOW",
                        "title": "Review BN254-based privacy pools and rotate exposed keys",
                        "detail": "Per the EF's Dec 6, 2026 advisory, BN254 should be treated as insecure even classically; rotate to fresh addresses on every spend (Drake, Dec 3).",
                        "src": "threat board · EF Dec 6 · Drake Dec 3",
                    },
                ],
            },
            {
                "id": "l1",
                "k": "B",
                "label": "L1 Core Devs",
                "summary": "Committee scale dictates the optimal design: raw PQ signatures below N ≈ 300, subnet-collapsed STARK trees at N ≥ 1,000.",
                "items": [
                    {
                        "id": "l1_1",
                        "priority": "NOW",
                        "title": "Raise packet/transaction byte caps and ship PQ precompiles",
                        "detail": "Raw Falcon-512 (1,563 B wire) and ML-DSA-44 (3,732 B wire) exceed Solana's 1,232 B legacy UDP MTU and cost 1.4M Solidity gas on Ethereum without Tx v1 (4,096 B) / SIMD-0742 (8,192 B) and EIP-8051/8052 precompiles.",
                        "src": "Module 03",
                    },
                    {
                        "id": "l1_2",
                        "priority": "NOW",
                        "title": "Deploy STARK aggregation only above N ≈ 300 with tree merging",
                        "detail": f"On Ethereum (64 committees), naive 819-agg leanVM STARKs fail 4,000 ms verify ({naive_lvm['verification_ms']['leanvm_819_unique_aggs_sequential_ms']:,.0f} ms) and gossip ({naive_lvm['wire_bytes_per_slot']['leanvm_819_node_mb_slot']} MB/slot). Tree merging verifies in {tree_lvm['verification_root_proof_m3pro_ms']} ms with {tree_lvm['global_agg_topic_1_root_reach1_mb_slot']} MB gossip. On BNB (n=21, 0.45s), raw Falcon-512 takes {bnb_cmp['raw_falcon_512']['share_of_450ms_block_pct']}% of block vs {bnb_cmp['leanvm_xmss_stark_rate2']['share_of_450ms_block_pct']}% leanVM.",
                        "src": "Module 01",
                    },
                    {
                        "id": "l1_3",
                        "priority": "ROADMAP",
                        "title": "Migrate L1 consensus and DA away from BLS12-381 / KZG",
                        "detail": "KZG blob commitments and BN254/BLS12-381 pairings are Shor-broken and cap downstream rollups; replace them with hash-based FRI/WHIR over Keccak-256 or BLAKE2s.",
                        "src": "Module 01 · rubric",
                    },
                    {
                        "id": "l1_4",
                        "priority": "NEXT",
                        "title": "Hedge structured lattices with a hash-based (SLH-DSA / XMSS) path",
                        "detail": "Anthropic's Nov 30 lattice results are impractical at standard sizes, but keeping a hash-based fallback ensures resilience without emergency hard forks.",
                        "src": "threat board · lattice ?",
                    },
                ],
            },
            {
                "id": "l2",
                "k": "C",
                "label": "L2 Rollup Teams",
                "summary": "Hash-based STARK provers lead L2 readiness, but end-to-end PQ guarantees require retiring pairing wrappers, EC tries, and ECDSA bridges.",
                "items": [
                    {
                        "id": "l2_1",
                        "priority": "NOW",
                        "title": "Verify proofs with pure FRI/WHIR on L1; drop BN254 Groth16/Plonk wrappers",
                        "detail": "12 audited ZK rollups wrap PQ-sound STARKs in BN254 Groth16/Plonk L1 verifiers; the EF flagged BN254 as classically unsafe on Dec 6, 2026. Follow Starknet's SHARP FRI-on-L1 or Polygon Miden's hash-based model.",
                        "src": "threat board · EF Dec 6 · Module 01",
                    },
                    {
                        "id": "l2_2",
                        "priority": "NOW",
                        "title": "Execute EC-trie migrations (Pedersen -> BLAKE2s-256) and use state diffs for DA",
                        "detail": "Incompressible PQ signatures inflate Arbitrum/OP/Base L1 blob DA 10.2×–120.9×. State-diff DA avoids per-sig blob blowup while retiring legacy Pedersen EC tries and L1_HANDLER hashes.",
                        "src": "Module 03 · Starknet audit",
                    },
                    {
                        "id": "l2_3",
                        "priority": "NEXT",
                        "title": "Upgrade sequencer BFT keys and prepare PQ L1 / Vault dual-settlement",
                        "detail": f"Settling on a hash-based PQ L1 lifts average L2 effective readiness immediately from {sm['avg_l2_effective']} to {sm['avg_l2_what_if_pq_l1']}/100 (Miden {by_name['Polygon Miden']['effective_score']}→{by_name['Polygon Miden']['what_if_pq_l1_score']}, Starknet {by_name['Starknet']['effective_score']}→{by_name['Starknet']['what_if_pq_l1_score']}, Paradex {by_name['Paradex']['effective_score']}→{by_name['Paradex']['what_if_pq_l1_score']}).",
                        "src": "top-100 audit",
                    },
                ],
            },
            {
                "id": "wallets",
                "k": "D",
                "label": "Wallet / SDK Maintainers",
                "summary": "User adoption depends on making PQ smart-account signers default presets and respecting strict hardware backup and RAM constraints.",
                "items": [
                    {
                        "id": "w1",
                        "priority": "NOW",
                        "title": "Promote Falcon-512 / ML-DSA AA presets to first-class defaults",
                        "detail": "Even where native AA already supports Falcon-512 verification (e.g., Starknet OpenZeppelin presets and starknet.js Falcon512Signer), consumer wallets still default to classical ECDSA.",
                        "src": "Starknet audit",
                    },
                    {
                        "id": "w2",
                        "priority": "NOW",
                        "title": "Exclude withdrawn or parameter-flawed schemes from SDKs",
                        "detail": "Do not ship HAWK (withdrawn July 2026) or Chipmunk CCS'23 parameter sets; standardize on NIST FIPS 204/205/206 or audited XMSS profiles.",
                        "src": "Module 02",
                    },
                    {
                        "id": "w3",
                        "priority": "NOW",
                        "title": "Replace Pedersen helpers for addresses and storage slots in SDK defaults",
                        "detail": "Deprecate STARK-curve Pedersen address/storage helpers in favor of versioned BLAKE2s-256 derivation.",
                        "src": "SDK posture",
                    },
                    {
                        "id": "w4",
                        "priority": "ROADMAP",
                        "title": "Engineer fail-safe monotonic state UX for XMSS and mobile Circle STARKs",
                        "detail": "Stateful hash signatures (leanXMSS / LMS) require strict monotonic counters to avoid one-time key reuse; Stwo M31 runs inside ~2.1 GiB RAM for client-side proving.",
                        "src": "Module 01 · Module 02",
                    },
                    {
                        "id": "w5",
                        "priority": "NEXT",
                        "title": "Offer a hash-based signer as a hedge against lattice surprises",
                        "detail": "Keep SLH-DSA / XMSS signer presets ready alongside ML-DSA and Falcon-512.",
                        "src": "threat board · lattice ?",
                    },
                ],
            },
        ]
    }
    (data_dir / "playbook_data.js").write_text(
        "window.PQ_PLAYBOOK_DATA = " + json.dumps(playbook_bundle, separators=(",", ":")) + ";\n"
    )

    # ---------------- 1. INDEX.HTML (PQ Tracker.dc.html) ----------------
    fig0_specs = [
        ("ECDSA", 65, "sig · pk recovered", "#141413"),
        ("FN-DSA-512", 1563, "FIPS 206", "#FF5A1F"),
        ("ML-DSA-44", 3732, "FIPS 204", "#FF5A1F"),
        ("SLH-DSA-128s", 7888, "FIPS 205", "#FF5A1F"),
    ]
    fig0_rows_html = []
    for idx, (nm, b, note, col) in enumerate(fig0_specs):
        squares = "".join(f'<span class="fig0-sq" style="background:{col}"></span>' for _ in range(math.ceil(b / 64)))
        fig0_rows_html.append(
            f"""<div class="fig0-row{' is-selected' if idx == 1 else ''}" data-label="{E(nm)}" data-bytes="{b}">
              <div class="fig0-meta">
                <span class="fig0-name">{E(nm)}</span>
                <span class="fig0-bytes">{b:,} B</span>
                <span class="fig0-note">{E(note)}</span>
              </div>
              <div class="fig0-cells">{squares}</div>
            </div>"""
        )

    home_gossip = [
        ("Raw ML-DSA-44 (819 aggs)", 1527.07, "1,527 MB", "#FF5A1F"),
        ("Raw Falcon-512 (819 aggs)", 420.27, "420 MB", "#FF5A1F"),
        ("STARK 64-leaf + 2→1 tree", 0.78, "0.78 MB", "#6FCF97"),
    ]
    home_gossip_html = "".join(
        f"""<div class="gossip-bar-row">
          <div class="gossip-bar-label"><span>{E(lbl)}</span><span class="mono" style="font-weight:600">{E(val)}</span></div>
          <div class="gossip-bar-track"><div class="gossip-bar-fill" style="--bar-w:{log_pct(mb, 0.1, 2000)};background:{col}"></div></div>
        </div>"""
        for lbl, mb, val, col in home_gossip
    )

    home_hashes = [
        ("Pedersen", "Shor-broken", "#FF5A1F", "#141413", "EC hash over the STARK curve; collisions reduce to ECDLP. Still anchors Starknet contract & storage tries, addresses and L1_HANDLER hashes."),
        ("Poseidon", "Algebraic caveats", "#E9C46A", "#141413", "Provisionally PQ-safe. Low-degree structure exposes it to Gröbner/CICO cryptanalysis. Used for v3 tx hashes, state commitment, block hashes."),
        ("BLAKE2s", "PQ-secure", "#1E7A4F", "#F1EFE8", "Bit-oriented symmetric hash, ~8× cheaper to prove in Stwo. Target of Starknet's 2027 trie migration."),
        ("Keccak-256", "PQ-secure", "#1E7A4F", "#F1EFE8", "Selectors, L1↔L2 messaging, SHARP FRI verifier on Ethereum."),
        ("SHAKE-256", "PQ-secure", "#1E7A4F", "#F1EFE8", "Standards-compliant Falcon-512 hash-to-point (FIPS 202)."),
    ]
    home_hashes_html = "".join(
        f"""<div class="hash-matrix-row">
          <div style="display:flex;flex-direction:column;gap:6px;align-items:flex-start">
            <span class="mono" style="font-weight:600;font-size:13px">{E(nm)}</span>
            <span class="st-badge" style="background:{bg};color:{fg}">{E(cls)}</span>
          </div>
          <span style="font:400 13px/1.5 var(--font-sans);color:var(--ink-soft)">{E(note)}</span>
        </div>"""
        for nm, cls, bg, fg, note in home_hashes
    )

    index_body = f"""
    <section class="home-hero">
      <div class="home-hero-copy">
        <div class="hero-tag-row">
          <span class="ink-pill">PQ Observatory</span>
          <span>100 chains · 45 schemes · 1 M3 Pro {info_btn('M3 Pro Provenance')}</span>
        </div>
        <h1>Who survives <button type="button" class="hero-hl hero-hl--qday" data-info="Q-Day" title="The day a quantum computer runs Shor’s algorithm at scale">Q-day</button>?</h1>
        <p>65-byte signatures become 1.5–8 KB. We measured what that does to gas, packets, blocks and blobs, and scored the <strong style="font-weight:600;color:var(--ink)">top 100 L1s &amp; L2s</strong> on how ready they are.</p>
        <div class="cta-row">
          <a class="btn-solid" href="#readiness">Search 100 chains →</a>
          <a class="btn-outline" href="playbook.html">Action playbook</a>
        </div>
      </div>

      <figure class="fig0-card">
        <span class="fig0-stamp">UP TO 121× HEAVIER</span>
        <figcaption class="fig0-cap">
          <span>Bytes on the wire, per signer</span>
          <span>■ = 64 bytes</span>
        </figcaption>
        {''.join(fig0_rows_html)}
        <div class="fig0-foot">
          <span id="fig0-readout">FN-DSA-512: 1,563 B (24.0× ECDSA). Exceeds 1,232 B Solana MTU — requires Tx v1 (4,096 B) or SIMD-0742.</span>
          <span>Hover / tap a row</span>
        </div>
      </figure>
    </section>

    <section class="headline-strip">
      <div class="hl-cell">
        <span class="mono-kicker">Chains Audited</span>
        <span class="hl-val">100 <span class="hl-sub-unit">Protocols</span></span>
        <span class="hl-desc">50 Layer-1s + 50 L2s/Rollups/Appchains (incl. Starknet &amp; Paradex)</span>
      </div>
      <div class="hl-cell">
        <span class="mono-kicker">PQ Schemes Catalogued</span>
        <span class="hl-val">45 <span class="hl-sub-unit">Schemes</span></span>
        <span class="hl-desc">Across all 6 mathematical families (10 measured on M3 Pro)</span>
      </div>
      <div class="hl-cell">
        <span class="mono-kicker">L2 Gravity Drag {info_btn('L2 Gravity Drag')}</span>
        <span class="hl-val">{sm['avg_l2_standalone']} <span class="hl-arrow">→</span> {sm['avg_l2_effective']}</span>
        <span class="hl-desc">Avg L2 drops −{sm['avg_l1_gravity_drag']} pts under ETH/BTC L1 inheritance; jumps to {sm['avg_l2_what_if_pq_l1']} on PQ L1</span>
      </div>
      <div class="hl-cell">
        <span class="mono-kicker">ETH 64-Committee STARK {info_btn('Subnet-Collapsed Tree')}</span>
        <span class="hl-val">1,840 <span class="hl-sub-unit">ms / 11.22 ms</span></span>
        <span class="hl-desc">Tree-merged leanVM beats naive 819-agg STARKs (6,011 ms seq verify)</span>
      </div>
    </section>

    <section class="threat-board" aria-label="Threat Board Dec 2026">
      <div class="tb-header">
        <div class="tb-header-left">
          <span class="tb-kicker"><span class="pulse-sq" aria-hidden="true"></span>THREAT BOARD · DEC 2026</span>
          <h2>Q-day isn’t the only clock</h2>
        </div>
        <p class="tb-lede">AI-assisted cryptanalysis moved three things this month. Hash-based crypto is still boring, which is the point.</p>
      </div>
      <div class="tb-grid">
        <article class="tb-card">
          <div class="tb-card-top">
            <span class="tb-title">BN254</span>
            <span class="tb-stamp tb-stamp--cooked">COOKED</span>
          </div>
          <div class="tb-meter" aria-label="Risk level 4 of 4: COOKED">
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--orange)"></div><span class="tb-meter-lbl">SAFE</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--orange)"></div><span class="tb-meter-lbl">WATCH</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--orange)"></div><span class="tb-meter-lbl">SHAKY</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--orange)"></div><span class="tb-meter-lbl is-active">COOKED</span></div>
          </div>
          <p class="tb-lead">Treat as insecure, even against a classical computer.</p>
          <p class="tb-body">The Ethereum Foundation’s Dec 6 warning hits curve-based SNARKs: Tornado Cash (immutable), RAILGUN, and rollups that wrap proofs in BN254 Groth16/PLONK. Rollups reviewed have backup safeguards; ZKsync is adding a hash-based second proof by year-end.</p>
          <div class="tb-foot">
            <span class="tb-do"><b class="tb-do-tag">DO →</b> Stop wrapping STARKs in BN254 Groth16/Plonk; verify FRI or WHIR natively on L1. Filter the index below by ⚠ Pairing.</span>
            <a class="tb-source" href="https://www.theblock.co/news/ecosystems/2026-12-06-ethereum-foundation-says-widely-used-cryptography-is-weak-urges-tornado-cash-users-to-withdraw-funds-450811" target="_blank" rel="noopener noreferrer">Ethereum Foundation / The Block · Dec 6, 2026 ↗</a>
          </div>
        </article>

        <article class="tb-card">
          <div class="tb-card-top">
            <span class="tb-title">secp256k1 · BLS12-381</span>
            <span class="tb-stamp tb-stamp--shaky">SHAKY</span>
          </div>
          <div class="tb-meter" aria-label="Risk level 3 of 4: SHAKY">
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--shaky)"></div><span class="tb-meter-lbl">SAFE</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--shaky)"></div><span class="tb-meter-lbl">WATCH</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--shaky)"></div><span class="tb-meter-lbl is-active">SHAKY</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar"></div><span class="tb-meter-lbl">COOKED</span></div>
          </div>
          <p class="tb-lead">No longer “unconditionally safe” against AI-assisted attacks.</p>
          <p class="tb-body">Justin Drake (Dec 3) called for “bunker mode” on large exposed keys and rated BLS12-381 and BN254 as more exposed. He flagged his timing estimates as speculative.</p>
          <div class="tb-foot">
            <span class="tb-do"><b class="tb-do-tag">DO →</b> Rotate to a fresh address on every spend; keep public keys off-chain.</span>
            <a class="tb-source" href="https://www.tokenpost.com/news/technology/67693" target="_blank" rel="noopener noreferrer">Justin Drake / TokenPost · Dec 3, 2026 ↗</a>
          </div>
        </article>

        <article class="tb-card">
          <div class="tb-card-top">
            <span class="tb-title">Lattices</span>
            <span class="tb-stamp tb-stamp--watch">?</span>
          </div>
          <div class="tb-meter" aria-label="Risk level 2 of 4: WATCH">
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--amber)"></div><span class="tb-meter-lbl">SAFE</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar" style="background:var(--amber)"></div><span class="tb-meter-lbl is-active">WATCH</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar"></div><span class="tb-meter-lbl">SHAKY</span></div>
            <div class="tb-meter-step"><div class="tb-meter-bar"></div><span class="tb-meter-lbl">COOKED</span></div>
          </div>
          <p class="tb-lead">ML-DSA and FN-DSA get a question mark.</p>
          <p class="tb-body">Anthropic’s Nov 30 papers describe an AI-found quantum attack on structured lattices. Reviewers call it “galactic” at standard sizes and advise no immediate action — lattices remain a question mark, not broken — though ML-DSA and Falcon share the assumption family.</p>
          <div class="tb-foot">
            <span class="tb-do"><b class="tb-do-tag">DO →</b> Keep deploying, but hedge with hash-based signatures (SLH-DSA, XMSS).</span>
            <a class="tb-source" href="https://blog.trailofbits.com/2026/12/01/answering-your-questions-about-anthropics-lattice-cryptography-results/" target="_blank" rel="noopener noreferrer">Anthropic (Nov 30) &amp; Trail of Bits · Dec 1, 2026 ↗</a>
          </div>
        </article>
      </div>
      <div class="tb-safe-strip">
        <span class="tb-safe-ok">✓ SAFE</span>
        <span>SHA-256 · Keccak · BLAKE2s · FRI/WHIR STARKs · SLH-DSA · XMSS</span>
        <span class="tb-safe-sub">no news is good news</span>
      </div>
    </section>

    <section id="readiness" class="band" style="border-top:0">
      <div class="band-head">
        <div class="band-head-title">
          {sec_tab('01', 'READINESS INDEX')}
          <h2>Who’s actually ready?</h2>
        </div>
        <p>Each chain gets a <strong style="font-weight:600">Standalone Stack Score</strong>, a <strong style="font-weight:600">Current Effective Score</strong> (dragged down by parent L1 BLS consensus, canonical ECDSA bridges, BN254 proof wrappers and EIP-4844 KZG blobs) and a <strong style="font-weight:600">What-If PQ L1 Score</strong>.</p>
      </div>

      <div class="summary-tiles">
        <div class="sum-tile">
          <span class="mono-kicker">50 L1 Chains Avg</span>
          <span class="sum-val">{sm['avg_l1_effective']}<span class="sum-val-max"> / 100</span></span>
          <div class="sum-bar-track"><div class="sum-bar-black" style="width:{sm['avg_l1_effective']}%"></div></div>
          <span class="sum-note">Leaders: {', '.join(f"{x['name']} ({x['effective']})" for x in sm['top_5_overall'][:4])}</span>
        </div>
        <div class="sum-tile">
          <span class="mono-kicker">50 L2s Standalone Avg</span>
          <span class="sum-val">{sm['avg_l2_standalone']}<span class="sum-val-max"> / 100</span></span>
          <div class="sum-bar-track"><div class="sum-bar-black" style="width:{sm['avg_l2_standalone']}%"></div></div>
          <span class="sum-note">Native AA + STARK VMs lead (Miden {by_name['Polygon Miden']['standalone_score']}, Starknet {by_name['Starknet']['standalone_score']})</span>
        </div>
        <div class="sum-tile">
          <span class="mono-kicker">50 L2s Effective Avg</span>
          <span class="sum-val sum-val--orange">{sm['avg_l2_effective']}<span class="sum-val-max"> / 100</span></span>
          <div class="sum-bar-track"><div class="sum-bar-black" style="width:{sm['avg_l2_effective']}%"></div><div class="sum-bar-hatch" style="width:{sm['avg_l1_gravity_drag']}%"></div></div>
          <span class="sum-note">Avg L1 inheritance penalty: −{sm['avg_l1_gravity_drag']} pts</span>
        </div>
        <div class="sum-tile">
          <span class="mono-kicker">50 L2s What-If PQ L1 {info_btn('What-If PQ L1')}</span>
          <span class="sum-val">{sm['avg_l2_what_if_pq_l1']}<span class="sum-val-max"> / 100</span></span>
          <div class="sum-bar-track"><div class="sum-bar-black" style="width:{sm['avg_l2_what_if_pq_l1']}%"></div></div>
          <span class="sum-note">Immediate lift upon settling on Vault / Lean PQ L1</span>
        </div>
      </div>

      <details class="arch-details">
        <summary><span>How a score is built: Standalone vs Effective vs What-If</span><span class="mono" style="font-size:12px;color:var(--orange-dark)">OPEN ▾</span></summary>
        <div class="arch-details-body">
          {render_score_method_html(show_rules_open=False, suffix="-home", starknet_snap=by_name['Starknet'])}
        </div>
      </details>

      {render_chain_table_shell(limit=12, show_export=False)}
      <div class="section-foot-link"><a href="readiness.html">Full readiness database &amp; methodology →</a></div>
    </section>

    <section class="band">
      <div class="band-head">
        <div class="band-head-title">
          {sec_tab('02', 'SIGNATURES')}
          <h2>Smaller, faster, or safer: pick two</h2>
        </div>
        <p>NIST ML-DSA, FN-DSA, SLH-DSA, Lemur, leanXMSS, MAYO, SQIsign &amp; MPC-in-the-Head — hover a row for the verdict, click any scheme for measured timings and adoption.</p>
      </div>
      {render_sig_table_shell(featured=True, show_search=False)}
      <div class="section-foot-link"><a href="signatures.html">All schemes &amp; measured benchmarks →</a></div>
    </section>

    <section class="band">
      <div class="band-head">
        <div class="band-head-title">
          {sec_tab('03', 'CHAIN IMPACT')}
          <h2>One bigger signature, six things break</h2>
        </div>
        <p>Replacing 65-byte ECDSA/BLS with kilobyte-scale PQ keys and signatures hits every VM's unique bottleneck: EVM gas &amp; EIP-7623 calldata, Solana CUs &amp; MTU, Cairo L2 steps, Bitcoin WU, TON BoC cells, EIP-4844 blob fees, and Cosmos 10 gas/byte.</p>
      </div>

      <div class="domino-grid-6">
        <div class="domino-stage-cell">
          <span class="mono-kicker">STAGE 1 · {info_btn('Stateful XMSS')}</span>
          <strong>Wallet / Signer</strong>
          <span class="domino-stage-big">+10× <span>→</span> +121×</span>
          <span class="sum-note">65 B ECDSA → 1.56 KB Falcon → 3.73 KB ML-DSA-44 → 7.89 KB SLH-DSA. XMSS state / HW RAM.</span>
        </div>
        <div class="domino-stage-cell">
          <span class="mono-kicker">STAGE 2 · {info_btn('Solana 1,232 B MTU')} {info_btn('TON BoC Cells')}</span>
          <strong>Wire &amp; Packet</strong>
          <span class="domino-stage-big">1,232 <span>→</span> 4,096 B</span>
          <span class="sum-note">Solana needs Tx v1. TON: 1 → 13..63 cells/tx. Bitcoin: 13.2 → 0.8..3.3 TPS.</span>
        </div>
        <div class="domino-stage-cell">
          <span class="mono-kicker">STAGE 3</span>
          <strong>VM Metering</strong>
          <span class="domino-stage-big">1.4M gas</span>
          <span class="sum-note">ETH Solidity verify; EIP-8051/52: 2k–4.5k. Solana 140k CU, Cairo 9.5M L2 gas. Bytes dwarf compute.</span>
        </div>
        <div class="domino-stage-cell">
          <span class="mono-kicker">STAGE 4 · {info_btn('EIP-4844 KZG Blobs')}</span>
          <strong>L1 Blob DA</strong>
          <span class="domino-stage-big">~25 TPS</span>
          <span class="sum-note">PQ sigs are random &amp; incompressible: +10.2×..+121× DA. 9-blob Pectra ceiling saturates.</span>
        </div>
        <div class="domino-stage-cell">
          <span class="mono-kicker">STAGE 5</span>
          <strong>Gossip &amp; Slot</strong>
          <span class="domino-stage-big">N ≈ 300</span>
          <span class="sum-note">Split point. BNB 0.45 s block: raw Falcon 0.02%, STARK 17.3%–244% of slot.</span>
        </div>
        <div class="domino-stage-cell">
          <span class="mono-kicker">STAGE 6</span>
          <strong>Disk &amp; Light</strong>
          <span class="domino-stage-big">6.9–25 TB/yr</span>
          <span class="sum-note">Sui raw PQ. BNB raw Falcon 0.93 TB/yr certs. Light clients verify &lt;12 ms via STARK/StateProof.</span>
        </div>
      </div>

      <div class="split-2">
        <div class="dark-gossip-box">
          <div class="dark-gossip-head"><span>Ethereum · 64 committees · gossip per slot</span><span>log</span></div>
          {home_gossip_html}
          <p style="margin:0;font:400 13px/1.5 var(--font-sans);color:#D5D2C8">A 64-leaf + 2→1 tree passes Ethereum's 4 s slot at 0.78 MB gossip. 819 independent aggregator STARKs fail it (6,011 ms seq verify).</p>
        </div>
        <div class="hash-matrix-box">
          <div class="mono-kicker">Hash matrix · what survives Shor {info_btn('Shor vs. Grover')}</div>
          {home_hashes_html}
        </div>
      </div>
      <div class="section-foot-link"><a href="chains-impact.html">Explore all 17 chains →</a></div>
    </section>

    <section class="band band--last">
      <div class="band-head-title" style="margin-bottom:24px">
        {sec_tab('04', 'WHAT TO DO')}
        <h2 style="margin:0;font:500 clamp(28px,3.4vw,44px)/1.05 var(--font-sans);letter-spacing:-0.03em">Checklists for every role</h2>
      </div>
      <div class="role-grid-4">
        <a class="role-card-link" href="playbook.html?role=users"><span class="mono-kicker">A</span><span class="role-card-title">Holders →</span></a>
        <a class="role-card-link" href="playbook.html?role=l1"><span class="mono-kicker">B</span><span class="role-card-title">L1 Core Devs →</span></a>
        <a class="role-card-link" href="playbook.html?role=l2"><span class="mono-kicker">C</span><span class="role-card-title">L2 Rollup Teams →</span></a>
        <a class="role-card-link" href="playbook.html?role=wallets"><span class="mono-kicker">D</span><span class="role-card-title">Wallet / SDK Maintainers →</span></a>
      </div>
    </section>
    """
    (SITE_ROOT / "index.html").write_text(
        shell_html(
            "overview",
            "Overview",
            index_body,
            ["data/home_data.js", "data/readiness_data.js", "data/signatures_data.js"],
            backdrop_mode="lattice",
        )
    )

    # ---------------- 2. STARK-ZK.HTML (Starks.dc.html) ----------------
    provers_cards = [
        (
            "Classic PLONK (KZG)", "COOKED", True,
            [("Curve", "BN254 / BLS12-381"), ("PCS", "KZG + trusted setup"), ("Proof", "0.4–1.5 KB"), ("EVM", "~300k gas"), ("Trap", "Shor breaks pairings; EF says BN254 is classically unsafe (Dec 6)")],
            "migrating away from",
        ),
        (
            "Cairo STARK (Stwo)", "PQ SAFE", False,
            [("Field", "Circle M31 (2³¹−1)"), ("Hash", "Poseidon2-M31 / BLAKE2s"), ("Speed", ">600k Pos2/s (M3 Pro)"), ("RAM", "2.1 GiB, iPhone NEON"), ("Proof", "~50–200 KB · 6M–20M+ gas")],
            "Starknet / appchains",
        ),
        (
            "Plonkish (Plonky3+WHIR)", "PQ SAFE", False,
            [("Field", "BabyBear / KoalaBear"), ("PCS", "FRI → WHIR (~50–114 KiB)"), ("Verify", "0.3–0.6 ms Rust"), ("EVM", "~3M–5.6M gas"), ("Trap", "Rollups wrap in BN254")],
            "modular zkVMs (SP1/Miden)",
        ),
        (
            "leanVM", "PQ SAFE · MEASURED", False,
            [("Field", "GF(2¹²⁸) + Keccak GKR"), ("N=1400", "1.63 s / 208 KB / 11 ms"), ("2→1", "208 ms / 254.8 KB"), ("M4 Max", "702 ms (869k Keccak/s)"), ("RAM", "3.8–4.5 GiB")],
            "Lean Ethereum L1 slots",
        ),
        (
            "Binius64", "PQ SAFE", False,
            [("Field", "64-bit binary tower"), ("16 XMSS", "322.1 KiB proof"), ("Verify", "135.3 ms (64 vCPU)"), ("E2E", "1.10 s, breaks 0.45 s BNB"), ("RAM", "High on consumer CPUs")],
            "server Keccak zkVMs",
        ),
    ]
    provers_html = "".join(
        f"""<div class="prover-card{' is-dark' if bad else ''}">
          <div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start">
            <span style="font:600 16px/1.2 var(--font-sans)">{E(nm)}</span>
            <span class="st-badge" style="background:{'#FF5A1F' if bad else '#1E7A4F'};color:{'#141413' if bad else '#F1EFE8'}">{E(tag)}</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:7px">
            {''.join(f'<div class="prover-kv"><span style="opacity:.65">{E(k)}</span><span>{E(v)}</span></div>' for k, v in rows)}
          </div>
          <span style="font:500 12px var(--font-sans);margin-top:auto;opacity:.85">Best for: {E(best)}</span>
        </div>"""
        for nm, tag, bad, rows, best in provers_cards
    )

    eth_rows = [
        ("Today BLS12-381 (ref)", "0.15 ms agg", "0.828 ms/agg", 0.8177, "817.7 KB/slot", "PASS · baseline", "base"),
        ("Raw Falcon-512 (819 aggs)", "0 ms", "761.96 ms aggs", 420.27, "420.27 MB/slot", "FAIL · 514× BLS", "fail"),
        ("Raw ML-DSA-44 (819 aggs)", "0 ms", "2,326.84 ms aggs", 1527.07, "1,527.07 MB/slot", "FAIL · 1,868× BLS", "fail"),
        ("Naive 819-agg STARKs (leanVM)", "592.2 ms/agg", "6,011 ms seq", 308.31, "308.31 MB/slot", "FAILS BOTH", "fail"),
        ("Subnet-collapsed tree: leanVM", "1,840 ms", "11.22 ms root", 0.78, "0.78 MB/node", "PASS · EF Lean Consensus", "pass"),
        ("Subnet-collapsed tree: Plonky3+WHIR", ">1M–2M hashes/s", "0.3–0.6 ms", 0.36, "0.16–0.36 MB/node", "PASS · no BN254 wrap", "pass"),
        ("Subnet-collapsed tree: Cairo Stwo", ">600k Pos2/s", "~10–20 ms", 0.63, "0.16–0.63 MB/node", "PASS · mobile M31", "pass"),
    ]
    v_pal = {
        "base": ("#E3E0D6", "#3A3934", "#141413"),
        "fail": ("#FF5A1F", "#141413", "#FF5A1F"),
        "pass": ("#1E7A4F", "#F1EFE8", "#1E7A4F"),
    }
    eth_html = "".join(
        f"""<div class="eth-gossip-row">
          <div style="display:flex;flex-direction:column;gap:4px">
            <span style="font:500 14px var(--font-sans)">{E(nm)}</span>
            <span class="mono muted" style="font-size:11.5px">prove {E(pr)} · verify {E(vf)}</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:6px">
            <div class="eth-bar-track"><div class="eth-bar-fill" style="--bar-w:{log_pct(mb, 0.1, 2000, 1.5)};background:{v_pal[k][2]}"></div></div>
            <span class="mono" style="font-size:12px;font-weight:500">{E(wire)}</span>
          </div>
          <span class="st-badge" style="background:{v_pal[k][0]};color:{v_pal[k][1]}">{E(ver)}</span>
        </div>"""
        for nm, pr, vf, mb, wire, ver, k in eth_rows
    )

    bnb_rows = [
        ("Today BLS12-381 (ref)", "99 B", "0.02 GB", 0.77, "base"),
        ("Raw FN-DSA-512", "13.0 KB", "2.56 GB", 0.09, "pq"),
        ("Raw ML-DSA-44", "47.3 KB", "9.29 GB", 0.22, "pq"),
        ("Lemur multi-sig", "143.1 KB", "28.1 GB", 28.8, "pq"),
        ("leanVM XMSS STARK", "159.4 KB", "31.3 GB", 77.8, "pq"),
        ("Binius64 Keccak XMSS", "322.1 KB", "63.3 GB", 1100.7, "pq"),
    ]
    bnb_html = []
    for nm, wire, disk, ms, k in bnb_rows:
        pct = ms / 450.0 * 100.0
        pct_str = f"{pct:.1f}%" if pct >= 1 else f"{pct:.2f}%"
        col = "#141413" if k == "base" else ("#FF5A1F" if pct > 100 else ("#C99A1A" if pct > 5 else "#1E7A4F"))
        tcol = "#C2410C" if pct > 100 else "#141413"
        bnb_html.append(
            f"""<div class="bnb-row">
              <div style="display:flex;flex-direction:column;gap:3px">
                <span style="font:500 14px var(--font-sans)">{E(nm)}</span>
                <span class="mono muted" style="font-size:11.5px">{E(wire)} · {E(disk)}/day</span>
              </div>
              <div class="bnb-bar-track">
                <div class="bnb-bar-fill" style="--bar-w:{log_pct(ms, 0.05, 450, 1.5)};background:{col}"></div>
                <div class="bnb-limit-line"></div>
              </div>
              <span class="mono r" style="font-weight:600;font-size:13px;color:{tcol}">{pct_str}</span>
            </div>"""
        )

    st_hashes = [
        ("Poseidon2", "No FIPS standard", "Fastest in-circuit by ~50–100×: >500k–600k hashes/s in Stwo, >1M–2M in Plonky3.", "Young algebraic assumptions; Gröbner, subspace-trail and CICO attacks have narrowed margins."),
        ("BLAKE2s", "IETF RFC 7693", "Used out-of-circuit in Stwo for Merkle/transcripts; in-circuit ~10–30× slower than Poseidon2.", "Conservative ARX design with no practical algebraic weakness. EVM has only BLAKE2b (EIP-152)."),
        ("Keccak-256", "NIST FIPS 202", "~5.1k perms/s in Plonky3 FRI, but 869,028 perms/s in leanVM binary-field GKR.", "Decades of cryptanalysis; immune to S-box/Gröbner attacks."),
        ("SHA-256", "NIST FIPS 180-4", "Slowest in prime-field STARKs: 12.0 s prove in Plonky3 vs 1.8–11.0 s in Binius64.", "25+ years of scrutiny; hardware-accelerated outside circuits."),
    ]
    st_hashes_html = "".join(
        f"""<div class="hash-4-card">
          <span class="mono" style="font-weight:600;font-size:18px">{E(nm)}</span>
          <span class="mono muted" style="font-size:12px">{E(std)}</span>
          <p style="margin:0;font:400 13.5px/1.5 var(--font-sans);color:var(--ink-soft)"><strong style="color:var(--ink)">Speed.</strong> {E(sp_txt)}</p>
          <p style="margin:0;font:400 13.5px/1.5 var(--font-sans);color:var(--ink-soft)"><strong style="color:var(--ink)">Risk.</strong> {E(rk_txt)}</p>
        </div>"""
        for nm, std, sp_txt, rk_txt in st_hashes
    )

    arch_tabs = "".join(
        f'<button type="button" class="chip-btn{" is-active" if i == 0 else ""}" data-aid="{E(a["id"])}">{E(a["label"])}</button>'
        for i, a in enumerate(am["archetypes"])
    )

    starks_body = f"""
    <section class="page-hero">
      <span class="section-kicker">MODULE 01 · PROVER ARITHMETIZATION, COMMITTEE TOPOLOGY &amp; ZK/TEE HYBRIDS</span>
      <h1>Do STARKs actually <span class="hero-hl hero-hl--sm">help</span>?</h1>
      <p>Replacing BLS aggregators with STARK proofs only beats raw PQ signatures when two conditions hold simultaneously: committee size exceeds ~300 signers AND the network collapses multiple aggregators per subnet into a recursive tree.</p>
    </section>

    <section class="band" style="border-top:0;padding-top:16px">
      <div class="band-head-title" style="margin-bottom:24px">
        {sec_tab('1A', 'PROVER ARCHITECTURE HEAD-TO-HEAD', info_btn('FRI vs. Groth16'))}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Five provers, one question: does it survive Shor?</h2>
      </div>
      <div class="prover-grid-5">{provers_html}</div>
    </section>

    <section class="band">
      <div class="band-head">
        <div class="band-head-title">
          {sec_tab('1B', 'ETHEREUM (64 COMMITTEES, ~819–1,024 AGGS, 4 S DEADLINE)', info_btn('Subnet-Collapsed Tree'))}
          <h2>Only a subnet-collapsed tree fits the slot</h2>
        </div>
        <p>Gossip bytes per slot on a log scale. The BLS baseline is 817.7 KB.</p>
      </div>
      <div class="eth-gossip-list">{eth_html}</div>
    </section>

    <section class="band">
      <div class="band-head-title" style="margin-bottom:24px">
        {sec_tab('1C', 'BNB SMART CHAIN (21 VALIDATORS, 0.45 S BLOCK) & CROSSOVER SIMULATOR')}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">At n=21, STARKs cost more than they save</h2>
      </div>
      <div class="bnb-list">{''.join(bnb_html)}</div>
      <p class="mono muted" style="margin:12px 0 0;font-size:12px">Bar = end-to-end ms as share of the 450 ms block (log, right edge = 100%).</p>

      <div class="crossover-panel">
        <div class="crossover-head">
          <div>
            <span class="mono-kicker">INTERACTIVE COMMITTEE SIZE CROSSOVER (N = 21 TO 26,414)</span>
            <div class="crossover-n-val" id="xover-n-val">N = 300 signers</div>
          </div>
          <div class="chip-row">
            <button type="button" class="chip-btn" data-xover-n="21">BNB (21)</button>
            <button type="button" class="chip-btn" data-xover-n="126">Sui (126)</button>
            <button type="button" class="chip-btn is-active" data-xover-n="300">Crossover (~300)</button>
            <button type="button" class="chip-btn" data-xover-n="851">Filecoin (851)</button>
            <button type="button" class="chip-btn" data-xover-n="1400">leanVM (1,400)</button>
            <button type="button" class="chip-btn" data-xover-n="26414">Ethereum (26,414)</button>
          </div>
        </div>
        <input id="xover-slider" class="crossover-slider" type="range" min="0" max="1000" value="372" aria-label="Committee size N">
        <div id="xover-cards" class="crossover-cards"></div>
        <div id="xover-verdict" style="font:400 13px/1.5 var(--font-sans)"></div>
      </div>
    </section>

    <section class="band">
      <div class="band-head-title" style="margin-bottom:24px">
        {sec_tab('1D', 'HASH INSIDE STARK CIRCUITS', info_btn('Poseidon2 vs. Blake2s'))}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Poseidon2 vs. BLAKE2s vs. Keccak-256 vs. SHA-256</h2>
      </div>
      <div class="hash-4-grid">{st_hashes_html}</div>
    </section>

    <section class="band band--last">
      <div class="band-head-title" style="margin-bottom:20px">
        {sec_tab('1E', 'WHERE ZK PROOFS & TEES FIT IN CONSENSUS AGGREGATION', info_btn('M3 Pro Provenance'))}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">ZK / TEE / Hybrid Placement Explorer</h2>
      </div>
      <div id="arch-btns" class="chip-row">{arch_tabs}</div>
      <div id="arch-detail"></div>
    </section>
    """
    (SITE_ROOT / "stark-zk.html").write_text(
        shell_html("starks", "STARKs & ZK/TEE", starks_body, ["data/stark_zk_data.js"], backdrop_mode="interference")
    )

    # ---------------- 3. SIGNATURES.HTML (Signatures.dc.html) ----------------
    measured_rows = []
    for sch in rb["schemes"]:
        sz, po = sch["sizes"], sch["per_op"]
        b1000 = next(x for x in sch["batches"] if x["n"] == 1000)
        cl = "bls" in sch["name"]
        measured_rows.append(
            f"""<div class="sig-m-row">
              <div style="display:flex;gap:8px;align-items:center">
                <span style="width:8px;height:8px;flex:none;background:{'#141413' if cl else '#FF5A1F'}"></span>
                <span style="font-weight:600">{E(sch['name'])}</span>
              </div>
              <span class="r">{sz['pk_bytes']:,} B</span>
              <span class="r">{sz['sig_bytes']:,} B</span>
              <span class="r">{po['sign_ns']/1000:,.1f} µs</span>
              <span class="r" style="font-weight:600">{po['verify_1_ns']/1000:,.1f} µs</span>
              <span class="r">{b1000['verify_rayon_ns']/1e6:.2f} ms</span>
              <span class="r muted">{b1000['verify_1t_ns']/1e6:.2f} ms</span>
            </div>"""
        )

    legend_items = [
        ("Lattice", "#FF5A1F"),
        ("Hash-based", "#1E7A4F"),
        ("Multivariate", "#C99A1A"),
        ("Code / MPCitH / Isogeny", "#6B5BD6"),
        ("Classical", "#141413"),
    ]
    legend_html = "".join(
        f'<span style="display:flex;gap:6px;align-items:center"><span class="legend-dot" style="background:{col}"></span>{E(lbl)}</span>'
        for lbl, col in legend_items
    )

    plotted_sig_count = sum(1 for r in sig_rows if r.get("bytes") is not None and r.get("verify_ms") is not None)
    total_sig_count = len(sig_rows)

    signatures_body = f"""
    <section class="page-hero">
      <span class="section-kicker">MODULE 02 · COMPLETE 6-FAMILY POST-QUANTUM SIGNATURE ENCYCLOPEDIA</span>
      <h1>Smaller, faster, or <span class="hero-hl hero-hl--sm">safer</span>?</h1>
      <p>Every major hash-based, lattice (FIPS 204/206 + multi-sig/threshold), multivariate MQ, code-based, MPC-in-the-Head, and isogeny signature compared by public key size, signature bytes, signing/verification latency, stateful traps, and why schemes like MAYO or SQIsign stall on chains.</p>
    </section>

    <section class="band" style="border-top:0;padding-top:16px">
      <div class="band-head-title" style="margin-bottom:20px">
        {sec_tab('2A', 'LOCAL MEASURED BASELINES (APPLE M3 PRO, 11 CORES, RELEASE+NATIVE)', info_btn('M3 Pro Provenance') + ' ' + info_btn('BDS08 State'))}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Measured single &amp; N=1,000 batch timings</h2>
      </div>
      <div class="sig-measured-wrap">
        <div class="sig-measured-grid">
          <div class="sig-m-head">
            <span>Scheme</span><span class="r">PK</span><span class="r">Sig</span><span class="r">Sign</span><span class="r">Verify</span><span class="r">N=1k · 11t</span><span class="r">N=1k · 1t</span>
          </div>
          {''.join(measured_rows)}
        </div>
      </div>
      <p class="mono muted" style="margin:12px 0 0;font-size:12px">Source: raw_pq_bench.json · ■ black = classical BLS reference</p>
    </section>

    <section class="band">
      <div class="band-head">
        <div class="band-head-title">
          {sec_tab('2B', 'SIZE VS. LATENCY LANDSCAPE', info_btn('Solana 1,232 B MTU'))}
          <h2>PK + signature footprint vs. single verification latency</h2>
        </div>
        <p>Shaded band marks Solana's legacy 1,232 B UDP packet limit; only BLS and SQIsign fit natively without Tx v1 (4,096 B). Ringed dots are M3 Pro measurements ({plotted_sig_count} schemes with single-verify timings plotted; all {total_sig_count} in table below).</p>
      </div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;margin-bottom:14px;font:400 12px var(--font-mono);color:var(--ink-soft)">{legend_html}</div>
      <div class="scatter-layout">
        <div class="scatter-svg-box">{build_scatter_svg(sig_rows)}</div>
        <aside id="sig-inspector" class="inspector-card"></aside>
      </div>
    </section>

    <section class="band band--last">
      <div class="band-head-title" style="margin-bottom:24px">
        {sec_tab('2C', 'FILTERABLE SCHEME DATABASE')}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Complete 6-family comparison ({total_sig_count} schemes)</h2>
      </div>
      {render_sig_table_shell(featured=False, show_search=True)}
      <div class="sandstone-note" style="margin-top:20px">
        <span class="sand-kicker">DESIGN TAKEAWAYS · BEYOND RAW WIRE SIZE</span>
        <p>Wire bytes alone do not predict on-chain viability: (1) constrained-use stateless hash signatures (<code class="mono">SP 800-230 SLH-DSA-128-24</code>) cut wire size in half (7.86 → 3.86 KB) and sharply reduce verification hashing while avoiding stateful leaf-index hazards; (2) swapping legacy Keccak/SHA-2 for VM- or ZK-native hashes (BLAKE2s, Poseidon) lowers on-chain verification work by ~60%–94% across hash-based schemes (subject to independent security review); and (3) compact signatures (<code class="mono">MAYO-2</code> 239 B) or SNARK-based signatures (<code class="mono">CAPSS</code>) can still saturate smart-contract VM budgets from dense finite-field or polynomial verifier arithmetic unless accelerated by native precompiles or off-chain recursion.</p>
      </div>
    </section>
    """
    (SITE_ROOT / "signatures.html").write_text(
        shell_html("signatures", "PQ Signatures", signatures_body, ["data/signatures_data.js"], backdrop_mode="avalanche")
    )

    # ---------------- 4. CHAINS-IMPACT.HTML (ChainImpact.dc.html) ----------------
    stages = [
        ("Wallet / Signer", "+10× to +121× size", [("ECDSA / Ed25519", "65 B / 96 B"), ("Falcon-512", "1.56 KB"), ("ML-DSA-44", "3.73 KB"), ("SLH-DSA", "7.89 KB"), ("XMSS", "state in HW RAM")]),
        ("Wire & Packet", "Hard MTU / cell cliff", [("Solana", "1,232 B MTU → needs 4,096 B Tx v1"), ("TON", "1 → 13..63 BoC cells / tx"), ("Bitcoin", "4M WU · 13.2 → 0.8..3.3 TPS")]),
        ("VM Metering", "Bytes dwarf compute", [("ETH Solidity", "1.4M gas"), ("EIP-8051/52", "2k–4.5k gas"), ("Solana SBF", "140k CU"), ("Cairo", "9.5M L2 gas"), ("Cosmos", "10 gas/byte"), ("Algorand", "1,700 ops")]),
        ("L1 Blob DA", "PQ sigs are random & incompressible", [("Arb / OP / Base", "+10.2×..+121× DA"), ("9-blob Pectra ceiling", "saturates @ ~25 TPS"), ("Starknet", "state diffs")]),
        ("Gossip & Slot", "Split at N ≈ 300", [("ETH 64 committees, raw PQ", "420–1,527 MB"), ("ETH STARK tree", "0.78 MB"), ("BNB 0.45 s, raw Falcon", "0.02% of block"), ("BNB 0.45 s, STARK", "17.3%–244%")]),
        ("Disk & Light Clients", "Archival growth", [("Sui raw PQ", "6.9–25 TB/yr"), ("BNB raw Falcon", "0.93 TB/yr certs"), ("Light clients", "STARK/StateProof < 12 ms")]),
    ]
    stages_html = "".join(
        f"""<div class="cascade-step">
          <span class="cascade-node"></span>
          <div style="display:flex;flex-direction:column;gap:6px">
            <span class="mono-kicker">STAGE {i+1}</span>
            <span style="font:600 20px var(--font-sans);letter-spacing:-0.01em">{E(nm)}</span>
            <span class="mono" style="font-weight:500;font-size:13px;color:var(--orange-dark)">{E(flag)}</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:4px">
            {''.join(f'<div class="cascade-fact"><span class="muted">{E(k)}</span><span class="r">{E(v)}</span></div>' for k, v in facts)}
          </div>
        </div>"""
        for i, (nm, flag, facts) in enumerate(stages)
    )

    res_tabs = "".join(
        f'<button type="button" class="chip-btn{" is-active" if i == 0 else ""}" data-cid="{E(c["chain_id"])}">{E(c["name"].replace(" L1", "").replace(" Smart Chain", "").replace(" (Madara)", ""))}</button>'
        for i, c in enumerate(dm["chains"])
    )
    net_tabs = "".join(
        f'<button type="button" class="chip-btn{" is-active" if i == 0 else ""}" data-nid="{E(c["id"])}">{E(c["name"].replace(" (Block Attestations)", ""))} ({c["n"]:,})</button>'
        for i, c in enumerate(ni["chains"])
    )

    impact_body = f"""
    <section class="page-hero">
      <span class="section-kicker">MODULE 03 · CROSS-CHAIN NATIVE RESOURCE DOMINO &amp; CONSENSUS IMPACT</span>
      <h1>Where every chain <span class="hero-hl hero-hl--sm">breaks</span></h1>
      <p>Replacing 65-byte ECDSA/BLS with kilobyte-scale PQ keys and signatures hits every VM's unique bottleneck: EVM gas &amp; EIP-7623 calldata, Solana CUs &amp; 1,232→4,096 B UDP MTU, Cairo L2 steps, Bitcoin WU, TON 1,023-bit BoC cells, L1 EIP-4844 blob fees, and Cosmos 10 gas/byte.</p>
    </section>

    <section class="band" style="border-top:0;padding-top:16px">
      <div class="band-head-title" style="margin-bottom:24px">
        {sec_tab('3A', 'END-TO-END FAILURE CASCADE', info_btn('Solana 1,232 B MTU') + ' ' + info_btn('TON BoC Cells') + ' ' + info_btn('EIP-4844 KZG Blobs'))}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Wallet → Wire → VM → Blob DA → Gossip → Disk</h2>
      </div>
      <div class="cascade-spine">{stages_html}</div>
    </section>

    <section class="band">
      <div class="band-head-title" style="margin-bottom:20px">
        {sec_tab('3B', 'INTERACTIVE 17-CHAIN NATIVE RESOURCE WORKBENCH')}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Each chain breaks on a different native unit</h2>
      </div>
      <div id="res-chain-btns" class="chip-row">{res_tabs}</div>
      <div id="res-chain-detail"></div>
    </section>

    <section class="band band--last">
      <div class="band-head-title" style="margin-bottom:20px">
        {sec_tab('3C', 'CONSENSUS BANDWIDTH, STORAGE & FINALITY (10 CHAINS)')}
        <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Validator certificates, TB/yr growth &amp; slot fit</h2>
      </div>
      <div id="net-chain-btns" class="chip-row">{net_tabs}</div>
      <div id="net-chain-detail"></div>
    </section>
    """
    (SITE_ROOT / "chains-impact.html").write_text(
        shell_html("impact", "Chain Impact", impact_body, ["data/chains_impact_data.js"], backdrop_mode="lattice-static")
    )

    # ---------------- 5. READINESS.HTML (Readiness.dc.html — Leaderboard FIRST) ----------------
    st_layers_html = []
    for i, lyr in enumerate(sp["starknet_layers"]):
        st_raw = lyr.get("pq_status", "")
        is_mixed = "sound" in st_raw or "partial" in st_raw or "poseidon" in st_raw
        badge_txt = "Partial / mixed" if is_mixed else "Shor-broken"
        bg = "#E9C46A" if is_mixed else "#FF5A1F"
        st_layers_html.append(
            f"""<div class="audit-layer-row">
              <div style="display:flex;gap:12px;align-items:flex-start">
                <span class="mono muted" style="font-size:12px;padding-top:2px">{i+1:02d}</span>
                <div style="display:flex;flex-direction:column;gap:6px">
                  <span style="font:500 15px/1.3 var(--font-sans)">{E(lyr['layer'])}</span>
                  <span class="st-badge" style="background:{bg};color:#141413;align-self:flex-start">{E(badge_txt)}</span>
                </div>
              </div>
              <p style="margin:0;font:400 13.5px/1.5 var(--font-sans);color:var(--ink-soft)">{E(lyr['current_crypto'])}</p>
              <p style="margin:0;font:400 13.5px/1.5 var(--font-sans);color:var(--ink)"><span class="mono" style="font-weight:500;font-size:11px;color:var(--emerald)">FIX → </span>{E(lyr['remediation'])}</p>
            </div>"""
        )

    sn_c = by_name["Starknet"]
    px_c = by_name["Paradex"]
    md_c = by_name["Polygon Miden"]

    readiness_body = f"""
    <section class="page-hero">
      <span class="section-kicker">MODULE 04 · 100-CHAIN POST-QUANTUM READINESS INDEX (50 L1s + 50 L2s)</span>
      <h1>Who’s actually <span class="hero-hl hero-hl--sm">ready</span>?</h1>
      <p>Separates each chain's <strong style="font-weight:600">Standalone Stack Score</strong> from its <strong style="font-weight:600">Current Effective Score</strong> (dragged down by parent L1 BLS consensus, canonical ECDSA bridges, BN254 proof wrappers, and EIP-4844 KZG blobs) and <strong style="font-weight:600">What-If PQ L1 Score</strong>.</p>
    </section>

    <section class="summary-tiles summary-tiles--shadow" style="margin-bottom:36px">
      <div class="sum-tile"><span class="mono-kicker">50 L1 CHAINS AVG</span><span class="sum-val">{sm['avg_l1_effective']}</span><span class="sum-note">Leaders: {', '.join(f"{x['name']} ({x['effective']})" for x in sm['top_5_overall'][:4])}</span></div>
      <div class="sum-tile"><span class="mono-kicker">50 L2s STANDALONE AVG</span><span class="sum-val">{sm['avg_l2_standalone']}</span><span class="sum-note">Native AA + STARK VMs lead (Miden {md_c['standalone_score']}, Starknet {sn_c['standalone_score']})</span></div>
      <div class="sum-tile"><span class="mono-kicker">50 L2s EFFECTIVE AVG {info_btn('L2 Gravity Drag')}</span><span class="sum-val sum-val--orange">{sm['avg_l2_effective']}</span><span class="sum-note">Avg L1 inheritance penalty: −{sm['avg_l1_gravity_drag']} pts</span></div>
      <div class="sum-tile"><span class="mono-kicker">50 L2s WHAT-IF PQ L1 {info_btn('What-If PQ L1')}</span><span class="sum-val">{sm['avg_l2_what_if_pq_l1']}</span><span class="sum-note">Immediate lift upon settling on Vault / Lean PQ L1</span></div>
    </section>

    <section class="band" style="border-top:0;padding-top:16px">
      <div class="band-head">
        <div class="band-head-title">
          {sec_tab('4A', 'INTERACTIVE TOP-100 LEADERBOARD')}
          <h2>Search, filter &amp; sort all 100 audited chains</h2>
        </div>
        <p>Open any row for its 8-dimension breakdown, the L1 penalties it inherits, and its key gaps.</p>
      </div>
      {render_chain_table_shell(limit=0, show_export=True)}
    </section>

    <section class="band">
      <div class="band-head-title" style="margin-bottom:28px">
        {sec_tab('4B', 'METHODOLOGY')}
        <h2 style="margin:0;font:500 clamp(26px,3.2vw,40px)/1.05 var(--font-sans);letter-spacing:-0.03em">How every point is awarded</h2>
      </div>
      {render_score_method_html(show_rules_open=True, suffix="-main", starknet_snap=sn_c)}
    </section>

    <section class="band">
      <div class="band-head-title" style="margin-bottom:28px;max-width:880px">
        {sec_tab('4C', 'L2 STACK TRANSITION NOTES · STARKNET, PARADEX (MADARA) & MIDEN')}
        <h2 style="margin:0;font:500 clamp(26px,3.2vw,40px)/1.05 var(--font-sans);letter-spacing:-0.03em;text-wrap:balance">Constructive migration path for STARK-native L2s</h2>
        <p style="margin:0;font:400 15px/1.55 var(--font-sans);color:var(--ink-soft)">STARK-native rollups (Polygon Miden {md_c['standalone_score']} standalone / {md_c['effective_score']} effective, Starknet {sn_c['standalone_score']} / {sn_c['effective_score']}, Paradex {px_c['standalone_score']} / {px_c['effective_score']}) hold the highest L2 stack scores thanks to hash-based FRI verifiers and native Account Abstraction. Reaching full PQ maturity requires completing trie migrations from Pedersen to BLAKE2s, rotating wallet defaults to Falcon-512, upgrading sequencer keys, and resolving Ethereum L1 KZG/BLS settlement inheritance.</p>
      </div>
      <div class="audit-layers">{''.join(st_layers_html)}</div>
      <div class="split-2">
        <div class="dark-card">
          <span class="mono-kicker" style="color:#B9B6AC">STARKNET · {sn_c['standalone_score']} → {sn_c['effective_score']} → {sn_c['what_if_pq_l1_score']} → {sn_c['full_pq_maturity_potential']}</span>
          <div class="dark-kv"><span>Effective today (ETH L1)</span><span>{sn_c['effective_score']} (−{sn_c['standalone_score'] - sn_c['effective_score']})</span></div>
          <div class="dark-kv is-emerald"><span>What-if Starknet Vault L1</span><span>{sn_c['what_if_pq_l1_score']} (+{sn_c['what_if_pq_l1_delta']})</span></div>
          <div class="dark-kv"><span>Full PQ maturity (drop EC tries + default AA)</span><span>{sn_c['full_pq_maturity_potential']}</span></div>
        </div>
        <div class="dark-card">
          <span class="mono-kicker" style="color:#B9B6AC">PARADEX / MADARA · {px_c['standalone_score']} → {px_c['effective_score']} → {px_c['what_if_pq_l1_score']} → {px_c['full_pq_maturity_potential']}</span>
          <div class="dark-kv"><span>Effective today (ETH + SIWE)</span><span>{px_c['effective_score']} (−{px_c['standalone_score'] - px_c['effective_score']})</span></div>
          <div class="dark-kv is-emerald"><span>What-if PQ L1 settlement</span><span>{px_c['what_if_pq_l1_score']} (+{px_c['what_if_pq_l1_delta']})</span></div>
          <div class="dark-kv"><span>Full PQ maturity (drop SIWE + EC)</span><span>{px_c['full_pq_maturity_potential']}</span></div>
        </div>
      </div>
    </section>

    <section class="band band--last" style="display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;align-items:center">
      {sec_tab('4D', 'EXPORT DATASET')}
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        <a class="btn-outline" href="data/raw/top100_pq_readiness.json" download>top100_pq_readiness.json ↓</a>
        <a class="btn-outline" href="data/raw/starknet_paradex_audit.json" download>starknet_paradex_audit.json ↓</a>
      </div>
    </section>
    """
    (SITE_ROOT / "readiness.html").write_text(
        shell_html("readiness", "Top-100 Readiness", readiness_body, ["data/readiness_data.js"], backdrop_mode="lattice")
    )

    # ---------------- 6. PLAYBOOK.HTML (Playbook.dc.html) ----------------
    raw_file_links = "".join(
        f'<a class="raw-file-row" href="data/raw/{E(fn)}" download><span>{E(fn)}</span><span class="muted">{E(fmt_bytes((SITE_ROOT / "data" / "raw" / fn).stat().st_size))} ↓</span></a>'
        for fn in RAW_FILES
        if (SITE_ROOT / "data" / "raw" / fn).exists()
    )

    role_btns_html = "".join(
        f"""<button type="button" class="pb-role-btn{' is-active' if i == 0 else ''}" data-rid="{E(r['id'])}">
          <span class="mono-kicker">{E(r['k'])}</span>
          <span style="font:500 21px/1.15 var(--font-sans);letter-spacing:-0.02em">{E(r['label'])}</span>
        </button>"""
        for i, r in enumerate(playbook_bundle["roles"])
    )

    playbook_body = f"""
    <section class="page-hero">
      <span class="section-kicker">MODULE 05 · ACTIONABLE ROADMAP &amp; EXPERIMENTAL PROVENANCE</span>
      <h1>What to do before <button type="button" class="hero-hl hero-hl--sm hero-hl--qday" data-info="Q-Day" title="The day a quantum computer runs Shor’s algorithm at scale">Q-day</button></h1>
      <p>Select your role for prioritized actions grounded directly in our measured Apple M3 Pro benchmarks, 100-chain audits, and the Dec 2026 threat board, plus downloadable verified raw JSON artifacts. Progress saves automatically in your browser.</p>
    </section>

    <section class="band" style="border-top:0;padding-top:16px">
      <div style="margin-bottom:16px">{sec_tab('5A', 'CHOOSE YOUR ROLE')}</div>
      <div id="pb-role-btns" class="pb-role-grid">{role_btns_html}</div>
      <div id="pb-checklist-box" class="pb-checklist-box"></div>
    </section>

    <section class="band band--last">
      <div class="sm-grid">
        <div style="display:flex;flex-direction:column;gap:14px">
          {sec_tab('5B', 'PROVENANCE & RAW RESEARCH ARTIFACTS', info_btn('M3 Pro Provenance'))}
          <h2 style="margin:0;font:500 clamp(24px,3vw,36px)/1.1 var(--font-sans);letter-spacing:-0.03em">Hardware baseline &amp; downloadable datasets</h2>
          <p style="margin:0;font:400 14.5px/1.55 var(--font-sans);color:var(--ink-soft)">{E(am['hardware_baseline'])} running uncontended compiled Rust binaries (<code class="mono">blst 0.3.17</code>, <code class="mono">fips204</code>, <code class="mono">fn-dsa</code>, <code class="mono">fips205</code>, <code class="mono">lemur-rs</code>, <code class="mono">leanVM</code>) paired with primary specification &amp; NIST FIPS 204/205/206 + Round 2/3 data.</p>
        </div>
        <div style="border-top:1px solid var(--ink)">{raw_file_links}</div>
      </div>
    </section>
    """
    (SITE_ROOT / "playbook.html").write_text(
        shell_html("playbook", "What To Do", playbook_body, ["data/playbook_data.js"], backdrop_mode="lattice-static")
    )

    readme = """# PQ-Ready Research Observatory

Static, zero-framework research observatory implementing the archival editorial design system backed by verified Post-Quantum Cryptography (PQ) benchmarks on Apple M3 Pro, STARK vs. ZK/TEE consensus aggregation studies, 45 PQ signature schemes across 6 families, 17-chain native resource domino models, and a deterministic Top-100 blockchain PQ Readiness Index.

## Pages
- `index.html` — Overview, interactive Fig. 0 wire footprint, featured Top-100 & Signature tables, 6-stage domino cascade & role entry points
- `stark-zk.html` — 5-prover comparison, Ethereum & BNB slot budgets, interactive committee crossover slider (`N = 21..26,414`), hash matrix & ZK/TEE placement explorer
- `signatures.html` — Apple M3 Pro measured baselines, interactive log-log scatter plot + scheme inspector, and full 45-scheme filterable database
- `chains-impact.html` — 6-stage propagation cascade, 17-chain native resource workbench, and 10-chain consensus bandwidth/storage explorer
- `readiness.html` — Top-100 PQ Readiness Leaderboard (`Copy Markdown` / `Download CSV`), 100-point rubric methodology, and constructive L2 stack transition notes
- `playbook.html` — 4-role interactive action checklists (`localStorage` persistence) and all 11 raw JSON research artifacts (`data/raw/`)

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
    write_all()
    print("Built PQ-Ready Research Observatory in:", SITE_ROOT)


if __name__ == "__main__":
    main()
