import { renderRuby } from "./ruby.js";
import { pickVerb, formatElapsed } from "./thinking.js";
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
import { hasReviewable, reviewRequest, changedParts, markPieces, praiseParts, redPen } from "./review-logic.js";
import { parseMouth, acceptMood } from "./mouth.js";
import { checkVrmFile, saveAvatar, loadSavedAvatar, clearAvatar, DEFAULT_AVATAR_CREDIT, readableName } from "./avatar-store.js";
import { THEME_KEY, loadTheme, nextTheme } from "./theme.js";
import * as icons from "./icons.js";
import { PLACES, PLACE_KEY, placeById, pickImage } from "./places.js";
import {
  PROVIDER_HEADER,
  CLOUD_SETUP_HINT,
  CLOUD_PROVIDERS,
  setupBlock,
  showSetupHelp,
  createProviderState,
  withHealth,
  requestProvider,
  providerHeader,
  noticeText,
} from "./provider.js";
import { serviceLine, showsLine, allOk } from "./services.js";
import { initSetupView } from "./setup-view.js";

const LEVEL_KEY = "tutor.level";
const AVATAR_KEY = "tutor.avatar";
const AVATAR_URL = "/avatars/default.vrm";
const AVATAR_ERROR = "The avatar couldn't be shown. The conversation works as usual.";
const OWN_AVATAR_FAILED = "That file couldn't be loaded as a VRM avatar. Using the default.";

const setupView = document.getElementById("setup-view");
const chatView = document.getElementById("chat-view");
const levelSelect = document.getElementById("level");
const speedSelect = document.getElementById("speed");
const providerSelect = document.getElementById("provider");
const cloudOption = providerSelect.querySelector('option[value="cloud"]');
const providerHint = document.getElementById("provider-hint");
const providerNotice = document.getElementById("provider-notice");
const cloudSetupHelp = document.getElementById("cloud-setup-help");
const cloudSetupIntro = document.getElementById("cloud-setup-intro");
const cloudProviderSelect = document.getElementById("cloud-provider-select");
const cloudSetupBlock = document.getElementById("cloud-setup-block");
const cloudCopyBtn = document.getElementById("cloud-copy-btn");
const cloudKeyLink = document.getElementById("cloud-key-link");
const cloudSetupNote = document.getElementById("cloud-setup-note");
const chatProviderNotice = document.getElementById("chat-provider-notice");
const placeSelect = document.getElementById("place");
const avatarToggle = document.getElementById("avatar-toggle");
const avatarPanel = document.getElementById("avatar-panel");
const sceneEl = document.getElementById("scene");
const placeTag = document.getElementById("place-tag");
const avatarStatus = document.getElementById("avatar-status");
const avatarSelect = document.getElementById("avatar-select");
const avatarFile = document.getElementById("avatar-file");
const avatarName = document.getElementById("avatar-name");
const avatarCreditEl = document.getElementById("avatar-credit");
const placeCreditEl = document.getElementById("place-credit");
const ownOption = avatarSelect.querySelector('option[value="own"]');
const voiceCreditEl = document.getElementById("voice-credit");
const scenarioInput = document.getElementById("scenario");
const startBtn = document.getElementById("start-btn");
const setupStage = document.getElementById("setup-stage");
const stageSceneEl = document.getElementById("stage-scene");
const stageStatusEl = document.getElementById("stage-status");
const stageLabelEl = document.getElementById("stage-avatar-label");
const stageLoadBtn = document.getElementById("stage-load-btn");
const stageToggleBtn = document.getElementById("stage-avatar-toggle-btn");
const stageDefaultBtn = document.getElementById("stage-default-btn");
const modelName = document.getElementById("model-name");
const providerLocalLine = document.getElementById("provider-local-line");
const placeTilesEl = document.getElementById("place-tiles");
const levelButtonsEl = document.getElementById("level-buttons");
const speedButtonsEl = document.getElementById("speed-buttons");
const providerButtonsEl = document.getElementById("provider-buttons");
const themeBtn = document.getElementById("theme-btn");
const messagesEl = document.getElementById("messages");
const sendForm = document.getElementById("send-form");
const messageInput = document.getElementById("message-input");
const talkBtn = document.getElementById("talk-btn");
const sendBtn = document.getElementById("send-btn");
const endBtn = document.getElementById("end-btn");
const chatTitle = document.getElementById("chat-title");
const talkLabel = document.getElementById("talk-label");
const linesBtn = document.getElementById("lines-btn");
const waveBars = [...document.querySelectorAll("#wave i")];
const reviewView = document.getElementById("review-view");
const reviewRoom = document.getElementById("review-room");
const reviewProviderNotice = document.getElementById("review-provider-notice");
const reviewTabs = document.getElementById("review-tabs");
const tabReview = document.getElementById("tab-review");
const tabConversation = document.getElementById("tab-conversation");
const reviewStatus = document.getElementById("review-status");
const reviewBook = document.getElementById("review-book");
const reviewLeft = document.getElementById("review-left");
const reviewRight = document.getElementById("review-right");
const reviewDesk = document.getElementById("review-desk");
const serviceVoiceLine = document.getElementById("service-voice");
const serviceLocalLine = document.getElementById("service-local");
const startVoiceBtn = document.getElementById("start-voice-btn");
const startLocalBtn = document.getElementById("start-local-btn");

const state = createChatState();
const player = createPlayer();
const recorder = createRecorder();
let abortController = null;
let lastTutorEntry = null; // the reply bubble speakReply attaches audio to
let recording = false;
let starting = null; // the pending recorder.start() promise, so endTalk can wait it out
let pressedAt = 0;
let voiceTurnStart = null; // performance.now() when a spoken turn was released

// Live touches (plan 5 task 5): the mic wave frame and the role request that is sent once per conversation, after the first
// speech audio ("Try this scenario again" keeps the role).
let waveFrame = null;
let roleRequested = false;

// Avatar and moods. Every tutor reply gets a turn number; a mood answer is kept
// only for the current turn, before that turn's speech has finished (acceptMood).
let avatar = null; // createAvatar(...) result while the avatar is on and working
let avatarStarting = null; // the pending start (import + load), so it runs once
let avatarFailed = false; // a load or WebGL error: don't try again this visit
let tutorTurn = 0;
let turnFinished = true;
let speakingTurn = null; // the turn whose audio the player is playing
let replySeq = 0; // goes up with every reply request: a voice that arrives after the learner sent the next message never auto-plays
let turnMood = "neutral"; // the accepted mood of the current turn (shown once the model has loaded)
let lastReaction = null; // the reaction clip played last (a variant is not repeated)
player.onFinish(() => {
  if (speakingTurn !== null && speakingTurn === tutorTurn) turnFinished = true;
  speakingTurn = null;
  avatarPanel.classList.remove("speaking"); // the glow ends with the audio
});

// Review state: the pending /api/review fetch, a review id (bumped when a
// review starts and when the learner leaves, so a late answer is dropped,
// like isStale), the conversation and answer being shown, and the
// "Hold to talk" try of the fix being shown.
let reviewAbort = null;
let reviewSeq = 0;
let reviewHistory = []; // the conversation, for "Read the conversation again"
let reviewData = null; // the /api/review answer: fixes, phrases, praise
let reviewFixIndex = 0;
let tryTalkBtn = null; // the .review-talk-btn of the fix whose try step is showing
let tryFix = null; // the fix being tried
let tryEl = null; // the .fix element being shown
let reviewRecording = false;
let reviewStarting = null;
let reviewPressedAt = 0;

// Setup-screen service status (/api/services): the last answer and the poll
// timer (every ~3 s until every part is ok). Declared here so the provider
// refresh below can re-render the lines when Cloud availability arrives.
let servicesData = null;
let servicesTimer = null;

// The setup buttons/tiles wiring (setup-view.js), created further down once
// the stage avatar state exists; refreshProviderUI runs before that.
let setupUI = null;

levelSelect.value = localStorage.getItem(LEVEL_KEY) || "N5";
speedSelect.value = chosenSpeed(localStorage.getItem(SPEED_KEY), levelSelect.value);
levelSelect.addEventListener("change", () => {
  localStorage.setItem(LEVEL_KEY, levelSelect.value);
  // With no saved speed the select follows the level; a saved speed wins.
  speedSelect.value = chosenSpeed(localStorage.getItem(SPEED_KEY), levelSelect.value);
});
speedSelect.addEventListener("change", () => {
  localStorage.setItem(SPEED_KEY, speedSelect.value);
});

// Dark/light theme: dark is the default, anything stored but "light" is dark.
let theme = loadTheme(localStorage.getItem(THEME_KEY));
function applyTheme() {
  document.body.classList.toggle("dark", theme === "dark");
  document.body.classList.toggle("light", theme === "light");
  themeBtn.innerHTML = theme === "dark" ? icons.SUN : icons.MOON; // trusted icon constants
}
themeBtn.addEventListener("click", () => {
  theme = nextTheme(theme);
  localStorage.setItem(THEME_KEY, theme);
  applyTheme();
});
applyTheme();

// The Place select is built from PLACES; a stored id that no longer exists
// (junk from an older version) falls back to the default room.
for (const place of PLACES) {
  const option = document.createElement("option");
  option.value = place.id;
  option.textContent = place.label; // textContent: place labels are never HTML
  placeSelect.append(option);
}
placeSelect.value = placeById(localStorage.getItem(PLACE_KEY)).id;
placeSelect.addEventListener("change", () => {
  localStorage.setItem(PLACE_KEY, placeSelect.value);
  updatePlaceCredit();
});

function currentPlace() {
  return placeById(localStorage.getItem(PLACE_KEY));
}

