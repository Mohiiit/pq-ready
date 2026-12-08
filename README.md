# PQ-Ready Research Observatory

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
