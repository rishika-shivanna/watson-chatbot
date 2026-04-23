(function () {
  const script = document.currentScript;
  const apiBase = script?.dataset?.apiBase || "http://localhost:8000";

  const styles = `
    #watson-chat-toggle {
      position: fixed;
      right: 20px;
      bottom: 20px;
      width: 60px;
      height: 60px;
      border: none;
      border-radius: 50%;
      background: #005A8D;
      color: white;
      font-size: 24px;
      cursor: pointer;
      z-index: 99999;
      box-shadow: 0 4px 16px rgba(0,0,0,0.25);
    }
    #watson-chat-panel {
      position: fixed;
      right: 20px;
      bottom: 90px;
      width: 360px;
      height: 520px;
      background: white;
      border-radius: 16px;
      box-shadow: 0 8px 30px rgba(0,0,0,0.2);
      display: none;
      flex-direction: column;
      z-index: 99999;
      overflow: hidden;
      font-family: Arial, sans-serif;
    }
    #watson-chat-header {
      background: #005A8D;
      color: white;
      padding: 14px;
      font-weight: bold;
    }
    #watson-chat-messages {
      flex: 1;
      overflow-y: auto;
      padding: 12px;
      background: #f7f9fb;
    }
    .watson-msg {
      margin-bottom: 10px;
      padding: 10px 12px;
      border-radius: 12px;
      line-height: 1.4;
      font-size: 14px;
      white-space: pre-wrap;
    }
    .watson-user {
      background: #d9ebff;
      margin-left: 50px;
    }
    .watson-bot {
      background: #ffffff;
      border: 1px solid #e5e7eb;
      margin-right: 30px;
    }
    #watson-chat-input-wrap {
      display: flex;
      gap: 8px;
      padding: 12px;
      border-top: 1px solid #e5e7eb;
      background: white;
    }
    #watson-chat-input {
      flex: 1;
      padding: 10px;
      border-radius: 10px;
      border: 1px solid #d1d5db;
    }
    #watson-chat-send {
      padding: 10px 14px;
      border: none;
      background: #005A8D;
      color: white;
      border-radius: 10px;
      cursor: pointer;
    }
    .watson-sources a {
      display: block;
      margin-top: 4px;
      color: #005A8D;
      text-decoration: none;
      font-size: 13px;
    }
    .watson-quick {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 8px 0 12px;
    }
    .watson-quick button {
      border: 1px solid #cbd5e1;
      background: white;
      border-radius: 999px;
      padding: 6px 10px;
      cursor: pointer;
      font-size: 12px;
    }
  `;

  const styleEl = document.createElement("style");
  styleEl.textContent = styles;
  document.head.appendChild(styleEl);

  const toggle = document.createElement("button");
  toggle.id = "watson-chat-toggle";
  toggle.innerText = "💬";

  const panel = document.createElement("div");
  panel.id = "watson-chat-panel";
  panel.innerHTML = `
    <div id="watson-chat-header">Watson Continuing Education Assistant</div>
    <div id="watson-chat-messages"></div>
    <div id="watson-chat-input-wrap">
      <input id="watson-chat-input" placeholder="Ask about courses, discounts, or contact info..." />
      <button id="watson-chat-send">Send</button>
    </div>
  `;

  document.body.appendChild(toggle);
  document.body.appendChild(panel);

  const messages = document.getElementById("watson-chat-messages");
  const input = document.getElementById("watson-chat-input");
  const sendBtn = document.getElementById("watson-chat-send");

  function addMessage(text, who = "bot", sources = []) {
    const div = document.createElement("div");
    div.className = `watson-msg ${who === "user" ? "watson-user" : "watson-bot"}`;
    div.textContent = text;
    messages.appendChild(div);

    if (sources.length) {
      const srcDiv = document.createElement("div");
      srcDiv.className = "watson-msg watson-bot watson-sources";
      srcDiv.innerHTML = "<strong>Sources</strong>";
      sources.forEach((s) => {
        const a = document.createElement("a");
        a.href = s.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = s.title || s.url;
        srcDiv.appendChild(a);
      });
      messages.appendChild(srcDiv);
    }

    messages.scrollTop = messages.scrollHeight;
  }

  function addQuickButtons() {
    const wrap = document.createElement("div");
    wrap.className = "watson-quick";
    const quickPrompts = [
      "What course categories are available?",
      "Are courses self-paced?",
      "Do you offer discounts?",
      "How do I contact Watson Continuing Education?",
    ];

    quickPrompts.forEach((q) => {
      const btn = document.createElement("button");
      btn.textContent = q;
      btn.onclick = () => {
        input.value = q;
        sendMessage();
      };
      wrap.appendChild(btn);
    });

    messages.appendChild(wrap);
  }

  async function sendMessage() {
    const text = input.value.trim();
    if (!text) return;

    addMessage(text, "user");
    input.value = "";

    try {
      const res = await fetch(`${apiBase}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ message: text }),
      });

      const data = await res.json();
      addMessage(
        data.answer || "No answer returned.",
        "bot",
        data.sources || [],
      );
    } catch (err) {
      addMessage("Sorry, I couldn’t reach the chatbot service.", "bot");
    }
  }

  toggle.onclick = () => {
    panel.style.display = panel.style.display === "flex" ? "none" : "flex";
  };

  sendBtn.onclick = sendMessage;
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendMessage();
  });

  addMessage(
    "Hi! Ask me about Watson Continuing Education courses, registration details on the page, discounts, or contact information.",
    "bot",
  );
  addQuickButtons();
})();