function updatePlaceCredit() {
  placeCreditEl.textContent = currentPlace().credit; // textContent: the credit is never HTML
}
updatePlaceCredit();

// Static icon buttons (the icon constants are the only trusted HTML strings).
sendBtn.innerHTML = icons.SEND;
talkBtn.innerHTML = icons.MIC;
talkBtn.setAttribute("aria-label", "Hold to talk");
function setTalkLabel(text) {
  talkLabel.textContent = text;
}

// Local/Cloud choice: never saved. Cloud is offered, and chosen by itself, when
// /api/health says the server has a key and a model (decision 0006); the notice
// stays visible while Cloud is on.
let providerState = createProviderState();
let providerKnown = false; // /api/health has answered: before that, no word about the local model

// The "How to set up Cloud" fold-out (spec 2026-12-16): shown only while Cloud
// is unavailable, closed by default. Everything data-driven here is set with
// textContent only, and the key link always opens in a new tab. No key is ever
// typed or stored in the page: the block carries the placeholder only.
cloudSetupIntro.textContent =
  "Cloud sends the conversation text to the provider you pick, with your own API key. Your voice stays on this computer.";
for (const provider of CLOUD_PROVIDERS) {
  const option = document.createElement("option");
  option.value = provider.id;
  option.textContent = provider.name; // textContent only: provider names are never HTML
  cloudProviderSelect.append(option);
}
cloudProviderSelect.value = CLOUD_PROVIDERS[0].id;
let cloudCopyTimer = null;
function refreshCloudSetupBlock() {
  const provider =
    CLOUD_PROVIDERS.find((p) => p.id === cloudProviderSelect.value) || CLOUD_PROVIDERS[0];
  cloudSetupBlock.textContent = setupBlock(provider.id); // textContent only
  cloudKeyLink.href = provider.keyUrl;
  cloudKeyLink.target = "_blank";
  cloudKeyLink.rel = "noopener noreferrer";
  cloudKeyLink.textContent = `Get an API key for ${provider.name}`; // textContent only
  cloudSetupNote.textContent = provider.note; // textContent only
  if (cloudCopyTimer) clearTimeout(cloudCopyTimer);
  cloudCopyBtn.textContent = "Copy";
}
cloudProviderSelect.addEventListener("change", refreshCloudSetupBlock);
cloudCopyBtn.addEventListener("click", async () => {
  const showCopyResult = (text) => {
    cloudCopyBtn.textContent = text; // textContent only
    if (cloudCopyTimer) clearTimeout(cloudCopyTimer);
    cloudCopyTimer = setTimeout(() => {
      cloudCopyBtn.textContent = "Copy";
    }, 2000);
  };
  try {
    if (!navigator.clipboard || !navigator.clipboard.writeText) throw new Error("no clipboard");
    await navigator.clipboard.writeText(cloudSetupBlock.textContent);
    showCopyResult("Copied");
  } catch {
    // No permission or no secure context: select the block so the learner can
    // copy it by hand, and say so on the button. Nothing breaks either way.
    try {
      const range = document.createRange();
      range.selectNodeContents(cloudSetupBlock);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    } catch {}
    showCopyResult("Select and copy the text");
  }
});
refreshCloudSetupBlock();

function refreshProviderUI() {
  cloudOption.disabled = !providerState.cloudAvailable;
  providerHint.textContent = providerState.cloudAvailable ? "" : CLOUD_SETUP_HINT;
  cloudSetupHelp.hidden = !showSetupHelp(providerState);
  const notice = noticeText(providerState);
  providerNotice.textContent = notice; // textContent only: the host name is never HTML
  providerNotice.hidden = notice === "";
  providerLocalLine.hidden = notice !== "";
  modelName.textContent = providerState.provider === "cloud" ? "Cloud" : "Local";
  chatProviderNotice.textContent = notice; // textContent only
  chatProviderNotice.hidden = notice === "";
  reviewProviderNotice.textContent = notice; // textContent only; End sends the history to /api/review
  reviewProviderNotice.hidden = notice === "";
  renderServices(); // the Cloud suggestion on the local line follows cloudAvailable
  setupUI?.syncProvider(); // the Cloud button follows the option's disabled flag
}
providerSelect.addEventListener("change", () => {
  providerState = requestProvider(providerState, providerSelect.value);
  providerSelect.value = providerState.provider;
  refreshProviderUI();
});
refreshProviderUI();
const providerReady = fetch("/api/health")
  .then((res) => (res.ok ? res.json() : null))
  .then((body) => {
    providerState = withHealth(providerState, body);
    providerSelect.value = providerState.provider;
  })
  .catch(() => {}) // server unreachable: Cloud stays disabled with the hint
  .finally(() => {
    providerKnown = true;
    refreshProviderUI();
  });

// Every LLM call carries the chosen provider. Voice calls (/api/speak,
// /api/transcribe) never do: voice stays on this computer in both modes.
// Start pressed right after the page opened waits for the Local/Cloud answer, so a
// conversation never begins on the wrong one.
async function llmFetch(url, options = {}) {
  await providerReady;
  const headers = new Headers(options.headers || {});
  headers.set(PROVIDER_HEADER, providerHeader(providerState));
  return fetch(url, { ...options, headers });
}

// Service status on the setup screen: check VOICEVOX and Ollama through
// /api/services, recheck every ~3 s until both are ok, and offer a Start
// button only when the app can start the part itself. The server starts
// nothing on its own; a press here is the only thing that starts a service.
function renderServiceLine(lineEl, name, state, model) {
  const line = serviceLine(name, state, providerState.cloudAvailable, model);
  lineEl.hidden = !showsLine(name, state, providerState.provider) || (name === "local_llm" && !providerKnown);
  lineEl.querySelector(".service-dot").dataset.state = line.dot;
  lineEl.querySelector(".service-text").textContent = line.text; // textContent only
  const btn = lineEl.querySelector(".service-start-btn");
  if (line.button) {
    btn.textContent = line.button; // textContent only
    btn.hidden = false;
  } else {
    btn.hidden = true;
  }
}

function renderServices() {
  renderServiceLine(serviceVoiceLine, "voice", servicesData ? servicesData.voice : undefined);
  // servicesData.model is present only in the no_model state; the line builder
  // falls back to plain wording when it is missing. Text goes through textContent.
  renderServiceLine(
    serviceLocalLine,
    "local_llm",
    servicesData ? servicesData.local_llm : undefined,
    servicesData ? servicesData.model : undefined,
  );
}

function ensureServicesPolling() {
  if (servicesTimer === null) {
    servicesTimer = setInterval(() => {
      void refreshServices();
    }, 3000);
  }
}

function stopServicesPolling() {
  if (servicesTimer !== null) {
    clearInterval(servicesTimer);
    servicesTimer = null;
  }
}

async function refreshServices() {
  let body = null;
  try {
    const res = await fetch("/api/services");
    if (res.ok) body = await res.json();
  } catch {
    body = null; // server unreachable: keep the last lines, try again next poll
  }
  if (body) servicesData = body;
  renderServices();
  if (allOk(servicesData)) stopServicesPolling();
  else ensureServicesPolling();
}

async function startService(name, btn) {
  btn.disabled = true;
  try {
    await fetch(`/api/services/${name}/start`, { method: "POST" });
  } catch {
    // the refresh below shows the real state either way
  }
  await refreshServices();
  btn.disabled = false;
}

startVoiceBtn.addEventListener("click", () => {
  void startService("voice", startVoiceBtn);
});
startLocalBtn.addEventListener("click", () => {
  void startService("local_llm", startLocalBtn);
});
void refreshServices();

// The scene picture, the place tag and the title line are fixed when a
// conversation starts; the picture never changes mid-chat.
function startScene() {
  const place = currentPlace();
  sceneEl.style.backgroundImage = `url("${pickImage(place, new Date().getHours())}")`;
  placeTag.textContent = `${levelSelect.value}, ${place.label}`; // textContent only
}
avatarToggle.value = localStorage.getItem(AVATAR_KEY) === "off" ? "off" : "on"; // on by default
avatarToggle.addEventListener("change", () => {
  localStorage.setItem(AVATAR_KEY, avatarToggle.value);
  if (avatarToggle.value === "on") stageFailed = false; // turning it back on retries the stage load
  showAvatarChoice(); // the default avatar's credit shows only while the avatar is on
  if (avatarToggle.value === "off") disposeStageAvatar();
  else ensureStageAvatar();
});

// The learner's own .vrm (Task 5): kept in the browser, used instead of the default.
let ownAvatar = null; // { blob, name } or null
let avatarChoice = 0; // bumped on every choice, so a file still loading from an older choice is dropped
const savedAvatarReady = loadSavedAvatar()
  .then((saved) => {
    ownAvatar = saved;
  })
  .catch(() => {}) // no IndexedDB (private window etc.): the default is used
  .finally(showAvatarChoice);

function showAvatarChoice() {
  ownOption.hidden = ownAvatar === null;
  avatarSelect.value = ownAvatar ? "own" : "default";
  avatarName.textContent = ownAvatar ? readableName(ownAvatar.name) : ""; // textContent only
  avatarCreditEl.textContent = ownAvatar || avatarToggle.value === "off" ? "" : DEFAULT_AVATAR_CREDIT;
  setupUI?.syncStage(); // the stage chip names the chosen model
}

avatarSelect.addEventListener("change", async () => {
  if (avatarSelect.value === "load") {
    avatarSelect.value = ownAvatar ? "own" : "default"; // stays as it was if the picker is cancelled
    avatarFile.click();
  } else if (avatarSelect.value === "default") {
    avatarChoice += 1; // a picked file still loading is dropped
    const had = ownAvatar !== null;
    ownAvatar = null;
    showAvatarChoice();
    if (had) {
      showChosenAvatar();
      ensureStageAvatar();
      await clearAvatar().catch(() => {});
    }
  }
});

