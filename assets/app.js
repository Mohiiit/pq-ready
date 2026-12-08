/* PQ-Ready Interactive Controllers — Zero Framework, Stateful Only in Client DOM */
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
