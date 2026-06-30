/* Floating AI chat assistant. */
const Chat = (() => {
  const WELCOME = {
    role: "assistant",
    content:
      "Hi! I'm the ChiliCare Assistant 🌶. Ask me about chili plant diseases, symptoms, or treatments — or paste your diagnosis and I'll explain it.",
  };
  let messages = [WELCOME];
  let open = false;
  let sending = false;

  function toggle() {
    open = !open;
    document.getElementById("chatPanel").style.display = open ? "flex" : "none";
    document.getElementById("chatFabIcon").className = open ? "fas fa-times" : "fas fa-comment-dots";
    if (open) render();
  }

  function render() {
    const box = document.getElementById("chatMessages");
    box.innerHTML =
      messages.map((m) => `<div class="chat-msg chat-${m.role}">${escapeHtml(m.content)}</div>`).join("") +
      (sending ? `<div class="chat-msg chat-assistant chat-typing"><span></span><span></span><span></span></div>` : "");
    box.scrollTop = box.scrollHeight;
  }

  function escapeHtml(s) {
    const d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML.replace(/\n/g, "<br>");
  }

  async function send() {
    const input = document.getElementById("chatInput");
    const text = input.value.trim();
    if (!text || sending) return;
    messages.push({ role: "user", content: text });
    input.value = "";
    sending = true;
    render();
    try {
      const payload = messages.filter((m) => m !== WELCOME);
      const { reply } = await API.chat(payload);
      messages.push({ role: "assistant", content: reply });
    } catch (e) {
      messages.push({ role: "assistant", content: "⚠️ " + e.message });
    } finally {
      sending = false;
      render();
    }
  }

  // Enter to send (Shift+Enter for newline)
  document.addEventListener("DOMContentLoaded", () => {
    const input = document.getElementById("chatInput");
    if (input) {
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
      });
    }
  });

  return { toggle, send };
})();