avatarFile.addEventListener("change", async () => {
  const file = avatarFile.files[0];
  avatarFile.value = ""; // picking the same file again fires change again
  if (!file) return;
  const problem = checkVrmFile(file);
  if (problem) {
    avatarName.textContent = problem;
    return;
  }
  avatarChoice += 1;
  const choice = avatarChoice;
  avatarName.textContent = "Loading…";
  let buffer;
  try {
    buffer = await file.arrayBuffer(); // fails if the file was moved or deleted after picking
    const { checkVrm } = await import("./avatar.js");
    await checkVrm(buffer); // parse only: a broken file is caught before it is saved
  } catch (err) {
    if (choice !== avatarChoice) return; // the learner chose something else meanwhile
    console.warn("own avatar:", err);
    await useDefaultAfterFailure();
    return;
  }
  if (choice !== avatarChoice) return; // the learner chose something else meanwhile
  ownAvatar = { blob: new Blob([buffer]), name: file.name };
  showAvatarChoice();
  showChosenAvatar();
  stageFailed = false; // a freshly checked file gets its stage try
  ensureStageAvatar();
  try {
    await saveAvatar(ownAvatar.blob, ownAvatar.name);
  } catch {
    avatarName.textContent = `${readableName(file.name)} (for now: the browser couldn't save it for next time)`;
  }
});

// Makes the drawn model match the current choice (ownAvatar, else the default).
// Loads run one after another, and each one checks the choice again when its turn
// comes, so the last choice always wins: picking a file, Default, or Start while
// a model is still loading can't leave the wrong model on screen.
let shownAvatar = null; // the ownAvatar object, or "default", that the avatar now draws
let avatarLoads = Promise.resolve();
function showChosenAvatar() {
  avatarLoads = avatarLoads.then(async () => {
    const want = ownAvatar ?? "default";
    if (!avatar || shownAvatar === want) return;
    try {
      await avatar.load(want === "default" ? AVATAR_URL : await want.blob.arrayBuffer());
      shownAvatar = want;
    } catch (err) {
      console.warn("avatar:", err);
      if (want !== "default") await useDefaultAfterFailure();
    }
  });
  return avatarLoads;
}

async function useDefaultAfterFailure() {
  ownAvatar = null;
  // Clear the saved file first: the failure message below is the signal that
  // the default is back, so a reload right after it must not find the broken
  // (or previous) avatar still in storage.
  await clearAvatar().catch(() => {});
  showAvatarChoice();
  avatarName.textContent = OWN_AVATAR_FAILED;
  setupUI?.openTutorPanel(); // the message is in there
  if (!chatView.hidden) {
    avatarStatus.textContent = OWN_AVATAR_FAILED; // shown above the chat, which goes on as usual
    avatarStatus.hidden = false;
  }
  showChosenAvatar();
  ensureStageAvatar(); // the stage falls back to the default too (no-op while its load failed)
}

// The stage preview (spec 2026-12-17): a second avatar instance on the setup
// stage, showing the chosen model in the chosen place. It lives only while
// the setup screen shows with the avatar on, loads run one after another like
// the chat's (the last choice wins), and a failure stays on the stage: the
// chat avatar still gets its own try (and its own status line) at Start.
let stageAvatar = null; // createAvatar(...) result for the stage canvas
let stageCanvas = null;
let stageFailed = false; // a stage load or WebGL error: the stage shows the plain line
let stageLoadedFor = null; // the ownAvatar object, or "default", the stage now draws
let stageToken = 0; // bumped on every new load/dispose: stale loads drop their result
let stageLoads = Promise.resolve();

function updateStageScene() {
  const place = placeById(placeSelect.value);
  stageSceneEl.style.backgroundImage = `url("${pickImage(place, new Date().getHours())}")`;
}

function disposeStageAvatar() {
  stageToken += 1;
  if (stageAvatar) {
    stageAvatar.dispose();
    stageAvatar = null;
  }
  if (stageCanvas) {
    stageCanvas.remove();
    stageCanvas = null;
  }
  stageLoadedFor = null;
}

function ensureStageAvatar() {
  if (setupView.hidden || avatarToggle.value === "off" || stageFailed) {
    setupUI?.syncStage();
    return stageLoads;
  }
  const want = ownAvatar ?? "default";
  if (stageAvatar && stageLoadedFor === want) return stageLoads;
  const token = ++stageToken;
  stageLoads = stageLoads.then(async () => {
    if (token !== stageToken || setupView.hidden || avatarToggle.value === "off") return;
    try {
      if (!stageAvatar) {
        stageCanvas = document.createElement("canvas");
        stageCanvas.id = "stage-avatar-canvas";
        stageSceneEl.after(stageCanvas);
        const { createAvatar } = await import("./avatar.js");
        if (token !== stageToken) {
          stageCanvas?.remove(); // disposed or superseded while importing
          stageCanvas = null;
          return;
        }
        stageAvatar = createAvatar(stageCanvas, { player, clips: "idle" }); // the stage needs only the idle clips
      }
      await savedAvatarReady; // the saved own model (if any) is known by now
      if (token !== stageToken) return;
      if (want !== "default") {
        try {
          await stageAvatar.load(await want.blob.arrayBuffer());
        } catch (err) {
          if (token !== stageToken) return;
          console.warn("stage own avatar:", err);
          await useDefaultAfterFailure(); // clears the choice; its ensure loads the default next
          return;
        }
      } else {
        await stageAvatar.load(AVATAR_URL);
      }
      if (token !== stageToken) return;
      stageLoadedFor = want;
      stageAvatar.setActive(true);
      setupUI?.syncStage();
    } catch (err) {
      if (token !== stageToken) return;
      console.warn("stage avatar:", err);
      stageFailed = true;
      disposeStageAvatar();
      setupUI?.syncStage();
    }
  });
  return stageLoads;
}

setupUI = initSetupView({
  levelSelect,
  speedSelect,
  providerSelect,
  placeSelect,
  avatarToggle,
  avatarFile,
  stageEl: setupStage,
  levelButtonsEl,
  speedButtonsEl,
  providerButtonsEl,
  placeTilesEl,
  stageToggleBtn,
  stageLoadBtn,
  stageStatusEl,
  stageLabelEl,
  stageDefaultBtn,
  avatarSelect,
  placesMoreBtn: document.getElementById("places-more-btn"),
  tutorBtn: document.getElementById("tutor-btn"),
  tutorPanel: document.getElementById("tutor-panel"),
  modelBtn: document.getElementById("model-change-btn"),
  modelPanel: document.getElementById("model-panel"),
  getStageState: () => ({
    on: avatarToggle.value !== "off",
    failed: stageFailed,
    own: ownAvatar !== null,
    name: ownAvatar ? readableName(ownAvatar.name) : "Default",
  }),
  onPlacePicked: () => updateStageScene(),
});
updateStageScene();
void savedAvatarReady.then(() => {
  if (!setupView.hidden) ensureStageAvatar();
});

// The stage avatar draws only while the setup screen shows: leaving setup
// throws it away (the chat avatar is separate), coming back recreates it.
new MutationObserver(() => {
  if (setupView.hidden) {
    disposeStageAvatar();
  } else {
    updateStageScene();
    setupUI.syncAll();
    ensureStageAvatar();
  }
}).observe(setupView, { attributes: true, attributeFilter: ["hidden"] });

// The avatar draws only while the chat screen shows. It is created (and its
// model loaded) the first time the chat shows with the avatar on, and thrown
// away when the chat shows with it off.
new MutationObserver(syncAvatar).observe(chatView, { attributes: true, attributeFilter: ["hidden"] });

function syncAvatar() {
  const showing = !chatView.hidden;
  if (avatarToggle.value === "off") {
    if (avatar && showing) {
      avatar.dispose();
      avatar = null;
      avatarPanel.querySelector("#avatar-canvas")?.remove();
    }
    avatarPanel.hidden = true;
    return;
  }
  if (avatarFailed) return;
  if (avatar) {
    avatar.setActive(showing);
    return;
  }
  if (showing && !avatarStarting) avatarStarting = startAvatar().finally(() => (avatarStarting = null));
}

async function startAvatar() {
  const canvas = document.createElement("canvas");
  canvas.id = "avatar-canvas";
  avatarPanel.prepend(canvas);
  avatarPanel.hidden = false;
  avatarStatus.hidden = true;
  let made = null;
  let loaded = null; // what this start loaded: the ownAvatar object or "default"
  try {
    const { createAvatar } = await import("./avatar.js");
    made = createAvatar(canvas, { player });
    await savedAvatarReady;
    loaded = ownAvatar ?? "default";
    if (loaded !== "default") {
      try {
        await made.load(await loaded.blob.arrayBuffer());
      } catch (err) {
        console.warn("own avatar:", err);
        loaded = "default";
        await useDefaultAfterFailure();
      }
    }
    if (loaded === "default") await made.load(AVATAR_URL);
  } catch (err) {
    console.warn("avatar:", err);
    made?.dispose();
    canvas.remove();
    avatarFailed = true;
    avatarStatus.textContent = AVATAR_ERROR; // textContent only
    avatarStatus.hidden = false;
    return;
  }
  avatar = made;
  shownAvatar = loaded;
  if (!turnFinished) avatar.setMood(turnMood); // a mood that came while the model was loading
  syncAvatar(); // active only if the chat still shows and the avatar is still on
  await showChosenAvatar(); // a choice made while this was loading wins
}

