/* Admin knowledge-base editor — login + CRUD over every KB table. */
const Admin = (() => {
  const SEVERITIES = ["Critical", "High", "Medium", "Low"];
  const LEVELS = ["HIGH", "MEDIUM", "LOW"];
  const CONDITION_HELP =
    'JSON condition, e.g. {"op":"OR","facts":["F1","F2"]} or ' +
    '{"op":"AND","parts":[{"op":"OR","facts":["F5","F6"]},{"op":"AND","facts":["F7"]}]}';

  let tab = "facts";
  let items = [];
  let editingId = null; // 'new' | id
  let fieldsCache = []; // field defs for the open form

  function resources() {
    const KB = App.getKB();
    const catOpts = KB.categories.map((c) => ({ value: c.key, label: `${c.key} — ${c.label}` }));
    const disOpts = KB.diseases.map((d) => ({ value: d.code, label: `${d.code} — ${d.name}` }));
    return {
      facts: { label: "Facts", columns: ["code", "category_key", "description"], fields: [
        { name: "code", type: "text" }, { name: "category_key", type: "select", options: catOpts },
        { name: "description", type: "textarea" }, { name: "question_text", type: "textarea" },
        { name: "hint", type: "textarea" }, { name: "order", type: "number" }] },
      diseases: { label: "Diseases", columns: ["code", "name", "severity"], fields: [
        { name: "code", type: "text" }, { name: "name", type: "text" }, { name: "short_name", type: "text" },
        { name: "icon", type: "text" }, { name: "color", type: "color" },
        { name: "severity", type: "select", options: SEVERITIES.map((s) => ({ value: s, label: s })) },
        { name: "display_category", type: "text" }, { name: "description", type: "textarea" }] },
      categories: { label: "Categories", columns: ["key", "label", "order"], fields: [
        { name: "key", type: "text" }, { name: "label", type: "text" }, { name: "emoji", type: "text" },
        { name: "icon", type: "text" }, { name: "color", type: "color" }, { name: "bg", type: "color" },
        { name: "order", type: "number" }, { name: "gateway_text", type: "textarea" }, { name: "gateway_hint", type: "textarea" }] },
      "diagnosis-rules": { label: "Diagnosis Rules", columns: ["code", "conclusion", "label"], fields: [
        { name: "code", type: "text" }, { name: "label", type: "text" },
        { name: "conclusion", type: "select", options: disOpts }, { name: "condition", type: "json" }] },
      "treatment-rules": { label: "Treatment Rules", columns: ["code", "disease_code"], fields: [
        { name: "code", type: "text" }, { name: "disease_code", type: "select", options: disOpts },
        { name: "treatments", type: "list" }] },
      "risk-rules": { label: "Risk Rules", columns: ["code", "disease_code", "level"], fields: [
        { name: "code", type: "text" }, { name: "disease_code", type: "select", options: disOpts },
        { name: "label", type: "text" }, { name: "level", type: "select", options: LEVELS.map((l) => ({ value: l, label: l })) },
        { name: "condition", type: "json" }] },
    };
  }

  function authed() { return !!localStorage.getItem("cc_admin_token"); }

  function open() {
    document.getElementById("adminTopActions").style.display = authed() ? "flex" : "none";
    if (!authed()) { renderLogin(); return; }
    renderShell();
    loadTab();
  }

  function renderLogin() {
    document.getElementById("adminBody").innerHTML = `
      <div class="admin-login">
        <div class="admin-login-icon">🔐</div>
        <h2>Admin Login</h2>
        <p class="settings-desc">Edit facts, diseases and rules without touching any code.</p>
        <div class="settings-row" style="margin-top:14px">
          <input type="password" class="field-input" id="adminPass" placeholder="Admin password"
                 onkeydown="if(event.key==='Enter')Admin.login()">
          <button class="btn-save" onclick="Admin.login()">Log in</button>
        </div>
      </div>`;
  }

  async function login() {
    const pass = document.getElementById("adminPass").value;
    try {
      const { token } = await API.login(pass);
      localStorage.setItem("cc_admin_token", token);
      App.toast("Welcome, admin!", "success");
      open();
    } catch (e) { App.toast(e.message, "error"); }
  }

  function logout() {
    localStorage.removeItem("cc_admin_token");
    App.toast("Logged out.", "info");
    open();
  }

  function renderShell() {
    const R = resources();
    const tabs = Object.entries(R).map(([k, r]) =>
      `<button class="admin-tab${tab === k ? " active" : ""}" onclick="Admin.selectTab('${k}')">${r.label}</button>`).join("");
    document.getElementById("adminBody").innerHTML = `
      <div class="admin-tabs">${tabs}</div>
      <div class="admin-toolbar">
        <span id="adminCount"></span>
        <button class="btn-save" onclick="Admin.startNew()"><i class="fas fa-plus"></i> Add new</button>
      </div>
      <div class="admin-table-wrap"><table class="admin-table" id="adminTable"></table></div>`;
  }

  function selectTab(k) { tab = k; renderShell(); loadTab(); }

  async function loadTab() {
    try {
      items = await API.adminList(tab);
      renderTable();
    } catch (e) {
      App.toast(e.message, "error");
      if (String(e.message).includes("Unauthorized")) logout();
    }
  }

  function fmt(v) {
    if (v == null) return "";
    if (typeof v === "object") v = JSON.stringify(v);
    v = String(v);
    return v.length > 70 ? v.slice(0, 70) + "…" : v;
  }

  function renderTable() {
    const cfg = resources()[tab];
    document.getElementById("adminCount").textContent = `${items.length} ${cfg.label.toLowerCase()}`;
    const head = `<thead><tr>${cfg.columns.map((c) => `<th>${c}</th>`).join("")}<th style="width:110px">Actions</th></tr></thead>`;
    const body = items.map((it, i) => `
      <tr>${cfg.columns.map((c) => `<td>${fmt(it[c])}</td>`).join("")}
        <td>
          <button class="icon-btn" onclick="Admin.startEdit(${i})"><i class="fas fa-pen"></i></button>
          <button class="icon-btn danger" onclick="Admin.remove(${i})"><i class="fas fa-trash"></i></button>
        </td></tr>`).join("");
    document.getElementById("adminTable").innerHTML = head + `<tbody>${body}</tbody>`;
  }

  function fieldInput(f, value) {
    const label = `<span class="admin-field-label">${f.name.replace(/_/g, " ")}</span>`;
    let input;
    if (f.type === "textarea" || f.type === "list") {
      input = `<textarea data-name="${f.name}" rows="${f.type === "list" ? 4 : 2}" placeholder="${f.type === "list" ? "One item per line" : ""}">${value || ""}</textarea>`;
    } else if (f.type === "json") {
      input = `<textarea data-name="${f.name}" class="mono" rows="5">${value || ""}</textarea><span class="admin-field-help">${CONDITION_HELP}</span>`;
    } else if (f.type === "select") {
      input = `<select data-name="${f.name}"><option value="">— choose —</option>${f.options.map((o) => `<option value="${o.value}"${o.value === value ? " selected" : ""}>${o.label}</option>`).join("")}</select>`;
    } else if (f.type === "color") {
      input = `<div class="admin-color-row"><input type="color" value="${value || "#2C5F3F"}" oninput="this.nextElementSibling.value=this.value"><input type="text" data-name="${f.name}" value="${value || ""}"></div>`;
    } else {
      input = `<input type="${f.type === "number" ? "number" : "text"}" data-name="${f.name}" value="${value ?? ""}">`;
    }
    return `<label class="admin-field">${label}${input}</label>`;
  }

  function openForm(title, getValue) {
    const cfg = resources()[tab];
    fieldsCache = cfg.fields;
    document.getElementById("adminModalTitle").textContent = title;
    document.getElementById("adminForm").innerHTML = cfg.fields.map((f) => fieldInput(f, getValue(f))).join("");
    document.getElementById("adminModalOverlay").classList.add("open");
  }

  function startNew() {
    editingId = "new";
    openForm("Add " + resources()[tab].label.replace(/s$/, ""), (f) => (f.type === "number" ? 0 : ""));
  }

  function startEdit(i) {
    const item = items[i];
    editingId = item.id;
    openForm("Edit " + resources()[tab].label.replace(/s$/, ""), (f) => {
      const v = item[f.name];
      if (f.type === "json") return JSON.stringify(v ?? {}, null, 2);
      if (f.type === "list") return (v || []).join("\n");
      return v ?? "";
    });
  }

  function closeForm() {
    document.getElementById("adminModalOverlay").classList.remove("open");
    editingId = null;
  }

  async function save() {
    const payload = {};
    for (const f of fieldsCache) {
      const el = document.querySelector(`#adminForm [data-name="${f.name}"]`);
      const raw = el ? el.value : "";
      if (f.type === "json") {
        try { payload[f.name] = JSON.parse(raw || "{}"); }
        catch { App.toast(`Invalid JSON in "${f.name}".`, "error"); return; }
      } else if (f.type === "list") {
        payload[f.name] = raw.split("\n").map((s) => s.trim()).filter(Boolean);
      } else if (f.type === "number") {
        payload[f.name] = Number(raw) || 0;
      } else payload[f.name] = raw;
    }
    try {
      if (editingId === "new") await API.adminCreate(tab, payload);
      else await API.adminUpdate(tab, editingId, payload);
      App.toast("Saved.", "success");
      closeForm();
      await loadTab();
      await App.refreshKB(); // so the rest of the app sees the change
    } catch (e) { App.toast(e.message, "error"); }
  }

  async function remove(i) {
    const item = items[i];
    if (!confirm(`Delete ${item.code || item.key || item.id}?`)) return;
    try {
      await API.adminDelete(tab, item.id);
      App.toast("Deleted.", "info");
      await loadTab();
      await App.refreshKB();
    } catch (e) { App.toast(e.message, "error"); }
  }

  async function reset() {
    if (!confirm("Reset the entire knowledge base to factory defaults?")) return;
    try {
      await API.adminReset();
      App.toast("Knowledge base reset.", "success");
      await loadTab();
      await App.refreshKB();
    } catch (e) { App.toast(e.message, "error"); }
  }

  return { open, login, logout, selectTab, startNew, startEdit, closeForm, save, remove, reset };
})();
