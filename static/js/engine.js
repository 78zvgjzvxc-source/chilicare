/* Client-side mirror of the server inference engines.
   Used ONLY to power the live "engine" side-panel as the user answers — the
   authoritative result is always computed on the server when they submit. */
const CCEngine = (() => {
  function evalCond(cond, mem) {
    if (!cond) return false;
    const { op, facts, parts } = cond;
    if (op === "AND") {
      if (parts) return parts.every((p) => evalCond(p, mem));
      if (facts) return facts.every((f) => mem.has(f));
    } else if (op === "OR") {
      if (parts) return parts.some((p) => evalCond(p, mem));
      if (facts) return facts.some((f) => mem.has(f));
    }
    return false;
  }

  function condText(node) {
    if (!node) return "?";
    const join = node.op === "AND" ? " AND " : " OR ";
    if (node.parts) return "(" + node.parts.map(condText).join(join) + ")";
    return (node.facts || []).join(join);
  }

  const LEAF_SEVERITY = (yesFacts, KB) => {
    const leaf = new Set(KB.facts.filter((f) => f.category_key === "leaf").map((f) => f.code));
    const n = yesFacts.filter((f) => leaf.has(f)).length;
    return n > 7 ? "HIGH" : n >= 3 ? "MODERATE" : "LOW";
  };

  // ── Diagnosis (Mode B) ──────────────────────────────────────────────────────
  function runDiagnosis(yesFacts, KB) {
    const mem = new Set(yesFacts);
    const byCode = Object.fromEntries(KB.diseases.map((d) => [d.code, d]));
    const fired = [];
    const diagnosed = [];

    let changed = true;
    while (changed) {
      changed = false;
      for (const rule of KB.diagnosisRules || []) {
        if (fired.some((f) => f.code === rule.code)) continue;
        if (evalCond(rule.condition, mem)) {
          if (!diagnosed.includes(rule.conclusion)) { diagnosed.push(rule.conclusion); changed = true; }
          const dn = byCode[rule.conclusion]?.name || rule.conclusion;
          fired.push({ code: rule.code, text: `IF ${condText(rule.condition)} THEN ${dn}` });
        }
      }
    }
    const risks = [];
    for (const rule of KB.riskRules || []) {
      if (evalCond(rule.condition, mem)) {
        fired.push({ code: rule.code, text: `IF ${condText(rule.condition)} THEN ${rule.label}` });
        risks.push(rule);
      }
    }
    const produced = diagnosed.map((c) => ({ code: c, text: byCode[c]?.name || c }));
    return { severity: LEAF_SEVERITY(yesFacts, KB), diseases: diagnosed, risks, produced, fired };
  }

  // ── Prevention (Mode A) ─────────────────────────────────────────────────────
  const RISK_ORDER = { LOW: 0, MODERATE: 1, HIGH: 2, "VERY HIGH": 3 };
  const RISK_NAME = ["LOW", "MODERATE", "HIGH", "VERY HIGH"];

  function runPrevention(facts, rules) {
    const mem = new Set(facts.filter(Boolean));
    const fired = [];
    const produced = [];
    let changed = true;
    while (changed) {
      changed = false;
      for (const rule of rules || []) {
        if (fired.some((f) => f.code === rule.code)) continue;
        if (evalCond(rule.condition, mem)) {
          if (!mem.has(rule.produces)) { mem.add(rule.produces); changed = true; }
          produced.push({ code: rule.produces, text: rule.message, kind: rule.kind });
          fired.push({ code: rule.code, text: `IF ${condText(rule.condition)} THEN ${rule.produces}`,
                       kind: rule.kind, risk_level: rule.risk_level, message: rule.message });
        }
      }
    }
    let score = 0;
    const risks = [];
    const recommendations = [];
    const seen = new Set();
    for (const f of fired) {
      if (f.kind === "risk") {
        score = Math.max(score, RISK_ORDER[f.risk_level] || 0);
        risks.push({ ruleId: f.code, label: f.message, level: f.risk_level });
      } else if (f.kind === "recommendation" && !seen.has(f.message)) {
        seen.add(f.message);
        recommendations.push({ ruleId: f.code, text: f.message });
      }
    }
    const risk = risks.length ? RISK_NAME[score] : "LOW";
    return { riskLevel: risk, risks, recommendations, produced, fired };
  }

  // ── Shared side-panel renderer ──────────────────────────────────────────────
  function renderPanel(el, state) {
    if (!el) return;
    const riskCls = "risk-" + (state.risk || "LOW").toLowerCase().replace(/\s+/g, "-");
    const entered = state.entered || [];
    const produced = state.produced || [];
    const fired = state.fired || [];
    el.innerHTML = `
      <div class="engine-title">${state.title}</div>
      <div class="engine-counters">
        <div class="ec"><span class="ec-val">${state.facts}</span><span class="ec-lbl">FACTS</span></div>
        <div class="ec"><span class="ec-val">${fired.length}</span><span class="ec-lbl">RULES</span></div>
        <div class="ec"><span class="ec-val ec-risk ${riskCls}">${state.risk}</span><span class="ec-lbl">RISK</span></div>
        <div class="ec"><span class="ec-val">${state.mode}</span><span class="ec-lbl">MODE</span></div>
      </div>
      <div class="engine-section-title">Facts Entered (${entered.length})</div>
      <div class="engine-facts">${
        entered.length
          ? entered.map((p) => `<div class="engine-fact"><span class="rule-tag">${p.code}</span><span>${p.text}</span></div>`).join("")
          : '<span class="engine-empty">Nothing entered yet — answer a question.</span>'
      }</div>
      <div class="engine-section-title">Facts Produced (${produced.length})</div>
      <div class="engine-facts">${
        produced.length
          ? produced.map((p) => `<div class="engine-fact"><span class="rule-tag">${p.code}</span><span>${p.text}</span></div>`).join("")
          : '<span class="engine-empty">No facts derived yet.</span>'
      }</div>
      <div class="engine-section-title">Rules Fired (${fired.length})</div>
      <div class="engine-rules">${
        fired.length
          ? fired.slice().reverse().map((r) => `<div class="engine-rule"><span class="rule-tag">${r.code}</span> ${r.text}</div>`).join("")
          : '<span class="engine-empty">No rules fired yet.</span>'
      }</div>`;
  }

  return { evalCond, runDiagnosis, runPrevention, renderPanel };
})();