// For experiments/browser_check.py only: read the face and load other test models.
window.__avatar = {
  weights: () => (avatar ? avatar.weights() : null),
  expressions: () => (avatar ? avatar.expressions() : null),
  load: async (source) => (avatar ? [...(await avatar.load(source))] : null),
  headPosition: () => (avatar ? avatar.headPosition() : null),
  hipsPosition: () => (avatar ? avatar.hipsPosition() : null),
  pose: () => (avatar ? avatar.pose() : null),
  motionState: () => (avatar ? avatar.motionState() : null),
  react: (name) => (avatar ? avatar.react(name) : null),
  reactForMood: (mood, gesture, last) => (avatar ? avatar.reactForMood(mood, gesture, last) : null),
  reactWave: () => (avatar ? avatar.reactWave() : null),
  hipsWorld: () => (avatar ? avatar.hipsWorld() : null),
  ready: () => avatar !== null,
  mood: () => turnMood,
};

fetch("/api/voice")
  .then((res) => (res.ok ? res.json() : null))
  .then((body) => {
    if (body && body.credit) voiceCreditEl.textContent = `Voice: ${body.credit}`; // textContent only
  })
  .catch(() => {});

// Clears the messages and every live-touch timer bound to them.
function clearMessages() {
  messagesEl.querySelectorAll(".thinking").forEach((t) => t._stopTimer?.());
  messagesEl.replaceChildren();
  setLinesOpen(false);
}

// "Earlier lines" shows the whole conversation; otherwise only the newest lines
// show: the learner's last line, then the tutor's newest line, or what stands in
// its place (the thinking line, an error).
function setLinesOpen(open) {
  chatView.classList.toggle("lines-open", open);
  linesBtn.setAttribute("aria-expanded", String(open));
  linesBtn.textContent = open ? "Close" : "Earlier lines"; // textContent only
  if (open) scrollDown();
}
linesBtn.addEventListener("click", () => setLinesOpen(!chatView.classList.contains("lines-open")));
window.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !chatView.classList.contains("lines-open")) return;
  setLinesOpen(false);
  linesBtn.focus();
});

function markNewest() {
  const all = [...messagesEl.children];
  const last = (name) => all.findLastIndex((el) => el.classList.contains(name));
  const learner = last("learner");
  const tutor = last("tutor");
  const thinking = last("thinking");
  const error = last("error");
  all.forEach((el, i) => {
    const now =
      i === learner ||
      i === thinking ||
      (i === tutor && tutor > learner && thinking < 0) ||
      // Only a newer error counts: once she answers, the old one is history.
      (i === error && error > Math.max(learner, tutor) && thinking < 0);
    el.classList.toggle("now", now);
  });
}
// Every added or removed line, in one place.
new MutationObserver(markNewest).observe(messagesEl, { childList: true });

startBtn.addEventListener("click", () => {
  abortController?.abort();
  player.stop();
  turnFinished = true;
  cancelRecording(); // a hold in progress stops the mic; no turn is sent
  startConversation(state);
  clearMessages();
  chatTitle.textContent = "Tutor"; // until /api/role answers
  roleRequested = false;
  startScene();
  setupView.hidden = true;
  chatView.hidden = false;
  messageInput.focus();
  requestReply(null);
});

endBtn.addEventListener("click", () => {
  abortController?.abort();
  player.stop();
  turnFinished = true;
  avatar?.setMood("neutral");
  cancelRecording(); // a hold in progress stops the mic; no turn is sent
  const history = [...state.history]; // copy before endConversation clears it
  endConversation(state);
  clearMessages();
  chatView.hidden = true;
  if (hasReviewable(history)) startReview(history);
  else setupView.hidden = false;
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

// Space bar works the same when the cursor is not in a text field. On the
// review screen it works only while a fix's try step is showing (tryTalkBtn).
// When no talk can start, Space keeps its normal job (scrolling, activating a
// focused button, toggling a fold-out) and the page is not prevented. While a
// recording runs, Space is always prevented so a held key cannot scroll.
window.addEventListener("keydown", (e) => {
  const input = talkKeyInput(e);
  if (input.code !== "Space") return;
  if ((recording || reviewRecording) && !["INPUT", "TEXTAREA", "SELECT"].includes(input.targetTag)) {
    e.preventDefault();
    return;
  }
  if (!isTalkKey(input)) return;
  if (!reviewView.hidden) {
    if (!tryTalkBtn) return;
    e.preventDefault(); // no scroll; also no click on the focused button at keyup
    startReviewTalk(tryTalkBtn);
  } else {
    if (chatView.hidden || talkBtn.disabled) return;
    e.preventDefault();
    startTalk();
  }
});
window.addEventListener("keyup", (e) => {
  if (talkKeyInput(e).code === "Space") {
    if (recording) endTalk();
    else if (reviewRecording) endReviewTalk();
  }
});

async function startTalk() {
  if (recording || talkBtn.disabled || chatView.hidden) return; // a turn is in flight, or no chat yet
  recording = true;
  pressedAt = performance.now();
  player.stop(); // talking over the tutor stops its voice (and keeps it out of the mic)
  turnFinished = true; // and ends the tutor's turn: a late mood for it is dropped
  avatar?.setListening(true); // the avatar leans in while the learner talks
  setTalkLabel("Recording… release to send");
  talkBtn.classList.add("recording");
  startWave();
  starting = recorder.start();
  try {
    await starting;
  } catch {
    recording = false;
    avatar?.setListening(false);
    setTalkLabel("Hold to talk");
    talkBtn.classList.remove("recording");
    stopWave();
    addError("The app can't use your microphone. Allow microphone access in the browser, or type instead.");
  }
}

// While recording, the input box lights up and its wave bars follow the mic level.
function startWave() {
  sendForm.classList.add("rec");
  const tick = () => {
    const level = recorder.level;
    const t = performance.now();
    waveBars.forEach((bar, k) => {
      bar.style.height = `${4 + 18 * level * (0.5 + 0.5 * Math.abs(Math.sin(t / 250 + k * 0.9)))}px`;
    });
    waveFrame = requestAnimationFrame(tick);
  };
  waveFrame = requestAnimationFrame(tick);
}

function stopWave() {
  sendForm.classList.remove("rec");
  if (waveFrame !== null) {
    cancelAnimationFrame(waveFrame);
    waveFrame = null;
  }
  waveBars.forEach((bar) => {
    bar.style.height = "";
  });
}

// Resets the hold UI and waits out a pending recorder.start() (slow on first
// use: permission prompt). Returns false when the start failed, so the mic
// never came on and there is nothing to stop.
async function settleRecording() {
  recording = false;
  avatar?.setListening(false);
  setTalkLabel("Hold to talk");
  talkBtn.classList.remove("recording");
  stopWave();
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
  await requestReply(text, true); // re-enables Talk/Send when the reply arrives or fails
}

async function requestReply(userText, spoken = false) {
  setWaiting(true);
  replySeq += 1;
  const seq = replySeq;
  const waiting = addThinking();
  const conversationId = currentConversation(state);
  abortController = new AbortController();
  // The just-typed message goes into the request but not yet into history;
  // history is only updated after a successful reply (commitTurn).
  const messages = userText === null
    ? state.history
    : [...state.history, { role: "user", content: userText }];
  try {
    const res = await llmFetch("/api/chat", {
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
      removeWaiting(waiting);
      addError(detail);
      if (userText !== null) messageInput.value = userText; // let the learner retry
      return;
    }
    const body = await res.json();
    if (isStale(state, conversationId)) return; // old conversation: drop silently
    removeWaiting(waiting);
    addTutorTurn(body.reply);
    commitTurn(state, userText, body.reply.text, spoken);
    tutorTurn += 1;
    turnFinished = false;
    turnMood = "neutral";
    avatar?.setMood("neutral"); // an old mood never carries into this reply
    lastTutorEntry.turn = tutorTurn;
    const speakable = speakableText(body.reply.text);
    // Speech never waits for the mood or the role name. Both are asked for once the
    // speech audio has arrived (or failed): run at the same time, Qwen and VOICEVOX
    // share the CPU and /api/speak took 0.8 s → 1.4 s (measured 2026-12-07).
    const turn = tutorTurn;
    const opening = userText === null; // the conversation's opening line (no learner message yet)
    const onAudio = () => {
      if (isStale(state, conversationId)) return; // the chat ended while the voice was coming
      requestMood(messages, body.reply.text, turn, conversationId, opening);
      if (!roleRequested) requestRole(conversationId);
      // The opening line gets a wave once its speech starts; the wave wins over the
      // mood's reaction for that reply (the face still takes the mood).
      if (opening) waveHello(turn, seq, conversationId);
    };
    if (speakable) speakReply(speakable, conversationId, onAudio);
    else onAudio();
  } catch (err) {
    if (err.name === "AbortError" || isStale(state, conversationId)) return;
    removeWaiting(waiting);
    addError("Could not reach the server. Is it running?");
    if (userText !== null) messageInput.value = userText;
  } finally {
    if (!isStale(state, conversationId)) setWaiting(false);
  }
}

// The opening wave. On a slow start her voice can come before her model or her
// clips: keep trying while this is still her opening turn (not after she has
// finished, or once the learner talks or sends a message).
function waveHello(turn, seq, conversationId) {
  if (seq !== replySeq) return;
  if (isStale(state, conversationId) || !acceptMood(turn, tutorTurn, turnFinished)) return;
  if (avatarToggle.value === "off" || avatarFailed) return;
  const wave = avatar?.reactWave();
  if (wave) lastReaction = wave;
  else setTimeout(() => waveHello(turn, seq, conversationId), 100);
}

// The partner's name: the screen's heading and the tag on every tutor line.
function setRoleName(name) {
  chatTitle.textContent = name; // textContent: the role name is never HTML
  for (const tag of messagesEl.querySelectorAll(".who")) tag.textContent = name;
}

// Asks /api/role for the conversation partner's short Japanese role name, once
// per conversation. Any failure is silent: the title keeps "Tutor".
async function requestRole(conversationId) {
  roleRequested = true;
  try {
    const res = await llmFetch("/api/role", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ level: levelSelect.value, scenario: scenarioInput.value, place: currentPlace().label }),
    });
    if (!res.ok) return;
    const body = await res.json();
    if (isStale(state, conversationId)) return; // old conversation: drop silently
    if (body && typeof body.role === "string" && body.role !== "") {
      setRoleName(body.role);
    }
  } catch {
    // no role name: the title stays "Tutor"
  }
}

