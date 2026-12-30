// The setup screen's new controls (spec 2026-12-17-setup-redesign-design.md):
// level/speed/model as pressed buttons, places as picture tiles, and the stage
// avatar line. The pure option builders are covered by node --test; the DOM
// wiring (initSetupView) only ever sets the existing <select> values and fires
// `change`, so the selects stay the source of truth for app.js. No three.js
// here: the stage avatar is loaded by app.js, only while the avatar is on.
import { PLACES } from "./places.js";

const LEVELS = ["N5", "N4", "N3", "N2", "N1"];

export function levelOptions(selected) {
  return LEVELS.map((v) => ({ value: v, label: v, pressed: v === selected }));
}

export function speedOptions(selected) {
  return [
    { value: "slow", label: "Slow", pressed: selected === "slow" },
    { value: "normal", label: "Normal", pressed: selected === "normal" },
  ];
}

export function providerOptions(selected) {
  return [
    { value: "local", label: "Local", pressed: selected === "local" },
    { value: "cloud", label: "Cloud", pressed: selected === "cloud" },
  ];
}

// Six places: the first six, or the first five and the selected one when it is
// not among them (so the learner always sees their place picked), and how many
// more there are. Expanded shows every place once.
export function placeTiles(places, selectedId, { expanded = false } = {}) {
  const toTile = (p) => ({ id: p.id, label: p.label, image: p.image, selected: p.id === selectedId });
  if (expanded) return { tiles: places.map(toTile), moreCount: 0 };
  const tiles = places.slice(0, 6).map(toTile);
  const selected = places.find((p) => p.id === selectedId);
  if (selected && !tiles.some((t) => t.id === selected.id)) tiles[tiles.length - 1] = toTile(selected);
  return { tiles, moreCount: places.length - tiles.length };
}

// The line on the stage picture: empty while the avatar shows, plain English
// when it is off or couldn't load.
export function avatarStageLine({ on, failed }) {
  if (!on) return "Avatar off (for slower computers)";
  if (failed) return "The avatar couldn't load, pick another model or turn it off.";
  return "";
}

// The stage button names the action it will do, given the current state.
export function avatarToggleLabel(on) {
  return on ? "Avatar off" : "Avatar on";
}

function setSelectValue(select, value) {
  select.value = value;
  select.dispatchEvent(new Event("change", { bubbles: true }));
}

