/* Tiny fetch wrapper around the Flask JSON API (same origin). */
const API = (() => {
  function authHeaders() {
    const t = localStorage.getItem("cc_admin_token");
    return t ? { Authorization: "Bearer " + t } : {};
  }

  async function request(path, { method = "GET", body, auth = false } = {}) {
    const res = await fetch("/api" + path, {
      method,
      headers: { "Content-Type": "application/json", ...(auth ? authHeaders() : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
    return data;
  }

  return {
    knowledge: () => request("/knowledge"),
    disease: (code) => request("/diseases/" + code),
    diagnose: (payload) => request("/diagnose", { method: "POST", body: payload }),
    history: () => request("/history"),
    deleteHistory: (id) => request("/history/" + id, { method: "DELETE" }),
    clearHistory: () => request("/history", { method: "DELETE" }),
    stats: () => request("/stats"),
    chat: (messages) => request("/chat", { method: "POST", body: { messages } }),
    preventionConfig: () => request("/prevention/config"),
    preventionAssess: (payload) => request("/prevention/assess", { method: "POST", body: payload }),
    assessFull: (payload) => request("/assess/full", { method: "POST", body: payload }),
    login: (password) => request("/auth/login", { method: "POST", body: { password } }),
    adminList: (r) => request("/admin/" + r, { auth: true }),
    adminCreate: (r, b) => request("/admin/" + r, { method: "POST", body: b, auth: true }),
    adminUpdate: (r, id, b) => request(`/admin/${r}/${id}`, { method: "PUT", body: b, auth: true }),
    adminDelete: (r, id) => request(`/admin/${r}/${id}`, { method: "DELETE", auth: true }),
    adminReset: () => request("/admin/reset", { method: "POST", auth: true }),
  };
})();