// Asks /api/mood for the face to show with this reply. Any failure is silent
// (the face stays as it is); a late answer is dropped by acceptMood.
async function requestMood(messages, reply, turn, conversationId, opening = false) {
  if (avatarToggle.value === "off" || avatarFailed || !reply) return;
  try {
    const res = await llmFetch("/api/mood", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ level: levelSelect.value, scenario: scenarioInput.value, messages, reply }),
    });
    if (!res.ok) return;
    const body = await res.json();
    if (isStale(state, conversationId) || !acceptMood(turn, tutorTurn, turnFinished)) return;
    if (body && typeof body.mood === "string") {
      turnMood = body.mood;
      avatar?.setMood(body.mood);
      // The body reacts to the mood (Plan 6 Task 1 + Mixamo); a null reaction is a no-op.
      // The opening line's wave wins: no mood reaction for that reply.
      if (!opening) {
        const reaction = avatar?.reactForMood(body.mood, "none", lastReaction);
        if (reaction) lastReaction = reaction;
      }
    }
  } catch {
    // no mood: the face stays as it is
  }
}

// Speaks a tutor reply. The blob is stored on the reply entry captured when
// the request started, so Replay can re-play it without another /api/speak
// call — even if a newer reply has appeared since. Only the newest reply is
// auto-played. A reply from an old conversation (isStale) is never spoken.
async function speakReply(text, conversationId, onAudio = () => {}) {
  if (!text) return;
  const entry = lastTutorEntry; // the bubble this audio belongs to, fixed now
  const seq = replySeq; // a newer request makes this voice Replay-only
  let blob;
  let mouth = [];
  try {
    const res = await fetch("/api/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, speed: speedSelect.value }),
    });
    if (!res.ok) {
      onAudio();
        const detail = await errorDetail(res);
      if (isStale(state, conversationId)) return; // old conversation: drop silently
      addError(detail);
      return;
    }
    mouth = parseMouth(res.headers.get("X-Mouth"));
    blob = await res.blob();
    onAudio();
  } catch (err) {
    onAudio();
    if (isStale(state, conversationId)) return;
    addError("Could not reach the server. Is it running?");
    return;
  }
  if (isStale(state, conversationId)) return; // old conversation: drop silently
  if (entry) {
    entry.audio = blob;
    entry.mouth = mouth;
    const replay = entry.querySelector(".replay-btn");
    if (replay) replay.disabled = false;
  }
  // Only the newest reply auto-plays, and only while no newer request has started
  // (a late voice must not talk over the learner's next turn; Replay still has it).
  if (entry === lastTutorEntry && seq === replySeq) await playEntry(blob, conversationId, mouth, entry?.turn ?? null); // play stops any audio already playing
}

