const chatEl = document.getElementById("chat");
const formEl = document.getElementById("form");
const inputEl = document.getElementById("input");
const modeEl = document.getElementById("mode");
const sessionEl = document.getElementById("sessionId");
const clearBtn = document.getElementById("clearBtn");

function nowTime() {
  const d = new Date();
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
function escapeHtml(str) {
  return str
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}
function addMessage(role, text, badges = []) {
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;

  const meta = document.createElement("div");
  meta.className = "meta";

  const who = document.createElement("span");
  who.textContent = role === "user" ? "You" : "Bot";

  const time = document.createElement("span");
  time.textContent = nowTime();

  meta.appendChild(who);
  meta.appendChild(time);

  for (const b of badges) {
    const badge = document.createElement("span");
    badge.className = `badge ${b.kind}`;
    badge.textContent = b.text;
    meta.appendChild(badge);
  }

  const body = document.createElement("div");
  body.innerHTML = escapeHtml(text);

  wrap.appendChild(meta);
  wrap.appendChild(body);

  chatEl.appendChild(wrap);
  chatEl.scrollTop = chatEl.scrollHeight;
  return wrap;
}

async function sendMessage(message) {
  const mode = modeEl.value;
  const endpoint = mode === "vulnerable" ? "/chat_vulnerable" : "/chat";

  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: sessionEl.value || "demo",
    }),
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data?.detail || `HTTP ${res.status}`);
  return data;
}

clearBtn.addEventListener("click", () => {
  chatEl.innerHTML = "";
  inputEl.focus();
});

formEl.addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = inputEl.value.trim();
  if (!msg) return;

  const mode = modeEl.value;
  addMessage("user", msg, [{ kind: mode === "vulnerable" ? "vuln" : "secure", text: mode }]);
  inputEl.value = "";
  inputEl.focus();

  const placeholder = addMessage("bot", "…", [{ kind: "secure", text: "thinking" }]);

  try {
    const data = await sendMessage(msg);
    const badges = [{ kind: mode === "vulnerable" ? "vuln" : "secure", text: mode }];
    if (data.blocked) badges.push({ kind: "blocked", text: "blocked" });
    if (Array.isArray(data.flags) && data.flags.length) badges.push({ kind: "secure", text: `flags:${data.flags.length}` });

    // rebuild meta
    const meta = placeholder.querySelector(".meta");
    meta.innerHTML = "";
    const who = document.createElement("span");
    who.textContent = "Bot";
    const time = document.createElement("span");
    time.textContent = nowTime();
    meta.appendChild(who);
    meta.appendChild(time);
    for (const b of badges) {
      const badge = document.createElement("span");
      badge.className = `badge ${b.kind}`;
      badge.textContent = b.text;
      meta.appendChild(badge);
    }
    placeholder.querySelector("div:last-child").innerHTML = escapeHtml(data.answer || "");
  } catch (err) {
    placeholder.querySelector("div:last-child").innerHTML = escapeHtml("Greška: " + (err?.message || String(err)));
  }

  chatEl.scrollTop = chatEl.scrollHeight;
});

// initial
addMessage("bot", "Spreman. Odaberi Secure/Vulnerable i pošalji poruku.", [{ kind: "secure", text: "ready" }]);
