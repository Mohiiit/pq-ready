# PQ-Ready Research Observatory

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
