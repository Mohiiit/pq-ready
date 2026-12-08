/* PQ-Ready Interactive Controllers — Zero Framework, Strictly JSON-Backed */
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