// Wires the button/tiles UI to the hidden selects. `getStageState` reads the
// avatar state app.js owns ({ on, failed, name }); `onPlacePicked` updates the
// stage picture. Returns sync functions for the spots where app.js changes a
// select value or a disabled flag without firing `change`.
export function initSetupView({
  levelSelect,
  speedSelect,
  providerSelect,
  placeSelect,
  avatarToggle,
  avatarFile,
  stageEl,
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
  placesMoreBtn,
  tutorBtn,
  tutorPanel,
  modelBtn,
  modelPanel,
  getStageState,
  onPlacePicked,
}) {
  const cloudOption = providerSelect.querySelector('option[value="cloud"]');

  function buildSegmented(container, options, select, className) {
    const buttons = new Map();
    for (const opt of options) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = className;
      btn.dataset.value = opt.value;
      btn.textContent = opt.label; // textContent only
      btn.setAttribute("aria-pressed", String(opt.pressed));
      btn.addEventListener("click", () => setSelectValue(select, opt.value));
      container.append(btn);
      buttons.set(opt.value, btn);
    }
    return buttons;
  }

  function paintSegmented(buttons, selected) {
    for (const [value, btn] of buttons) {
      btn.setAttribute("aria-pressed", String(value === selected));
    }
  }

  const levelButtons = buildSegmented(levelButtonsEl, levelOptions(levelSelect.value), levelSelect, "level-btn");
  const speedButtons = buildSegmented(speedButtonsEl, speedOptions(speedSelect.value), speedSelect, "speed-btn");
  const providerButtons = buildSegmented(
    providerButtonsEl,
    providerOptions(providerSelect.value),
    providerSelect,
    "provider-btn",
  );

  function syncLevel() {
    paintSegmented(levelButtons, levelSelect.value);
  }
  function syncSpeed() {
    paintSegmented(speedButtons, speedSelect.value);
  }
  function syncProvider() {
    paintSegmented(providerButtons, providerSelect.value);
    const cloudBtn = providerButtons.get("cloud");
    if (cloudBtn && cloudOption) cloudBtn.disabled = cloudOption.disabled;
  }

  // Places: picture tiles. Rebuilt when the shown set changes (expand, or the
  // selected place moves in/out of the first six); otherwise just repainted.
  let expanded = false;
  function renderPlaces() {
    const { tiles } = placeTiles(PLACES, placeSelect.value, { expanded });
    placeTilesEl.replaceChildren();
    for (const tile of tiles) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "place-tile";
      btn.dataset.placeId = tile.id;
      btn.setAttribute("aria-pressed", String(tile.selected));
      const img = document.createElement("img");
      img.src = tile.image;
      img.alt = "";
      img.loading = "lazy";
      const label = document.createElement("span");
      label.className = "place-tile-label";
      label.textContent = tile.label; // textContent only: place labels are never HTML
      btn.append(img, label);
      btn.addEventListener("click", () => setSelectValue(placeSelect, tile.id));
      placeTilesEl.append(btn);
    }
    placesMoreBtn.textContent = expanded ? "Show fewer" : `All ${PLACES.length} places`; // textContent only
    placesMoreBtn.setAttribute("aria-expanded", String(expanded));
  }
  placesMoreBtn.addEventListener("click", () => {
    expanded = !expanded;
    renderPlaces();
  });

  function syncPlaces() {
    const { tiles } = placeTiles(PLACES, placeSelect.value, { expanded });
    const shown = [...placeTilesEl.querySelectorAll(".place-tile[data-place-id]")].map((b) => b.dataset.placeId);
    const wanted = tiles.map((t) => t.id);
    if (shown.length !== wanted.length || shown.some((id, i) => id !== wanted[i])) {
      renderPlaces();
      return;
    }
    for (const btn of placeTilesEl.querySelectorAll(".place-tile[data-place-id]")) {
      btn.setAttribute("aria-pressed", String(btn.dataset.placeId === placeSelect.value));
    }
  }

  function syncStage() {
    const state = getStageState();
    stageToggleBtn.textContent = avatarToggleLabel(state.on); // textContent only
    stageLabelEl.textContent = `Avatar: ${state.name}`; // textContent only
    stageDefaultBtn.hidden = !state.own;
    const line = avatarStageLine(state);
    stageStatusEl.textContent = line; // textContent only
    stageStatusEl.hidden = line === "";
    if (stageEl) stageEl.dataset.state = !state.on ? "off" : state.failed ? "failed" : "on";
  }

  stageToggleBtn.addEventListener("click", () => {
    setSelectValue(avatarToggle, avatarToggle.value === "off" ? "on" : "off");
  });
  stageLoadBtn.addEventListener("click", () => avatarFile.click());
  stageDefaultBtn.addEventListener("click", () => {
    setSelectValue(avatarSelect, "default");
    stageLoadBtn.focus(); // this button goes away
  });

  // "Change tutor" and "Change" (Local or Cloud) fold open and closed.
  function setOpen(btn, panel, open) {
    panel.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
  }
  tutorBtn.addEventListener("click", () => setOpen(tutorBtn, tutorPanel, tutorPanel.hidden));
  modelBtn.addEventListener("click", () => {
    setOpen(modelBtn, modelPanel, modelPanel.hidden);
    if (!modelPanel.hidden) modelPanel.scrollIntoView({ block: "nearest" });
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || tutorPanel.hidden) return;
    setOpen(tutorBtn, tutorPanel, false);
    tutorBtn.focus();
  });
  const openTutorPanel = () => setOpen(tutorBtn, tutorPanel, true);

  levelSelect.addEventListener("change", () => {
    syncLevel();
    syncSpeed(); // app.js may have moved the speed select with the level
  });
  speedSelect.addEventListener("change", syncSpeed);
  providerSelect.addEventListener("change", syncProvider);
  placeSelect.addEventListener("change", () => {
    syncPlaces();
    onPlacePicked?.();
  });
  avatarToggle.addEventListener("change", syncStage);

  function syncAll() {
    syncLevel();
    syncSpeed();
    syncProvider();
    syncPlaces();
    syncStage();
  }

  syncAll();
  return { syncAll, syncLevel, syncSpeed, syncProvider, syncPlaces, syncStage, openTutorPanel };
}
