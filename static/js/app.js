/* ChiliCare front-end logic — talks to the Flask/MySQL API. */
const App = (() => {
  // ── State ──────────────────────────────────────────────────────────────────
  let KB = { categories: [], facts: [], diseases: [] };
  let catOrder = [];          // ['fruit','leaf','stem','env']
  let factsByCat = {};        // key -> [facts]
  let lastResult = null;
  const historyCache = {};    // id -> record (for opening results)

  const SEV_COLOR = { Critical: "#B71C1C", High: "#E53935", Medium: "#E65100", Low: "#388E3C" };
  const SEV_CLASS = { CRITICAL: "sev-critical", "VERY HIGH": "sev-critical", HIGH: "sev-high", MODERATE: "sev-medium", LOW: "sev-low" };
  const SEV_BADGE = { Critical: "sev-critical", High: "sev-high", Medium: "sev-medium", Low: "sev-low" };

  const qa = {
    catIdx: 0, phase: "gateway", qIdx: 0,
    answers: {}, skipped: new Set(), visited: new Set(),
    plantAge: null, showBadge: true, combined: false,
  };
  // Carries the diagnosis answers across to the prevention step in Mode C (Full Assessment).
  const fullState = { diagFacts: [], plantAge: "" };

  // ── Live "Facts & Rules" panel toggle (drawer on mobile, collapse on desktop) ──
  let engineOpen = typeof window !== "undefined" && window.innerWidth > 980;
  function applyEngineState() {
    document.querySelectorAll(".engine-panel").forEach((p) => {
      p.classList.toggle("engine-collapsed", !engineOpen);
      p.classList.toggle("engine-open", engineOpen);
    });
    document.querySelectorAll(".iv-engine-btn").forEach((b) => b.classList.toggle("active", engineOpen));
    document.getElementById("engineClose")?.classList.toggle("show", engineOpen);
  }
  function toggleEngine() { engineOpen = !engineOpen; applyEngineState(); }

  // ── Init ───────────────────────────────────────────────────────────────────
  async function init() {
    loadProfileName();
    document.querySelectorAll(".sb-item, .bnav-item").forEach((btn) =>
      btn.addEventListener("click", () => navigate(btn.dataset.view))
    );
    try {
      KB = await API.knowledge();
    } catch (e) {
      toast("Could not load data — is MySQL running? " + e.message, "error");
    }
    catOrder = [...KB.categories].sort((a, b) => a.order - b.order).map((c) => c.key);
    factsByCat = {};
    KB.facts.forEach((f) => (factsByCat[f.category_key] ||= []).push(f));
    Object.values(factsByCat).forEach((arr) => arr.sort((a, b) => a.order - b.order));

    renderDiseaseChips();
    buildLibrary();
    buildCatPreview();
    applyEngineState();
    renderHome();
  }

  function cat(key) { return KB.categories.find((c) => c.key === key); }
  function catFacts(key) { return factsByCat[key] || []; }

  // ── Sidebar (mobile) ─────────────────────────────────────────────────────────
  function toggleSidebar() {
    document.getElementById("sidebar").classList.toggle("open");
    document.getElementById("sideOverlay").classList.toggle("open");
  }
  function closeSidebar() {
    document.getElementById("sidebar").classList.remove("open");
    document.getElementById("sideOverlay").classList.remove("open");
  }

  // ── Navigation ────────────────────────────────────────────────────────────────
  function activateView(view) {
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    document.querySelectorAll(".sb-item, .bnav-item").forEach((b) => b.classList.remove("active"));
    document.getElementById("view-" + view)?.classList.add("active");
    document.querySelectorAll(`[data-view="${view}"]`).forEach((b) => b.classList.add("active"));
    if (view === "results")
      document.querySelectorAll('[data-view="diagnose"]').forEach((b) => b.classList.add("active"));
  }

  function navigate(view) {
    activateView(view);
    closeSidebar();
    if (view === "diagnose") startDiagnose();
    if (view === "prevention") Prevention.open();
    if (view === "history") renderHistory();
    if (view === "home") renderHome();
    if (view === "admin") Admin.open();
  }

  // ── Home ────────────────────────────────────────────────────────────────────
  async function renderHome() {
    const name = localStorage.getItem("cc_user_name") || "Adam Ibrahim";
    const h = new Date().getHours();
    document.getElementById("greeting").textContent =
      h < 12 ? "Good morning," : h < 17 ? "Good afternoon," : "Good evening,";
    document.getElementById("userName").textContent = name;
    try {
      const s = await API.stats();
      document.getElementById("statTotal").textContent = s.total;
      document.getElementById("statMonth").textContent = s.thisMonth;
      document.getElementById("statHighRisk").textContent = s.highRisk;
      const history = await API.history();
      history.forEach((r) => (historyCache[r.id] = r));
      const el = document.getElementById("recentList");
      el.innerHTML = history.length
        ? history.slice(0, 5).map(buildDiagItem).join("")
        : `<div class="empty-state"><i class="fas fa-seedling"></i><p>No diagnoses yet.<br>Start your first diagnosis!</p></div>`;
    } catch (e) { /* offline */ }
  }

  function buildDiagItem(r) {
    const date = new Date(r.timestamp).toLocaleDateString("en-GB", { day: "2-digit", month: "long", year: "numeric" });
    let names, cats, icon, col, lvl;
    if (r.mode === "full") {
      const diag = r.diagnosis || {}, prev = r.prevention || {};
      const nd = (diag.diseases || []).length;
      const risk = prev.riskLevel || "LOW";
      names = "Full Assessment";
      cats = `${nd} disease(s) · ${risk} risk`;
      icon = "fa-clipboard-check";
      col = "#6A1B9A";
      lvl = (risk === "VERY HIGH" || risk === "HIGH" || diag.severity?.level === "HIGH") ? "HIGH" : (diag.severity?.level || "LOW");
    } else if (r.mode === "prevention") {
      lvl = r.riskLevel || "LOW";
      names = "Prevention Plan";
      cats = `${(r.recommendations || []).length} action(s)`;
      icon = "fa-shield-halved";
      col = { "VERY HIGH": "#B71C1C", HIGH: "#E53935", MODERATE: "#E65100", LOW: "#388E3C" }[lvl] || "#388E3C";
    } else {
      const ds = r.diseases || [];
      names = ds.length ? ds.map((d) => d.short_name || d.name).join(", ") : "No Disease Detected";
      cats = ds.length ? [...new Set(ds.map((d) => d.display_category))].join(", ") : "Healthy";
      const first = ds[0];
      icon = first ? first.icon : "fa-check-circle";
      col = first ? first.color : "#388E3C";
      lvl = r.severity?.level || "LOW";
    }
    const sClass = SEV_CLASS[lvl] || "sev-low";
    const sLabel = lvl === "VERY HIGH" ? "Very High" : lvl.charAt(0) + lvl.slice(1).toLowerCase();
    return `
    <div class="diag-item" style="border-left-color:${col}" onclick="App.viewResult(${r.id})">
      <div class="diag-icon" style="background:${col}20"><i class="fas ${icon}" style="color:${col}"></i></div>
      <div class="diag-info"><div class="diag-name">${names}</div><div class="diag-meta">${cats} &bull; ${date}</div></div>
      <div class="diag-right"><span class="sev-badge ${sClass}">${sLabel}</span><i class="fas fa-chevron-right diag-chevron"></i></div>
    </div>`;
  }

  function renderDiseaseChips() {
    const c = document.getElementById("diseaseChips");
    c.innerHTML = KB.diseases.map((d) => `
      <div class="d-chip" onclick="App.openDiseaseModal('${d.code}')">
        <div class="d-chip-dot" style="background:${d.color}"></div>
        <span>${d.name}</span>
        <span class="d-chip-sev" style="background:${SEV_COLOR[d.severity] || "#888"}">${d.severity}</span>
      </div>`).join("");
  }

  function viewResult(id) {
    const r = historyCache[id];
    if (!r) return;
    if (r.mode === "full") { lastResult = r; showCombinedResults(r); return; }
    if (r.mode === "prevention") { Prevention.showResults(r); return; }
    lastResult = r; showResults(r);
  }

  // ── Library ───────────────────────────────────────────────────────────────────
  function buildLibrary() {
    const grid = document.getElementById("libGrid");
    grid.innerHTML = KB.diseases.map((d) => `
      <div class="lib-card" onclick="App.openDiseaseModal('${d.code}')">
        <div class="lib-card-head" style="background:${d.color}12;border-bottom:2px solid ${d.color}30">
          <div class="lib-icon" style="background:${d.color}"><i class="fas ${d.icon}"></i></div>
          <div><h3>${d.name}</h3><span class="sev-badge" style="background:${SEV_COLOR[d.severity] || "#888"};font-size:10px;padding:2px 8px">${d.severity}</span></div>
        </div>
        <div class="lib-body"><p>${d.description}</p><span style="font-size:12px;color:var(--primary);font-weight:600">${d.display_category}</span></div>
      </div>`).join("");
  }
  function filterLibrary(q) {
    q = q.toLowerCase();
    document.querySelectorAll(".lib-card").forEach((c) => {
      c.style.display = c.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  }

  async function openDiseaseModal(code) {
    let d;
    try { d = await API.disease(code); } catch (e) { toast(e.message, "error"); return; }
    const sCol = SEV_COLOR[d.severity] || "#888";
    document.getElementById("modalContent").innerHTML = `
      <div style="margin-bottom:16px">
        <div style="display:flex;align-items:center;gap:14px;background:${d.color}12;padding:16px;border-radius:10px;margin-bottom:14px">
          <div style="width:52px;height:52px;background:${d.color};border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px;color:#fff;flex-shrink:0"><i class="fas ${d.icon}"></i></div>
          <div><h2 style="font-size:18px;color:${d.color};margin-bottom:4px">${d.name}</h2>
          <span class="sev-badge" style="background:${sCol}">${d.severity}</span>
          <span style="font-size:12px;color:var(--text-m);margin-left:8px">${d.display_category}</span></div>
        </div>
        <p style="font-size:13px;color:var(--text-2);line-height:1.6;margin-bottom:14px">${d.description}</p>
        <h4 class="modal-sub">Triggered by rules</h4>
        <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px">${(d.rules || []).map((r) => `<span class="rule-tag">${r.code}</span>`).join("")}</div>
        <h4 class="modal-sub">Treatment actions</h4>
        ${(d.treatments || []).map((t) => `<div style="display:flex;gap:8px;font-size:13px;color:var(--text-2);margin-bottom:6px"><i class="fas fa-circle-check" style="color:var(--primary-lt);margin-top:2px;flex-shrink:0"></i>${t}</div>`).join("")}
      </div>`;
    document.getElementById("modalOverlay").classList.add("open");
  }
  function closeModal() { document.getElementById("modalOverlay").classList.remove("open"); }

  // ── Diagnose interview ────────────────────────────────────────────────────────
  function buildCatPreview() {
    document.getElementById("qaCatPreview").innerHTML = catOrder.map((k) => {
      const c = cat(k);
      return `<div class="qa-cat-pill" style="--c:${c.color}"><span class="qcp-dot" style="background:${c.color}">${c.emoji}</span><span>${c.label}</span><span class="qcp-n">${catFacts(k).length} questions</span></div>`;
    }).join("");
    document.getElementById("ivTabs").innerHTML = catOrder.map((k) => {
      const c = cat(k);
      return `<button class="iv-tab" data-cat="${k}" onclick="App.jumpToCategory('${k}')"><span>${c.emoji}</span> ${c.label}</button>`;
    }).join("");
  }

  function setDiagTitle(t) {
    const e = document.querySelector("#view-diagnose .iv-title");
    if (e) e.textContent = t;
  }

  function startDiagnose() {
    qa.catIdx = 0;
    qa.answers = {}; qa.skipped = new Set(); qa.visited = new Set();
    qa.plantAge = null; qa.combined = false;
    setDiagTitle("Chili Diagnosis Interview");
    document.querySelectorAll(".iv-pa-btn").forEach((b) => b.classList.remove("active"));
    showQAScreen("start");
  }

  // Mode C — Full Assessment: run the diagnosis interview first, then chain
  // straight into the prevention wizard, and show one combined report.
  function startFull() {
    activateView("diagnose");
    closeSidebar();
    startDiagnose();
    qa.combined = true;
    fullState.diagFacts = []; fullState.plantAge = "";
    setDiagTitle("Full Assessment · Step 1 of 2: Diagnosis");
    toast("Full Assessment — first, diagnose current symptoms.", "info");
  }

  // Demo: auto-fill a realistic sample case and go straight to the result, so the
  // system can be shown in one click (the results page lists the rules it fired).
  function runDiagnoseDemo() {
    startDiagnose();
    ["F1", "F28", "F36"].forEach((c) => { qa.answers[c] = true; });  // anthracnose in humid weather
    qa.plantAge = "5-8";
    toast("Demo: sample Anthracnose case auto-filled.", "info");
    finishQA();
  }

  function showQAScreen(screen) {
    document.getElementById("qa-start").style.display = screen === "start" ? "flex" : "none";
    document.getElementById("qa-interview").style.display = screen === "interview" ? "flex" : "none";
    document.getElementById("qa-loading").style.display = screen === "loading" ? "flex" : "none";
  }

  function beginQA() {
    if (!catOrder.length) { toast("Knowledge base still loading…", "warning"); return; }
    showQAScreen("interview");
    renderSection();
  }

  // Related symptoms grouped into sub-sections within each category ("section in a
  // section"). Any fact not listed here falls back into an "Other symptoms" group.
  const SUBGROUPS = {
    fruit: [
      { label: "Lesions, spots & rot", facts: ["F1", "F2", "F3", "F4", "F53"] },
      { label: "Surface & texture", facts: ["F5", "F6", "F52"] },
      { label: "Sun exposure", facts: ["F7"] },
    ],
    leaf: [
      { label: "Spots on leaves", facts: ["F8", "F9", "F10", "F49", "F50"] },
      { label: "Coating & deformation", facts: ["F11", "F12", "F13", "F17"] },
      { label: "Curling & shape", facts: ["F15", "F16"] },
      { label: "Colour & pattern", facts: ["F19", "F20", "F21"] },
      { label: "Leaf drop & growth", facts: ["F14", "F18", "F51"] },
    ],
    stem: [
      { label: "Wilting & collapse", facts: ["F22", "F23", "F24", "F45", "F47"] },
      { label: "Stem base & crown", facts: ["F25", "F26", "F27", "F41", "F42"] },
      { label: "Inside the stem & roots", facts: ["F43", "F44", "F46", "F48"] },
    ],
    env: [
      { label: "Weather & humidity", facts: ["F28", "F29", "F36", "F39", "F37"] },
      { label: "Soil & water", facts: ["F33", "F34", "F38", "F54", "F55"] },
      { label: "Pests", facts: ["F30", "F31"] },
      { label: "Field history & practices", facts: ["F32", "F35", "F40", "F56", "F57", "F58"] },
    ],
  };

  // Per-section demo: which symptoms to mark "Yes" to show a realistic case.
  const DEMO_SECTION = {
    fruit: ["F1", "F4"],          // anthracnose lesions + pink spores → D1
    leaf: ["F8", "F9", "F10"],    // frog-eye spots → D3 Cercospora
    stem: ["F22", "F23", "F24"],  // sudden green wilt → D7 Bacterial Wilt
    env: ["F28", "F36"],          // humid + high humidity → anthracnose risk
  };

  function groupsForCategory(key) {
    const facts = catFacts(key);
    const byCode = Object.fromEntries(facts.map((f) => [f.code, f]));
    const defs = SUBGROUPS[key] || [];
    const used = new Set();
    const groups = [];
    defs.forEach((d) => {
      const gf = d.facts.map((c) => byCode[c]).filter(Boolean);
      gf.forEach((f) => used.add(f.code));
      if (gf.length) groups.push({ label: d.label, facts: gf });
    });
    const rest = facts.filter((f) => !used.has(f.code));
    if (rest.length) groups.push({ label: defs.length ? "Other symptoms" : `${cat(key).label} symptoms`, facts: rest });
    return groups;
  }

  function factRow(f) {
    const v = qa.answers[f.code];
    const yes = v === true;
    const hint = (f.hint || "").replace(/"/g, "&quot;");
    return `
      <div class="dx-fact" id="dxf-${f.code}">
        <div class="dx-fact-q">
          <span class="dx-fact-text">${f.question_text || f.description}</span>
          ${f.hint ? `<span class="dx-fact-hint" title="${hint}"><i class="fas fa-circle-info"></i></span>` : ""}
        </div>
        <div class="dx-yn" role="radiogroup">
          <button class="dx-yn-btn dx-no ${yes ? "" : "active"}" onclick="App.setFact('${f.code}',false)">No</button>
          <button class="dx-yn-btn dx-yes ${yes ? "active" : ""}" onclick="App.setFact('${f.code}',true)">Yes</button>
        </div>
      </div>`;
  }

  function renderSection() {
    const key = catOrder[qa.catIdx];
    const c = cat(key);
    updateCategoryTabs(key);

    document.getElementById("ivSectionIcon").textContent = c.emoji;
    document.getElementById("ivSectionName").textContent = c.label;
    document.getElementById("ivSectionHint").textContent = c.gateway_text || "";
    document.getElementById("ivSkipLabel").textContent = `Skip ${c.label}`;
    document.getElementById("ivNextBtn").innerHTML = qa.catIdx >= catOrder.length - 1
      ? '<i class="fas fa-circle-check"></i> See Diagnosis'
      : 'Next section <i class="fas fa-chevron-right"></i>';

    document.getElementById("dxGroups").innerHTML = groupsForCategory(key).map((g) => `
      <div class="dx-group">
        <div class="dx-group-title">${g.label}</div>
        ${g.facts.map(factRow).join("")}
      </div>`).join("");

    const content = document.querySelector("#qa-interview .iv-content");
    if (content) { content.style.animation = "none"; void content.offsetWidth; content.style.animation = "qslide .22s ease"; }

    updateProgress();
    updateDiagPanel();
  }

  function scrollInterviewTop() {
    const b = document.querySelector("#qa-interview .iv-body");
    if (b) b.scrollTop = 0;
  }

  function updateDiagPanel() {
    const yes = Object.entries(qa.answers).filter(([, v]) => v === true).map(([c]) => c);
    const facts = [...new Set(yes)];
    const factMap = Object.fromEntries(KB.facts.map((f) => [f.code, f.description]));
    const entered = facts.map((c) => ({ code: c, text: factMap[c] || c }));
    const res = CCEngine.runDiagnosis(facts, KB);
    CCEngine.renderPanel(document.getElementById("diagEnginePanel"), {
      title: "DIAGNOSIS ENGINE", mode: "B", facts: facts.length,
      risk: res.severity, entered, produced: res.produced, fired: res.fired,
    });
  }

  function updateCategoryTabs(activeKey) {
    document.querySelectorAll(".iv-tab").forEach((tab) => {
      const k = tab.dataset.cat;
      tab.classList.remove("active", "done", "skipped");
      if (k === activeKey) tab.classList.add("active");
      else if (qa.skipped.has(k)) tab.classList.add("skipped");
      else if (qa.visited.has(k)) tab.classList.add("done");
    });
  }

  function updateProgress() {
    const total = catOrder.length || 1;
    const step = qa.catIdx + 1;
    document.getElementById("ivProgFill").style.width = Math.round((step / total) * 100) + "%";
    const yesCount = Object.values(qa.answers).filter((v) => v === true).length;
    document.getElementById("ivCounter").textContent = `Section ${step}/${total} · ${yesCount} symptom(s)`;
    const cf = catFacts(catOrder[qa.catIdx]);
    const touched = cf.filter((f) => qa.answers[f.code] !== undefined).length;
    const fill = document.getElementById("ivCatFill");
    if (fill) fill.style.width = (cf.length ? Math.round((touched / cf.length) * 100) : 0) + "%";
  }

  // Toggle a single symptom's Yes/No without re-rendering the whole section.
  function setFact(code, value) {
    qa.answers[code] = value;
    qa.visited.add(catOrder[qa.catIdx]);
    const row = document.getElementById("dxf-" + code);
    if (row) {
      row.querySelector(".dx-yes").classList.toggle("active", value === true);
      row.querySelector(".dx-no").classList.toggle("active", value === false);
    }
    updateDiagPanel();
    updateProgress();
  }

  // Per-section demo: mark the sample symptoms Yes and the rest No.
  function demoSection() {
    const key = catOrder[qa.catIdx];
    const codes = DEMO_SECTION[key] || [];
    catFacts(key).forEach((f) => { qa.answers[f.code] = codes.includes(f.code); });
    qa.visited.add(key);
    renderSection();
    toast(codes.length ? `Demo: filled ${codes.length} symptom(s) for ${cat(key).label}.` : `No demo for ${cat(key).label}.`, "info");
  }

  function nextSection() {
    qa.visited.add(catOrder[qa.catIdx]);
    if (qa.catIdx >= catOrder.length - 1) { finishQA(); return; }
    qa.catIdx++; renderSection(); scrollInterviewTop();
  }

  function skipSection() {
    const key = catOrder[qa.catIdx];
    catFacts(key).forEach((f) => { qa.answers[f.code] = false; });  // "no symptoms here"
    qa.skipped.add(key); qa.visited.add(key);
    if (qa.catIdx >= catOrder.length - 1) { finishQA(); return; }
    qa.catIdx++; renderSection(); scrollInterviewTop();
  }

  function jumpToCategory(key) {
    const idx = catOrder.indexOf(key);
    if (idx < 0) return;
    qa.catIdx = idx;
    showQAScreen("interview"); renderSection(); scrollInterviewTop();
  }

  function qaBack() {
    if (qa.catIdx > 0) { qa.catIdx--; renderSection(); scrollInterviewTop(); }
    else showQAScreen("start");
  }

  function setPlantAge(age) {
    qa.plantAge = qa.plantAge === age ? null : age;
    document.querySelectorAll(".iv-pa-btn").forEach((b) =>
      b.classList.toggle("active", b.dataset.age === qa.plantAge));
  }

  async function finishQA() {
    const yes = Object.entries(qa.answers).filter(([, v]) => v === true).map(([c]) => c);
    const selectedFacts = [...new Set(yes)];

    // Mode C: hand off to the prevention wizard instead of showing results now.
    if (qa.combined) {
      fullState.diagFacts = selectedFacts;
      fullState.plantAge = qa.plantAge || "";
      qa.combined = false;
      toast("Symptoms recorded. Step 2 of 2 — prevention assessment.", "info");
      Prevention.beginCombined();
      return;
    }

    showQAScreen("loading");
    try {
      const result = await API.diagnose({
        selectedFacts, plantAge: qa.plantAge || "",
        userName: localStorage.getItem("cc_user_name") || "Adam Ibrahim",
      });
      lastResult = result;
      historyCache[result.id] = result;
      showResults(result);
    } catch (e) {
      toast("Diagnosis failed: " + e.message, "error");
      showQAScreen("interview");
    }
  }

  // Called by the prevention wizard when finishing in Mode C.
  async function finishFull(prevFacts) {
    try {
      const result = await API.assessFull({
        diagnosisFacts: fullState.diagFacts,
        preventionFacts: prevFacts,
        plantAge: fullState.plantAge,
        userName: localStorage.getItem("cc_user_name") || "Adam Ibrahim",
      });
      lastResult = result;
      historyCache[result.id] = result;
      showCombinedResults(result);
    } catch (e) {
      toast("Assessment failed: " + e.message, "error");
      navigate("home");
    }
  }

  // ── Results ───────────────────────────────────────────────────────────────────
  const SEV_CFG = {
    HIGH: { color: "#B71C1C", bg: "#FFEBEE", icon: "fa-circle-xmark", label: "Critical Severity" },
    MODERATE: { color: "#E65100", bg: "#FFF3E0", icon: "fa-circle-exclamation", label: "Moderate Severity" },
    LOW: { color: "#388E3C", bg: "#E8F5E9", icon: "fa-circle-check", label: "Low Severity" },
  };

  function showResults(result) {
    lastResult = result;
    navigate("results");
    const date = new Date(result.timestamp).toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
    document.getElementById("resultsDate").textContent = "Diagnosed " + date;

    const sl = result.severity.level;
    const sc = SEV_CFG[sl] || SEV_CFG.LOW;
    document.getElementById("severityBar").innerHTML = `
      <div class="sev-icon" style="background:${sc.bg}"><i class="fas ${sc.icon}" style="color:${sc.color}"></i></div>
      <div><div class="sev-title">${sc.label}</div><div class="sev-desc">${result.severity.label}${result.plantAge ? " &bull; Plant age: " + result.plantAge + " weeks" : ""}</div></div>`;

    const dEl = document.getElementById("diseasesList");
    if (!result.diseases.length) {
      dEl.innerHTML = `<div class="no-disease-card"><i class="fas fa-check-circle"></i><h3>No Disease Detected</h3><p>The reported symptoms don't match any disease in the knowledge base. Monitor your plant and consult an agronomist if symptoms persist.</p></div>`;
    } else {
      dEl.innerHTML = result.diseases.map((d) => `
        <div class="res-disease-card animate__animated animate__fadeInUp" style="border-left-color:${d.color}">
          <div class="res-disease-header">
            <div class="res-d-icon" style="background:${d.color}"><i class="fas ${d.icon}"></i></div>
            <div><div class="res-d-name">${d.name}</div><div class="res-d-cat">${d.display_category}
              <span class="sev-badge ${SEV_BADGE[d.severity] || "sev-low"}" style="font-size:10px;padding:2px 8px">${d.severity}</span></div></div>
          </div>
          <div class="res-disease-body">
            <p class="res-d-desc">${d.description}</p>
            ${(d.treatments || []).length ? `<div class="res-treat-lbl">Recommended Actions</div>${d.treatments.map((t) => `<div class="res-treat-item"><i class="fas fa-circle-check"></i>${t}</div>`).join("")}` : ""}
          </div>
        </div>`).join("");
    }

    const riskEl = document.getElementById("risksList");
    riskEl.innerHTML = result.risks.length
      ? `<div class="res-side-title">Risk Assessment</div>` + result.risks.map((r) => {
          const dn = KB.diseases.find((d) => d.code === r.disease)?.name || r.disease;
          return `<div class="risk-alert"><i class="fas fa-triangle-exclamation"></i><span>${r.label} — <strong>${dn}</strong></span></div>`;
        }).join("")
      : "";

    const factMap = Object.fromEntries(KB.facts.map((f) => [f.code, f.description]));
    const symps = (result.selectedFacts || []).map((c) => factMap[c]).filter(Boolean);
    document.getElementById("symptomsUsed").innerHTML = symps.length
      ? `<div class="res-panel"><div class="res-panel-title"><i class="fas fa-clipboard-list"></i> Observed Symptoms (${symps.length})</div><div class="sym-tags">${symps.map((s) => `<span class="sym-tag">${s}</span>`).join("")}</div></div>`
      : "";

    document.getElementById("rulesFired").innerHTML = result.firedRules.length
      ? `<div class="res-panel"><div class="res-panel-title"><i class="fas fa-code-branch"></i> Inference Trace</div><div class="rule-tags">${result.firedRules.map((r) => `<span class="rule-tag">${r}</span>`).join("")}</div></div>`
      : "";
  }

  function exportPDF() {
    if (!lastResult) { toast("No result to export.", "warning"); return; }
    if (!window.html2pdf) { toast("PDF library not loaded.", "error"); return; }
    toast("Generating PDF…", "info");
    window.html2pdf().set({
      margin: 10, filename: `ChiliCare_Diagnosis_${Date.now()}.pdf`,
      image: { type: "jpeg", quality: 0.98 },
      html2canvas: { scale: 2, useCORS: true },
      jsPDF: { unit: "mm", format: "a4", orientation: "portrait" },
    }).from(document.getElementById("resultsBody")).save()
      .then(() => toast("PDF saved!", "success"))
      .catch((e) => toast("Export failed: " + e.message, "error"));
  }

  // ── Full Assessment (Mode C) combined results ─────────────────────────────────
  const PREV_RISK_CFG = {
    "VERY HIGH": { color: "#B71C1C", bg: "#FFEBEE", icon: "fa-circle-radiation", label: "Very High Risk" },
    HIGH: { color: "#E53935", bg: "#FFEBEE", icon: "fa-circle-xmark", label: "High Risk" },
    MODERATE: { color: "#E65100", bg: "#FFF3E0", icon: "fa-circle-exclamation", label: "Moderate Risk" },
    LOW: { color: "#388E3C", bg: "#E8F5E9", icon: "fa-circle-check", label: "Low Risk" },
  };

  function diseaseCardHTML(d) {
    return `
      <div class="res-disease-card animate__animated animate__fadeInUp" style="border-left-color:${d.color}">
        <div class="res-disease-header">
          <div class="res-d-icon" style="background:${d.color}"><i class="fas ${d.icon}"></i></div>
          <div><div class="res-d-name">${d.name}</div><div class="res-d-cat">${d.display_category}
            <span class="sev-badge ${SEV_BADGE[d.severity] || "sev-low"}" style="font-size:10px;padding:2px 8px">${d.severity}</span></div></div>
        </div>
        <div class="res-disease-body">
          <p class="res-d-desc">${d.description}</p>
          ${(d.treatments || []).length ? `<div class="res-treat-lbl">Recommended Actions</div>${d.treatments.map((t) => `<div class="res-treat-item"><i class="fas fa-circle-check"></i>${t}</div>`).join("")}` : ""}
        </div>
      </div>`;
  }

  function showCombinedResults(result) {
    lastResult = result;
    activateView("full");
    closeSidebar();
    const diag = result.diagnosis || {};
    const prev = result.prevention || {};

    const date = new Date(result.timestamp).toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
    document.getElementById("fullResultsDate").textContent = "Assessed " + date;

    // ── Diagnosis block ──
    const sl = diag.severity?.level || "LOW";
    const sc = SEV_CFG[sl] || SEV_CFG.LOW;
    document.getElementById("fullSeverityBar").innerHTML = `
      <div class="sev-icon" style="background:${sc.bg}"><i class="fas ${sc.icon}" style="color:${sc.color}"></i></div>
      <div><div class="sev-title">${sc.label}</div><div class="sev-desc">${diag.severity?.label || ""}${diag.plantAge ? " &bull; Plant age: " + diag.plantAge + " weeks" : ""}</div></div>`;

    document.getElementById("fullDiseasesList").innerHTML = (diag.diseases || []).length
      ? diag.diseases.map(diseaseCardHTML).join("")
      : `<div class="no-disease-card"><i class="fas fa-check-circle"></i><h3>No Disease Detected</h3><p>The reported symptoms don't match any disease in the knowledge base. Keep monitoring your plant.</p></div>`;

    document.getElementById("fullRisksList").innerHTML = (diag.risks || []).length
      ? `<div class="res-side-title">Risk Assessment</div>` + diag.risks.map((r) => {
          const dn = KB.diseases.find((d) => d.code === r.disease)?.name || r.disease;
          return `<div class="risk-alert"><i class="fas fa-triangle-exclamation"></i><span>${r.label} — <strong>${dn}</strong></span></div>`;
        }).join("")
      : "";

    const factMap = Object.fromEntries(KB.facts.map((f) => [f.code, f.description]));
    const symps = (diag.selectedFacts || []).map((c) => factMap[c]).filter(Boolean);
    document.getElementById("fullSymptomsUsed").innerHTML = symps.length
      ? `<div class="res-panel"><div class="res-panel-title"><i class="fas fa-clipboard-list"></i> Observed Symptoms (${symps.length})</div><div class="sym-tags">${symps.map((s) => `<span class="sym-tag">${s}</span>`).join("")}</div></div>`
      : "";
    document.getElementById("fullRulesFired").innerHTML = (diag.firedRules || []).length
      ? `<div class="res-panel"><div class="res-panel-title"><i class="fas fa-code-branch"></i> Diagnosis Trace</div><div class="rule-tags">${diag.firedRules.map((r) => `<span class="rule-tag">${r}</span>`).join("")}</div></div>`
      : "";

    // ── Prevention block ──
    const cfg = PREV_RISK_CFG[prev.riskLevel] || PREV_RISK_CFG.LOW;
    document.getElementById("fullRiskBar").innerHTML = `
      <div class="sev-icon" style="background:${cfg.bg}"><i class="fas ${cfg.icon}" style="color:${cfg.color}"></i></div>
      <div><div class="sev-title">Overall Disease Risk: ${cfg.label}</div>
      <div class="sev-desc">${(prev.recommendations || []).length} preventive action(s) recommended</div></div>`;

    document.getElementById("fullRecommendations").innerHTML = (prev.recommendations || []).length
      ? `<div class="res-disease-card" style="border-left-color:${cfg.color}">
           <div class="res-disease-body">
             <div class="res-treat-lbl">Recommended Preventive Actions</div>
             ${prev.recommendations.map((r) => `<div class="res-treat-item"><i class="fas fa-circle-check"></i>${r.text}</div>`).join("")}
           </div></div>`
      : `<div class="no-disease-card"><i class="fas fa-check-circle"></i><h3>Low Risk</h3><p>Your current practices keep disease pressure low. Keep up good spacing, drainage, sanitation and certified seed.</p></div>`;

    document.getElementById("fullPrevRisks").innerHTML = (prev.risks || []).length
      ? `<div class="res-side-title">Risk Assessment</div>` +
        prev.risks.map((r) => `<div class="risk-alert"><i class="fas fa-triangle-exclamation"></i><span>${r.label}</span></div>`).join("")
      : "";
    document.getElementById("fullPrevRules").innerHTML = (prev.firedRules || []).length
      ? `<div class="res-panel"><div class="res-panel-title"><i class="fas fa-code-branch"></i> Prevention Trace</div><div class="rule-tags">${prev.firedRules.map((r) => `<span class="rule-tag">${r.code}</span>`).join("")}</div></div>`
      : "";
  }

  function exportFullPDF() {
    if (!lastResult) { toast("No result to export.", "warning"); return; }
    if (!window.html2pdf) { toast("PDF library not loaded.", "error"); return; }
    toast("Generating PDF…", "info");
    window.html2pdf().set({
      margin: 10, filename: `ChiliCare_FullAssessment_${Date.now()}.pdf`,
      image: { type: "jpeg", quality: 0.98 },
      html2canvas: { scale: 2, useCORS: true },
      jsPDF: { unit: "mm", format: "a4", orientation: "portrait" },
    }).from(document.getElementById("fullResultsBody")).save()
      .then(() => toast("PDF saved!", "success"))
      .catch((e) => toast("Export failed: " + e.message, "error"));
  }

  // ── History ───────────────────────────────────────────────────────────────────
  async function renderHistory() {
    const el = document.getElementById("historyListEl");
    try {
      const h = await API.history();
      h.forEach((r) => (historyCache[r.id] = r));
      el.innerHTML = h.length ? h.map(buildDiagItem).join("") : `<div class="empty-state"><i class="fas fa-inbox"></i><p>No history yet.</p></div>`;
    } catch (e) { el.innerHTML = `<div class="empty-state"><i class="fas fa-inbox"></i><p>${e.message}</p></div>`; }
  }

  async function clearHistory() {
    if (!confirm("Clear all diagnosis history?")) return;
    try { await API.clearHistory(); renderHistory(); renderHome(); toast("History cleared.", "info"); }
    catch (e) { toast(e.message, "error"); }
  }

  // ── Profile ───────────────────────────────────────────────────────────────────
  function loadProfileName() {
    const name = localStorage.getItem("cc_user_name") || "Adam Ibrahim";
    document.getElementById("nameInput").value = name;
    document.getElementById("profileName").textContent = name;
  }
  function saveName() {
    const name = document.getElementById("nameInput").value.trim();
    if (!name) { toast("Please enter a name.", "warning"); return; }
    localStorage.setItem("cc_user_name", name);
    document.getElementById("profileName").textContent = name;
    document.getElementById("userName").textContent = name;
    toast("Name updated!", "success");
  }

  // ── Toast ───────────────────────────────────────────────────────────────────
  function toast(msg, type = "info") {
    const icons = { success: "fa-check-circle", error: "fa-circle-xmark", warning: "fa-triangle-exclamation", info: "fa-circle-info" };
    const t = document.createElement("div");
    t.className = `toast toast-${type} animate__animated animate__fadeInRight`;
    t.innerHTML = `<i class="fas ${icons[type]}"></i> ${msg}`;
    document.getElementById("toastContainer").appendChild(t);
    setTimeout(() => { t.classList.replace("animate__fadeInRight", "animate__fadeOutRight"); setTimeout(() => t.remove(), 400); }, 3000);
  }

  return {
    init, navigate, activateView, toggleSidebar, closeSidebar,
    beginQA, setFact, demoSection, nextSection, qaBack, skipSection, jumpToCategory, setPlantAge,
    viewResult, exportPDF, clearHistory, filterLibrary, openDiseaseModal, closeModal,
    saveName, toast,
    // Mode C — Full Assessment (diagnosis + prevention combined)
    startFull, finishFull, exportFullPDF,
    // Demo and the live Facts & Rules panel
    runDiagnoseDemo, toggleEngine,
    // exposed for admin/chat helpers
    getKB: () => KB, refreshKB: init,
  };
})();

document.addEventListener("DOMContentLoaded", App.init);
