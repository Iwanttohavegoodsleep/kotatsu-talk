import { renderRuby } from "./ruby.js";

const LEVEL_KEY = "tutor.level";

const setupView = document.getElementById("setup-view");
const chatView = document.getElementById("chat-view");
const levelSelect = document.getElementById("level");
const scenarioInput = document.getElementById("scenario");
const startBtn = document.getElementById("start-btn");
const messagesEl = document.getElementById("messages");
const sendForm = document.getElementById("send-form");
const messageInput = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const endBtn = document.getElementById("end-btn");

let history = []; // [{role: "user"|"assistant", content: string}]

levelSelect.value = localStorage.getItem(LEVEL_KEY) || "N5";
levelSelect.addEventListener("change", () => localStorage.setItem(LEVEL_KEY, levelSelect.value));

startBtn.addEventListener("click", () => {
  history = [];
  messagesEl.replaceChildren();
  setupView.hidden = true;
  chatView.hidden = false;
  messageInput.focus();
  requestReply();
});

endBtn.addEventListener("click", () => {
  history = [];
  messagesEl.replaceChildren();
  chatView.hidden = true;
  setupView.hidden = false;
});

sendForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const text = messageInput.value.trim();
  if (!text) return;
  messageInput.value = "";
  addLearnerTurn(text);
  history.push({ role: "user", content: text });
  requestReply();
});

async function requestReply() {
  setWaiting(true);
  const waiting = addTutorBubble("…");
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        level: levelSelect.value,
        scenario: scenarioInput.value,
        messages: history,
      }),
    });
    const body = await res.json();
    if (!res.ok) {
      waiting.remove();
      addError(body.detail || "Something went wrong. Please try again.");
      return;
    }
    waiting.remove();
    addTutorTurn(body.reply);
    history.push({ role: "assistant", content: body.reply.text });
  } catch {
    waiting.remove();
    addError("Could not reach the server. Is it running?");
  } finally {
    setWaiting(false);
  }
}

function setWaiting(waiting) {
  sendBtn.disabled = waiting;
  messageInput.disabled = waiting;
}

function addLearnerTurn(text) {
  const entry = document.createElement("div");
  entry.className = "message learner";
  const label = document.createElement("div");
  label.className = "label";
  label.textContent = "What I heard";
  const body = document.createElement("div");
  body.className = "body";
  body.textContent = text; // textContent: learner text is never HTML
  entry.append(label, body);
  messagesEl.append(entry);
  scrollDown();
}

function addTutorBubble(html) {
  const entry = document.createElement("div");
  entry.className = "message tutor";
  const body = document.createElement("div");
  body.className = "body";
  body.innerHTML = html;
  entry.append(body);
  messagesEl.append(entry);
  scrollDown();
  return entry;
}

function addTutorTurn(reply) {
  const entry = document.createElement("div");
  entry.className = "message tutor";
  const body = document.createElement("div");
  body.className = "body";
  body.innerHTML = renderRuby(reply.segments); // tutor text only via renderRuby
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "english-toggle";
  toggle.textContent = "Show English";
  const english = document.createElement("div");
  english.className = "english";
  english.hidden = true;
  let translation = null;
  toggle.addEventListener("click", async () => {
    if (translation === null) {
      toggle.disabled = true;
      try {
        const res = await fetch("/api/translate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: reply.text }),
        });
        const body = await res.json();
        if (!res.ok) {
          addError(body.detail || "Translation failed.");
          return;
        }
        translation = body.english;
        english.textContent = translation; // textContent: never HTML
      } catch {
        addError("Could not reach the server. Is it running?");
        return;
      } finally {
        toggle.disabled = false;
      }
    }
    english.hidden = !english.hidden;
    toggle.textContent = english.hidden ? "Show English" : "Hide English";
  });
  entry.append(body, toggle, english);
  messagesEl.append(entry);
  scrollDown();
}

function addError(text) {
  const entry = document.createElement("div");
  entry.className = "message error";
  entry.textContent = text; // textContent: error text is never HTML
  messagesEl.append(entry);
  scrollDown();
}

function scrollDown() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}
