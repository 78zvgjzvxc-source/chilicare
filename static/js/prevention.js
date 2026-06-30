/* Prevention mode (Mode A): a multi-page risk-assessment wizard with the live
   inference panel, mirroring the Diagnosis mode but for pre-emptive advice. */
const Prevention = (() => {
  let config = { questions: [], rules: [] };
  let pages = [];          // [{ step, questions: [...] }]
  let loaded = false;
  let pageIdx = 0;
  const answers = {};      // questionCode -> selected option value (string) | [values] for multi
  let lastResult = null;
  let combined = false;    // true when running as step 2 of Mode C (Full Assessment)

  function setTitle(t) {
    const e = document.querySelector("#view-prevention .iv-title");
    if (e) e.textContent = t;
  }

  const RISK_CFG = {
    "VERY HIGH": { color: "#B71C1C", bg: "#FFEBEE", icon: "fa-circle-radiation", label: "Very High Risk" },
    HIGH: { color: "#E53935", bg: "#FFEBEE", icon: "fa-circle-xmark", label: "High Risk" },
    MODERATE: { color: "#E65100", bg: "#FFF3E0", icon: "fa-circle-exclamation", label: "Moderate Risk" },
    LOW: { color: "#388E3C", bg: "#E8F5E9", icon: "fa-circle-check", label: "Low Risk" },
  };

  async function ensureConfig() {
    if (loaded) return;
    config = await API.preventionConfig();
    const steps = [...new Set(config.questions.map((q) => q.step))].sort((a, b) => a - b);
    pages = steps.map((s) => ({ step: s, questions: config.questions.filter((q) => q.step === s) }));
    loaded = true;
  }

  function show(screen) {
    document.getElementById("pv-start").style.display = screen === "start" ? "flex" : "none";
    document.getElementById("pv-wizard").style.display = screen === "wizard" ? "flex" : "none";
    document.getElementById("pv-loading").style.display = screen === "loading" ? "flex" : "none";
    document.getElementById("pv-results").style.display = screen === "results" ? "block" : "none";
  }

  async function open() {
    try { await ensureConfig(); } catch (e) { App.toast(e.message, "error"); }
    show("start");
  }

  async function begin() {
    try { await ensureConfig(); } catch (e) { App.toast(e.message, "error"); return; }
    combined = false;
    setTitle("Prevention Assessment");
    for (const k of Object.keys(answers)) delete answers[k];
    pageIdx = 0;
    show("wizard");
    renderPage();
  }

  // Mode C: start the prevention wizard directly (skips the intro); on finish it
  // returns to the combined report.
  async function beginCombined() {
    try { await ensureConfig(); } catch (e) { App.toast(e.message, "error"); return; }
    combined = true;
    App.activateView("prevention");
    setTitle("Full Assessment · Step 2 of 2: Prevention");
    for (const k of Object.keys(answers)) delete answers[k];
    pageIdx = 0;
    show("wizard");
    renderPage();
  }

  // Demo: fill a realistic high-risk case (rainy season on poorly drained clay) and
  // drop the user on the last wizard page, where the live Facts & Rules panel is
  // fully populated — they just press "Get Prevention Plan".
  async function runDemo() {
    try { await ensureConfig(); } catch (e) { App.toast(e.message, "error"); return; }
    const demoFacts = ["PSEASON_RAINY", "PSOIL_CLAY", "PDRAIN_POOR", "PHUMID_HIGH"];
    for (const k of Object.keys(answers)) delete answers[k];
    for (const q of config.questions) {
      if (q.qtype === "multi") {
        const vals = q.options.filter((o) => o.fact && demoFacts.includes(o.fact)).map((o) => o.value);
        if (vals.length) answers[q.code] = vals;
      } else {
        const m = q.options.find((o) => o.fact && demoFacts.includes(o.fact));
        if (m) answers[q.code] = m.value;
      }
    }
    combined = false;
    App.activateView("prevention");
    setTitle("Prevention Assessment");
    pageIdx = pages.length - 1;
    show("wizard");
    renderPage();
    App.toast("Demo: rainy-season clay-soil case filled. Press Get Prevention Plan.", "info");
  }

  // Per-step demo: fill the questions on the CURRENT page with a plausible
  // high-risk case (matching known risky facts, else the first meaningful option).
  function demoStep() {
    const demoFacts = ["PSEASON_RAINY", "PSOIL_CLAY", "PSOIL_ACIDIC", "PDRAIN_POOR",
      "PHUMID_HIGH", "PWET", "PAIR_POOR", "PHOT"];
    const page = pages[pageIdx];
    if (!page) return;
    let n = 0;
    page.questions.forEach((q) => {
      if (q.qtype === "multi") {
        const vals = q.options.filter((o) => o.fact && demoFacts.includes(o.fact)).map((o) => o.value);
        if (vals.length) { answers[q.code] = vals; n++; }
      } else {
        let m = q.options.find((o) => o.fact && demoFacts.includes(o.fact));
        if (!m) m = q.options.find((o) => o.fact);  // fallback so the field is filled
        if (m) { answers[q.code] = m.value; n++; }
      }
    });
    renderPage();
    App.toast(n ? `Demo: filled ${n} field(s) on this step.` : "Nothing to fill on this step.", "info");
  }

  function collectFacts() {
    const facts = [];
    for (const q of config.questions) {
      const ans = answers[q.code];
      if (ans == null) continue;
      const vals = Array.isArray(ans) ? ans : [ans];
      for (const v of vals) {
        const opt = q.options.find((o) => o.value === v);
        if (opt && opt.fact) facts.push(opt.fact);
      }
    }
    return facts;
  }

  function renderPage() {
    const page = pages[pageIdx];
    document.getElementById("pvCounter").textContent = `Step ${pageIdx + 1} / ${pages.length}`;
    document.getElementById("pvProgFill").style.width = Math.round(((pageIdx + 1) / pages.length) * 100) + "%";
    document.getElementById("pvPageTitle").textContent = pageTitle(page.step);

    document.getElementById("pvQuestions").innerHTML = page.questions.map((q) => {
      const sel = answers[q.code];
      const opts = q.options.map((o) => {
        const active = Array.isArray(sel) ? sel.includes(o.value) : sel === o.value;
        return `<button class="pv-opt${active ? " active" : ""}" onclick="Prevention.select('${q.code}','${o.value}','${q.qtype}')">
          <span class="pv-opt-emoji">${o.emoji || ""}</span><span>${o.label}</span></button>`;
      }).join("");
      return `<div class="pv-q">
        <div class="pv-q-title">${q.title}</div>
        ${q.subtitle ? `<div class="pv-q-sub">${q.subtitle}</div>` : ""}
        <div class="pv-options">${opts}</div>
      </div>`;
    }).join("");

    document.getElementById("pvNextBtn").innerHTML =
      pageIdx === pages.length - 1
        ? '<i class="fas fa-clipboard-check"></i> Get Prevention Plan'
        : 'Next <i class="fas fa-chevron-right"></i>';

    updatePanel();
  }

  function pageTitle(step) {
    return {
      1: "Site & Climate", 2: "Soil & Water",
      3: "Crop & Practices", 4: "Field History & Sanitation",
    }[step] || `Page ${step}`;
  }

  function select(qcode, value, qtype) {
    if (qtype === "multi") {
      const arr = Array.isArray(answers[qcode]) ? answers[qcode] : [];
      answers[qcode] = arr.includes(value) ? arr.filter((v) => v !== value) : [...arr, value];
    } else {
      answers[qcode] = value;
    }
    renderPage();
  }

  function updatePanel() {
    const facts = collectFacts();
    const labelMap = {};
    config.questions.forEach((q) => q.options.forEach((o) => { if (o.fact) labelMap[o.fact] = o.label; }));
    const entered = facts.map((c) => ({ code: c, text: labelMap[c] || c }));
    const res = CCEngine.runPrevention(facts, config.rules);
    CCEngine.renderPanel(document.getElementById("pvEnginePanel"), {
      title: "PREVENTION ENGINE", mode: "A", facts: facts.length,
      risk: res.riskLevel, entered, produced: res.produced, fired: res.fired,
    });
  }

  function nextPage() {
    if (pageIdx < pages.length - 1) { pageIdx++; renderPage(); }
    else finish();
  }
  function prevPage() { if (pageIdx > 0) { pageIdx--; renderPage(); } }
  function back() { if (pageIdx > 0) prevPage(); else show("start"); }

  async function finish() {
    // Mode C: hand the prevention facts back to App for the combined report.
    if (combined) {
      combined = false;
      show("loading");
      App.finishFull(collectFacts());
      return;
    }
    show("loading");
    try {
      const result = await API.preventionAssess({
        selectedFacts: collectFacts(),
        userName: localStorage.getItem("cc_user_name") || "Adam Ibrahim",
      });
      showResults(result);
    } catch (e) {
      App.toast("Assessment failed: " + e.message, "error");
      show("wizard");
    }
  }

  function showResults(result) {
    lastResult = result;
    App.activateView("prevention");  // activate the section without resetting the wizard
    show("results");

    const date = new Date(result.timestamp).toLocaleString("en-GB", {
      day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
    });
    document.getElementById("pvResultsDate").textContent = "Assessed " + date;

    const cfg = RISK_CFG[result.riskLevel] || RISK_CFG.LOW;
    document.getElementById("pvSeverityBar").innerHTML = `
      <div class="sev-icon" style="background:${cfg.bg}"><i class="fas ${cfg.icon}" style="color:${cfg.color}"></i></div>
      <div><div class="sev-title">Overall Disease Risk: ${cfg.label}</div>
      <div class="sev-desc">${(result.recommendations || []).length} preventive action(s) recommended</div></div>`;

    const recEl = document.getElementById("pvRecommendations");
    recEl.innerHTML = (result.recommendations || []).length
      ? `<div class="res-disease-card" style="border-left-color:${cfg.color}">
           <div class="res-disease-body">
             <div class="res-treat-lbl">Recommended Preventive Actions</div>
             ${result.recommendations.map((r) => `<div class="res-treat-item"><i class="fas fa-circle-check"></i>${r.text}</div>`).join("")}
           </div></div>`
      : `<div class="no-disease-card"><i class="fas fa-check-circle"></i><h3>Low Risk</h3><p>Your current practices keep disease pressure low. Keep up good spacing, drainage, sanitation and certified seed.</p></div>`;

    document.getElementById("pvRisksList").innerHTML = (result.risks || []).length
      ? `<div class="res-side-title">Risk Assessment</div>` +
        result.risks.map((r) => `<div class="risk-alert"><i class="fas fa-triangle-exclamation"></i><span>${r.label}</span></div>`).join("")
      : "";

    document.getElementById("pvRulesFired").innerHTML = (result.firedRules || []).length
      ? `<div class="res-panel"><div class="res-panel-title"><i class="fas fa-code-branch"></i> Inference Trace</div>
         <div class="rule-tags">${result.firedRules.map((r) => `<span class="rule-tag">${r.code}</span>`).join("")}</div></div>`
      : "";
  }

  function exportPDF() {
    if (!lastResult || !window.html2pdf) { App.toast("Nothing to export.", "warning"); return; }
    App.toast("Generating PDF…", "info");
    window.html2pdf().set({
      margin: 10, filename: `ChiliCare_Prevention_${Date.now()}.pdf`,
      image: { type: "jpeg", quality: 0.98 },
      html2canvas: { scale: 2, useCORS: true },
      jsPDF: { unit: "mm", format: "a4", orientation: "portrait" },
    }).from(document.getElementById("pvResultsBody")).save()
      .then(() => App.toast("PDF saved!", "success"))
      .catch((e) => App.toast("Export failed: " + e.message, "error"));
  }

  return { open, begin, beginCombined, runDemo, demoStep, select, nextPage, prevPage, back, showResults, exportPDF };
})();
