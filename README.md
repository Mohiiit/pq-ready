# PQ-Ready Research Observatory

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