// Plays a blob and reports playback failures plainly. AbortError (interrupted
// by stop()/a newer play) stays silent; only a current conversation shows an
// error, and Replay stays available on the entry either way.
async function playEntry(blob, conversationId, mouth = [], turn = null) {
  try {
    if (voiceTurnStart !== null) {
      // Step 6 timing: letting go of Talk -> this turn's reply audio starts.
      console.info("voice turn: release → reply audio", Math.round(performance.now() - voiceTurnStart), "ms");
      voiceTurnStart = null;
    }
    const playing = player.play(blob, mouth); // stops the old clip first (its onFinish runs now)
    speakingTurn = turn;
    avatarPanel.classList.add("speaking"); // the glow rises while the tutor speaks
    await playing;
  } catch (err) {
    // Playback failed (e.g. blocked by the browser): the speaking glow goes off.
    avatarPanel.classList.remove("speaking");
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

// Spoken turns get "heard by the tutor" under the bubble; typed turns get none.
function addLearnerTurn(text, { spoken = false } = {}) {
  const entry = document.createElement("div");
  entry.className = "message learner";
  const body = document.createElement("div");
  body.className = "body";
  body.lang = "ja"; // Japanese text: 、 is drawn correctly next to furigana only with lang="ja"
  body.textContent = text; // textContent: learner text is never HTML
  entry.append(body);
  if (spoken) {
    const heard = document.createElement("div");
    heard.className = "heard";
    heard.textContent = "heard by the tutor";
    entry.append(heard);
  }
  messagesEl.append(entry);
  scrollDown();
}

// The thinking line: a playful verb and a live timer while the tutor works on the reply.
function addThinking() {
  const el = document.createElement("div");
  el.className = "thinking";
  el.innerHTML = icons.SPARK + '<span class="w"></span><span class="sec"></span>'; // trusted icon + empty spans
  el.querySelector(".w").textContent = pickVerb(tutorTurn); // textContent only
  const sec = el.querySelector(".sec");
  const t0 = performance.now();
  sec.textContent = formatElapsed(0);
  const timer = setInterval(() => {
    sec.textContent = formatElapsed(performance.now() - t0);
  }, 100);
  el._stopTimer = () => clearInterval(timer);
  messagesEl.append(el);
  scrollDown();
  return el;
}

function removeWaiting(el) {
  el?._stopTimer?.();
  el?.remove();
}

// Long lines get smaller text, so the card never grows up to her face.
function lineSize(text) {
  const n = Array.from(text).length;
  return n <= 24 ? "l" : n <= 60 ? "m" : "s";
}

function addTutorTurn(reply) {
  const entry = document.createElement("div");
  entry.className = "message tutor";
  lastTutorEntry = entry;
  const who = document.createElement("div");
  who.className = "who";
  who.lang = "ja";
  who.textContent = chatTitle.textContent; // textContent: the role name is never HTML
  const body = document.createElement("div");
  body.className = "body";
  body.lang = "ja"; // Japanese text: 、 is drawn correctly next to furigana only with lang="ja"
  body.innerHTML = renderRuby(reply.segments); // tutor text only via renderRuby (escapes everything)
  body.dataset.size = lineSize(reply.text);
  const tools = document.createElement("div");
  tools.className = "tools";
  let translation = null;
  let showingEnglish = false;
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "english-toggle";
  const paintToggle = () => {
    toggle.textContent = showingEnglish ? "Japanese" : "English";
  };
  paintToggle();
  toggle.addEventListener("click", async () => {
    if (translation === null) {
      toggle.disabled = true;
      try {
        const res = await llmFetch("/api/translate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: reply.text }),
        });
        if (!res.ok) {
          addError(await errorDetail(res));
          return;
        }
        const data = await res.json();
        translation = data.english;
      } catch {
        addError("Could not reach the server. Is it running?");
        return;
      } finally {
        toggle.disabled = false;
      }
    }
    // The translation swaps the line's content in place; there is no separate line.
    showingEnglish = !showingEnglish;
    if (showingEnglish) {
      body.textContent = translation; // textContent: the English is never HTML
      body.lang = "en";
      body.classList.add("en");
    } else {
      body.innerHTML = renderRuby(reply.segments); // renderRuby escapes every piece of text
      body.lang = "ja";
      body.classList.remove("en");
    }
    paintToggle();
  });
  if (speakableText(reply.text)) {
    const replay = document.createElement("button");
    replay.type = "button";
    replay.className = "replay-btn";
    replay.innerHTML = icons.PLAY; // trusted icon constant
    replay.setAttribute("aria-label", "Play again");
    replay.disabled = true; // enabled when the audio has arrived
    replay.addEventListener("click", () => {
      // stored blob: no new /api/speak call; playEntry catches rejections
      if (entry.audio) playEntry(entry.audio, currentConversation(state), entry.mouth || [], entry.turn ?? null);
    });
    tools.append(replay);
  }
  tools.append(toggle);
  entry.append(who, body, tools);
  messagesEl.append(entry);
  scrollDown();
  return entry;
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

// ---------- Review (after End conversation) ----------
//
// A small state machine: waiting -> one fix at a time (the try step, then the
// answer) -> the finished page. Failed and skipped are end states too.
// reviewSeq is bumped when a review starts and when the learner leaves, so a
// late answer is dropped (the same idea as isStale).
//
// The screen is the open notebook (spec 2026-12-30): the place picture behind
// (blurred, dimmed), two paper pages in a blue cover, buttons under the book.
// The finished page has tabs "Review" and "Conversation".

// True when the focused element is inside one of these (about to be hidden or
// removed), so focus must move somewhere sensible instead of dropping to body.
// When focus is somewhere that stays visible, it is left alone.
function focusInAny(...els) {
  const active = document.activeElement;
  return !!active && active !== document.body && els.some((el) => el && (el === active || el.contains(active)));
}

// --- The room behind --------------------------------------------------------
// The place picture where the conversation happened, blurred and dimmed. If
// the picture is missing, the plain background stays and everything readable.
function setReviewRoom() {
  const place = currentPlace();
  const src = pickImage(place, new Date().getHours());
  reviewRoom.style.backgroundImage = `url("${src}")`;
}

// --- Tabs (finished page only) ----------------------------------------------
// "Review" shows the review content; "Conversation" shows the conversation
// over both pages. Arrow keys move between tabs (role="tablist").
let reviewTab = "review"; // "review" or "conversation"

function setReviewTab(tab, focus = false) {
  reviewTab = tab;
  const isReview = tab === "review";
  tabReview.setAttribute("aria-selected", String(isReview));
  tabConversation.setAttribute("aria-selected", String(!isReview));
  tabReview.tabIndex = isReview ? 0 : -1;
  tabConversation.tabIndex = isReview ? -1 : 0;
  if (focus) (isReview ? tabReview : tabConversation).focus();
  if (reviewData) renderFinishedBody();
}

tabReview.addEventListener("click", () => setReviewTab("review"));
tabConversation.addEventListener("click", () => setReviewTab("conversation"));

reviewTabs.addEventListener("keydown", (e) => {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  e.preventDefault();
  setReviewTab(reviewTab === "review" ? "conversation" : "review", true);
});

// --- Building blocks for the pages ------------------------------------------

// A label on paper (blue, like a heading).
function pageLabel(text) {
  const el = document.createElement("div");
  el.className = "fix-label";
  el.textContent = text;
  return el;
}

// Empties both pages and takes away the layout of the state before.
function clearPages() {
  reviewLeft.replaceChildren();
  reviewRight.replaceChildren();
  reviewLeft.classList.remove("try-left", "answer-right");
  reviewRight.classList.remove("try-right", "answer-right");
}

// A heading on paper (h2, blue).
function pageH2(text) {
  const el = document.createElement("h2");
  el.textContent = text;
  return el;
}

// A spacer that takes up one rule height.
function pageGap(rules = 1) {
  const el = document.createElement("div");
  el.style.minHeight = `calc(var(--rule-h) * ${rules})`;
  return el;
}

// The progress bars: "Fix 1 of 2".
function stepsEl(index) {
  const total = reviewData.fixes.length;
  const wrap = document.createElement("div");
  wrap.className = "steps";
  for (let i = 0; i < total; i += 1) {
    const bar = document.createElement("i");
    if (i < index) bar.className = "dn";
    else if (i === index) bar.className = "on";
    wrap.append(bar);
  }
  const label = document.createElement("span");
  label.textContent = `Fix ${index + 1} of ${total}`;
  wrap.append(label);
  return wrap;
}

// A play button that speaks Japanese text.
function playButton(text, label) {
  const play = document.createElement("button");
  play.type = "button";
  play.className = "play-btn";
  play.innerHTML = icons.PLAY; // trusted icon constant
  play.setAttribute("aria-label", label);
  play.addEventListener("click", () => playText(text));
  return play;
}

// --- The red pen ------------------------------------------------------------
// Renders the redPen() result into an element. Uses <del> for the struck part
// and <ins> for the red text above. Screen readers get the full better
// sentence once (visually hidden). Learner text goes in with textContent;
// model Japanese only through the escaping functions in ruby.js.

// The SVG wavy strike line (trusted constant, like the icons).
const STRIKE_SVG =
  '<svg class="strike" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">' +
  '<path vector-effect="non-scaling-stroke" d="M2 57C30 47 62 56 98 45" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"/>' +
  "</svg>";

// Renders one fix's said sentence with the red pen. Returns the element.
// fix: { said, better: { text, segments }, kind }
function renderRedPen(fix) {
  const pen = redPen(fix.said, fix.better.text, fix.better.segments);
  const line = document.createElement("div");
  line.className = "fix-said";
  line.lang = "ja";

  if (pen.kind === "two-lines") {
    // Said small and grey (NOT struck through — struck lines are unreadable),
    // the better sentence under it.
    line.classList.add("pen-two-lines");
    const said = document.createElement("span");
    said.className = "said-small";
    said.textContent = fix.said; // learner text: textContent only
    const better = document.createElement("span");
    better.className = "better-line";
    better.innerHTML = renderRuby(fix.better.segments); // model Japanese, escaped
    line.append(said, better);
    // Screen readers get the full better sentence once.
    const sr = document.createElement("span");
    sr.className = "visually-hidden";
    sr.textContent = fix.better.text;
    line.append(sr);
    return line;
  }

  if (pen.kind === "insert") {
    // Nothing struck; the missing part is written above the gap.
    const pts = Array.from(fix.said);
    const before = pts.slice(0, pen.at).join("");
    const after = pts.slice(pen.at).join("");
    if (before) line.append(document.createTextNode(before));
    const gap = document.createElement("span");
    gap.className = "pen-gap";
    const ins = document.createElement("ins");
    ins.textContent = pen.text; // model text, but plain (no furigana in red pen)
    gap.append("\u200b", ins); // zero-width text: the gap stands on the sentence's line
    line.append(gap);
    if (after) line.append(document.createTextNode(after));
    const sr = document.createElement("span");
    sr.className = "visually-hidden";
    sr.textContent = fix.better.text;
    line.append(sr);
    return line;
  }

  // "replace" or "delete": walk the pieces, wrapping marked ones in <del>.
  for (const piece of pen.pieces) {
    if (!piece.mark) {
      line.append(document.createTextNode(piece.text));
      continue;
    }
    const mark = document.createElement("span");
    mark.className = "pen-mark";
    const del = document.createElement("del");
    del.textContent = piece.text; // learner text: textContent only
    mark.append(del);
    mark.insertAdjacentHTML("beforeend", STRIKE_SVG); // trusted constant
    if (pen.kind === "replace" && pen.replacement) {
      const ins = document.createElement("ins");
      ins.textContent = pen.replacement; // model text, plain (no furigana in red pen)
      mark.append(ins);
      // Widen the struck part only when the red text is really wider (more
      // code points at a larger font size): gives the red word room so it
      // never touches its neighbours. A deletion has no gap around it.
      if (Array.from(pen.replacement).length > Array.from(piece.text).length) {
        mark.classList.add("wide");
      }
    }
    line.append(mark);
  }
  const sr = document.createElement("span");
  sr.className = "visually-hidden";
  sr.textContent = fix.better.text;
  line.append(sr);
  return line;
}

// Renders the "try" sentence: the learner's sentence with the wrong part
// underlined with a wavy red line (not struck through yet). Learner text via
// textContent only.
function renderTrySentence(fix) {
  const line = document.createElement("div");
  line.className = "fix-said";
  line.lang = "ja";
  const parts = changedParts(fix.said, fix.better.text);
  const pieces = markPieces(fix.said, parts ? parts.said : null);
  for (const piece of pieces) {
    if (piece.mark) {
      const span = document.createElement("span");
      span.className = "wavy";
      span.textContent = piece.text;
      line.append(span);
    } else {
      line.append(document.createTextNode(piece.text));
    }
  }
  return line;
}

// --- Conversation on the pages ----------------------------------------------
// The conversation runs over the book's pages, readable top to bottom on the
// left page first. Splits the history across the two pages. Appends to what
// is already on the pages (a heading and message may sit above on the left).
function renderConversationOnPages() {
  const half = Math.ceil(reviewHistory.length / 2);
  const left = reviewHistory.slice(0, half);
  const right = reviewHistory.slice(half);
  for (const m of left) reviewLeft.append(conversationRow(m));
  for (const m of right) reviewRight.append(conversationRow(m));
}

function conversationRow(m) {
  const row = document.createElement("div");
  row.className = "conv-line";
  const who = document.createElement("span");
  who.className = "conv-who";
  who.textContent = m.role === "user" ? "You" : "Tutor";
  const text = document.createElement("div");
  text.className = "conv-text";
  text.lang = "ja";
  if (m.role === "user") {
    text.textContent = m.content; // learner text: never HTML
  } else {
    text.innerHTML = renderRuby([{ text: m.content, reading: null }]); // model text, escaped
  }
  row.append(who, text);
  return row;
}

// --- Desk buttons (under the book) ------------------------------------------

function clearDesk() {
  reviewDesk.replaceChildren();
}

function deskButton(text, className, onClick) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = className;
  btn.textContent = text;
  btn.addEventListener("click", onClick);
  reviewDesk.append(btn);
  return btn;
}

// "Skip to your review": leaves the fix steps early. It stops any recording
// and any sound, drops a late transcription, and opens the finished page
// with all fixes listed, including the ones not tried.
function skipToReviewButton() {
  return deskButton("Skip to your review", "sec-btn skip-to-review-btn", () => {
    reviewSeq += 1; // a late transcription is dropped
    playSeq += 1; // a ▶ still loading must not play
    player.stop();
    cancelReviewRecording(tryTalkBtn); // stops the mic; endReviewTalk drops its late answer
    tryTalkBtn = null;
    tryFix = null;
    tryEl = null;
    showFinished();
  });
}

// The end buttons: New conversation and Try this scenario again.
function endButtons() {
  clearDesk();
  deskButton("New conversation", "main-btn new-btn", () => {
    leaveReview();
    reviewView.hidden = true;
    setupView.hidden = false;
  });
  deskButton("Try this scenario again", "sec-btn again-btn", () => {
    leaveReview();
    startConversation(state); // fresh conversation, same level and scenario
    clearMessages(); // the role name is kept ("Try this scenario again" reuses it)
    startScene();
    reviewView.hidden = true;
    setupView.hidden = true;
    chatView.hidden = false;
    messageInput.focus();
    requestReply(null);
  });
}

// --- State: chrome ----------------------------------------------------------
// Sets which chrome (tabs, status, desk) each state shows, and the room.
function setReviewChrome(step) {
  setReviewRoom();
  const showTabs = step === "done";
  reviewTabs.hidden = !showTabs;
  if (showTabs) {
    reviewTab = "review";
    tabReview.setAttribute("aria-selected", "true");
    tabConversation.setAttribute("aria-selected", "false");
    tabReview.tabIndex = 0;
    tabConversation.tabIndex = -1;
  }
}

// --- State: waiting ---------------------------------------------------------
// The heading and the waiting message sit on the left page (like "Your
// review" on the finished page), then the conversation over both pages.
function showWaiting() {
  setReviewChrome("waiting");
  reviewStatus.textContent = "";
  clearPages();
  const h1 = document.createElement("h1");
  h1.id = "review-heading";
  h1.className = "long-heading";
  h1.tabIndex = -1;
  h1.textContent = "Looking back at your conversation…";
  reviewLeft.append(h1);
  const msg = document.createElement("div");
  msg.className = "l mu";
  msg.textContent = "This can take a moment. You can read the conversation while you wait.";
  reviewLeft.append(msg);
  reviewLeft.append(pageGap(1));
  renderConversationOnPages();
  clearDesk();
  deskButton("Skip review", "sec-btn skip-review-btn", () => {
    leaveReview();
    showSkipped();
  });
  h1.focus();
}

// --- State: failed ----------------------------------------------------------
function showFailed(message) {
  const focusLost = focusInAny(reviewLeft, reviewRight, reviewDesk);
  setReviewChrome("failed");
  reviewStatus.textContent = "";
  tryTalkBtn = null;
  tryFix = null;
  tryEl = null;
  clearPages();
  const h1 = document.createElement("h1");
  h1.id = "review-heading";
  h1.tabIndex = -1;
  h1.textContent = "Review";
  reviewLeft.append(h1);
  const msg = document.createElement("div");
  msg.className = "l mu";
  msg.textContent = message; // the server's plain English message
  reviewLeft.append(msg);
  reviewLeft.append(pageGap(1));
  renderConversationOnPages();
  endButtons();
  if (focusLost) h1.focus();
}

// --- State: skipped ---------------------------------------------------------
function showSkipped() {
  const focusLost = focusInAny(reviewLeft, reviewRight, reviewDesk);
  setReviewChrome("skipped");
  reviewStatus.textContent = "";
  tryTalkBtn = null;
  tryFix = null;
  tryEl = null;
  clearPages();
  const h1 = document.createElement("h1");
  h1.id = "review-heading";
  h1.tabIndex = -1;
  h1.textContent = "Review";
  reviewLeft.append(h1);
  const msg = document.createElement("div");
  msg.className = "l mu";
  msg.textContent = "Review skipped. Try this scenario again or start a new conversation.";
  reviewLeft.append(msg);
  reviewLeft.append(pageGap(1));
  renderConversationOnPages();
  endButtons();
  if (focusLost) h1.focus();
}

// --- Leaving the review -----------------------------------------------------
// Leaving the review (Skip, Try this scenario again, New conversation): abort
// the /api/review fetch, stop audio and any try recording, and bump reviewSeq
// so a late answer is dropped (the same idea as isStale).
function leaveReview() {
  reviewSeq += 1;
  playSeq += 1; // a ▶ still loading must not play after leaving
  reviewAbort?.abort();
  reviewAbort = null;
  player.stop();
  cancelReviewRecording();
  tryTalkBtn = null;
  tryFix = null;
  tryEl = null;
}

// --- Starting the review ----------------------------------------------------
async function startReview(history) {
  reviewSeq += 1;
  const seq = reviewSeq;
  reviewAbort = new AbortController();
  reviewHistory = history;
  reviewData = null;
  reviewFixIndex = 0;
  tryTalkBtn = null;
  tryFix = null;
  tryEl = null;
  reviewView.hidden = false;
  setupView.hidden = true;
  showWaiting();
  try {
    const res = await llmFetch("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reviewRequest(history, levelSelect.value, scenarioInput.value)),
      signal: reviewAbort.signal,
    });
    if (!res.ok) {
      const detail = await errorDetail(res);
      if (seq !== reviewSeq) return; // left the review: drop silently
      showFailed(detail);
      return;
    }
    const body = await res.json();
    if (seq !== reviewSeq) return; // left the review: drop the late answer
    reviewData = body;
    if ((body.fixes || []).length === 0) showFinished();
    else showFix(0);
  } catch (err) {
    if (err.name === "AbortError" || seq !== reviewSeq) return;
    showFailed("Could not reach the server. Is it running?");
  }
}

