import { renderRuby } from "./ruby.js";
import { defaultSpeed, chosenSpeed, SPEED_KEY, speakableText, playbackErrorMessage } from "./speech.js";
import { createPlayer } from "./player.js";
import { createRecorder } from "./recorder.js";
import { isTalkKey, holdResult, talkKeyInput } from "./talk.js";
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
const talkBtn = document.getElementById("talk-btn");
const sendBtn = document.getElementById("send-btn");
const endBtn = document.getElementById("end-btn");

const state = createChatState();
const player = createPlayer();
const recorder = createRecorder();
let abortController = null;
let lastTutorEntry = null; // the reply bubble speakReply attaches audio to
let recording = false;
let starting = null; // the pending recorder.start() promise, so endTalk can wait it out
let pressedAt = 0;
let voiceTurnStart = null; // performance.now() when a spoken turn was released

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
  cancelRecording(); // a hold in progress stops the mic; no turn is sent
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
  cancelRecording(); // a hold in progress stops the mic; no turn is sent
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
  voiceTurnStart = null; // timing log is for spoken turns only
  addLearnerTurn(text);
  requestReply(text);
});

// Hold to talk, mouse and touch: press = start, release or leaving = stop.
talkBtn.addEventListener("pointerdown", (e) => {
  e.preventDefault();
  startTalk();
});
talkBtn.addEventListener("pointerup", endTalk);
talkBtn.addEventListener("pointerleave", endTalk);
talkBtn.addEventListener("pointercancel", endTalk);

// Space bar works the same when the cursor is not in a text field.
window.addEventListener("keydown", (e) => {
  if (isTalkKey(talkKeyInput(e))) {
    e.preventDefault(); // keep the page from scrolling
    startTalk();
  }
});
window.addEventListener("keyup", (e) => {
  if (talkKeyInput(e).code === "Space" && recording) endTalk();
});

async function startTalk() {
  if (recording || talkBtn.disabled || chatView.hidden) return; // a turn is in flight, or no chat yet
  recording = true;
  pressedAt = performance.now();
  player.stop(); // talking over the tutor stops its voice (and keeps it out of the mic)
  talkBtn.textContent = "Recording… release to send";
  talkBtn.classList.add("recording");
  starting = recorder.start();
  try {
    await starting;
  } catch {
    recording = false;
    talkBtn.textContent = "Hold to talk";
    talkBtn.classList.remove("recording");
    addError("The app can't use your microphone. Allow microphone access in the browser, or type instead.");
  }
}

// Resets the hold UI and waits out a pending recorder.start() (slow on first
// use: permission prompt). Returns false when the start failed, so the mic
// never came on and there is nothing to stop.
async function settleRecording() {
  recording = false;
  talkBtn.textContent = "Hold to talk";
  talkBtn.classList.remove("recording");
  if (starting) {
    try {
      await starting;
    } catch {
      return false; // startTalk already reported the failure
    }
  }
  return true;
}

async function endTalk() {
  if (!recording) return;
  const releasedAt = performance.now();
  // Talk and Send are locked from the moment Talk is released, so a second
  // press can't start while this recording is still stopping.
  setWaiting(true);
  if (!(await settleRecording())) {
    setWaiting(false); // the mic never started: nothing to send
    return;
  }
  const wav = await recorder.stop(); // also stops the mic track
  if (holdResult(pressedAt, releasedAt) === "ignore") {
    setWaiting(false); // mis-click: unlock and send nothing
    return;
  }
  await sendSpokenTurn(wav, releasedAt);
}

// End/Start pressed mid-hold: stop the mic and send no turn.
async function cancelRecording() {
  if (!recording) return;
  if (!(await settleRecording())) return;
  await recorder.stop();
}

// Sends one recorded turn: WAV -> /api/transcribe -> chat. Talk and Send stay
// disabled until the reply arrives or fails, so turns can't overlap.
async function sendSpokenTurn(wav, releasedAt) {
  const conversationId = currentConversation(state);
  setWaiting(true);
  let text;
  try {
    const res = await fetch("/api/transcribe", {
      method: "POST",
      headers: { "Content-Type": "audio/wav" },
      body: wav,
    });
    if (!res.ok) {
      if (!isStale(state, conversationId)) {
        addError(await errorDetail(res));
        setWaiting(false);
      }
      return;
    }
    const body = await res.json();
    if (isStale(state, conversationId)) return;
    text = body.text;
  } catch {
    if (isStale(state, conversationId)) return;
    addError("Could not reach the server. Is it running?");
    setWaiting(false);
    return;
  }
  if (!text) {
    addError("I didn't catch that. Hold the button and try again.");
    setWaiting(false);
    return;
  }
  voiceTurnStart = releasedAt;
  addLearnerTurn(text, { spoken: true });
  await requestReply(text); // re-enables Talk/Send when the reply arrives or fails
}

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
    if (voiceTurnStart !== null) {
      // Step 6 timing: letting go of Talk -> this turn's reply audio starts.
      console.info("voice turn: release → reply audio", Math.round(performance.now() - voiceTurnStart), "ms");
      voiceTurnStart = null;
    }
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
  talkBtn.disabled = waiting;
  messageInput.disabled = waiting;
}

// The "What I heard" label marks spoken turns only; typed turns get no label.
function addLearnerTurn(text, { spoken = false } = {}) {
  const entry = document.createElement("div");
  entry.className = "message learner";
  if (spoken) {
    const label = document.createElement("div");
    label.className = "label";
    label.textContent = "What I heard";
    entry.append(label);
  }
  const body = document.createElement("div");
  body.className = "body";
  body.textContent = text; // textContent: learner text is never HTML
  entry.append(body);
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
