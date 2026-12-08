/* PQ-Ready Research Observatory — Vanilla JS Controllers (Zero Framework) */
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