// --- State: one fix at a time ------------------------------------------------
// A misheard fix has no try step: there is nothing to practise, so its answer
// shows at once.
function showFix(index, focusTalk = false) {
  reviewFixIndex = index;
  const fix = reviewData.fixes[index];
  const focusLost = focusInAny(reviewLeft, reviewRight, reviewDesk);
  setReviewChrome("fix");
  reviewStatus.textContent = "";
  tryTalkBtn = null;
  tryFix = null;
  tryEl = null;
  clearPages();
  clearDesk();

  if (fix.kind === "misheard") {
    // No try step: the answer shows at once. Left page: what was said (never
    // red, never struck) and the misheard note. Right page: the better
    // sentence with furigana and play, and the main button.
    reviewLeft.append(stepsEl(index));
    reviewLeft.append(pageGap(1));
    const kind = document.createElement("div");
    kind.className = "fix-kind";
    kind.textContent = "Misheard?";
    reviewLeft.append(kind);
    const said = document.createElement("div");
    said.className = "fix-said";
    said.lang = "ja";
    said.textContent = fix.said; // learner text: textContent only, never red
    reviewLeft.append(said);
    const note = document.createElement("div");
    note.className = "fix-misheard";
    note.textContent = "I may have misheard this. Did you mean …?";
    reviewLeft.append(note);

    renderAnswerRightPage(fix, null);
    if (focusLost) reviewLeft.focus();
    return;
  }

  // Try step: left page has the sentence with the wavy line (64 px rules,
  // 46 px sentence); right page has NO ruled lines, the talk button group
  // centred in its height.
  reviewLeft.classList.add("try-left");
  reviewRight.classList.add("try-right");
  const leftWrap = document.createElement("div");
  leftWrap.className = "fix-page";
  leftWrap.tabIndex = -1; // focus moves here when the try buttons are replaced
  leftWrap.append(stepsEl(index));
  leftWrap.append(pageLabel("You said"));
  leftWrap.append(renderTrySentence(fix));
  const hint = document.createElement("div");
  hint.className = "fix-hint";
  hint.textContent = "Something is off here. Try saying it a better way.";
  leftWrap.append(hint);
  reviewLeft.append(leftWrap);

  // Right page: the talk button (132 px), labels, Show me.
  const center = document.createElement("div");
  center.className = "try-center";
  const talk = document.createElement("button");
  talk.type = "button";
  talk.className = "review-talk-btn";
  talk.innerHTML = icons.MIC; // trusted icon constant
  talk.setAttribute("aria-label", "Hold to talk");
  talk.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    startReviewTalk(talk);
  });
  talk.addEventListener("pointerup", () => endReviewTalk());
  talk.addEventListener("pointerleave", () => endReviewTalk());
  talk.addEventListener("pointercancel", () => endReviewTalk());
  const labelMain = document.createElement("div");
  labelMain.className = "try-label-main";
  labelMain.textContent = "Hold to talk";
  const labelSub = document.createElement("div");
  labelSub.className = "try-label-sub mu";
  labelSub.textContent = "or hold Space";
  const show = document.createElement("button");
  show.type = "button";
  show.className = "show-btn";
  show.textContent = "Show me";
  show.addEventListener("click", () => revealFix(fix, null)); // skip the try
  talk._labelMain = labelMain;
  talk._labelSub = labelSub;
  center.append(talk, labelMain, labelSub, show);
  reviewRight.append(center);

  tryTalkBtn = talk;
  tryFix = fix;
  tryEl = leftWrap;
  skipToReviewButton();

  if (focusTalk) talk.focus(); // the Next button was replaced: focus the new try
  else if (focusLost) leftWrap.focus();
}

// Renders the right page of the answer step: what was heard (if tried), the
// better sentence with furigana and play, and the main button.
function renderAnswerRightPage(fix, heardText) {
  clearDesk();
  reviewRight.replaceChildren();
  reviewRight.classList.remove("try-right");
  reviewRight.classList.add("answer-right");
  const center = document.createElement("div");
  center.className = "try-center";
  if (heardText !== null) {
    center.append(pageLabel("I heard:"));
    const heard = document.createElement("div");
    heard.className = "fix-heard";
    heard.lang = "ja";
    heard.textContent = heardText; // textContent: heard text is never HTML
    center.append(heard);
    center.append(pageGap(1));
  }
  center.append(pageLabel("Better"));
  const betterRow = document.createElement("div");
  betterRow.className = "row";
  const better = document.createElement("div");
  better.className = "fix-better sp";
  better.lang = "ja";
  better.innerHTML = renderRuby(fix.better.segments); // model Japanese, escaped
  betterRow.append(better, playButton(fix.better.text, "Play the better version"));
  center.append(betterRow);

  const last = reviewFixIndex + 1 >= reviewData.fixes.length;
  const next = document.createElement("button");
  next.type = "button";
  next.className = "next-btn main-btn";
  next.textContent = last ? "See your review" : "Next fix";
  next.style.marginTop = "calc(var(--rule-h) * 1)";
  next.addEventListener("click", () => {
    if (last) showFinished();
    else showFix(reviewFixIndex + 1, true);
  });
  center.append(next);
  reviewRight.append(center);

  // Not on the last answer step: its main button already says "See your review".
  if (!last) skipToReviewButton();
}

