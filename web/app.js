import { renderRuby } from "./ruby.js";
import { defaultSpeed, chosenSpeed, SPEED_KEY, speakableText, playbackErrorMessage } from "./speech.js";
import { createPlayer } from "./player.js";
import {
  createChatState,
  startConversation,
  endConversation,
  currentConversation,
  isStale,
  commitTurn,
} from "./chat-state.js";

const LEVEL_KEY = "tutor.level";

const setupView = document.getElementById("setup-view");
const chatView = document.getElementById("chat-view");
const levelSelect = document.getElementById("level");
const speedSelect = document.getElementById("speed");
const voiceCreditEl = document.getElementById("voice-credit");
const scenarioInput = document.getElementById("scenario");
const startBtn = document.getElementById("start-btn");
const messagesEl = document.getElementById("messages");
const sendForm = document.getElementById("send-form");
const messageInput = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const endBtn = document.getElementById("end-btn");

const state = createChatState();
const player = createPlayer();
let abortController = null;
let lastTutorEntry = null; // the reply bubble speakReply attaches audio to

levelSelect.value = localStorage.getItem(LEVEL_KEY) || "N5";
speedSelect.value = chosenSpeed(localStorage.getItem(SPEED_KEY), levelSelect.value);
levelSelect.addEventListener("change", () => {
  localStorage.setItem(LEVEL_KEY, levelSelect.value);
  // With no saved speed the select follows the level; a saved speed wins.
  speedSelect.value = chosenSpeed(localStorage.getItem(SPEED_KEY), levelSelect.value);
});
speedSelect.addEventListener("change", () => localStorage.setItem(SPEED_KEY, speedSelect.value));

fetch("/api/voice")
  .then((res) => (res.ok ? res.json() : null))
  .then((body) => {
    if (body && body.credit) voiceCreditEl.textContent = `Voice: ${body.credit}`; // textContent only
  })
  .catch(() => {});

startBtn.addEventListener("click", () => {
  abortController?.abort();
  player.stop();
  startConversation(state);
  messagesEl.replaceChildren();
  setupView.hidden = true;
  chatView.hidden = false;
  messageInput.focus();
  requestReply(null);
});

endBtn.addEventListener("click", () => {
  abortController?.abort();
  player.stop();
  endConversation(state);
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
  requestReply(text);
});

async function requestReply(userText) {
  setWaiting(true);
  const waiting = addTutorBubble("…");
  const conversationId = currentConversation(state);
  abortController = new AbortController();
  // The just-typed message goes into the request but not yet into history;
  // history is only updated after a successful reply (commitTurn).
  const messages = userText === null
    ? state.history
    : [...state.history, { role: "user", content: userText }];
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        level: levelSelect.value,
        scenario: scenarioInput.value,
        messages,
      }),
      signal: abortController.signal,
    });
    if (!res.ok) {
      const detail = await errorDetail(res);
      if (isStale(state, conversationId)) return; // old conversation: drop silently
      waiting.remove();
      addError(detail);
      if (userText !== null) messageInput.value = userText; // let the learner retry
      return;
    }
    const body = await res.json();
    if (isStale(state, conversationId)) return; // old conversation: drop silently
    waiting.remove();
    addTutorTurn(body.reply);
    commitTurn(state, userText, body.reply.text);
    const speakable = speakableText(body.reply.text);
    if (speakable) speakReply(speakable, conversationId);
  } catch (err) {
    if (err.name === "AbortError" || isStale(state, conversationId)) return;
    waiting.remove();
    addError("Could not reach the server. Is it running?");
    if (userText !== null) messageInput.value = userText;
  } finally {
    if (!isStale(state, conversationId)) setWaiting(false);
  }
}

// Speaks a tutor reply. The blob is stored on the reply entry captured when
// the request started, so Replay can re-play it without another /api/speak
// call — even if a newer reply has appeared since. Only the newest reply is
// auto-played. A reply from an old conversation (isStale) is never spoken.
async function speakReply(text, conversationId) {
  if (!text) return;
  const entry = lastTutorEntry; // the bubble this audio belongs to, fixed now
  let blob;
  try {
    const res = await fetch("/api/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, speed: speedSelect.value }),
    });
    if (!res.ok) {
      const detail = await errorDetail(res);
      if (isStale(state, conversationId)) return; // old conversation: drop silently
      addError(detail);
      return;
    }
    blob = await res.blob();
  } catch (err) {
    if (isStale(state, conversationId)) return;
    addError("Could not reach the server. Is it running?");
    return;
  }
  if (isStale(state, conversationId)) return; // old conversation: drop silently
  if (entry) {
    entry.audio = blob;
    const replay = entry.querySelector(".replay-btn");
    if (replay) replay.disabled = false;
  }
  if (entry === lastTutorEntry) await playEntry(blob, conversationId); // play stops any audio already playing
}

// Plays a blob and reports playback failures plainly. AbortError (interrupted
// by stop()/a newer play) stays silent; only a current conversation shows an
// error, and Replay stays available on the entry either way.
async function playEntry(blob, conversationId) {
  try {
    await player.play(blob);
  } catch (err) {
    if (isStale(state, conversationId)) return;
    const message = playbackErrorMessage(err);
    if (message !== null) addError(message);
  }
}

// Reads an error body; non-JSON error responses get a generic message.
async function errorDetail(res) {
  try {
    const body = await res.json();
    if (body && typeof body.detail === "string") return body.detail;
  } catch {
    // not JSON
  }
  return `Server error (${res.status}). Please try again.`;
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

function addTutorBubble(text) {
  const entry = document.createElement("div");
  entry.className = "message tutor";
  const body = document.createElement("div");
  body.className = "body";
  body.textContent = text;
  entry.append(body);
  messagesEl.append(entry);
  scrollDown();
  return entry;
}

function addTutorTurn(reply) {
  const entry = document.createElement("div");
  entry.className = "message tutor";
  lastTutorEntry = entry;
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
        if (!res.ok) {
          addError(await errorDetail(res));
          return;
        }
        const body = await res.json();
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
  if (speakableText(reply.text)) {
    const replay = document.createElement("button");
    replay.type = "button";
    replay.className = "replay-btn";
    replay.textContent = "Replay";
    replay.disabled = true; // enabled when the audio has arrived
    replay.addEventListener("click", () => {
      // stored blob: no new /api/speak call; playEntry catches rejections
      if (entry.audio) playEntry(entry.audio, currentConversation(state));
    });
    entry.append(replay);
  }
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