// Reveals the answer: what was heard (if they tried), the better version with
// its play button, the reason, and the one main button. The try buttons go
// away and focus moves to the answer. The sentence stays in the same place
// and size on the left page, now with the red pen.
function revealFix(fix, heardText) {
  cancelReviewRecording(tryTalkBtn); // Show me mid-hold: stop the mic, drop the try
  tryTalkBtn = null;
  tryFix = null;
  tryEl = null;

  // Left page: keep the try-left class (same rule pitch, same sentence
  // position), swap the wavy sentence for the red-pen sentence + why.
  reviewLeft.replaceChildren();
  const leftWrap = document.createElement("div");
  leftWrap.className = "fix-page";
  leftWrap.tabIndex = -1;
  leftWrap.append(stepsEl(reviewFixIndex));
  leftWrap.append(pageLabel("You said"));
  leftWrap.append(renderRedPen(fix));
  const why = document.createElement("div");
  why.className = "fix-why";
  why.textContent = fix.why; // textContent: model English is never HTML
  leftWrap.append(why);
  reviewLeft.append(leftWrap);

  renderAnswerRightPage(fix, heardText);
  leftWrap.focus(); // the try buttons are gone: focus moves to the answer
}

// --- State: finished --------------------------------------------------------
// The finished page: tabs "Review" and "Conversation". The Review tab shows
// praise (when present), every fix with the red pen, and the phrases on a
// yellow note. The Conversation tab shows the conversation over both pages.
function renderFinishedBody() {
  clearPages();
  clearDesk();
  reviewStatus.textContent = "";

  if (reviewTab === "conversation") {
    renderConversationOnPages();
    endButtons();
    return;
  }

  // Review tab.
  const body = reviewData || {};
  const fixes = body.fixes || [];

  // Left page: heading, level/place, praise, fixes.
  const h1 = document.createElement("h1");
  h1.id = "review-heading";
  h1.tabIndex = -1;
  h1.textContent = "Your review";
  reviewLeft.append(h1);
  const sub = document.createElement("div");
  sub.className = "l mu";
  sub.id = "review-sub";
  sub.textContent = `${levelSelect.value}, ${currentPlace().label}`; // textContent only
  reviewLeft.append(sub);
  reviewLeft.append(pageGap(1));

  // Praise: shown when present, and no gap left when it is missing or blank.
  const praise = praiseParts(body.praise);
  if (praise) {
    reviewLeft.append(pageH2("What you did well"));
    const said = document.createElement("div");
    said.className = "praise-said";
    said.lang = "ja";
    said.innerHTML = renderRuby([{ text: praise.said, reading: null }]); // model text, escaped
    reviewLeft.append(said);
    const why = document.createElement("div");
    why.className = "praise-why";
    why.textContent = praise.why; // textContent: model English is never HTML
    reviewLeft.append(why);
    reviewLeft.append(pageGap(1));
  }

  reviewLeft.append(pageH2("Your fixes"));
  if (fixes.length === 0) {
    const p = document.createElement("p");
    p.className = "no-fixes";
    p.textContent = "Nothing to fix this time.";
    reviewLeft.append(p);
  } else {
    for (const fix of fixes) {
      const row = document.createElement("div");
      row.className = "li";
      const main = document.createElement("div");
      main.className = "li-main";
      if (fix.kind === "misheard") {
        const kind = document.createElement("div");
        kind.className = "fix-kind";
        kind.textContent = "Misheard?";
        main.append(kind);
        // Misheard: never red, never struck. Plain said + better under it.
        const said = document.createElement("div");
        said.className = "li-said";
        said.lang = "ja";
        said.textContent = fix.said; // learner text: textContent only
        const better = document.createElement("div");
        better.className = "fix-better";
        better.lang = "ja";
        better.style.fontSize = "22px";
        better.innerHTML = renderRuby(fix.better.segments); // model Japanese, escaped
        main.append(said, better);
      } else {
        main.append(renderRedPen(fix));
      }
      const why = document.createElement("div");
      why.className = "li-why";
      why.textContent = fix.why; // textContent: model English is never HTML
      main.append(why);
      row.append(main, playButton(fix.better.text, "Play the better version"));
      reviewLeft.append(row);
    }
  }

  // Right page: the yellow note with phrases (when present).
  const phrases = body.phrases || [];
  if (phrases.length > 0) {
    const note = document.createElement("div");
    note.className = "note";
    const h2 = document.createElement("h2");
    h2.textContent = "Phrases you could have used";
    note.append(h2);
    for (const phrase of phrases) {
      const row = document.createElement("div");
      row.className = "phrase-row";
      const main = document.createElement("div");
      main.className = "sp";
      main.style.flex = "1";
      main.style.minWidth = "0";
      const jp = document.createElement("div");
      jp.className = "phrase-text";
      jp.lang = "ja";
      jp.innerHTML = renderRuby(phrase.text.segments); // model Japanese, escaped
      const en = document.createElement("div");
      en.className = "phrase-english";
      en.textContent = phrase.english; // textContent: never HTML
      main.append(jp, en);
      row.append(main, playButton(phrase.text.text, "Play the phrase"));
      note.append(row);
    }
    reviewRight.append(note);
  }

  endButtons();
}

function showFinished() {
  const focusLost = focusInAny(reviewLeft, reviewRight, reviewDesk);
  setReviewChrome("done");
  tryTalkBtn = null;
  tryFix = null;
  tryEl = null;
  renderFinishedBody();
  if (focusLost) document.getElementById("review-heading").focus();
}

// ▶ speaks Japanese at the chosen speech speed, like a tutor reply.
// playSeq: bumped by each ▶, by Hold to talk and by leaving the review, so audio
// (or an error) that arrives late for an older ▶ is dropped.
let playSeq = 0;
async function playText(text) {
  const speakable = speakableText(text);
  if (!speakable) return;
  const seq = ++playSeq;
  player.stop();
  try {
    const res = await fetch("/api/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: speakable, speed: speedSelect.value }),
    });
    if (!res.ok) {
      const detail = await errorDetail(res);
      if (seq === playSeq) reviewStatus.textContent = detail;
      return;
    }
    const audio = await res.blob();
    if (seq !== playSeq) return; // left the review, started a try, or pressed another ▶
    await player.play(audio);
  } catch (err) {
    if (err.name === "AbortError" || seq !== playSeq) return;
    reviewStatus.textContent = "Could not reach the server. Is it running?";
  }
}

// The review's "Hold to talk": same recorder and talk rules as the chat, but
// the recording only goes to /api/transcribe — it is never sent to the tutor.
function setTryLabel(btn, main, sub) {
  if (btn?._labelMain) btn._labelMain.textContent = main;
  if (btn?._labelSub) btn._labelSub.textContent = sub;
}

async function startReviewTalk(btn) {
  if (reviewRecording || reviewView.hidden || !tryTalkBtn) return;
  reviewRecording = true;
  reviewPressedAt = performance.now();
  playSeq += 1; // a ▶ still loading must not play into the mic
  player.stop(); // talking stops any review audio (and keeps it out of the mic)
  setTryLabel(btn, "Recording…", "release to send");
  btn.classList.add("recording");
  reviewStarting = recorder.start();
  try {
    await reviewStarting;
  } catch {
    reviewRecording = false;
    setTryLabel(btn, "Hold to talk", "or hold Space");
    btn.classList.remove("recording");
    reviewStatus.textContent = "The app can't use your microphone. Allow microphone access in the browser, or type instead.";
  }
}

async function settleReviewRecording(btn) {
  reviewRecording = false;
  setTryLabel(btn, "Hold to talk", "or hold Space");
  btn?.classList.remove("recording");
  if (reviewStarting) {
    try {
      await reviewStarting;
    } catch {
      return false; // startReviewTalk already reported the failure
    }
  }
  return true;
}

// Leaving the review mid-hold: stop the mic and send no try.
async function cancelReviewRecording(btn = tryTalkBtn) {
  if (!reviewRecording) return;
  if (!(await settleReviewRecording(btn))) return;
  await recorder.stop();
}

async function endReviewTalk() {
  const btn = tryTalkBtn;
  if (!btn || !reviewRecording) return;
  const fix = tryFix;
  const seq = reviewSeq; // leaving the review (Skip, Again, New) bumps it
  const releasedAt = performance.now();
  if (!(await settleReviewRecording(btn))) return;
  const wav = await recorder.stop(); // also stops the mic track
  if (holdResult(reviewPressedAt, releasedAt) === "ignore") return; // mis-click
  let text;
  try {
    const res = await fetch("/api/transcribe", {
      method: "POST",
      headers: { "Content-Type": "audio/wav" },
      body: wav,
    });
    if (!res.ok) {
      const detail = await errorDetail(res);
      if (seq === reviewSeq) reviewStatus.textContent = detail;
      return;
    }
    text = (await res.json()).text;
  } catch {
    if (seq === reviewSeq) reviewStatus.textContent = "Could not reach the server. Is it running?";
    return;
  }
  if (seq !== reviewSeq || tryTalkBtn !== btn) return; // left the review mid-try
  if (!text) {
    // The try step stays available; say so on the right page.
    reviewRight.querySelector(".fix-heard")?.remove(); // a second miss replaces the first
    const heard = document.createElement("div");
    heard.className = "fix-heard";
    heard.setAttribute("role", "status");
    heard.textContent = "I didn't catch that. Hold the button and try again.";
    reviewRight.prepend(heard);
    return;
  }
  revealFix(fix, text);
}
