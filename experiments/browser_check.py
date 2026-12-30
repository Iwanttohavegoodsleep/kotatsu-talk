"""Browser check: drives the real page in headless Chromium with a fake microphone.

The mic plays Japanese sentences that VOICEVOX speaks, so spoken turns are repeatable
and nobody has to click through by hand. It checks hold to talk, "heard by the tutor",
the tutor's voice, End/Start, speed, the mic-blocked and silence messages, and that the
mic is always turned off; it also times 10 spoken turns (letting go -> reply audio).
The avatar (Plan 4 Task 4) is drawn on the real GPU during the timed turns, with the
heaviest test avatar loaded, and its mouth, moods, framing and failure cases are
checked on all test avatars. The review screen's phrase cards are measured too:
a visible gap between cards, furigana inside its own card, a wide reading keeping
its word together (no 友 達 split), and neighbouring readings not overlapping.

Needs the app (uv run japanese-tutor), Ollama and VOICEVOX running, and once:
  uv run playwright install chromium chromium-headless-shell
  uv run python experiments/fetch_test_avatars.py
Usage: uv run python experiments/browser_check.py [URL]   (default http://127.0.0.1:8000/)
Exit code 1 when any check fails. Paste the output into the PR.
"""

import base64
import contextlib
import io
import json
import os
import re
import statistics
import struct
import tempfile
import time
import sys
import wave
from pathlib import Path

import httpx
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

from tutor.config import load_settings

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/"
SPEAKER = 3  # a different VOICEVOX voice than the tutor's, so the input isn't the tutor's own voice
SENTENCES = [
    "こんにちは。",
    "はい、げんきです。",
    "わたしはがくせいです。",
    "きのう、ともだちとえいがをみました。",
    "すしがすきです。",
    "にほんごのべんきょうはたのしいです。",
    "あしたはやすみです。",
    "コーヒーをのみます。",
    "えきのちかくのレストランでばんごはんをたべました。",
    "しゅうまつはなにをしますか。",
]


def synthesize(text: str) -> bytes:
    base = load_settings().voicevox_url
    with httpx.Client(timeout=60) as c:
        q = c.post(f"{base}/audio_query", params={"text": text, "speaker": SPEAKER})
        q.raise_for_status()
        r = c.post(f"{base}/synthesis", params={"speaker": SPEAKER}, json=q.json())
        r.raise_for_status()
        return r.content


def silent_wav(seconds: float) -> bytes:
    """A voice without sound, of an exact length."""
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(b"\0\0" * int(24000 * seconds))
    return out.getvalue()


def secs(data: bytes) -> float:
    with wave.open(io.BytesIO(data)) as w:
        return w.getnframes() / w.getframerate()


# The test avatars (experiments/avatars.json), served to the page at /test-avatars/<n>.vrm.
# The heaviest is loaded for the timed turns (Step 6 gate).
ROOT = Path(__file__).resolve().parent.parent
GPU_ARGS = ["--ignore-gpu-blocklist", "--enable-gpu", "--use-angle=gl-egl"]  # draws on the real GPU (Task 1)
AVATARS = [(e["name"], ROOT / Path(e["file"]).expanduser())
           for e in json.loads((ROOT / "experiments" / "avatars.json").read_text(encoding="utf-8"))]
_missing = [str(f) for _, f in AVATARS if not f.is_file()]
if _missing:
    sys.exit("Test avatar missing: " + ", ".join(_missing) + "\nFetch them with: uv run python experiments/fetch_test_avatars.py")
HEAVIEST = max(range(len(AVATARS)), key=lambda i: AVATARS[i][1].stat().st_size)
# The heaviest one that is not the default (entry 0): "the picked model shows, not the default" needs two different models.
HEAVIEST_PICK = max(range(1, len(AVATARS)), key=lambda i: AVATARS[i][1].stat().st_size)


def without_expressions(vrm_bytes: bytes) -> bytes:
    """The same VRM with its expressions block deleted from the glTF JSON chunk (VRM 1.0 or 0.x)."""
    json_len, _ = struct.unpack_from("<II", vrm_bytes, 12)
    doc = json.loads(vrm_bytes[20:20 + json_len])
    ext = doc.get("extensions", {})
    ext.get("VRMC_vrm", {}).pop("expressions", None)
    ext.get("VRM", {}).pop("blendShapeMaster", None)
    new_json = json.dumps(doc, separators=(",", ":")).encode()
    new_json += b" " * (-len(new_json) % 4)  # chunks are 4-byte aligned
    rest = vrm_bytes[20 + json_len:]
    body = struct.pack("<II", len(new_json), 0x4E4F534A) + new_json + rest
    return struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body


def fulfil_with(kwargs):
    """A route handler that answers with route.fulfill(**kwargs). (Playwright also passes the request.)"""
    return lambda route: route.fulfill(**kwargs)


# Whether the server has the developer's Mixamo folder (TUTOR_MIXAMO_DIR). Checks
# that need the real FBX files report SKIP, not fail, when it is missing (another
# computer, GitHub CI). Detected through the clip index with a plain HTTP GET
# before the browser starts.
def detect_mixamo():
    try:
        r = httpx.get(URL.rstrip("/") + "/mixamo/", timeout=5)
        return r.status_code == 200 and "idle-weight" in r.json().get("clips", [])
    except Exception:
        return False


MIXAMO_AVAILABLE = detect_mixamo()


def skip(name, reason):
    """Report a SKIP (not a failure) for a check that needs unavailable resources."""
    print(f"SKIP {name} — {reason}", flush=True)


def serve_avatars(page_or_ctx):
    def handler(route):
        n = int(route.request.url.rsplit("/", 1)[1].split(".")[0])
        route.fulfill(path=str(AVATARS[n][1]), content_type="model/gltf-binary")
    page_or_ctx.route("**/test-avatars/*.vrm", handler)


try:
    CLIPS = [synthesize(s) for s in SENTENCES]
except httpx.HTTPError as e:
    sys.exit(f"Can't make the test speech with VOICEVOX ({e}). Start VOICEVOX (see README) and try again.")


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


# Fake microphone: getUserMedia returns a stream playing window.__clip (base64 WAV), or silence.
# Also track the last played <audio> (did the tutor's voice stop?) and how many mics are live.
# Records the head's largest turn from one drawn frame to the next, scaled to 30 fps.
HEAD_STEP_START = """() => {
  let last = window.__avatar.pose().head, at = performance.now(), worst = 0, on = true;
  const tick = () => {
    if (!on) return;
    const head = window.__avatar.pose().head, now = performance.now();
    if (head.some((v, i) => v !== last[i])) {
      const frames = Math.max(1, (now - at) / 33.3);
      worst = Math.max(worst, ...head.map((v, i) => Math.abs(v - last[i]) / frames));
      last = head; at = now;
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  window.__headStep = { stop: () => { on = false; return worst; } };
}"""

INIT = """
window.__micMode = 'ok';
window.__clip = null;
window.__plays = 0;
window.__liveMics = 0;
const origPlay = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function () { window.__lastAudio = this; window.__plays++; return origPlay.call(this); };
navigator.mediaDevices.getUserMedia = async function () {
  if (window.__micMode === 'blocked') throw new DOMException('denied', 'NotAllowedError');
  const ctx = new AudioContext();
  const dest = ctx.createMediaStreamDestination();
  if (window.__clip) {
    const bytes = Uint8Array.from(atob(window.__clip), c => c.charCodeAt(0));
    const buf = await ctx.decodeAudioData(bytes.buffer);
    const src = ctx.createBufferSource(); src.buffer = buf; src.connect(dest); src.start();
  }
  const s = dest.stream; const t = s.getTracks()[0];
  window.__liveMics++; let done = false;
  const origStop = t.stop.bind(t); t.stop = () => { if (!done) { done = true; window.__liveMics--; } origStop(); ctx.close(); };
  return s;
};
// Avatar: count WebGL contexts (none when the avatar is off), refuse them when __noWebGL is
// set (the WebGL-disabled check), and record the largest texture uploaded to the GPU.
window.__glContexts = 0;
window.__maxTexture = 0;
const origGetContext = HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext = function (type, ...rest) {
  const gl = /webgl/.test(type);
  if (gl && window.__noWebGL) return null;
  const c = origGetContext.call(this, type, ...rest);
  if (gl && c && !this.__glCounted) { this.__glCounted = true; window.__glContexts++; }
  return c;
};
for (const C of [WebGLRenderingContext, WebGL2RenderingContext]) {
  const size = (w, h) => { window.__maxTexture = Math.max(window.__maxTexture, w || 0, h || 0); };
  const ti = C.prototype.texImage2D;
  C.prototype.texImage2D = function (...a) {
    if (a.length >= 8) size(a[3], a[4]); else { const src = a[a.length - 1]; if (src) size(src.width, src.height); }
    return ti.apply(this, a);
  };
  if (C.prototype.texStorage2D) {
    const ts = C.prototype.texStorage2D;
    C.prototype.texStorage2D = function (...a) { size(a[3], a[4]); return ts.apply(this, a); };
  }
}
"""

# Samples the avatar while the next reply is spoken: largest mouth and happy weights,
# every expression name written, and the mouth 300 ms after the audio ended.
SAMPLE_SPEECH = """() => { window.__sample = (async () => {
  const mouth = w => ['aa','ih','ou','ee','oh'].reduce((s, k) => s + (w[k] || 0), 0);
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const t0 = performance.now();
  while (!(window.__lastAudio && !window.__lastAudio.paused)) {
    if (performance.now() - t0 > 60000) return null;
    await sleep(15);
  }
  const a = window.__lastAudio; let maxMouth = 0, maxHappy = 0; const keys = new Set();
  while (!a.paused && !a.ended) {
    const w = window.__avatar.weights() || {};
    maxMouth = Math.max(maxMouth, mouth(w)); maxHappy = Math.max(maxHappy, w.happy || 0);
    Object.keys(w).forEach(k => keys.add(k)); await sleep(15);
  }
  await sleep(300);
  return { maxMouth, maxHappy, after: mouth(window.__avatar.weights() || {}), keys: [...keys] };
})(); }"""

# Samples the avatar's body for ms: per bone axis its range and mean frame-to-frame change.
POSE_SAMPLE = """async (ms) => {
  const rows = []; const t0 = performance.now();
  while (performance.now() - t0 < ms) { rows.push(window.__avatar.pose()); await new Promise(r => setTimeout(r, 33)); }
  const out = {};
  for (const bone of ['head', 'spine', 'chest']) for (const i of [0, 1, 2]) {
    const xs = rows.map(r => r[bone] ? r[bone][i] : 0);
    const mean = xs.reduce((a, b) => a + b, 0) / xs.length;
    const moves = xs.slice(1).reduce((a, x, j) => a + Math.abs(x - xs[j]), 0) / Math.max(1, xs.length - 1);
    out[bone + 'xyz'[i]] = { range: Math.max(...xs) - Math.min(...xs), mean, moves };
  }
  return out;
}"""

MOUTH_NOW = "(() => { const w = window.__avatar.weights() || {}; return ['aa','ih','ou','ee','oh'].reduce((s, k) => s + (w[k] || 0), 0); })()"

# Share of canvas pixels that differ from its background (the most common colour), decoded by the browser.
DRAWN_SHARE = """async (b64) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d'); g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, c.width, c.height).data;
  const counts = new Map();
  for (let i = 0; i < d.length; i += 4) { const k = (d[i] >> 3) << 10 | (d[i+1] >> 3) << 5 | (d[i+2] >> 3); counts.set(k, (counts.get(k) || 0) + 1); }
  const bg = [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0];
  const [r0, g0, b0] = [(bg >> 10) << 3, ((bg >> 5) & 31) << 3, (bg & 31) << 3]; let n = 0;
  for (let i = 0; i < d.length; i += 4) if (Math.abs(d[i]-r0) + Math.abs(d[i+1]-g0) + Math.abs(d[i+2]-b0) > 30) n++;
  return n / (d.length / 4);
}"""

results, timings, page_errors, console_errors = [], [], [], []
RULES_JS = """() => {
    // Every written line on ruled paper, also inside wrapped sentences: the rule
    // must stay out of the middle of the letters. The red words and furigana
    // stand above their sentence on purpose, so they are left out.
    let n = 0; const bad = [];
    for (const pg of document.querySelectorAll("#review-view .pg")) {
        const cs = getComputedStyle(pg), box = pg.getBoundingClientRect();
        if (!cs.backgroundImage.includes("gradient")) continue; // no ruled lines here
        const pitch = parseFloat(cs.getPropertyValue("--rule-h"));
        const first = box.top + parseFloat(cs.backgroundPositionY)
            + (cs.backgroundOrigin.startsWith("content-box") ? parseFloat(cs.paddingTop) : 0);
        const walk = document.createTreeWalker(pg, NodeFilter.SHOW_TEXT);
        while (walk.nextNode()) {
            const node = walk.currentNode, el = node.parentElement;
            if (!node.data.trim() || el.closest("rt, ins, .visually-hidden, .note, button")) continue;
            const size = parseFloat(getComputedStyle(el).fontSize);
            const range = document.createRange(); range.selectNodeContents(node);
            for (const r of range.getClientRects()) {
                if (r.width < 2) continue;
                n += 1;
                const mid = (r.top + r.bottom) / 2;
                const off = Math.abs(mid - first - Math.round((mid - first) / pitch) * pitch);
                if (off < size * 0.3) bad.push(node.data.slice(0, 12) + " " + off.toFixed(1) + "px");
            }
        }
    }
    return [n, bad]; }"""


def rules_through_text(page):
    """(written lines measured, the ones a ruled line runs through)"""
    return page.evaluate(RULES_JS)


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""), flush=True)

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chromium", args=["--autoplay-policy=no-user-gesture-required", *GPU_ARGS])
    ctx = browser.new_context()
    page = ctx.new_page()
    page.add_init_script(INIT)
    serve_avatars(page)
    console = []
    page.on("console", lambda m: console.append(m.text))
    page.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
    page.on("pageerror", lambda e: page_errors.append(str(e)))  # uncaught exceptions in the page
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    events = []  # ("req"|"resp", url) in order, for the request-order checks (plan 5 task 5)
    page.on("request", lambda r: events.append(("req", r.url)))
    page.on("response", lambda r: events.append(("resp", r.url)))

    page.goto(URL)
    # Stored junk from an old version (plan 5 task 4): a made-up theme and place
    # fall back to dark and the default room, without console errors.
    errs0 = len(console_errors)
    page.evaluate("localStorage.setItem('tutor-theme', 'blue'); localStorage.setItem('tutor-place', 'mars')")
    page.reload()
    page.wait_for_timeout(500)
    body_class = page.evaluate("document.body.className")
    place_val = page.evaluate("document.getElementById('place') ? document.getElementById('place').value : null")
    check("stored junk ('blue' theme, 'mars' place) loads as dark and the room, no console errors",
          "dark" in body_class and place_val == "room" and len(console_errors) == errs0,
          f"body '{body_class}', place {place_val}, errors {console_errors[errs0:][:2]}")
    page.evaluate("localStorage.clear()")
    page.reload()
    check("dark by default", "dark" in page.evaluate("document.body.className"))
    # The Place choice (plan 5 task 4) is remembered.
    try:
        page.select_option("#place", "cafe", timeout=3000)
        page.reload()
        place_kept = page.evaluate("document.getElementById('place') ? document.getElementById('place').value : null") == "cafe"
    except PlaywrightTimeout:
        place_kept = False
    check("the Place choice is remembered", place_kept)

    # The starting page at every size (spec 2026-12-30): Start always in view on a
    # computer, nothing sideways, and she is never behind the notebook page.
    for w, h in ((1440, 900), (1280, 720), (1024, 700), (390, 844)):
        page.set_viewport_size({"width": w, "height": h}); page.wait_for_timeout(300)
        fit = page.evaluate("""() => { const R = (id) => document.getElementById(id).getBoundingClientRect();
            const start = R('start-btn'), book = R('setup-book'), c = document.getElementById('stage-avatar-canvas');
            const cr = c ? c.getBoundingClientRect() : null;
            return { startBottom: start.bottom, sideways: document.documentElement.scrollWidth - innerWidth,
                     herLeft: cr ? (cr.left + cr.right) / 2 : null, herTop: cr ? cr.top : null, bookRight: book.right, bookTop: book.top }; }""")
        her_ok = fit["herLeft"] is None or (fit["herLeft"] > fit["bookRight"] if w > 760 else fit["herTop"] < fit["bookTop"])
        check(f"setup at {w}x{h}: nothing sideways, she stands free of the page" + (", Start in view" if w > 760 else ""),
              fit["sideways"] <= 0 and her_ok and (w <= 760 or fit["startBottom"] <= h), str(fit))
    page.set_viewport_size({"width": 1280, "height": 720})

    # ---------- Service status on the setup screen (app-services) ----------
    # /api/services and its Start POST are faked in a side context: off shows
    # the line with a Start button; pressing it sends the POST and shows
    # "starting"; ok removes the button; not_installed and failed say what
    # to do. The local line stays "off" throughout, so polling never stops.
    svc = {"voice": "off", "local_llm": "off"}
    svc_posts, svc_errs = [], []

    def svc_get(route):
        body = {"voice": svc["voice"], "local_llm": svc["local_llm"]}
        if body["local_llm"] == "no_model":
            body["model"] = "my-custom:7b"  # the configured model, as /api/services reports it
        route.fulfill(json=body)

    def svc_post(route):
        svc_posts.append(route.request.url)
        svc["voice"] = "starting"
        route.fulfill(json={"voice": "starting", "local_llm": svc["local_llm"]})

    sc = browser.new_context(); sp = sc.new_page()
    sp.on("pageerror", lambda e: svc_errs.append(str(e)))
    sp.add_init_script(INIT)
    sp.route("**/api/health", lambda r: r.fulfill(json={"cloud_available": False}))  # Local: only then its line shows
    sp.route("**/api/services", svc_get)
    sp.route("**/api/services/*/start", svc_post)
    sp.goto(URL)
    try:
        sp.wait_for_selector("#start-voice-btn", state="visible", timeout=10000)
        off_txt = sp.locator("#service-voice-text").inner_text()
        off_dot = sp.evaluate("document.querySelector('#service-voice .service-dot').dataset.state")
        local_btn_visible = sp.is_visible("#start-local-btn")
    except PlaywrightTimeout:
        off_txt, off_dot, local_btn_visible = "", "", False
    check("services off → 'Voice engine is off' with Start voice and Start local model buttons",
          off_txt == "Voice engine is off" and off_dot == "problem" and local_btn_visible,
          f"text {off_txt!r}, dot {off_dot!r}, local button {local_btn_visible}")
    sp.click("#start-voice-btn")
    try:
        sp.wait_for_selector("#start-voice-btn", state="hidden", timeout=10000)
        starting_txt = sp.locator("#service-voice-text").inner_text()
    except PlaywrightTimeout:
        starting_txt = ""
    check("pressing Start voice → POST sent, then 'starting' line with the button gone",
          any("/api/services/voice/start" in u for u in svc_posts)
          and "Starting the voice engine" in starting_txt, f"text {starting_txt!r}, posts {svc_posts}")
    svc["voice"] = "ok"
    try:
        sp.wait_for_function("() => document.getElementById('service-voice-text').textContent.includes('Voice engine is on')", timeout=10000)
        ok_hidden = not sp.is_visible("#service-voice") and not sp.is_visible("#start-voice-btn")
    except PlaywrightTimeout:
        ok_hidden = False
    check("voice ok → its line and Start button are gone", ok_hidden)
    svc["voice"] = "not_installed"
    try:
        sp.wait_for_function("() => document.getElementById('service-voice-text').textContent.includes('installed')", timeout=10000)
        ni_txt = sp.locator("#service-voice-text").inner_text()
        ni_hidden = sp.evaluate("document.getElementById('start-voice-btn').hidden")
    except PlaywrightTimeout:
        ni_txt, ni_hidden = "", False
    check("voice not_installed → plain message saying what to do once, no button",
          "isn't installed" in ni_txt and "README" in ni_txt and ni_hidden, f"text {ni_txt!r}")
    svc["voice"] = "failed"
    try:
        sp.wait_for_function("() => document.getElementById('service-voice-text').textContent.includes('couldn')", timeout=10000)
        failed_txt = sp.locator("#service-voice-text").inner_text()
        failed_btn = sp.is_visible("#start-voice-btn")
    except PlaywrightTimeout:
        failed_txt, failed_btn = "", False
    check("voice failed → couldn't-start message with the log path, Start voice offered again",
          "couldn't start" in failed_txt and "voicevox.log" in failed_txt and failed_btn, f"text {failed_txt!r}")
    svc["voice"] = "ok"
    svc["local_llm"] = "no_model"
    try:
        sp.wait_for_function("() => document.getElementById('service-local-text').textContent.includes('my-custom:7b')", timeout=10000)
        nm_txt = sp.locator("#service-local-text").inner_text()
    except PlaywrightTimeout:
        nm_txt = ""
    check("local no_model → line names the configured model from /api/services (ollama pull my-custom:7b)",
          "ollama pull my-custom:7b" in nm_txt and "qwen3.5:9b" not in nm_txt, f"text {nm_txt!r}")
    svc["voice"], svc["local_llm"] = "ok", "off"
    sp.unroute("**/api/health")
    sp.route("**/api/health", lambda r: r.fulfill(json={"cloud_available": True, "cloud_host": "cloud.example.com"}))
    sp.reload(); sp.wait_for_timeout(1500)
    cloud_quiet = not sp.is_visible("#service-local") and not sp.is_visible("#service-voice")
    sp.click("#model-change-btn"); sp.click('.provider-btn[data-value="local"]'); sp.wait_for_timeout(300)
    check("local model off: no word about it on Cloud, its line and button once Local is chosen",
          cloud_quiet and sp.is_visible("#start-local-btn"), f"quiet on Cloud {cloud_quiet}")
    check("no page errors during the service checks", not svc_errs, "; ".join(svc_errs[:2]))
    sc.close()

    # ---------- Setup screen redesign (spec 2026-12-17): stage, tiles, cards ----------
    # Fresh contexts so the stored place/level below can't disturb the main flow.
    nctx = browser.new_context(); np = nctx.new_page(); nerrs = []
    np.on("pageerror", lambda e: nerrs.append(str(e)))
    np.add_init_script(INIT)
    np.goto(URL)
    np.click('.level-btn[data-value="N3"]')
    np.wait_for_timeout(300)
    lvl = np.evaluate("""() => ({ value: document.getElementById('level').value,
        pressed: [...document.querySelectorAll('.level-btn')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.value) })""")
    check("setup: N3 level button → only N3 pressed and #level is N3",
          lvl["value"] == "N3" and lvl["pressed"] == ["N3"], str(lvl))
    np.click('.place-tile[data-place-id="cafe"]')
    np.wait_for_timeout(300)
    tile_state = np.evaluate("""() => ({ place: document.getElementById('place').value,
        pressed: document.querySelector('.place-tile[data-place-id="cafe"]').getAttribute('aria-pressed'),
        bg: getComputedStyle(document.getElementById('stage-scene')).backgroundImage })""")
    check("setup: Café tile → #place cafe, tile pressed, stage picture is a Café picture",
          tile_state["place"] == "cafe" and tile_state["pressed"] == "true" and "/scenes/cafe" in tile_state["bg"],
          str(tile_state)[:160])
    np.click("#tutor-btn")
    np.click("#stage-avatar-toggle-btn")
    np.wait_for_timeout(300)
    off_state = np.evaluate("""() => ({ v: document.getElementById('avatar-toggle').value,
        status: document.getElementById('stage-status').textContent,
        canvas: !!document.getElementById('stage-avatar-canvas'),
        btn: document.getElementById('stage-avatar-toggle-btn').textContent })""")
    check("setup: Avatar off → toggle off, stage line, no stage canvas, button reads Avatar on",
          off_state["v"] == "off" and off_state["status"] == "Avatar off (for slower computers)"
          and not off_state["canvas"] and off_state["btn"] == "Avatar on", str(off_state))
    np.click("#stage-avatar-toggle-btn")
    try:
        np.wait_for_function("() => { const c = document.getElementById('stage-avatar-canvas'); return c && c.width > 0; }", timeout=60000)
        on_ok = np.evaluate("document.getElementById('avatar-toggle').value") == "on"
    except PlaywrightTimeout:
        on_ok = False
    check("setup: Avatar on → the stage canvas draws again", on_ok)
    np.keyboard.press("Escape"); np.wait_for_timeout(100)
    check("setup: Escape closes 'Change tutor' and focus goes back to its button",
          not np.is_visible("#tutor-panel") and np.evaluate("document.activeElement.id") == "tutor-btn")
    check("setup: no page errors in the stage checks", not nerrs, "; ".join(nerrs[:2]))
    nctx.close()

    # A stored place beyond the first six takes the sixth tile, picked; "All 18 places" shows all.
    bctx = browser.new_context(); bp = bctx.new_page(); berrs = []
    bp.on("pageerror", lambda e: berrs.append(str(e)))
    bp.add_init_script(INIT + "localStorage.setItem('tutor-place', 'beach');")
    bp.goto(URL)
    bp.wait_for_timeout(500)
    six = bp.evaluate("""() => ({ ids: [...document.querySelectorAll('.place-tile[data-place-id]')].map(b => b.dataset.placeId),
        pressed: [...document.querySelectorAll('.place-tile[data-place-id]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.placeId),
        more: document.getElementById('places-more-btn').textContent })""")
    check("setup: stored Beach beyond the first six → six tiles, the last one Beach, picked",
          len(six["ids"]) == 6 and six["ids"][-1] == "beach" and six["pressed"] == ["beach"] and six["more"] == "All 18 places",
          str(six))
    bp.click("#places-more-btn"); bp.wait_for_timeout(300)
    exp = bp.evaluate("""() => { const ids = [...document.querySelectorAll('.place-tile[data-place-id]')].map(b => b.dataset.placeId);
        return { count: ids.length, unique: new Set(ids).size, more: document.getElementById('places-more-btn').textContent }; }""")
    start_seen = bp.evaluate("document.getElementById('start-btn').getBoundingClientRect().bottom <= innerHeight")
    bp.click("#places-more-btn"); bp.wait_for_timeout(200)
    back = bp.locator(".place-tile[data-place-id]").count()
    check("setup: 'All 18 places' shows every place once with Start still in view, 'Show fewer' goes back to six",
          exp["count"] == 18 and exp["unique"] == 18 and exp["more"] == "Show fewer" and start_seen and back == 6, f"{exp}, back {back}")

    # Keyboard only: Tab reaches every control, the focused tile shows a ring,
    # and Enter/Space on the focused tile/button works. Reload first: the click
    # on More places left the sequential-focus starting point mid-page, so Tab
    # would never reach the buttons above it.
    bp.reload()
    bp.wait_for_timeout(800)
    seen = []
    kb = {"cafe": False, "n3": False, "ring": None, "start": False}
    for _ in range(150):
        bp.keyboard.press("Tab")
        cur = bp.evaluate("""() => { const a = document.activeElement;
            return a ? [a.id || "", a.dataset?.placeId || "", a.dataset?.value || "", a.className || ""].join("|") : ""; }""")
        seen.append(cur)
        if "place-tile" in cur and "|cafe|" in cur and not kb["cafe"]:
            if kb["ring"] is None:
                kb["ring"] = bp.evaluate("""() => { const cs = getComputedStyle(document.activeElement);
                    return cs.outlineStyle + " " + cs.outlineWidth; }""")
            bp.keyboard.press("Enter"); bp.wait_for_timeout(200)
            kb["cafe"] = bp.evaluate("document.getElementById('place').value") == "cafe"
        if "level-btn" in cur and "|N3|" in cur and not kb["n3"]:
            bp.keyboard.press("Space"); bp.wait_for_timeout(200)
            kb["n3"] = bp.evaluate("document.getElementById('level').value") == "N3"
        if cur.startswith("start-btn|"):
            kb["start"] = True
            break
    reached = (any("place-tile" in s for s in seen) and any("level-btn" in s for s in seen)
               and any(s.startswith("places-more-btn|") for s in seen) and kb["start"])
    check("setup keyboard: Tab reaches All places, the tiles, level buttons and Start; Enter/Space activate; focus ring shows",
          reached and kb["cafe"] and kb["n3"] and kb["ring"] and kb["ring"] != "none 0px",
          f"reached {reached}, cafe {kb['cafe']}, n3 {kb['n3']}, ring {kb['ring']!r}, tabs {len(seen)}")
    for _ in range(4):
        bp.keyboard.press("Tab")
        if bp.evaluate("document.activeElement.id") == "tutor-btn": break
    bp.keyboard.press("Enter"); bp.keyboard.press("Shift+Tab")
    check("setup keyboard: 'Change tutor' opens with Enter and Avatar off can be reached",
          bp.evaluate("document.activeElement.id") == "stage-avatar-toggle-btn", bp.evaluate("document.activeElement.id"))
    check("setup: no page errors in the beyond-six/keyboard checks", not berrs, "; ".join(berrs[:2]))
    bctx.close()

    # Avatar file fails on the stage: plain line, place picture, Start still works.
    fctx = browser.new_context(); fp = fctx.new_page(); ferrs = []
    fp.on("pageerror", lambda e: ferrs.append(str(e)))
    fp.add_init_script(INIT)
    fp.route("**/avatars/default.vrm", lambda r: r.fulfill(status=404, body="not found"))
    fp.goto(URL)
    try:
        fp.wait_for_function("() => document.getElementById('stage-status').textContent.includes(\"couldn't load\")", timeout=60000)
        fail_line = fp.evaluate("document.getElementById('stage-status').textContent")
    except PlaywrightTimeout:
        fail_line = ""
    fail_state = fp.evaluate("""() => ({ bg: getComputedStyle(document.getElementById('stage-scene')).backgroundImage,
        startVisible: document.getElementById('start-btn').checkVisibility(),
        startDisabled: document.getElementById('start-btn').disabled })""")
    check("setup: avatar can't load → stage line says couldn't load, pick another model or turn it off; picture and Start stay",
          "couldn't load" in fail_line and "pick another model or turn it off" in fail_line
          and "/scenes/" in fail_state["bg"] and fail_state["startVisible"] and not fail_state["startDisabled"],
          f"line {fail_line!r}, bg {fail_state['bg'][:70]}")
    fp.click("#start-btn")
    try:
        fp.wait_for_function("window.__plays >= 1", timeout=60000)
        started = fp.is_visible("#chat-view")
    except PlaywrightTimeout:
        started = False
    check("setup: Start still works after the stage avatar failed (chat opens, opening line spoken)",
          started and not ferrs, "; ".join(ferrs[:2]))
    fctx.close()

    # Both themes render the setup screen (dark default, stored light).
    tctx = browser.new_context(); tp = tctx.new_page()
    tp.add_init_script(INIT)
    tp.goto(URL)
    tp.wait_for_timeout(800)
    dark_ok = tp.evaluate("""() => document.body.classList.contains('dark')
        && getComputedStyle(document.getElementById('stage-scene')).backgroundImage.includes('/scenes/')
        && document.querySelectorAll('.place-tile[data-place-id]').length >= 6
        && document.getElementById('start-btn').checkVisibility()""")
    tp.evaluate("localStorage.setItem('tutor-theme', 'light')")
    tp.reload()
    tp.wait_for_timeout(800)
    light_ok = tp.evaluate("""() => document.body.classList.contains('light')
        && getComputedStyle(document.getElementById('stage-scene')).backgroundImage.includes('/scenes/')
        && document.querySelectorAll('.place-tile[data-place-id]').length >= 6
        && document.getElementById('start-btn').checkVisibility()""")
    check("setup: dark default and stored light both render stage, tiles and Start", bool(dark_ok) and bool(light_ok),
          f"dark {dark_ok}, light {light_ok}")
    tctx.close()

    page.select_option("#level", "N5")
    page.click("#start-btn")
    try:
        page.wait_for_function("window.__plays >= 1", timeout=60000)
        opening = True
    except Exception:
        opening = False
    check("opening line is spoken", opening)
    if not opening:
        browser.close()
        sys.exit("The opening line was never spoken: is the app, Ollama and VOICEVOX running? Stopping here.")

    # The scene picture and place tag of the chosen place (plan 5 task 4).
    scene_bg = page.evaluate("(() => { const s = document.getElementById('scene'); return s ? getComputedStyle(s).backgroundImage : ''; })()")
    tag = page.evaluate("(() => { const t = document.getElementById('place-tag'); return t ? t.textContent : ''; })()")
    check("the chosen place's picture fills #scene and #place-tag shows level and place",
          "/scenes/cafe" in scene_bg and "N5" in tag and "Café" in tag, f"bg {scene_bg[:80]}, tag {tag!r}")
    named = page.evaluate("document.getElementById('chat-view').innerText")
    check("the place shows once on the chat screen, and no timings, mood or speed line",
          named.count("Café") == 1 and not re.search(r"replied in|mood:|speech", named), f"'Café' x{named.count('Café')}")

    # The theme button (plan 5 task 4) switches to light and survives a reload.
    try:
        page.click("#theme-btn", timeout=3000)
        light_now = "light" in page.evaluate("document.body.className")
    except PlaywrightTimeout:
        light_now = False
    page.reload()
    light_kept = "light" in page.evaluate("document.body.className")
    check("#theme-btn switches to light and it is remembered after a reload", light_now and light_kept)
    page.click("#start-btn")
    page.wait_for_selector("#chat-view", state="visible")
    try:
        page.click("#theme-btn", timeout=3000)  # back to dark for the rest of the run
    except PlaywrightTimeout:
        pass

    # The timed turns run with the heaviest test avatar drawn on the GPU (Step 6 gate).
    try:
        page.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
        page.evaluate("u => window.__avatar.load(u)", f"/test-avatars/{HEAVIEST}.vrm")
        renderer = page.evaluate("""() => { const c = document.createElement('canvas').getContext('webgl2');
            const x = c && c.getExtension('WEBGL_debug_renderer_info'); return x ? c.getParameter(x.UNMASKED_RENDERER_WEBGL) : '?'; }""")
        heavy_ok = True
    except (PlaywrightError, PlaywrightTimeout) as e:
        heavy_ok, renderer = False, str(e)[:120]
    check(f"heaviest test avatar loaded for the timed turns ({AVATARS[HEAVIEST][0]})", heavy_ok, renderer)
    hips_before = page.evaluate("window.__avatar.hipsWorld()")  # clips keep the hips in place (Plan 6 Task 1)

    def learner_count():
        return page.locator(".message.learner").count()

    def hold(seconds, clip=None, use_space=False):
        page.evaluate("c => { window.__clip = c; }", clip)
        if use_space:
            page.locator("body").click(position={"x": 5, "y": 5})
            page.keyboard.down("Space"); page.wait_for_timeout(1000 * (seconds)); page.keyboard.up("Space")
        else:
            page.hover("#talk-btn"); page.mouse.down(); page.wait_for_timeout(1000 * (seconds)); page.mouse.up()

    def wait_ready(timeout=90):
        page.wait_for_function("!document.getElementById('talk-btn').disabled", timeout=timeout * 1000)

    def leave_review():
        """Leave the review page for setup, from any review state: Skip review
        while waiting, Skip to your review (or the fix buttons) on a fix step,
        the end buttons on the finished/failed/skipped page. The state can change
        between the check and the click (a fast review answer hides the button),
        so every click has a short timeout and the loop looks again."""
        for _ in range(20):
            if not page.is_visible("#review-view"):
                return
            try:
                if page.is_visible(".new-btn"):
                    page.click(".new-btn", timeout=2000)
                    return
                if page.is_visible(".skip-review-btn"):
                    page.click(".skip-review-btn", timeout=2000)
                elif page.locator("#review-desk .skip-to-review-btn").count() > 0:
                    page.click("#review-desk .skip-to-review-btn", timeout=2000)
                elif page.locator("#review-right .next-btn").count() > 0:
                    page.click("#review-right .next-btn", timeout=2000)
                else:
                    page.wait_for_timeout(300)  # the review answer is still arriving
                    continue
            except PlaywrightTimeout:
                pass  # the state changed mid-click; look again
            page.wait_for_timeout(150)

    def end_to_setup():
        """End; if that opened a review (the chat had a Japanese line), leave it."""
        page.click("#end-btn")
        if page.is_visible("#review-view"):
            leave_review()

    # 10 timed spoken turns
    for i, clip in enumerate(CLIPS, 1):
        wait_ready()
        before_console = len(console); before = learner_count()
        hold(secs(clip) + 0.4, b64(clip), use_space=(i == 2))
        disabled_during = page.evaluate("document.getElementById('message-input').disabled")
        t0 = time.time()
        while time.time() - t0 < 90 and not any("voice turn" in c for c in console[before_console:]):
            page.wait_for_timeout(100)
        line = next((c for c in console[before_console:] if "voice turn" in c), None)
        heard = page.locator(".message.learner").last.text_content() if learner_count() > before else "(none)"
        ms = int(re.findall(r"(\d+)\s*ms", line)[0]) if line else None
        timings.append(ms)
        print(f"turn {i}: {ms} ms | heard: {heard.replace(chr(10), ' / ')}", flush=True)
        check(f"turn {i}: heard something and the reply was spoken", ms is not None and "heard by the tutor" in heard)
        if i == 1:
            check("spoken turn shows 'heard by the tutor'", "heard by the tutor" in heard)
            check("text box locked while the turn is processed", disabled_during)
        if i == 2:
            check("held space bar records one turn", learner_count() == before + 1)
        if i == 3:
            # talk over the tutor: reply audio is playing now; press Talk and check it stops
            page.wait_for_timeout(300)
            playing = page.evaluate("window.__lastAudio && !window.__lastAudio.paused")
            page.evaluate("window.__clip = null"); page.hover("#talk-btn"); page.mouse.down(); page.wait_for_timeout(150)
            stopped = page.evaluate("window.__lastAudio.paused"); page.mouse.up()
            check("talking over the tutor stops its voice", playing and stopped, f"was playing={playing}")
        page.wait_for_timeout(500)

    good = [t for t in timings if t is not None]
    # Speed depends on the learner's GPU and model, so it is reported, not judged (decision 0004).
    check("every spoken turn got a spoken reply", len(good) == len(timings) and good, f"{len(good)}/{len(timings)} turns")
    if good:
        print(f"INFO timing (report only): median {statistics.median(good):.0f} ms, slowest {max(good)} ms", flush=True)
    check("no console errors during normal use", not console_errors, "; ".join(console_errors[:3]))
    hips_after = page.evaluate("window.__avatar.hipsWorld()")
    check("clips on: the hips stay in place over 10 turns (world x/z within 0.02 of the start)",
          hips_before and hips_after
          and abs(hips_after["x"] - hips_before["x"]) <= 0.02 and abs(hips_after["z"] - hips_before["z"]) <= 0.02,
          f"{hips_before} -> {hips_after}")

    # ---------- Avatar checks (plan 4 task 4), on each of the test avatars ----------
    def audio_idle():
        page.wait_for_function("!window.__lastAudio || window.__lastAudio.paused || window.__lastAudio.ended", timeout=60000)

    def speak_typed(text):
        """Type a turn and sample the avatar while the reply is spoken."""
        wait_ready(); audio_idle()
        page.evaluate(SAMPLE_SPEECH)
        page.fill("#message-input", text); page.keyboard.press("Enter")
        return page.evaluate("window.__sample")

    def wait_speaking():
        page.wait_for_function("window.__lastAudio && !window.__lastAudio.paused && window.__lastAudio.currentTime > 0.3", timeout=60000)

    def drawn_share():
        shot = page.locator("#avatar-canvas").screenshot()
        return page.evaluate(DRAWN_SHARE, b64(shot))

    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "happy"}))  # answers at once, before the speech
    for n, (name, path) in enumerate(AVATARS):
        page.evaluate("window.__maxTexture = 0")
        exprs = set(page.evaluate("u => window.__avatar.load(u)", f"/test-avatars/{n}.vrm"))
        try:
            page.wait_for_function("window.__avatar.motionState().clips === true && window.__avatar.motionState().loaded", timeout=30000)
            clips_on = True
        except PlaywrightTimeout:
            clips_on = False
        check(f"[{name}] the recorded clips load and turn on (motionState().clips)", clips_on,
              str(page.evaluate("window.__avatar.motionState()")))
        page.wait_for_timeout(700)
        head = page.evaluate("window.__avatar.headPosition()")
        check(f"[{name}] framed on the head bone: head in the canvas's upper half",
              head and 0 < head["y"] < 1 and abs(head["x"]) < 1, f"head at {head}")
        hips = page.evaluate("window.__avatar.hipsPosition()")
        check(f"[{name}] waist-up: hips in the canvas's lower part, so the scene shows around the avatar",
              hips and -1 < hips["y"] < -0.4, f"hips at {hips}")
        share = drawn_share()
        check(f"[{name}] the canvas draws the avatar on the chat screen", share > 0.05, f"{share:.0%} of pixels drawn")
        audio_idle()
        idle = page.evaluate(POSE_SAMPLE, 4000)
        st0 = page.evaluate("window.__avatar.motionState()")
        check(f"[{name}] base is 'idle' while she waits", clips_on and st0["base"] == "idle", str(st0))
        # Clips mode: she must not be frozen (the old code-made idle/nods checks run on
        # the clips-off page below; clips are random, so no speaking/idle ratio here).
        frozen_idle = max(idle["headx"]["range"], idle["spinez"]["range"])
        check(f"[{name}] clips on: not frozen while idle (max head-x/spine-z range over 4 s > 0.005 rad)",
              frozen_idle > 0.005, f"{frozen_idle:.4f}")
        biggest = page.evaluate("window.__maxTexture")
        check(f"[{name}] largest uploaded texture at most 1024 px", 0 < biggest <= 1024, f"{biggest} px")
        wait_ready(); audio_idle()
        page.evaluate(SAMPLE_SPEECH)
        page.fill("#message-input", "すしがすきです。にほんのたべものはおいしいですね。"); page.keyboard.press("Enter")
        wait_speaking()
        st_talk = page.evaluate("window.__avatar.motionState()")
        check(f"[{name}] base is 'explain' while the voice plays", st_talk["base"] == "explain", str(st_talk))
        try:
            page.wait_for_function("['clap','fist-pump','cheeks','happy','excited'].includes(window.__avatar.motionState().reaction)", timeout=5000)
            react_ok = True
        except PlaywrightTimeout:
            react_ok = False
        check(f"[{name}] the faked mood 'happy' plays a happy reaction clip", react_ok,
              str(page.evaluate("window.__avatar.motionState()")))
        talk = page.evaluate(POSE_SAMPLE, 4000)
        frozen_talk = max(talk["headx"]["range"], talk["spinez"]["range"])
        check(f"[{name}] clips on: not frozen while speaking (max head-x/spine-z range over 4 s > 0.005 rad)",
              frozen_talk > 0.005, f"{frozen_talk:.4f}")
        res = page.evaluate("window.__sample")
        if res is None:
            check(f"[{name}] reply spoken", False, "no audio within 60 s")
            continue
        has_mouth = bool(exprs & {"aa", "ih", "ou", "ee", "oh"})
        check(f"[{name}] the mouth opens while the tutor speaks (sum > 0.2)", res["maxMouth"] > 0.2 or not has_mouth,
              f"max {res['maxMouth']:.2f}")
        check(f"[{name}] mouth closed within 300 ms of the audio ending (< 0.05)", res["after"] < 0.05, f"{res['after']:.3f}")
        if "happy" in exprs:
            check(f"[{name}] mood 'happy' (answered before the speech) shows while the tutor speaks (> 0.3)",
                  res["maxHappy"] > 0.3, f"max {res['maxHappy']:.2f}")
        else:
            check(f"[{name}] no happy expression on this model: nothing written for it", "happy" not in res["keys"])
        extra = set(res["keys"]) - exprs
        check(f"[{name}] only expressions the model has get weights", not extra, f"extra: {sorted(extra)}" if extra else
              f"{len(res['keys'])} written of {len(exprs)}")
    page.unroute("**/api/mood")
    page.evaluate("u => window.__avatar.load(u)", "/avatars/default.vrm")

    # ---------- Recorded clips: reactions, opening wave, fallback (Plan 6 Task 1) ----------
    try:
        page.wait_for_function("window.__avatar.motionState().clips === true && window.__avatar.motionState().loaded", timeout=30000)
        clips_default = True
    except PlaywrightTimeout:
        clips_default = False
    check("the default avatar's clips load and turn on", clips_default,
          str(page.evaluate("window.__avatar.motionState()")))

    # The opening line (no learner message yet) waves once its speech starts, and the
    # wave wins over the mood's reaction: a faked 'happy' mood for that reply must not
    # replace it (the face still takes the mood).
    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "happy"}))
    end_to_setup()
    plays0 = page.evaluate("window.__plays")
    page.click("#start-btn")
    page.wait_for_function(f"window.__plays > {plays0}", timeout=60000)  # the opening line is spoken
    try:
        page.wait_for_function("['wave', 'wave-small'].includes(window.__avatar.motionState().reaction)", timeout=15000)
        wave_ok = True
    except PlaywrightTimeout:
        wave_ok = False
    check("opening line → reaction 'wave' or 'wave-small' once the speech starts", wave_ok,
          str(page.evaluate("window.__avatar.motionState()")))
    try:
        page.wait_for_function("window.__avatar.mood() === 'happy'", timeout=30000)
        mood_arrived = True
    except PlaywrightTimeout:
        mood_arrived = False
    # The wave wins over the mood reaction: sample the reaction for 2 s after the
    # mood answer; it must never become a happy clip (the wave either still plays
    # or already finished on its own — the Mixamo wave is shorter than the CC0 one).
    happy_replaced = page.evaluate("""async () => {
      const happy = ['clap','fist-pump','cheeks','happy','excited'];
      const t0 = performance.now();
      while (performance.now() - t0 < 2000) {
        const r = window.__avatar.motionState().reaction;
        if (r && happy.includes(r)) return r;
        await new Promise(r2 => setTimeout(r2, 100));
      }
      return null;
    }""")
    check("opening line: a faked mood 'happy' does not replace the wave (no happy clip in the 2 s after the mood answer)",
          mood_arrived and happy_replaced is None, f"mood arrived {mood_arrived}, happy clip seen: {happy_replaced}")
    wait_ready(); audio_idle(); page.wait_for_timeout(1500)

    # A faked mood 'surprised' plays the surprise clip within 2 s of the reply showing.
    page.unroute("**/api/mood")
    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "surprised"}))
    wait_ready(); audio_idle()
    n = page.locator(".message.tutor").count()
    page.fill("#message-input", "ほんとうですか。"); page.keyboard.press("Enter")
    page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n}", timeout=90000)
    t0 = time.time()
    try:
        page.wait_for_function("window.__avatar.motionState().reaction === 'surprise'", timeout=2000)
        sur_ok = True
    except PlaywrightTimeout:
        sur_ok = False
    check("mood 'surprised' → reaction 'surprise' within 2 s", sur_ok,
          f"{time.time() - t0:.1f} s, {page.evaluate('window.__avatar.motionState()')}")

    # While the reaction plays, the base clip is faded out (not blended 50/50).
    page.wait_for_timeout(600)  # ~0.6 s into the reaction, after the 0.4 s fade
    bw = page.evaluate("window.__avatar.motionState().baseWeight")
    check("~0.6 s into a reaction the base clip is faded out (baseWeight < 0.1)",
          bw is not None and bw < 0.1, f"baseWeight {bw}")

    # Holding Talk during a reaction ends it within 1 s (Review Focus 1), and the base returns.
    # The base weight also dips for 0.5 s whenever one idle clip blends into the next,
    # so one sample at exactly 1 s can hit that: wait for it to be back within the 1 s.
    def base_back_within_1s():
        try:
            page.wait_for_function("window.__avatar.motionState().baseWeight > 0.9", timeout=1000)
            return 1.0
        except PlaywrightTimeout:
            return page.evaluate("window.__avatar.motionState().baseWeight")

    page.evaluate("window.__clip = null")
    page.hover("#talk-btn"); page.mouse.down()
    try:
        page.wait_for_function("window.__avatar.motionState().reaction === null", timeout=1000)
        end_react_ok = True
    except PlaywrightTimeout:
        end_react_ok = False
    page.mouse.up()
    check("Hold to talk during a reaction → the reaction ends within 1 s", end_react_ok,
          str(page.evaluate("window.__avatar.motionState()")))
    bw3 = base_back_within_1s()  # 1 s after the reaction was cut
    check("within 1 s after Hold to talk cut the reaction the base is back (baseWeight > 0.9)",
          end_react_ok and bw3 is not None and bw3 > 0.9, f"baseWeight {bw3}")
    page.wait_for_timeout(2500); wait_ready(); audio_idle()

    # A reaction that plays to its end also brings the base back.
    n = page.locator(".message.tutor").count()
    page.fill("#message-input", "ほんとうですか。"); page.keyboard.press("Enter")
    page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n}", timeout=90000)
    try:
        page.wait_for_function("window.__avatar.motionState().reaction === 'surprise'", timeout=2000)
        sur2 = True
    except PlaywrightTimeout:
        sur2 = False
    try:
        page.wait_for_function("window.__avatar.motionState().reaction === null", timeout=20000)
        react_ended = True
    except PlaywrightTimeout:
        react_ended = False
    bw2 = base_back_within_1s()  # 1 s after the reaction ended by itself
    check("within 1 s after the reaction played to its end the base is back (baseWeight > 0.9)",
          sur2 and react_ended and bw2 is not None and bw2 > 0.9,
          f"reaction started {sur2}, ended {react_ended}, baseWeight {bw2}")
    wait_ready(); audio_idle()

    # A faked mood 'angry': with the Mixamo folder it plays an angry clip (new);
    # without it, no reaction clip (the CC0 pack has none; the pose stays code-made).
    page.unroute("**/api/mood")
    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "angry"}))
    wait_ready(); audio_idle()
    n = page.locator(".message.tutor").count()
    page.fill("#message-input", "ちがいます。"); page.keyboard.press("Enter")
    page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n}", timeout=90000)
    page.wait_for_timeout(2500)
    st_angry = page.evaluate("window.__avatar.motionState()")
    if MIXAMO_AVAILABLE:
        check("mood 'angry' → plays an angry Mixamo clip (new)",
              st_angry["reaction"] in ("angry", "pout"), str(st_angry))
    else:
        check("mood 'angry' → no reaction clip (no Mixamo folder; code-made pose)",
              st_angry["reaction"] is None, str(st_angry))
    page.unroute("**/api/mood")
    wait_ready(); audio_idle(); page.wait_for_timeout(1000)

    # Screenshots mid-clip, per test avatar (numbers can't judge hands through a face).
    # Clip names differ between the Mixamo set and the CC0 fallback, so pick from
    # what actually loaded (motionState().mixamo / .cc0) rather than hardcoding.
    # Targets: a surprised clip, a happy clip, heart, a bow clip, and one explain —
    # 5 shots per avatar, every role screenshotted even when its clip did not load.
    results_dir = ROOT / "experiments" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    slug = lambda name: re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:24]
    # Drop this run's avatars' older shots first, so the count below is exact.
    for name, _ in AVATARS:
        for old in results_dir.glob(f"gestures-{slug(name)}-*.png"):
            old.unlink()
    # /api/chat is faked (quick replies); /api/speak stays real so the X-Mouth header
    # makes the avatar speak (base 'explain') for the explain screenshot.
    page.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "そうですね。", "segments": [{"text": "そうですね。", "reading": None}]}}))
    for n, (name, path) in enumerate(AVATARS):
        page.evaluate("u => window.__avatar.load(u)", f"/test-avatars/{n}.vrm")
        try:
            page.wait_for_function("window.__avatar.motionState().clips === true && window.__avatar.motionState().loaded", timeout=30000)
        except PlaywrightTimeout:
            pass  # the screenshots check below reports the missing files
        st = page.evaluate("window.__avatar.motionState()")
        loaded = set(st.get("mixamo", [])) | set(st.get("cc0", []))
        for role, candidates in (
            ("surprise", ["surprise"]),
            ("happy", ["happy", "cheeks", "clap", "fist-pump", "excited"]),
            ("heart", ["heart"]),
            ("bow", ["bow-formal", "bow-informal", "thankful", "bow"]),
        ):
            # The loaded clip of this role, else the first candidate (a no-op react).
            clip = next((c for c in candidates if c in loaded), candidates[0])
            page.evaluate("c => window.__avatar.react(c)", clip)
            page.wait_for_timeout(800)  # mid-clip, after the 0.4 s fade-in
            page.locator("#avatar-canvas").screenshot(path=str(results_dir / f"gestures-{slug(name)}-{role}.png"))
        wait_ready(); audio_idle()
        page.fill("#message-input", "せつめいします。"); page.keyboard.press("Enter")
        try:
            page.wait_for_function("window.__avatar.motionState().base === 'explain'", timeout=15000)
        except PlaywrightTimeout:
            pass
        page.wait_for_timeout(800)
        page.locator("#avatar-canvas").screenshot(path=str(results_dir / f"gestures-{slug(name)}-explain.png"))
        wait_ready(); audio_idle()
    page.unroute("**/api/chat"); page.unroute("**/api/speak")
    page.evaluate("u => window.__avatar.load(u)", "/avatars/default.vrm")
    # Only this run's avatars, and only this run's shots (cleared above).
    shots = [p for name, _ in AVATARS for p in sorted(results_dir.glob(f"gestures-{slug(name)}-*.png"))]
    check(f"gesture screenshots saved ({len(AVATARS)} avatars x 5 clips) to experiments/results/",
          len(shots) == 5 * len(AVATARS) and all(p.stat().st_size > 20000 for p in shots),
          ", ".join(p.name for p in shots))

    # Every /motions/* and /mixamo/* route 404s: clips stay off and the code-made
    # motion runs unchanged. The two code-made motion checks (idle moves, head moves
    # more while speaking) run here on the same avatars, with their original
    # thresholds (Plan 6 Task 1, per review).
    mc = browser.new_context(); mp = mc.new_page(); merrs = []
    mp.on("pageerror", lambda e: merrs.append(str(e)))
    mp.add_init_script(INIT)
    serve_avatars(mp)
    mp.route("**/motions/*", lambda r: r.fulfill(status=404, body="not found"))
    mp.route("**/mixamo/", lambda r: r.fulfill(status=404, body="not found"))  # the clip index
    mp.route("**/mixamo/*", lambda r: r.fulfill(status=404, body="not found"))
    # /api/chat is faked (quick replies); /api/speak stays real, so the X-Mouth header
    # drives the mouth and the code-made speaking pose works as in normal use.
    mp.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "そうですね。", "segments": [{"text": "そうですね。", "reading": None}]}}))
    mp.goto(URL); mp.select_option("#level", "N5"); mp.click("#start-btn")
    mp.wait_for_function("window.__plays >= 1", timeout=60000)
    mp.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
    mp.wait_for_timeout(4000)  # the clip load attempts have failed by now
    st404 = mp.evaluate("window.__avatar.motionState()")
    check("all /motions/* and /mixamo/* 404 → clips off, no page errors", st404["clips"] is False and st404["base"] is None and not merrs,
          f"state {st404}, errors {merrs[:2]}")
    for n, (name, path) in enumerate(AVATARS):
        mp.evaluate("u => window.__avatar.load(u)", f"/test-avatars/{n}.vrm")
        mp.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
        mp.wait_for_timeout(4000)  # the clip load attempts for this model have failed
        stn = mp.evaluate("window.__avatar.motionState()")
        mp.wait_for_function("!window.__lastAudio || window.__lastAudio.paused || window.__lastAudio.ended", timeout=60000)
        mp.wait_for_timeout(500)
        idle404 = mp.evaluate(POSE_SAMPLE, 4000)
        check(f"[{name}] body moves while idle (head and spine, range > 0.02 rad over 4 s) [clips off]",
              stn["clips"] is False
              and idle404["headx"]["range"] + idle404["heady"]["range"] > 0.02 and idle404["spinez"]["range"] > 0.02,
              f"clips {stn['clips']}, head {idle404['headx']['range']:.3f}/{idle404['heady']['range']:.3f}, spine {idle404['spinez']['range']:.3f}")
        mp.wait_for_function("!document.getElementById('talk-btn').disabled", timeout=90000)
        mp.fill("#message-input", "すしがすきです。"); mp.keyboard.press("Enter")
        mp.wait_for_function("window.__lastAudio && !window.__lastAudio.paused && window.__lastAudio.currentTime > 0.3", timeout=60000)
        talk404 = mp.evaluate(POSE_SAMPLE, 1500)
        check(f"[{name}] the avatar's head moves more while speaking (nods) [clips off]",
              talk404["headx"]["moves"] > 1.5 * idle404["headx"]["moves"],
              f"speaking {talk404['headx']['moves']:.4f} vs idle {idle404['headx']['moves']:.4f} rad/frame")
        mp.wait_for_function("!window.__lastAudio || window.__lastAudio.paused || window.__lastAudio.ended", timeout=60000)
    check("all /motions/* and /mixamo/* 404 → no page errors on any avatar", not merrs, "; ".join(merrs[:2]))
    mc.close()

    # Holding Talk: the avatar leans in and tilts their head (listening).
    # The playing idle clip sways the spine too, so a single short window can
    # miss the lean (an idle-clip rotation mid-window); take the median delta
    # over three holds. Same signal, same +0.03 bar as the single window had.
    wait_ready(); audio_idle(); page.wait_for_timeout(1500)
    lean_deltas = []
    for _ in range(3):
        before = page.evaluate(POSE_SAMPLE, 1500)
        page.evaluate("window.__clip = null"); page.hover("#talk-btn"); page.mouse.down(); page.wait_for_timeout(600)
        held = page.evaluate(POSE_SAMPLE, 1000); page.mouse.up(); page.wait_for_timeout(2500)
        lean_deltas.append(held["spinex"]["mean"] - before["spinex"]["mean"])
        wait_ready(); audio_idle(); page.wait_for_timeout(500)
    lean = statistics.median(lean_deltas)
    check("holding Talk: the avatar leans in (spine forward)", lean > 0.03,
          f"spine x deltas {[round(d, 3) for d in lean_deltas]}, median {lean:.3f}")

    # She eases into and out of listening: no jump in a single frame (it was 0.14 rad).
    # The second press comes 0.2 s into a gesture, while that is still fading in.
    head_steps = {}
    for label, before_press in (("idle", ""), ("early in a gesture", "wave")):
        wait_ready(); audio_idle(); page.wait_for_timeout(1500)
        page.evaluate("window.__clip = null"); page.hover("#talk-btn")
        if before_press:
            page.evaluate("() => { window.__avatar.reactWave(); }"); page.wait_for_timeout(200)
        page.evaluate(HEAD_STEP_START); page.mouse.down(); page.wait_for_timeout(1000)
        page.mouse.up(); page.wait_for_timeout(1000)
        head_steps[label] = page.evaluate("window.__headStep.stop()")
        page.wait_for_timeout(1500)
    check("holding and releasing Talk: the head never jumps (largest step per frame < 0.06 rad)",
          all(0 < v < 0.06 for v in head_steps.values()), str({k: round(v, 3) for k, v in head_steps.items()}))

    # Talking over the tutor closes the mouth within 300 ms (Review Focus 1)
    wait_ready(); audio_idle(); page.fill("#message-input", "きょうはなにをしますか。"); page.keyboard.press("Enter")
    wait_speaking()
    page.evaluate("window.__clip = null"); page.hover("#talk-btn"); page.mouse.down(); page.wait_for_timeout(300)
    m = page.evaluate(MOUTH_NOW); page.mouse.up()
    check("talking over the tutor closes the mouth within 300 ms", m < 0.05, f"mouth {m:.3f}")
    page.wait_for_timeout(2500)

    # A mood answer for an old turn is dropped once a new turn started (Review Focus 2):
    # the first /api/mood answer (happy) is held 4 s in the page; later ones are neutral at once.
    page.evaluate("""() => { window.__origFetch = window.fetch; let n = 0; window.fetch = async (u, o) => {
        if (!String(u).includes('/api/mood')) return window.__origFetch(u, o);
        n += 1; const mood = n === 1 ? 'happy' : 'neutral';
        if (n === 1) await new Promise(r => setTimeout(r, 4000));
        return new Response(JSON.stringify({ mood }), { status: 200, headers: { 'Content-Type': 'application/json' } }); }; }""")
    wait_ready(); audio_idle()
    page.fill("#message-input", "ねこがすきです。"); page.keyboard.press("Enter"); wait_ready()
    page.fill("#message-input", "いぬもすきです。"); page.keyboard.press("Enter"); wait_ready()
    happy = page.evaluate("""async () => { let m = 0; const t0 = performance.now();
        while (performance.now() - t0 < 6000) { m = Math.max(m, (window.__avatar.weights() || {}).happy || 0);
          await new Promise(r => setTimeout(r, 30)); } return m; }""")
    check("late mood for an old turn is dropped after a new turn starts", happy < 0.05, f"max happy {happy:.2f}")
    page.evaluate("() => { window.fetch = window.__origFetch; }")

    # /api/mood broken (503, then garbage): the speech timing is unchanged and no error is shown
    for label, fulfil in (("503", {"status": 503, "json": {"detail": "TEST MOOD ERROR"}}),
                          ("garbage", {"status": 200, "body": "not json", "content_type": "application/json"})):
        page.route("**/api/mood", fulfil_with(fulfil))
        wait_ready(); audio_idle()
        errors0 = page.locator(".message.error").count(); before_console = len(console)
        hold(secs(CLIPS[4]) + 0.4, b64(CLIPS[4]))
        t0 = time.time()
        while time.time() - t0 < 90 and not any("voice turn" in c for c in console[before_console:]):
            page.wait_for_timeout(100)
        line = next((c for c in console[before_console:] if "voice turn" in c), None)
        ms = int(re.findall(r"(\d+)\s*ms", line)[0]) if line else None
        page.wait_for_timeout(1500)
        check(f"/api/mood {label} → speech on time, no error shown",
              # Relative to this run's normal turns, so it holds on any machine (decision 0004).
              ms is not None and ms < (max(good) if good else 3000) + 1000 and page.locator(".message.error").count() == errors0,
              f"release → audio {ms} ms")
        page.unroute("**/api/mood")

    # End while the tutor speaks closes the mouth within 300 ms (Review Focus 1)
    wait_ready(); audio_idle(); page.fill("#message-input", "ありがとうございます。"); page.keyboard.press("Enter")
    wait_speaking(); page.evaluate("window.__avatar.react('clap')")
    page.click("#end-btn"); page.wait_for_timeout(300)
    m = page.evaluate(MOUTH_NOW)
    check("End while the tutor speaks closes the mouth within 300 ms", m < 0.05, f"mouth {m:.3f}")
    st_end = page.evaluate("window.__avatar.motionState()")
    check("End mid-reaction ends the reaction (the next chat starts clean)",
          st_end is not None and st_end["reaction"] is None, str(st_end))
    if page.is_visible("#review-view"):
        leave_review()
    page.click("#start-btn")

    def side_page(init_extra="", storage=None, route_404=False):
        """A fresh context for one avatar failure case; returns (context, page, page_errors)."""
        c = browser.new_context()
        pg = c.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script(INIT + init_extra)
        if storage:
            pg.add_init_script(f"localStorage.setItem('tutor.avatar', '{storage}')")
        if route_404:
            pg.route("**/avatars/default.vrm", lambda r: r.fulfill(status=404, body="not found"))
        pg.goto(URL); pg.select_option("#level", "N5"); pg.click("#start-btn")
        pg.wait_for_function("window.__plays >= 1", timeout=60000)  # the chat works: opening line spoken
        return c, pg, errs

    AVATAR_MSG = "The avatar couldn't be shown. The conversation works as usual."
    # The avatar file returns 404: the status shows and the chat works
    c, pg, errs = side_page(route_404=True)
    pg.wait_for_function("document.getElementById('avatar-status').textContent.length > 0", timeout=30000)
    check("avatar file 404 → status message, the chat works",
          pg.locator("#avatar-status").inner_text() == AVATAR_MSG and pg.locator("#avatar-canvas").count() == 0
          and not errs, "; ".join(errs[:2]))
    c.close()
    # WebGL disabled: the status shows and the chat works
    c, pg, errs = side_page(init_extra="window.__noWebGL = true;")
    pg.wait_for_function("document.getElementById('avatar-status').textContent.length > 0", timeout=30000)
    check("WebGL disabled → status message, the chat works",
          pg.locator("#avatar-status").inner_text() == AVATAR_MSG and not errs, "; ".join(errs[:2]))
    c.close()
    # Avatar off: no WebGL context is created and nothing is loaded
    c, pg, errs = side_page(storage="off")
    pg.wait_for_timeout(2000)
    loaded = pg.evaluate("performance.getEntriesByType('resource').some(e => e.name.includes('.vrm') || e.name.includes('three'))")
    check("avatar off → no WebGL context, no model or three.js loaded, the chat works",
          pg.evaluate("window.__glContexts") == 0 and not loaded and pg.input_value("#avatar-toggle") == "off" and not errs,
          f"contexts {pg.evaluate('window.__glContexts')}, loaded {loaded}")
    c.close()

    # quick tap does nothing
    wait_ready(); n_req = sum("/api/transcribe" in u for u in requests); before = learner_count()
    hold(0.1, b64(CLIPS[0])); page.wait_for_timeout(1500)
    check("quick tap does nothing", learner_count() == before and sum("/api/transcribe" in u for u in requests) == n_req)

    # tap, then press again at once (PR #17 review): the mic must end up off
    wait_ready()
    page.evaluate("c => { window.__clip = c; }", b64(CLIPS[0]))
    page.hover("#talk-btn"); page.mouse.down(); page.wait_for_timeout(80); page.mouse.up()
    page.mouse.down(); page.wait_for_timeout(600); page.mouse.up(); page.wait_for_timeout(2500)
    check("tap then press again: no mic left on", page.evaluate("window.__liveMics") == 0, f"live mics: {page.evaluate('window.__liveMics')}")

    # silence -> "I didn't catch that"
    wait_ready(); hold(1.2, None); page.wait_for_timeout(3000)
    check("silence → 'I didn't catch that'", "I didn't catch that" in page.locator("#messages").inner_text())

    # typed turn: no label; space types in the text box and does not record
    wait_ready()
    page.click("#message-input"); page.keyboard.type("すし"); page.keyboard.press("Space"); page.keyboard.type("です")
    val = page.input_value("#message-input"); rec = page.evaluate("document.getElementById('talk-btn').classList.contains('recording')")
    check("space in the text box types a space, no recording", val == "すし です" and not rec, repr(val))
    before = learner_count(); page.keyboard.press("Enter")
    page.wait_for_function(f"document.querySelectorAll('.message.learner').length > {before}")
    check("typed turn has no 'heard by the tutor' line", "heard by the tutor" not in page.locator(".message.learner").last.text_content())
    wait_ready()

    # End while speaking stops audio; nothing old is spoken after a new Start
    page.wait_for_function("window.__lastAudio && !window.__lastAudio.paused", timeout=60000)
    page.click("#end-btn"); page.wait_for_timeout(200)
    check("End while speaking stops the audio", page.evaluate("window.__lastAudio.paused"))
    if page.is_visible("#review-view"):
        leave_review()  # End with Japanese lines opened the review; leave it for setup
    page.click("#start-btn"); plays0 = page.evaluate("window.__plays")
    page.wait_for_function(f"window.__plays > {plays0}", timeout=60000); page.wait_for_timeout(3000)
    check("after a new Start only the new opening line is spoken", page.evaluate("window.__plays") == plays0 + 1,
          f"plays after Start: {page.evaluate('window.__plays') - plays0}")

    # End during transcription: nothing from the old conversation appears
    wait_ready(); hold(secs(CLIPS[3]) + 0.4, b64(CLIPS[3])); page.click("#end-btn"); page.wait_for_timeout(4000)
    if page.is_visible("#review-view"):
        leave_review()  # End opened a review (only if a Japanese line got through)
    page.click("#start-btn"); page.wait_for_timeout(8000)
    txt = page.locator("#messages").text_content()
    check("End during transcription: nothing old appears", "heard by the tutor" not in txt, txt[:80].replace("\n", " / "))

    # Speed survives a reload
    page.click("#end-btn"); page.select_option("#speed", "slow"); page.reload()
    check("Slow speed survives a reload", page.input_value("#speed") == "slow")

    # ---------- Mixamo body clips and living face (spec 2026-12-24) ----------
    # Checks that need the real Mixamo FBX files report SKIP (via skip()), not
    # fail, when the folder is missing on the server (MIXAMO_AVAILABLE is False).
    # (We are on the setup screen here: the speed check above ended with a reload.)
    page.select_option("#speed", "normal")
    console_mark = len(console_errors)  # this section must add no console errors

    # --- Face checks (run with or without Mixamo; they test mouth.js logic) ---
    # Rest face: a gentle smile (relaxed > 0), not a blank stare.
    # The stand-in cloud answers /api/mood "happy" in ~0.5 s, which races the
    # rest sample below (the face is still easing to happy when sampled; this
    # check is unchanged from master and flaked the same way before). Pin the
    # mood to neutral for the opening line so the sample measures the rest
    # face itself; the assertion is unchanged.
    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "neutral"}))
    page.click("#start-btn")
    page.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
    page.wait_for_function("!window.__lastAudio || window.__lastAudio.paused || window.__lastAudio.ended", timeout=60000)
    page.wait_for_timeout(2000)  # let the rest face ease in
    rest_weights = page.evaluate("window.__avatar.weights()")
    page.unroute("**/api/mood")
    relaxed_key = next((k for k in rest_weights if k.lower() == "relaxed"), None)
    rest_relaxed = rest_weights.get(relaxed_key, 0) if relaxed_key else 0
    check("rest face is not blank: relaxed > 0.2 at rest (gentle smile)",
          rest_relaxed > 0.2, f"relaxed={rest_relaxed:.2f} (key {relaxed_key!r}), weights {rest_weights}")

    # Surprised shows on the default avatar (the case bug: 'Surprised' vs 'surprised').
    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "surprised"}))
    page.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "ええっ。", "segments": [{"text": "ええっ。", "reading": None}]}}))
    page.route("**/api/speak", lambda r: r.fulfill(body=CLIPS[0], content_type="audio/wav"))
    wait_ready()
    n = page.locator(".message.tutor").count()
    page.fill("#message-input", "ほんとうですか。"); page.keyboard.press("Enter")
    page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n}", timeout=30000)
    try:
        page.wait_for_function(
            "() => { const w = window.__avatar.weights() || {}; "
            "return Object.entries(w).some(([k, v]) => k.toLowerCase() === 'surprised' && v > 0.3); }",
            timeout=10000)
        surprised_face_ok = True
    except PlaywrightTimeout:
        surprised_face_ok = False
    check("mood 'surprised' shows on the face (case-insensitive match, the 'Surprised' bug fixed)",
          surprised_face_ok, str(page.evaluate("window.__avatar.weights()")))
    page.unroute("**/api/mood"); page.unroute("**/api/chat"); page.unroute("**/api/speak")
    wait_ready(); audio_idle()

    # --- Mixamo clip checks (SKIP when the folder is missing) ---
    if MIXAMO_AVAILABLE:
        # The setup stage loads only the idle clips, not all of them (the chat
        # loads the rest later), so entering the chat is not a second full load.
        real_clips = set(httpx.get(URL.rstrip("/") + "/mixamo/", timeout=5).json().get("clips", []))
        idle_names = {"idle-weight", "idle-stand", "idle-short", "idle-female"}
        expected_idle = real_clips & idle_names
        sc2 = browser.new_context(); sp2 = sc2.new_page(); sreqs = []; serrs2 = []
        sp2.on("request", lambda r: sreqs.append(r.url))
        sp2.on("pageerror", lambda e: serrs2.append(str(e)))
        sp2.add_init_script(INIT)
        sp2.goto(URL)
        sp2.wait_for_selector("#stage-avatar-canvas", timeout=60000)
        fbx_reqs = lambda: [u for u in sreqs if "/mixamo/" in u and u.split("?")[0].endswith(".fbx")]
        t0 = time.time()
        while len(fbx_reqs()) < len(expected_idle) and time.time() - t0 < 90:
            sp2.wait_for_timeout(250)
        sp2.wait_for_timeout(2000)  # let the last parse finish
        requested = {u.rsplit("/", 1)[1][: -len(".fbx")] for u in fbx_reqs()}
        check("the setup stage loads only the idle Mixamo clips (not all of them)",
              requested == expected_idle and requested <= idle_names and not serrs2,
              f"requested {sorted(requested)}, expected {sorted(expected_idle)}, errors {serrs2[:2]}")
        sc2.close()

        # Mixamo clips load and play on the default avatar.
        end_to_setup()
        page.click("#start-btn")
        page.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
        try:
            page.wait_for_function("window.__avatar.motionState().clips === true && window.__avatar.motionState().loaded", timeout=60000)
            st_mx = page.evaluate("window.__avatar.motionState()")
            mx_loaded = st_mx.get("mixamo", [])
            check("Mixamo clips load and turn on (motionState().mixamo non-empty)",
                  len(mx_loaded) > 0 and st_mx["clips"] is True,
                  f"mixamo={mx_loaded}, cc0={st_mx.get('cc0', [])}, longestBlock={st_mx.get('longestBlockMs', 0):.1f}ms")
            print(f"INFO longest main-thread block while loading clips: {st_mx.get('longestBlockMs', 0):.1f} ms", flush=True)
        except PlaywrightTimeout:
            check("Mixamo clips load and turn on (motionState().mixamo non-empty)", False,
                  str(page.evaluate("window.__avatar.motionState()")))

        # The Mixamo clap is 1.2 s long and plays 3 times (LoopOnce would ignore the count).
        # Wait for the opening line first: its wave would cut the clap short.
        wait_ready(); audio_idle(); page.wait_for_timeout(1500)
        clap_ms, after_clap = page.evaluate("""async () => {
          window.__avatar.react('clap');
          const t0 = performance.now();
          while (window.__avatar.motionState().reaction === 'clap' && performance.now() - t0 < 6000)
            await new Promise(r => setTimeout(r, 30));
          return [performance.now() - t0, window.__avatar.motionState().reaction];
        }""")
        check("the Mixamo clap repeats (lasts 3 to 4.5 s)", 3000 < clap_ms < 4500 and after_clap is None, f"{clap_ms:.0f} ms, then {after_clap}")

        # A normal visit: Start at once, nothing waits for the clips. The first words
        # come 1.5 s later (faked, faster than the real model), and she already waves.
        wc = browser.new_context(); wp = wc.new_page()
        wp.add_init_script(INIT)
        wp.route("**/api/mood", lambda r: r.fulfill(json={"mood": "neutral"}))
        wp.route("**/api/speak", lambda r: r.fulfill(body=CLIPS[0], content_type="audio/wav"))
        wp.route("**/api/chat", lambda r: (time.sleep(1.5), r.fulfill(json={"reply": {"text": "こんにちは。", "segments": [{"text": "こんにちは。", "reading": None}]}})))
        wp.goto(URL); wp.click("#start-btn")
        try:
            wp.wait_for_function("/^wave/.test(window.__avatar?.motionState()?.reaction || '')", timeout=10000)
            waved = True
        except PlaywrightTimeout:
            waved = False
        check("a normal visit → she waves at the opening line, without waiting for all clips", waved,
              str(wp.evaluate("window.__avatar.motionState()")))
        wc.close()

        # Her voice can also win the race against her clips (a slow start). One clip is
        # held back until she speaks: the wave then comes late instead of never, but
        # not after the learner has already pressed Talk or sent a message.
        for label, learner in (("she still waves", None), ("no late wave once Talk is pressed", "talk"),
                               ("no late wave once a message is typed", "type")):
            lc = browser.new_context(); lp = lc.new_page(); held, asked = [], []
            lp.add_init_script(INIT)
            lp.route("**/api/mood", lambda r: r.fulfill(json={"mood": "neutral"}))
            lp.route("**/api/role", lambda r: r.fulfill(json={"role": None}))
            lp.route("**/api/transcribe", lambda r: r.fulfill(json={"text": ""}))
            lp.route("**/api/speak", lambda r: r.fulfill(body=silent_wav(8), content_type="audio/wav"))
            lp.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "こんにちは。", "segments": [{"text": "こんにちは。", "reading": None}]}}))
            lp.route("**/mixamo/talk-general.fbx", lambda r, _req, held=held: held.append(r))
            lp.goto(URL); lp.click("#start-btn")
            lp.wait_for_selector("#avatar-panel.speaking", timeout=15000)
            lp.wait_for_function("window.__avatar.ready()", timeout=30000)
            deadline = time.time() + 10
            while not held and time.time() < deadline:
                lp.wait_for_timeout(50)
            early = lp.evaluate("window.__avatar.motionState()")
            if learner == "talk":
                lp.hover("#talk-btn"); lp.mouse.down(); lp.wait_for_timeout(400); lp.mouse.up()
            elif learner == "type":  # its reply never comes: the wave must stay away while she thinks
                lp.unroute("**/api/chat"); lp.route("**/api/chat", lambda r, _req, asked=asked: asked.append(r))
                lp.fill("#message-input", "はい。"); lp.keyboard.press("Enter")
            for r in held:
                r.continue_()
            lp.wait_for_function("window.__avatar.motionState().clips", timeout=15000)
            try:
                lp.wait_for_function("/^wave/.test(window.__avatar.motionState().reaction || '')", timeout=2000)
                waved = True
            except PlaywrightTimeout:
                waved = False
            check(f"the voice comes before the clips → {label}",
                  bool(held) and early["clips"] is False and waved is (learner is None),
                  f"held {len(held)}, clips before {early['clips']}, waved {waved}")
            for r in asked:
                r.abort()
            lc.close()

        # Angry and sad play a Mixamo clip.
        for mood_name, expected in (("angry", ("angry", "pout")), ("sad", ("sad",))):
            def make_mood_handler(m):
                return lambda r: r.fulfill(json={"mood": m})
            page.route("**/api/mood", make_mood_handler(mood_name))
            page.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "そうですね。", "segments": [{"text": "そうですね。", "reading": None}]}}))
            page.route("**/api/speak", lambda r: r.fulfill(body=CLIPS[0], content_type="audio/wav"))
            wait_ready(); audio_idle()
            n = page.locator(".message.tutor").count()
            page.fill("#message-input", "テストです。"); page.keyboard.press("Enter")
            page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n}", timeout=30000)
            try:
                page.wait_for_function(
                    f"{list(expected)!r}.includes(window.__avatar.motionState().reaction)", timeout=5000)
                mood_clip_ok = True
            except PlaywrightTimeout:
                mood_clip_ok = False
            check(f"mood '{mood_name}' plays a Mixamo clip {list(expected)}", mood_clip_ok,
                  str(page.evaluate("window.__avatar.motionState()")))
            page.unroute("**/api/mood"); page.unroute("**/api/chat"); page.unroute("**/api/speak")
            wait_ready(); audio_idle()

        # One Mixamo clip missing: the server's index does not list it, so the
        # page never requests it (no 404, no console error); the other clips load.
        fc = browser.new_context(); fp2 = fc.new_page(); ferrs2 = []; fcons2 = []; freqs2 = []
        fp2.on("pageerror", lambda e: ferrs2.append(str(e)))
        fp2.on("console", lambda m: m.type == "error" and fcons2.append(m.text))
        fp2.on("request", lambda r: freqs2.append(r.url))
        fp2.add_init_script(INIT)
        without_one = [c for c in real_clips if c != "idle-weight"]
        fp2.route("**/mixamo/", lambda r: r.fulfill(json={"clips": without_one}))
        fp2.goto(URL); fp2.select_option("#level", "N5"); fp2.click("#start-btn")
        fp2.wait_for_function("window.__plays >= 1", timeout=60000)
        fp2.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
        try:
            fp2.wait_for_function("window.__avatar.motionState().clips === true && window.__avatar.motionState().loaded", timeout=60000)
            st_one = fp2.evaluate("window.__avatar.motionState()")
            mx_one = st_one.get("mixamo", [])
            cc0_one = st_one.get("cc0", [])
            # idle-weight is not in the index, so it is never requested; the other
            # Mixamo idles loaded, so the idle role needs no CC0 fallback.
            check("one Mixamo clip missing (not in the index) → never requested, no console errors, clips stay on",
                  "idle-weight" not in mx_one and len(mx_one) > 0 and st_one["clips"] is True
                  and not any(u.split("?")[0].endswith("/mixamo/idle-weight.fbx") for u in freqs2)
                  and not ferrs2 and not fcons2,
                  f"mixamo={mx_one}, cc0={cc0_one}, pageerrors={ferrs2[:2]}, console={fcons2[:2]}")
        except PlaywrightTimeout:
            check("one Mixamo clip missing (not in the index) → never requested, no console errors, clips stay on", False,
                  str(fp2.evaluate("window.__avatar.motionState()")))
        fc.close()

        # A broken FBX: garbage bytes for one clip; it falls back silently.
        bc = browser.new_context(); bp2 = bc.new_page(); berrs2 = []; bcons2 = []
        bp2.on("pageerror", lambda e: berrs2.append(str(e)))
        bp2.on("console", lambda m: m.type == "error" and bcons2.append(m.text))
        bp2.add_init_script(INIT)
        bp2.route("**/mixamo/sad.fbx", lambda r: r.fulfill(status=200, body=b"NOT AN FBX FILE", content_type="application/octet-stream"))
        bp2.goto(URL); bp2.select_option("#level", "N5"); bp2.click("#start-btn")
        bp2.wait_for_function("window.__plays >= 1", timeout=60000)
        bp2.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
        bp2.wait_for_timeout(5000)  # let the clip load attempts settle
        st_broken = bp2.evaluate("window.__avatar.motionState()")
        check("a broken FBX → that clip is skipped, no page or console errors, clips still on",
              "sad" not in st_broken.get("mixamo", []) and st_broken["clips"] is True and not berrs2 and not bcons2,
              f"state={st_broken}, pageerrors={berrs2[:2]}, console={bcons2[:2]}")
        bc.close()

        # The folder missing: the server answers the index with an empty list
        # (200, not 404), so the page requests no /mixamo/*.fbx at all and falls
        # back to the CC0 clips — no console errors.
        nc = browser.new_context(); np2 = nc.new_page(); nerrs2 = []; ncons2 = []; nreqs2 = []
        np2.on("pageerror", lambda e: nerrs2.append(str(e)))
        np2.on("console", lambda m: m.type == "error" and ncons2.append(m.text))
        np2.on("request", lambda r: nreqs2.append(r.url))
        np2.add_init_script(INIT)
        np2.route("**/mixamo/", lambda r: r.fulfill(json={"clips": []}))
        np2.goto(URL); np2.select_option("#level", "N5"); np2.click("#start-btn")
        np2.wait_for_function("window.__plays >= 1", timeout=60000)
        np2.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
        try:
            np2.wait_for_function("window.__avatar.motionState().clips === true && window.__avatar.motionState().loaded", timeout=60000)
            st_none = np2.evaluate("window.__avatar.motionState()")
            fbx_requested = [u for u in nreqs2 if "/mixamo/" in u and u.split("?")[0].endswith(".fbx")]
            check("Mixamo folder missing (empty index) → no clip requested, no console errors, CC0 clips play",
                  len(st_none.get("mixamo", [])) == 0 and len(st_none.get("cc0", [])) > 0
                  and st_none["clips"] is True and not fbx_requested and not nerrs2 and not ncons2,
                  f"mixamo={st_none.get('mixamo', [])}, cc0={st_none.get('cc0', [])}, "
                  f"fbx requested={len(fbx_requested)}, console errors={len(ncons2)} {ncons2[:2]}, pageerrors={nerrs2[:2]}")
        except PlaywrightTimeout:
            check("Mixamo folder missing (empty index) → no clip requested, no console errors, CC0 clips play", False,
                  str(np2.evaluate("window.__avatar.motionState()")))
        nc.close()
    else:
        skip("Mixamo clips load and turn on", "no Mixamo folder on the server (TUTOR_MIXAMO_DIR)")
        skip("mood 'angry' plays a Mixamo clip", "no Mixamo folder on the server")
        skip("mood 'sad' plays a Mixamo clip", "no Mixamo folder on the server")
        skip("the setup stage loads only the idle Mixamo clips", "no Mixamo folder on the server")
        skip("one Mixamo clip missing → per-role fallback", "no Mixamo folder on the server")
        skip("a broken FBX → silent fallback", "no Mixamo folder on the server")
        skip("Mixamo folder missing → CC0 fallback", "no Mixamo folder on the server (this IS the fallback case)")

    check("no console errors during the Mixamo and face checks",
          len(console_errors) == console_mark, "; ".join(console_errors[console_mark:][:3]))

    # Back to the setup screen for the sections below.
    end_to_setup()

    # ---------- The new look (plan 5 task 4) ----------
    EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2190-\u21FF\u2300-\u23FF\uFE0F]")
    check("no emoji in the setup view", not EMOJI.search(page.locator("#setup-view").inner_text()))

    page.select_option("#speed", "normal")
    page.click("#start-btn"); wait_ready()

    # Long chat: 30 typed turns (the reply is faked to keep it quick); the avatar
    # panel must stay fully inside the viewport and only #messages scrolls.
    page.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "そうですね。", "segments": [{"text": "そう", "reading": "そう"}, {"text": "ですね。", "reading": None}]}}))
    page.route("**/api/speak", lambda r: r.fulfill(body=CLIPS[0], content_type="audio/wav"))
    for _ in range(30):
        page.fill("#message-input", "テストです"); page.keyboard.press("Enter"); wait_ready()
    shown = page.evaluate("""() => [...document.querySelectorAll('#messages > *')].filter(e => e.checkVisibility())
        .map(e => e.classList.contains('learner') ? 'learner' : e.classList.contains('tutor') ? 'tutor' : e.className)""")
    check("long chat (30 typed turns): only the learner's last line and the tutor's newest line show",
          shown == ["learner", "tutor"], str(shown))
    page.click("#lines-btn"); page.wait_for_timeout(300)
    geo = page.evaluate("""() => { const ms = document.getElementById('messages'), r = ms.getBoundingClientRect();
        const lines = [...ms.children].filter(e => e.checkVisibility());
        return { n: lines.length, learners: ms.querySelectorAll('.message.learner').length, scrollTop: ms.scrollTop,
                 atEnd: ms.scrollTop + ms.clientHeight >= ms.scrollHeight - 2, top: r.top, bottom: r.bottom,
                 form: document.getElementById('send-form').getBoundingClientRect().top,
                 tools: [...ms.querySelectorAll('.message.tutor')].every(e => e.querySelector('.replay-btn') && e.querySelector('.english-toggle')),
                 open: document.getElementById('lines-btn').getAttribute('aria-expanded') }; }""")
    check("Earlier lines: the whole conversation, scrolled to the end, play and English on each line, above the controls",
          geo["learners"] == 30 and geo["n"] >= 61 and geo["scrollTop"] > 0 and geo["atEnd"] and geo["tools"]
          and geo["top"] >= 0 and geo["bottom"] <= geo["form"] and geo["open"] == "true", str(geo))
    page.keyboard.press("Escape"); page.wait_for_timeout(200)
    check("Escape closes Earlier lines and focus goes back to its button",
          page.evaluate("!document.getElementById('chat-view').classList.contains('lines-open') && document.activeElement.id === 'lines-btn'"))

    # Very long lines on both sides: the card and bubble never cover her face (the
    # head joint is at the bottom of the face), and nothing goes sideways.
    long_ja = "きょうはとてもさむいですから、あたたかいおちゃもおすすめですよ。" * 8
    page.unroute("**/api/chat")
    page.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": long_ja, "segments": [{"text": long_ja, "reading": None}]}}))
    for w, h in ((1840, 966), (1440, 900), (1280, 720), (700, 900), (390, 844), (844, 390)):
        page.set_viewport_size({"width": w, "height": h})
        wait_ready(); page.fill("#message-input", long_ja[:200]); page.keyboard.press("Enter"); wait_ready(); page.wait_for_timeout(500)
        face = page.evaluate("""() => { const head = window.__avatar.headPosition(), c = document.getElementById('avatar-canvas').getBoundingClientRect();
            const lines = [...document.querySelectorAll('#messages > .now')].filter(e => e.checkVisibility()).map(e => e.getBoundingClientRect());
            const top = Math.min(...lines.map(r => r.top));
            const card = document.querySelector('.message.tutor.now').getBoundingClientRect();
            return { top, headX: c.left + (1 + head.x) / 2 * c.width, left: Math.min(...lines.map(r => r.left)), cardTop: card.top, canvasBottom: c.bottom,
                     buttons: document.querySelector('.chat-top').getBoundingClientRect().bottom, cardBottom: card.bottom,
                     form: document.getElementById('send-form').getBoundingClientRect().top,
                     sideways: document.documentElement.scrollWidth - innerWidth }; }""")
        # Wide: the talk is beside her (her shoulders are about 0.16 of the height from her middle).
        # Upright phone: she ends where the table with the card begins.
        beside = face["left"] > face["headX"] + 0.17 * h
        behind = face["cardTop"] >= face["canvasBottom"] - 1
        check(f"chat at {w}x{h}: very long lines never cover her, and fit between the top buttons and the controls",
              (behind if w <= 900 and h > w else beside) and face["top"] >= face["buttons"]
              and face["cardBottom"] <= face["form"] and face["sideways"] <= 0, str(face))
    # A long answer whose voice fails: her line and the error both fit, neither hides the top buttons.
    page.route("**/api/speak", lambda r: r.fulfill(status=503, json={"detail": "VOICEVOX is not running. Start it and try again."}))
    for w, h in ((1280, 720), (390, 844), (844, 390)):
        page.set_viewport_size({"width": w, "height": h})
        wait_ready(); page.fill("#message-input", "はい"); page.keyboard.press("Enter"); wait_ready()
        page.locator(".message.error.now").wait_for(timeout=10000); page.wait_for_timeout(400)
        fit = page.evaluate("""() => { const r = s => document.querySelector(s).getBoundingClientRect(), t = r('.message.tutor.now'), e = r('.message.error.now');
            return { buttons: r('.chat-top').bottom, top: Math.min(t.top, e.top), bottom: Math.max(t.bottom, e.bottom), form: r('#send-form').top,
                     apart: t.bottom <= e.top || e.bottom <= t.top }; }""")
        check(f"chat at {w}x{h}: a long answer and an error both fit",
              fit["top"] >= fit["buttons"] and fit["bottom"] <= fit["form"] and fit["apart"], str(fit))
    page.unroute("**/api/speak")
    page.route("**/api/speak", lambda r: r.fulfill(body=CLIPS[0], content_type="audio/wav"))
    page.set_viewport_size({"width": 1280, "height": 720})
    page.unroute("**/api/chat")
    page.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "そうですね。", "segments": [{"text": "そう", "reading": "そう"}, {"text": "ですね。", "reading": None}]}}))
    wait_ready(); page.fill("#message-input", "テストです"); page.keyboard.press("Enter"); wait_ready()
    page.unroute("**/api/chat"); page.unroute("**/api/speak")

    # Translate swaps the tutor line's text in place (English in the second
    # colour, then back to the Japanese with its <ruby>), no separate line.
    last_tutor = page.locator(".message.tutor").last
    last_tutor.locator(".english-toggle").click()
    try:
        page.wait_for_function(
            "() => { const es = document.querySelectorAll('.message.tutor'); const b = es[es.length-1].querySelector('.body'); return b && b.classList.contains('en'); }",
            timeout=30000)
        en = page.evaluate("""() => { const es = document.querySelectorAll('.message.tutor'); const e = es[es.length-1];
            const b = e.querySelector('.body');
            return { text: b.textContent, html: b.innerHTML, englishLines: e.querySelectorAll('.english').length, tools: e.innerText }; }""")
        check("Translate swaps the line in place to the English (no separate .english line)",
              en["englishLines"] == 0 and "ruby" not in en["html"] and "そう" not in en["text"]
              and len(en["text"].strip()) > 0 and "Japanese" in en["tools"], repr(en["text"][:60]))
    except PlaywrightTimeout:
        check("Translate swaps the line in place to the English (no separate .english line)", False, "never showed English")
    last_tutor.locator(".english-toggle").click()
    try:
        page.wait_for_function(
            "() => { const es = document.querySelectorAll('.message.tutor'); const b = es[es.length-1].querySelector('.body'); return b && !b.classList.contains('en') && !!b.querySelector('ruby'); }",
            timeout=30000)
        ja = page.evaluate("""() => { const es = document.querySelectorAll('.message.tutor'); const e = es[es.length-1];
            const b = e.querySelector('.body');
            return { text: b.textContent, en: b.classList.contains('en'), hasRuby: !!b.querySelector('ruby') }; }""")
        check("Translate again brings the Japanese back with its <ruby>", ja["hasRuby"] and not ja["en"] and "そう" in ja["text"])
        rt = page.evaluate("""() => { const es = document.querySelectorAll('.message.tutor'); const b = es[es.length-1].querySelector('.body');
            const r = b.querySelector('rt'); if (!r) return null; const cs = getComputedStyle(r);
            return { color: cs.color, fg: getComputedStyle(b).color, size: parseFloat(cs.fontSize), opacity: cs.opacity }; }""")
        check("furigana is readable: the main text colour, at least 11 px",
              rt and rt["color"] == rt["fg"] and rt["size"] >= 11 and rt["opacity"] == "1", f"rt {rt}")
        cut = page.evaluate("""() => { const b = document.querySelector('.message.tutor.now .body'), r = b.querySelector('rt'), was = b.dataset.size;
            const out = ['l', 'm', 's'].map(size => { b.dataset.size = size; return r.getBoundingClientRect().top - b.getBoundingClientRect().top; });
            b.dataset.size = was; return out; }""")
        check("furigana on the first line is not cut off by the card, at all three text sizes", min(cut) >= 0, f"px inside: {cut}")
    except PlaywrightTimeout:
        check("Translate again brings the Japanese back with its <ruby>", False, "Japanese with <ruby> never came back")

    check("no emoji in the chat view", not EMOJI.search(page.locator("#chat-view").inner_text()))

    # Avatar off: the avatar panel hides and the chat takes the full width.
    page.route("**/api/review", lambda r: r.fulfill(json={"fixes": [], "phrases": []}))
    end_to_setup()
    page.select_option("#avatar-toggle", "off")
    page.click("#start-btn"); wait_ready(); page.wait_for_timeout(1500)
    off = page.evaluate("""() => {
        const p = document.getElementById('avatar-panel');
        const c = document.getElementById('chat-view');
        return { hidden: p.hidden || !p.offsetParent, w: c.getBoundingClientRect().width, vw: window.innerWidth }; }""")
    check("avatar off: the avatar panel is hidden and the chat fills the width",
          off["hidden"] and off["w"] >= 0.9 * off["vw"], f"hidden {off['hidden']}, chat width {off['w']:.0f} of {off['vw']}")
    top = page.evaluate("""() => { const e = document.getElementById('place-tag'); const sel = document.getElementById('place');
        return { shown: !!e && !!e.offsetParent && e.innerText.length > 0, text: e ? e.innerText : '', label: sel.options[sel.selectedIndex].text }; }""")
    check("avatar off: the place still shows at the top, and its picture fills the screen",
          top["shown"] and top["label"] in top["text"]
          and page.evaluate("document.getElementById('scene').getBoundingClientRect().width === innerWidth"), f"top {top}")
    end_to_setup()
    page.select_option("#avatar-toggle", "on")
    page.unroute("**/api/review")

    # ---------- The live touches (plan 5 task 5) ----------
    verbs = page.evaluate("() => import('./thinking.js').then(m => m.THINKING_VERBS)")

    # Role name: /api/role is asked only after the first speech audio of the
    # conversation, and its answer becomes #chat-title.
    page.route("**/api/role", lambda r: r.fulfill(json={"role": "店員さん"}))
    mark = len(events)
    plays0 = page.evaluate("window.__plays")
    page.click("#start-btn")
    try:
        page.wait_for_function(f"window.__plays > {plays0}", timeout=60000)
        page.wait_for_function("document.getElementById('chat-title').textContent === '店員さん'", timeout=30000)
        title_ok = True
    except PlaywrightTimeout:
        title_ok = False
    wait_ready()
    role_req = next((i for i, (k, u) in enumerate(events[mark:], mark) if k == "req" and "/api/role" in u), None)
    speak_resp = next((i for i, (k, u) in enumerate(events[mark:], mark) if k == "resp" and "/api/speak" in u), None)
    title = page.evaluate("document.getElementById('chat-title').textContent")
    check("role name: /api/role is asked only after the first /api/speak response, and #chat-title shows it",
          title_ok and role_req is not None and speak_resp is not None and role_req > speak_resp and title == "店員さん",
          f"role req at {role_req}, first speak resp at {speak_resp}, title {title!r}")

    # Thinking line: a verb from the list and a counting-up timer, gone once the reply shows.
    wait_ready(); audio_idle()
    page.fill("#message-input", "きょうはなにをしますか。"); page.keyboard.press("Enter")
    think = page.evaluate("""() => { const t = document.querySelector('.thinking'); if (!t) return null;
        const w = t.querySelector('.w'), s = t.querySelector('.sec');
        return { verb: w ? w.textContent : '', sec: s ? s.textContent : '' }; }""")
    check("thinking line: after sending, a verb from THINKING_VERBS and a timer show",
          think is not None and think["verb"] in verbs and re.fullmatch(r"\(\d+\.\ds\)", think["sec"] or "") is not None,
          f"{think}")
    s1 = s2 = None
    try:
        s1 = page.evaluate("document.querySelector('.thinking .sec').textContent")
        page.wait_for_timeout(400)
        s2 = page.evaluate("document.querySelector('.thinking .sec').textContent")
        counting = s1 != s2 and float(s2.strip("()s")) > float(s1.strip("()s"))
    except Exception:
        counting = False
    check("thinking line: the timer counts up", counting, f"{s1!r} -> {s2!r}")
    wait_ready()
    check("thinking line: gone once the reply text shows",
          page.locator(".thinking").count() == 0 and page.locator(".message.tutor .body").count() >= 1)

    # Speaking glow and the name on the card, on the next turn.
    wait_ready(); audio_idle()
    page.fill("#message-input", "コーヒーをのみます。"); page.keyboard.press("Enter")
    glow_on = glow_off = False
    try:
        page.wait_for_function("window.__lastAudio && !window.__lastAudio.paused && window.__lastAudio.currentTime > 0", timeout=60000)
        glow_on = page.evaluate("document.getElementById('avatar-panel').classList.contains('speaking')")
        page.wait_for_function("!window.__lastAudio || window.__lastAudio.paused || window.__lastAudio.ended", timeout=60000)
        page.wait_for_timeout(300)
        glow_off = page.evaluate("document.getElementById('avatar-panel').classList.contains('speaking')")
    except PlaywrightTimeout:
        pass
    check("speaking glow: #avatar-panel has .speaking while the audio plays, not after it ends",
          glow_on and not glow_off, f"on {glow_on}, after end {glow_off}")
    names = page.evaluate("[...document.querySelectorAll('.message.tutor .who')].map(e => e.textContent)")
    check("the card carries the role name", names and all(n == "店員さん" for n in names), str(names))
    wait_ready(); audio_idle()

    # Mic wave: while Talk is held, the input box has .rec and the bars move.
    wait_ready(); audio_idle()
    page.evaluate("c => { window.__clip = c; }", b64(CLIPS[4]))
    page.hover("#talk-btn"); page.mouse.down(); page.wait_for_timeout(700)
    rec = page.evaluate("document.getElementById('send-form').classList.contains('rec')")
    h1 = page.evaluate("[...document.querySelectorAll('#wave i')].map(b => b.getBoundingClientRect().height)")
    page.wait_for_timeout(250)
    h2 = page.evaluate("[...document.querySelectorAll('#wave i')].map(b => b.getBoundingClientRect().height)")
    page.mouse.up()
    wave_ok = rec and len(h1) > 0 and h1 != h2 and all(h > 0 for h in h1 + h2)
    check("mic wave: while holding Talk the input box has .rec and the wave bars change height",
          wave_ok, f"rec {rec}, bars {len(h1)}, changed {h1 != h2}")
    wait_ready(); page.wait_for_timeout(2500); audio_idle()

    # No voice: /api/speak 503 -> the reply text is there, plus the plain error.
    page.route("**/api/speak", lambda r: r.fulfill(status=503, json={"detail": "TEST SPEAK ERROR: voice is down."}))
    wait_ready(); audio_idle()
    before = page.locator(".message.tutor").count()
    errs0 = page.locator(".message.error").count()
    page.fill("#message-input", "おみずをください。"); page.keyboard.press("Enter")
    try:
        page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {before}", timeout=90000)
        page.wait_for_timeout(500)  # the 503 has arrived by now
        full = page.evaluate("""() => { const es = [...document.querySelectorAll('.message.tutor')]; const b = es[es.length-1].querySelector('.body');
            return { text: b.innerText }; }""")
        err_shown = page.locator(".message.error").count() > errs0 and "TEST SPEAK ERROR" in page.locator("#messages").inner_text()
        novoice_ok = full["text"].strip() != "" and err_shown
    except PlaywrightTimeout:
        novoice_ok, full, err_shown = False, {}, False
    check("no voice (/api/speak 503): the reply text shows and the plain error appears", novoice_ok,
          f"text {full.get('text', '')[:30]!r}, error shown {err_shown}")
    page.unroute("**/api/speak")
    wait_ready()

    # A late voice from an older reply never plays once the next message is sent:
    # reply A's voice is held 1.5 s, the learner sends B at once, B's reply is held 3 s.
    page.evaluate("""() => { window.__origFetch2 = window.fetch; window.__slowChat = false; window.__plays = 0;
        const op = HTMLMediaElement.prototype.play; window.__origPlay = op;
        HTMLMediaElement.prototype.play = function () { window.__plays += 1; return op.apply(this, arguments); };
        window.fetch = async (u, o) => {
            const res = await window.__origFetch2(u, o);
            const url = String(u);
            if (url.includes('/api/speak')) { const b = await res.blob(); await new Promise(r => setTimeout(r, 1500));
                return new Response(b, { status: res.status, headers: res.headers }); }
            if (url.includes('/api/chat') && window.__slowChat) { const b = await res.blob(); await new Promise(r => setTimeout(r, 3000));
                return new Response(b, { status: res.status, headers: res.headers }); }
            return res; }; }""")
    wait_ready(); audio_idle()
    n = page.locator(".message.tutor").count()
    page.fill("#message-input", "はい、そうです。"); page.keyboard.press("Enter")
    late_ok, plays_during = False, None
    try:
        page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n}", timeout=90000)
        wait_ready()
        page.evaluate("() => { window.__slowChat = true; window.__plays = 0; }")
        page.fill("#message-input", "もういちどおねがいします。"); page.keyboard.press("Enter")
        page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n + 1}", timeout=90000)
        plays_during = page.evaluate("window.__plays")
        late_ok = plays_during == 0
    except PlaywrightTimeout:
        pass
    check("late voice: an older reply's voice does not play after the next message is sent",
          late_ok, f"audio started {plays_during} time(s) while the next reply was pending")
    page.evaluate("() => { window.fetch = window.__origFetch2; HTMLMediaElement.prototype.play = window.__origPlay; window.__slowChat = false; }")
    page.wait_for_timeout(4000)
    wait_ready(); audio_idle()

    # Playback blocked (audio.play() rejects): the reply text is there and the glow goes off (PR #41 review).
    page.evaluate("""() => { window.__origPlay2 = HTMLMediaElement.prototype.play;
        HTMLMediaElement.prototype.play = function () { return Promise.reject(new DOMException('blocked', 'NotAllowedError')); }; }""")
    wait_ready(); audio_idle()
    n = page.locator(".message.tutor").count()
    page.fill("#message-input", "すみません。"); page.keyboard.press("Enter")
    blocked = None
    try:
        page.wait_for_function(f"document.querySelectorAll('.message.tutor').length > {n}", timeout=90000)
        page.wait_for_function("""() => { const es = [...document.querySelectorAll('.message.tutor')]; const b = es[es.length-1].querySelector('.body');
            return b.innerText.trim().length > 0 && document.querySelectorAll('.message.error').length > 0; }""", timeout=20000)
        blocked = page.evaluate("""() => ({ glow: document.getElementById('avatar-panel').classList.contains('speaking'),
            thinking: document.querySelectorAll('.thinking').length })""")
    except PlaywrightTimeout:
        pass
    check("playback blocked: the reply text and an error show, no thinking line, the glow is off",
          bool(blocked and not blocked["glow"] and blocked["thinking"] == 0), f"{blocked}")
    page.evaluate("() => { HTMLMediaElement.prototype.play = window.__origPlay2; }")
    wait_ready(); audio_idle()

    # End while the tutor speaks: nothing from the old conversation shows afterwards.
    wait_ready(); audio_idle()
    page.fill("#message-input", "おかいけいをおねがいします。"); page.keyboard.press("Enter")
    try:
        page.wait_for_function("window.__lastAudio && !window.__lastAudio.paused && window.__lastAudio.currentTime > 0", timeout=60000)
        old = page.evaluate("() => { const es = [...document.querySelectorAll('.message.tutor')]; return es[es.length-1].querySelector('.body').textContent; }")
        ended = True
    except PlaywrightTimeout:
        old, ended = "", False
    page.click("#end-btn")
    if page.is_visible("#review-view"):
        leave_review()
    page.click("#start-btn"); wait_ready()
    txt = page.locator("#messages").text_content()
    check("End while the tutor speaks: nothing from the old conversation shows afterwards",
          ended and old.strip() not in txt and page.locator(".message.tutor").count() == 1 and page.locator(".thinking").count() == 0,
          f"old line {old[:30]!r}, tutor lines {page.locator('.message.tutor').count()}")

    # A faked mood answer reaches her face.
    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "happy"}))
    wait_ready(); audio_idle()
    page.fill("#message-input", "げんきです。"); page.keyboard.press("Enter")
    try:
        page.wait_for_function("window.__avatar.mood() === 'happy'", timeout=30000)
        mood_ok = True
    except PlaywrightTimeout:
        mood_ok = False
    check("mood: after a mood answer, her mood is that one", mood_ok,
          page.evaluate("window.__avatar.mood()"))
    page.unroute("**/api/mood")
    wait_ready(); audio_idle()

    # Role name: a null role leaves the title as "Tutor".
    page.unroute("**/api/role")
    page.route("**/api/role", lambda r: r.fulfill(json={"role": None}))
    end_to_setup()
    plays0 = page.evaluate("window.__plays")
    page.click("#start-btn")
    try:
        page.wait_for_function(f"window.__plays > {plays0}", timeout=60000)
        page.wait_for_timeout(1500)  # the null role answer has arrived by now
        title_null = page.evaluate("document.getElementById('chat-title').textContent")
        null_ok = title_null == "Tutor"
    except PlaywrightTimeout:
        null_ok, title_null = False, "?"
    check("role name: a null role leaves the title as 'Tutor'", null_ok, repr(title_null))
    page.unroute("**/api/role")
    end_to_setup()  # back at setup for the sections below

    # A 503 from /api/role in a fresh context: the title stays "Tutor".
    rc = browser.new_context()
    rp = rc.new_page()
    rp.add_init_script(INIT)
    rp.route("**/api/role", lambda r: r.fulfill(status=503, body="role down", content_type="text/plain"))
    rp.goto(URL)
    rp.select_option("#level", "N5")
    rp.click("#start-btn")
    try:
        rp.wait_for_function("window.__plays >= 1", timeout=60000)
        rp.wait_for_timeout(1500)
        title3 = rp.evaluate("document.getElementById('chat-title').textContent")
        ok3 = title3 == "Tutor"
    except PlaywrightTimeout:
        ok3, title3 = False, "?"
    check("role name: a 503 from /api/role leaves the title as 'Tutor'", ok3, repr(title3))
    rc.close()

    # Mic blocked
    page.select_option("#speed", "normal")
    page.evaluate("window.__micMode = 'blocked'"); page.click("#start-btn"); wait_ready()
    hold(0.6, None); page.wait_for_timeout(500)
    check("mic blocked → plain message", "can't use your microphone" in page.locator("#messages").inner_text())
    check("typing still possible with mic blocked", not page.evaluate("document.getElementById('message-input').disabled"))

    # Talk on the setup screen does nothing
    page.evaluate("window.__micMode = 'ok'"); page.click("#end-btn"); n_req = sum("/api/transcribe" in u for u in requests)
    page.locator("body").click(position={"x": 5, "y": 5}); page.keyboard.down("Space"); page.wait_for_timeout(600); page.keyboard.up("Space"); page.wait_for_timeout(1000)
    check("space on the setup screen does nothing", sum("/api/transcribe" in u for u in requests) == n_req)

    # Failure cases. A broken backend is faked in the page, so the real services stay up.
    page.select_option("#level", "N5"); page.click("#start-btn"); wait_ready()
    page.wait_for_timeout(1500)
    msgs = lambda: page.locator("#messages").inner_text()

    # Ollama/server unreachable: the typed text comes back for a retry
    page.route("**/api/chat", lambda r: r.abort())
    page.fill("#message-input", "テストです"); page.keyboard.press("Enter"); wait_ready()
    check("server unreachable → plain message, text kept for retry",
          "Could not reach the server" in msgs() and page.input_value("#message-input") == "テストです")
    page.unroute("**/api/chat"); page.fill("#message-input", "")

    # Each API's plain error (detail) is shown
    detail = {"detail": "TEST ERROR: start the service and try again."}
    # The chat shows only the newest error, so count the ones in the page and ask that the new one is on screen.
    errors = lambda: page.locator(".message.error", has_text="TEST ERROR").count()
    for api, action in (("chat", "type"), ("speak", "type"), ("transcribe", "talk")):
        page.route(f"**/api/{api}", lambda r: r.fulfill(status=503, json=detail))
        before = errors()
        if action == "type":
            page.fill("#message-input", "すしがすきです"); page.keyboard.press("Enter")
        else:
            hold(secs(CLIPS[4]) + 0.4, b64(CLIPS[4]))
        wait_ready(); page.wait_for_timeout(1500)
        ok = errors() == before + 1 and page.locator(".message.error").last.is_visible() and "TEST ERROR" in page.locator(".message.error").last.inner_text() and not page.evaluate("document.getElementById('talk-btn').disabled")
        check(f"/api/{api} error → its message shown, page usable", ok)
        page.unroute(f"**/api/{api}")
    page.fill("#message-input", "")

    # Slow reply, End while waiting: the old reply really arrives late (the fake ignores
    # End's abort and holds the answer 4 s), after a new Start. The page must drop it:
    # exactly one tutor bubble (the new opening line), no "…" placeholder left.
    page.evaluate("""() => { window.__origFetch = window.fetch; window.fetch = async (u, o) => {
        if (!String(u).includes('/api/chat')) return window.__origFetch(u, o);
        const res = await window.__origFetch(u, { ...o, signal: undefined });
        const body = await res.text();
        await new Promise(r => setTimeout(r, 4000));
        return new Response(body, { status: res.status, headers: res.headers }); }; }""")
    page.fill("#message-input", "おそいです"); page.keyboard.press("Enter"); page.wait_for_timeout(800)
    end_to_setup(); page.click("#start-btn")
    page.wait_for_timeout(15000)  # both the old reply and the new opening line have arrived by now
    tutor = page.locator(".message.tutor")
    texts = [tutor.nth(i).inner_text() for i in range(tutor.count())]
    ok = len(texts) == 1 and not texts[0].startswith("…") and page.locator(".message.learner").count() == 0
    check("slow reply + End while waiting → only the new opening line after a new Start", ok,
          f"tutor bubbles: {len(texts)}")
    page.evaluate("() => { window.fetch = window.__origFetch; }")
    end_to_setup()

    # ---------- Review checks (plan 3 task 4) ----------
    # /api/review is faked in the page for these; the real one is checked at the very end.
    seg = lambda t: [{"text": t, "reading": None}]
    TWO_FIXES = {
        "fixes": [
            {"kind": "wrong", "said": "すしをたべますた",
             "better": {"text": "すしをたべました", "segments": seg("すしをたべました")},
             "why": "TEST WHY: past tense is ました."},
            {"kind": "misheard", "said": "ラーメンをにください",
             "better": {"text": "ラーメンをください", "segments": seg("ラーメンをください")},
             "why": "TEST WHY: misheard"},
        ],
        "phrases": [
            {"text": {"text": "おいしいですね", "segments": seg("おいしいですね")}, "english": "It looks delicious."}
        ],
    }

    review_bodies = []
    def on_response(r):
        if "/api/review" in r.url and r.ok:
            with contextlib.suppress(ValueError, PlaywrightError):  # body not JSON, or already gone
                review_bodies.append(r.json())
    page.on("response", on_response)
    failed_requests = []
    page.on("requestfailed", lambda r: failed_requests.append(r.url))

    def fake_review(payload, status=200):
        page.unroute("**/api/review")
        page.route("**/api/review", lambda route: route.fulfill(status=status, json=payload))

    def end_to_review():
        page.click("#end-btn")
        page.wait_for_selector("#review-view", state="visible")

    def type_turn(text):
        page.fill("#message-input", text)
        page.keyboard.press("Enter")
        wait_ready()

    # Faked review with one wrong fix and one misheard fix
    fake_review(TWO_FIXES)
    page.fill("#scenario", "ラーメン屋で注文する")
    page.click("#start-btn"); wait_ready()
    type_turn("すしをたべますた")
    type_turn("ラーメンをにください")
    # The chat bubbles are cleared when End is pressed, so the chat lang check
    # runs here, while the chat is still on screen.
    check("chat lines carry lang='ja' and the page stays lang='en'",
          page.evaluate("document.documentElement.lang") == "en"
          and page.locator(".message.learner .body").first.get_attribute("lang") == "ja"
          and page.locator(".message.tutor .body").first.get_attribute("lang") == "ja")
    chat_reqs = sum("/api/chat" in u for u in requests)
    tr_reqs = sum("/api/transcribe" in u for u in requests)
    end_to_review()
    page.wait_for_selector("#review-left .steps", timeout=15000)
    check("End with Japanese lines shows the review with the first fix",
          page.locator("#review-left .steps span").inner_text() == "Fix 1 of 2"
          and page.locator("#review-left .fix-said").inner_text() == "すしをたべますた"
          and page.locator("#review-right .review-talk-btn").count() == 1
          and page.locator("#review-right .show-btn").count() == 1
          and page.locator("#review-desk .skip-to-review-btn").count() == 1)
    said_mark = page.locator("#review-left .fix-said .wavy")
    check("the try step underlines the wrong part in red (wavy)",
          said_mark.count() == 1 and said_mark.inner_text() == "す"
          and said_mark.evaluate("e => getComputedStyle(e).textDecorationStyle") == "wavy")
    check("review Japanese carries lang='ja'",
          page.locator("#review-left .fix-said").get_attribute("lang") == "ja"
          and page.evaluate("document.documentElement.lang") == "en")

    # Try the fix with the space bar (works on the review screen while the try step shows)
    page.evaluate("c => { window.__clip = c; }", b64(CLIPS[4]))
    page.locator("body").click(position={"x": 5, "y": 5})
    page.keyboard.down("Space"); page.wait_for_timeout(1500)
    rec = page.evaluate("document.querySelector('#review-right .review-talk-btn').classList.contains('recording')")
    page.keyboard.up("Space")
    check("space bar records a try on the review screen", rec)
    page.wait_for_selector("#review-right .fix-better", timeout=90000)
    heard = page.locator("#review-right .fix-heard").inner_text()
    check("try → I heard + better + why shown, and the try went to /api/transcribe only",
          heard.strip() != ""
          and "すしをたべました" in page.locator("#review-right .fix-better").inner_text()
          and "TEST WHY" in page.locator("#review-left .fix-why").inner_text()
          and sum("/api/transcribe" in u for u in requests) == tr_reqs + 1
          and sum("/api/chat" in u for u in requests) == chat_reqs,
          f"heard: {heard.strip()}")
    better_ins = page.locator("#review-left .fix-said ins")
    check("the answer writes the changed part in red above the struck part (red pen)",
          better_ins.count() == 1 and better_ins.inner_text() == "し"
          and better_ins.evaluate("e => getComputedStyle(e).color") == "rgb(211, 48, 58)"
          and better_ins.evaluate("e => getComputedStyle(e).fontWeight") in ("700", "bold"))

    plays0 = page.evaluate("window.__plays")
    page.click("#review-right .play-btn"); page.wait_for_timeout(2500)
    check("fix ▶ plays the better version", page.evaluate("window.__plays") > plays0)

    # Next → the misheard fix: no try step
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)
    check("misheard fix has no Hold to talk and shows the misheard text",
          page.locator("#review-right .review-talk-btn").count() == 0
          and page.locator("#review-left .fix-kind").inner_text() == "Misheard?"
          and "I may have misheard this. Did you mean" in page.locator("#review-left .fix-misheard").inner_text()
          and page.locator("#review-right .next-btn").inner_text() == "See your review"
          and page.locator("#review-desk .skip-to-review-btn").count() == 0)
    plays0 = page.evaluate("window.__plays")
    page.click("#review-right .play-btn"); page.wait_for_timeout(2500)
    check("misheard ▶ plays", page.evaluate("window.__plays") > plays0)
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)
    check("'See your review' opens the finished page: all fixes, phrases, conversation tab, end buttons",
          page.locator("#review-heading").inner_text() == "Your review"
          and page.locator("#review-left .steps").count() == 0
          and page.locator("#review-left .li").count() == 2
          and page.locator("#review-left .li del").count() >= 1
          and page.locator("#review-left .li ins").count() >= 1
          and page.locator("#review-left .li .fix-kind").inner_text() == "Misheard?"
          and page.locator(".note .phrase-row").count() == 1
          and "It looks delicious." in page.locator(".note .phrase-row").inner_text()
          and page.locator("#tab-conversation").get_attribute("aria-selected") == "false"
          and page.locator(".new-btn").is_visible() and page.locator(".again-btn").is_visible())
    check("the finished page keeps lang='ja' on the Japanese and lang='en' on the page",
          page.locator("#review-left .li .fix-said, #review-left .li .li-said").first.get_attribute("lang") == "ja"
          and page.locator(".note .phrase-text").first.get_attribute("lang") == "ja"
          and page.evaluate("document.documentElement.lang") == "en")
    # The conversation runs on the book's pages behind the Conversation tab.
    page.click("#tab-conversation"); page.wait_for_timeout(300)
    check("the Conversation tab lists the turns, lang='ja' on the Japanese",
          page.locator(".conv-line").count() >= 2
          and page.locator(".conv-text").first.get_attribute("lang") == "ja")
    page.click("#tab-review"); page.wait_for_timeout(200)
    plays0 = page.evaluate("window.__plays")
    page.click(".note .play-btn"); page.wait_for_timeout(2500)
    check("phrase ▶ plays", page.evaluate("window.__plays") > plays0)

    # Again → a fresh conversation with the same level and scenario
    page.click(".again-btn")
    page.wait_for_selector("#chat-view", state="visible")
    page.wait_for_function("document.querySelectorAll('#messages .message.tutor').length >= 1", timeout=60000)
    check("Again starts a new conversation with the same level and scenario",
          page.input_value("#level") == "N5" and page.input_value("#scenario") == "ラーメン屋で注文する")
    type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.click("#review-desk .skip-to-review-btn"); page.wait_for_timeout(300)
    check("Skip to your review opens the finished page with all fixes, even untried ones",
          page.locator("#review-heading").inner_text() == "Your review"
          and page.locator("#review-left .li").count() == 2
          and page.locator(".fix-heard").count() == 0)
    page.click(".new-btn")
    check("New conversation shows setup", page.locator("#setup-view").is_visible() and page.locator("#review-view").is_hidden())

    # Skip while waiting: the review answer is held 6 s in the page (like the slow-reply
    # check above), so the waiting state is visible; after Skip the late answer is dropped.
    page.evaluate("""() => { window.__origFetch = window.fetch; window.fetch = async (u, o) => {
        if (!String(u).includes('/api/review')) return window.__origFetch(u, o);
        const res = await window.__origFetch(u, { ...o, signal: undefined });
        const body = await res.text();
        await new Promise(r => setTimeout(r, 6000));
        return new Response(body, { status: res.status, headers: res.headers }); }; }""")
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review()
    check("while waiting: heading, waiting line, conversation and Skip review shown",
          "Looking back at your conversation" in page.locator("#review-heading").inner_text()
          and "This can take a moment" in page.locator("#review-left").inner_text()
          and page.locator(".skip-review-btn").is_visible()
          and page.locator(".new-btn").is_hidden()
          and page.locator("#review-tabs").is_hidden()
          and page.locator(".conv-line").count() >= 2)
    skipped = True
    try:
        page.click(".skip-review-btn", timeout=4000)
    except PlaywrightTimeout:
        skipped = False  # the held answer arrived mid-check; the checks below say so
    page.wait_for_timeout(7000)  # the late faked answer has arrived by now
    check("Skip while waiting → a line says the review was skipped and what to do next",
          skipped and "Review skipped." in page.locator("#review-left").inner_text())
    check("Skip while waiting → conversation and end buttons, late answer not shown",
          skipped and page.locator(".again-btn").is_visible() and page.locator(".new-btn").is_visible()
          and page.locator("#review-left .steps").count() == 0
          and page.locator(".conv-line").count() >= 2)
    leave_review()
    check("back at setup after New", page.locator("#setup-view").is_visible())

    # Leaving early (Review Focus 4): "Skip to your review" pressed while a try is
    # being recorded stops the mic, and nothing changes afterwards (the late
    # transcription is dropped). The review answer is still held 3 s in the page.
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review()
    page.wait_for_selector("#review-left .steps", timeout=15000)  # the held answer arrives after ~3 s
    page.evaluate("c => { window.__clip = c; }", b64(CLIPS[4]))
    page.locator("body").click(position={"x": 5, "y": 5})
    tr_before = sum("/api/transcribe" in u for u in requests)
    page.keyboard.down("Space"); page.wait_for_timeout(1200)
    mics_during = page.evaluate("window.__liveMics")
    page.click("#review-desk .skip-to-review-btn")
    page.keyboard.up("Space")
    page.wait_for_timeout(4000)  # a late transcription would have arrived by now
    check("Skip to your review while recording: the mic is off and nothing changes afterwards",
          mics_during == 1
          and page.evaluate("window.__liveMics") == 0
          and sum("/api/transcribe" in u for u in requests) == tr_before
          and page.locator("#review-heading").inner_text() == "Your review"
          and page.locator(".fix-heard").count() == 0
          and page.locator("#review-left .li").count() == 2)
    page.click(".new-btn")
    page.wait_for_selector("#setup-view", state="visible")

    # Review 503 → its detail shown with the conversation and the end buttons
    page.evaluate("() => { window.fetch = window.__origFetch; }")
    fake_review({"detail": "TEST REVIEW ERROR: the review service is down."}, status=503)
    page.click("#start-btn"); wait_ready(); type_turn("みずをください")
    end_to_review(); page.wait_for_timeout(1000)
    check("review 503 → its detail shown, conversation and end buttons visible, skip hidden",
          "TEST REVIEW ERROR" in page.locator("#review-left").inner_text()
          and page.locator(".again-btn").is_visible() and page.locator(".new-btn").is_visible()
          and page.locator(".skip-review-btn").is_hidden()
          and page.locator(".conv-line").count() >= 2)
    page.click(".new-btn")

    # 0 fixes → "Nothing to fix this time."
    fake_review({"fixes": [], "phrases": [{"text": {"text": "またあした", "segments": seg("またあした")}, "english": "See you tomorrow."}]})
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector("#review-left .no-fixes", timeout=15000)
    check("0 fixes → finished page says 'Nothing to fix this time.' plus phrases",
          page.locator("#review-heading").inner_text() == "Your review"
          and "Nothing to fix this time." in page.locator("#review-left").inner_text()
          and page.locator(".note .phrase-row").count() == 1)

    # ▶ then leave at once (PR #23 review): /api/speak is held 1.5 s in the page; the late
    # audio must not play on the setup screen.
    page.evaluate("""() => { window.__origFetch = window.fetch; window.fetch = async (u, o) => {
        const res = await window.__origFetch(u, o);
        if (String(u).includes('/api/speak')) await new Promise(r => setTimeout(r, 1500));
        return res; }; }""")
    plays0 = page.evaluate("window.__plays")
    page.click(".note .play-btn"); page.wait_for_timeout(200)
    page.click(".new-btn"); page.wait_for_timeout(2500)
    check("▶ then New at once: the late audio is not played",
          page.evaluate("window.__plays") == plays0, f"plays after leaving: {page.evaluate('window.__plays') - plays0}")
    page.evaluate("() => { window.fetch = window.__origFetch; }")

    # Phrase rows (furigana fix): 3 phrases, one with 友達 whose reading is wider than
    # its kanji, one with two neighbouring readings. Rows must not overlap and must be
    # separated by a line, every reading stays inside its own row, a wide reading must
    # not spread its word apart (友 達), and neighbouring readings must not overlap.
    # Measured at 1280 and 390 px wide. The gap inside a word is measured on the
    # painted pixels: range rects inside a <ruby> do not reflect where the glyphs are
    # drawn. Screenshots go to experiments/results/phrase-cards-<tag>-<width>.png; set
    # PHRASE_CARDS_BEFORE=1 when running on the old code so they are saved as "before".
    PHRASE_CARDS = [
        {"text": {"text": "友達とべんきょうします",
                  "segments": [{"text": "友達", "reading": "ともだち"},
                               {"text": "とべんきょうします", "reading": None}]},
         "english": "I study with a friend."},
        {"text": {"text": "今日天気がいいです",
                  "segments": [{"text": "今日", "reading": "きょう"},
                               {"text": "天気", "reading": "てんき"},
                               {"text": "がいいです", "reading": None}]},
         "english": "The weather is good today."},
        {"text": {"text": "おいしいですね", "segments": seg("おいしいですね")},
         "english": "It looks delicious."},
    ]
    fake_review({"fixes": [], "phrases": PHRASE_CARDS})
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector(".note .phrase-row", timeout=15000)
    page.wait_for_timeout(300)

    CARD_GEOM = """() => {
      const out = {gaps: [], inside: true, outside: [], overlaps: []};
      const cards = [...document.querySelectorAll(".note .phrase-row")];
      const R = (e) => e.getBoundingClientRect();
      // Measure with the note's rotation temporarily removed: the sticky-note
      // look rotates the whole note, and the axis-aligned bounding boxes of
      // rotated rows/readings overlap or spill even though the layout itself
      // is flush. The rotation is restored before returning.
      const note = document.querySelector(".note");
      const prevTransform = note.style.transform;
      note.style.transform = "none";
      for (let i = 1; i < cards.length; i++) {
        out.gaps.push(+(R(cards[i]).top - R(cards[i - 1]).bottom).toFixed(2));
      }
      cards.forEach((card, ci) => {
        const cr = R(card);
        card.querySelectorAll("rt").forEach((rt) => {
          const r = R(rt);
          if (r.top < cr.top - 0.5 || r.bottom > cr.bottom + 0.5 ||
              r.left < cr.left - 0.5 || r.right > cr.right + 0.5) {
            out.inside = false;
            out.outside.push([ci, rt.textContent]);
          }
        });
      });
      const rts = [...document.querySelectorAll(".note .phrase-text rt")].map((rt) => ({t: rt.textContent, r: R(rt)}));
      for (let i = 1; i < rts.length; i++) {
        const a = rts[i - 1].r, b = rts[i].r;
        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (ox > 0.5 && oy > 0.5) out.overlaps.push([rts[i - 1].t, rts[i].t, +ox.toFixed(2)]);
      }
      note.style.transform = prevTransform;
      return out;
    }"""
    RUBY_GEOM = """() => {
      const host = document.querySelector(".note");
      const hr = host.getBoundingClientRect();
      // the effective background behind a row: rows are transparent now, so walk up
      let panel = "rgba(0, 0, 0, 0)", el = host.querySelector(".phrase-row");
      while (el && /rgba\\(0, 0, 0, 0\\)|transparent/.test(panel)) {
        panel = getComputedStyle(el).backgroundColor;
        el = el.parentElement;
      }
      const fontSize = parseFloat(getComputedStyle(host.querySelector(".note .phrase-text")).fontSize);
      const rubies = [...host.querySelectorAll(".note .phrase-text ruby")].map((ruby) => {
        const tn = ruby.firstChild;
        const rr = ruby.getBoundingClientRect();
        const rtEl = ruby.querySelector("rt");
        const rt = rtEl.getBoundingClientRect();
        // the rt box stretches to the ruby box, so the reading width comes from
        // its text: kana advance one em at the rt font size
        return {base: tn.textContent, x: rr.left - hr.left, y: rr.top - hr.top,
                w: rr.width, h: rr.height, rtBottom: rt.bottom - hr.top,
                rtChars: rtEl.textContent.length,
                rtFont: parseFloat(getComputedStyle(rtEl).fontSize)};
      }).filter((r) => r.base.length >= 2);  // one character cannot spread apart
      return {panel, hostW: hr.width, hostH: hr.height, fontSize, rubies};
    }"""
    RUBY_PIXELS = """async (arg) => {
      const {b64, geom} = arg;
      const img = new Image();
      img.src = "data:image/png;base64," + b64;
      await img.decode();
      const cv = document.createElement("canvas");
      cv.width = img.width; cv.height = img.height;
      const ctx = cv.getContext("2d");
      ctx.drawImage(img, 0, 0);
      const sx = img.width / geom.hostW, sy = img.height / geom.hostH;
      const panel = geom.panel.match(/\\d+/g).map(Number);
      const out = [];
      for (const r of geom.rubies) {
        // the base-text band: rows below the reading, inside the ruby box
        const y0 = Math.max(0, Math.floor(r.rtBottom * sy));
        const y1 = Math.min(img.height, Math.ceil((r.y + r.h) * sy));
        const x0 = Math.max(0, Math.floor(r.x * sx));
        const x1 = Math.min(img.width, Math.ceil((r.x + r.w) * sx));
        const W = x1 - x0, H = y1 - y0;
        const data = ctx.getImageData(x0, y0, W, H).data;
        const colInk = new Array(W).fill(0);
        for (let y = 0; y < H; y++) {
          for (let x = 0; x < W; x++) {
            const i = (y * W + x) * 4;
            const d = Math.abs(data[i] - panel[0]) + Math.abs(data[i + 1] - panel[1]) + Math.abs(data[i + 2] - panel[2]);
            if (d > 150) colInk[x]++;  // ink = far from the card background
          }
        }
        let first = -1, last = -1;
        for (let x = 0; x < W; x++) if (colInk[x] > 0) { if (first < 0) first = x; last = x; }
        let maxGap = 0, run = 0;
        for (let x = first; x <= last; x++) {
          if (colInk[x] === 0) { run++; if (run > maxGap) maxGap = run; } else run = 0;
        }
        out.push({base: r.base, maxInnerGapPx: +(maxGap / sx).toFixed(2)});
      }
      return out;
    }"""
    shot_tag = "before" if os.environ.get("PHRASE_CARDS_BEFORE") else "after"
    results_dir = ROOT / "experiments" / "results"
    results_dir.mkdir(exist_ok=True)
    for width, height in ((1280, 720), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(300)
        m = page.evaluate(CARD_GEOM)
        geom = page.evaluate(RUBY_GEOM)
        shot = page.locator(".note").screenshot(
            path=str(results_dir / f"phrase-cards-{shot_tag}-{width}.png"))
        words = page.evaluate(RUBY_PIXELS, {"b64": b64(shot), "geom": geom})
        gaps_ok = len(m["gaps"]) == 2 and all(g >= -0.5 for g in m["gaps"])  # rows must not overlap
        borders_ok = page.evaluate("""() => {
          const rows = [...document.querySelectorAll(".note .phrase-row")];
          return rows.slice(1).every((r) => parseFloat(getComputedStyle(r).borderTopWidth) > 0);
        }""")
        check(f"phrase rows {width}px: rows do not overlap and are separated by a line, every furigana inside its own row, readings do not overlap",
              gaps_ok and borders_ok and m["inside"] and not m["overlaps"],
              f"gaps {m['gaps']}, outside {m['outside']}, overlaps {m['overlaps']}")
        # Word-together, measured comparatively so it works at any font size: the
        # old absolute 3 px limit was calibrated for 15 px card text, but the rows
        # use 22 px (20 px at phone width) where normal glyph side-bearing alone
        # measures ~4 px, and the fixed 11.5 px readings are close to the base
        # width, so a real spread adds only a few px. Instead, force the old
        # spreading behaviour (ruby-align: space-between) and measure again: with
        # the fix (ruby-align: center) each word must render tighter than the
        # spread rendering when the reading is wider than the base, and identically
        # when it is not. If the fix regressed, the two measurements would match
        # for the wide-reading word and the check fails.
        shot2_style = page.add_style_tag(content="ruby { ruby-align: space-between !important; }")
        page.wait_for_timeout(200)
        shot2 = page.locator(".note").screenshot()
        words_spread = page.evaluate(RUBY_PIXELS, {"b64": b64(shot2), "geom": geom})
        shot2_style.evaluate("e => e.remove()")
        spread_by_base = {w["base"]: w["maxInnerGapPx"] for w in words_spread}
        rubies_by_base = {r["base"]: r for r in geom["rubies"]}
        word_ok = len(words) == 3 and any(w["base"] == "友達" for w in words)
        word_details = []
        for w in words:
            spread_gap = spread_by_base.get(w["base"])
            r = rubies_by_base.get(w["base"])
            if spread_gap is None or r is None:
                word_ok = False
                continue
            # CJK advances are one em, so the natural base width is chars x fontSize
            # and the reading width is its kana count x the rt font size
            spread_possible = (r["rtChars"] * r["rtFont"]
                               > len(r["base"]) * geom["fontSize"] - 1)
            if spread_possible:
                good = w["maxInnerGapPx"] < spread_gap
            else:
                good = abs(w["maxInnerGapPx"] - spread_gap) <= 1.5
            word_ok = word_ok and good
            word_details.append(f"{w['base']} gap {w['maxInnerGapPx']} vs spread {spread_gap}"
                                f" ({'wide reading' if spread_possible else 'narrow reading'})")
        check(f"phrase rows {width}px: a wide reading keeps its word together (友達 reads as one word)",
              word_ok, "; ".join(word_details))
    page.set_viewport_size({"width": 1280, "height": 720})
    page.click(".new-btn")
    page.wait_for_selector("#setup-view", state="visible")

    # Show me skips the try (no /api/transcribe call)
    fake_review({"fixes": [{"kind": "awkward", "said": "すしをたべますた",
                            "better": {"text": "すしをたべました", "segments": seg("すしをたべました")},
                            "why": "TEST WHY: awkward"}], "phrases": []})
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    tr_reqs = sum("/api/transcribe" in u for u in requests)
    page.click("#review-right .show-btn"); page.wait_for_timeout(500)
    check("Show me skips the try and reveals better + why",
          "すしをたべました" in page.locator("#review-right .fix-better").inner_text()
          and "TEST WHY" in page.locator("#review-left .fix-why").inner_text()
          and page.locator("#review-right .fix-heard").count() == 0
          and sum("/api/transcribe" in u for u in requests) == tr_reqs)
    check("Show me moves focus to the answer (the try buttons were replaced)",
          page.evaluate("document.activeElement.className") == "fix-page")
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)  # "See your review" (the only fix)
    page.click(".new-btn")

    # An HTML-looking learner line is shown as text, never as an element (Review Focus 3)
    fake_review({"fixes": [{"kind": "wrong", "said": "<B>すし</B>",
                            "better": {"text": "<B>すし</B>です", "segments": seg("<B>すし</B>です")},
                            "why": "TEST WHY: html"}],
                 "phrases": []})
    page.click("#start-btn"); wait_ready(); type_turn("<B>すし</B>")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    said = page.locator("#review-left .fix-said")
    check("HTML-looking learner line shown as text",
          said.inner_text() == "<B>すし</B>" and said.locator("b").count() == 0)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    better = page.locator("#review-right .fix-better")
    check("HTML in the better version is escaped",
          better.inner_text() == "<B>すし</B>です"
          and better.locator("b").count() == 0)
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)  # "See your review"
    page.click(".new-btn")

    # Misheard only: no try step, labelled as misheard, never as a mistake
    fake_review({"fixes": [{"kind": "misheard", "said": "ラーメンをにください",
                            "better": {"text": "ラーメンをください", "segments": seg("ラーメンをください")},
                            "why": "TEST WHY: misheard only"}],
                 "phrases": []})
    page.click("#start-btn"); wait_ready(); type_turn("ラーメンをにください")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    check("misheard only → no try step, the answer shows at once, labelled misheard",
          page.locator("#review-right .review-talk-btn").count() == 0
          and page.locator("#review-left .fix-kind").inner_text() == "Misheard?"
          and page.locator("#review-right .fix-better").count() == 1
          and page.locator("#review-right .next-btn").count() == 1)
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)  # "See your review"
    check("misheard only → the finished list labels it misheard, not as a mistake",
          page.locator("#review-left .li .fix-kind").inner_text() == "Misheard?"
          and "Wrong" not in page.locator("#review-left").inner_text()
          and "Awkward" not in page.locator("#review-left").inner_text())
    page.click(".new-btn")

    # 40 turns: the conversation tab lists every line and nothing overflows.
    # /api/chat, /api/speak, /api/mood and /api/role are faked here so 40 turns
    # run fast; the review itself stays faked as usual.
    page.route("**/api/chat", lambda r: r.fulfill(json={"reply": {"text": "はい、わかりました。", "segments": seg("はい、わかりました.")}}))
    page.route("**/api/speak", lambda r: r.fulfill(body=CLIPS[0], content_type="audio/wav"))
    page.route("**/api/mood", lambda r: r.fulfill(json={"mood": "neutral"}))
    page.route("**/api/role", lambda r: r.fulfill(json={"role": "店員"}))
    fake_review({"fixes": [{"kind": "wrong", "said": "すしがすきです",
                            "better": {"text": "すしがすきです。", "segments": seg("すしがすきです。")},
                            "why": "TEST WHY: 40 turns"}], "phrases": []})
    page.click("#start-btn"); wait_ready()
    for _ in range(40):
        type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.click("#review-desk .skip-to-review-btn"); page.wait_for_timeout(300)
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#tab-conversation"); page.wait_for_timeout(300)
    conv_lines = page.locator(".conv-line").count()
    check("40 turns → the conversation tab lists all 81 lines, no sideways scrolling at 390 px",
          conv_lines == 81
          and page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
          f"lines: {conv_lines}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.click(".new-btn")
    page.unroute("**/api/chat"); page.unroute("**/api/speak")
    page.unroute("**/api/mood"); page.unroute("**/api/role")

    # Very long sentences at 390 px: no sideways scrolling on any review state
    long_base = "きのう、ともだちとこうえんへいって、たのしくあそびました。" * 4
    long_said = long_base.replace("こうえんへ", "こうえんを", 1)
    fake_review({"fixes": [{"kind": "wrong", "said": long_said,
                            "better": {"text": long_base, "segments": seg(long_base)},
                            "why": "Use へ for the direction you go to. " * 8}],
                 "phrases": [{"text": {"text": long_base, "segments": seg(long_base)},
                              "english": "I went to the park with a friend and played there. " * 6}]})
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#start-btn"); wait_ready(); type_turn(long_said)
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    ok_try = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    ok_answer = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)  # "See your review"
    ok_done = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.click("#tab-conversation"); page.wait_for_timeout(200)
    ok_conv = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    check("very long sentences at 390 px: no sideways scrolling on try, answer, finished, conversation",
          ok_try and ok_answer and ok_done and ok_conv)
    page.set_viewport_size({"width": 1280, "height": 720})
    page.click(".new-btn")

    # ---------- Round 2: the evaluator's fix list ----------
    TWO_WRONG = {
        "fixes": [
            {"kind": "wrong", "said": "すしをたべますた",
             "better": {"text": "すしをたべました", "segments": seg("すしをたべました")},
             "why": "TEST WHY: past tense is ました."},
            {"kind": "wrong", "said": "ラーメンがください",
             "better": {"text": "ラーメンをください", "segments": seg("ラーメンをください")},
             "why": "TEST WHY: the particle is を."},
        ],
        "phrases": [],
    }
    ONE_WRONG = {"fixes": [TWO_WRONG["fixes"][0]], "phrases": []}

    # 1. Space on the focused talk button records (chat and review), and the
    #    release does not also click the button.
    fake_review(TWO_WRONG)
    page.route("**/api/transcribe", lambda r: r.fulfill(json={"text": "すしをたべました"}))
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    page.evaluate("document.getElementById('talk-btn').focus()")
    page.keyboard.down("Space"); page.wait_for_timeout(600)
    chat_rec = page.evaluate("document.getElementById('talk-btn').classList.contains('recording')")
    chat_mics = page.evaluate("window.__liveMics")
    page.keyboard.up("Space")
    page.wait_for_function("document.querySelectorAll('.message.learner').length >= 2", timeout=15000)
    wait_ready()
    check("chat: Space on the focused talk button records and sends the turn",
          chat_rec and chat_mics == 1 and page.locator(".message.learner").count() >= 2)
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)   # fix 1 answer
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)   # -> fix 2 try, focus on talk
    page.evaluate("""() => { window.__talkClicks = 0;
        document.querySelector('#review-right .review-talk-btn').addEventListener('click', () => window.__talkClicks++); }""")
    focused_talk = page.evaluate("document.activeElement.classList.contains('review-talk-btn')")
    page.keyboard.down("Space"); page.wait_for_timeout(600)
    rev_rec = page.evaluate("document.querySelector('#review-right .review-talk-btn').classList.contains('recording')")
    rev_mics = page.evaluate("window.__liveMics")
    page.keyboard.up("Space")
    page.wait_for_selector("#review-right .fix-better", timeout=15000)
    check("review: Space on the focused Hold to talk records after Next fix, release does not click it",
          focused_talk and rev_rec and rev_mics == 1
          and page.evaluate("window.__talkClicks") == 0
          and "すしをたべました" in page.locator("#review-right .fix-heard").inner_text())

    # 2. Show me mid-recording stops the mic and sends no try; Space on Show me
    #    keeps its native job (activates the button, not prevented).
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)   # See your review (last)
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    fake_review(ONE_WRONG)
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.evaluate("""() => { window.__spacePrevented = null;
        window.addEventListener("keydown", (e) => { if (e.code === "Space") window.__spacePrevented = e.defaultPrevented; }); }""")
    page.evaluate("document.querySelector('#review-right .show-btn').focus()")
    page.keyboard.press("Space"); page.wait_for_timeout(400)
    check("Space on Show me keeps its native job (activates it, not prevented)",
          page.evaluate("window.__spacePrevented") is False
          and page.locator("#review-right .fix-better").count() == 1)
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)   # See your review
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.locator("body").click(position={"x": 5, "y": 5})
    tr_before = sum("/api/transcribe" in u for u in requests)
    page.keyboard.down("Space"); page.wait_for_timeout(600)
    mics_during = page.evaluate("window.__liveMics")
    page.click("#review-right .show-btn")
    page.keyboard.up("Space")
    page.wait_for_timeout(1500)
    check("Show me mid-recording stops the mic, clears recording, sends no try",
          mics_during == 1
          and page.evaluate("window.__liveMics") == 0
          and sum("/api/transcribe" in u for u in requests) == tr_before
          and page.locator("#review-right .fix-better").count() == 1
          and page.locator("#review-right .fix-heard").count() == 0)
    page.unroute("**/api/transcribe")

    # 3. Space on a tab activates it (native button behavior, not prevented);
    #    Space with no talk available is not prevented either.
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)   # See your review (last)
    sel0 = page.locator("#tab-review").get_attribute("aria-selected")
    page.evaluate("document.getElementById('tab-conversation').focus()")
    page.evaluate("window.__spacePrevented = null")
    page.keyboard.press("Space"); page.wait_for_timeout(200)
    sel1 = page.locator("#tab-conversation").get_attribute("aria-selected")
    prevented_tab = page.evaluate("window.__spacePrevented")
    page.evaluate("document.activeElement.blur()")
    page.evaluate("window.__spacePrevented = null")
    page.keyboard.press("Space"); page.wait_for_timeout(200)
    prevented_body = page.evaluate("window.__spacePrevented")
    check("Space on a tab activates it (native button job, not prevented)",
          sel0 == "true" and sel1 == "true" and prevented_tab is False)
    check("Space with no talk available is not prevented (finished page, body focus)",
          prevented_body is False)

    # 4. Focus moves only when the element that had it disappears; focus is
    #    never lost to <body>.
    page.evaluate("""() => { window.__origFetch = window.fetch; window.fetch = async (u, o) => {
        if (!String(u).includes('/api/review')) return window.__origFetch(u, o);
        const res = await window.__origFetch(u, { ...o, signal: undefined });
        const body = await res.text();
        await new Promise(r => setTimeout(r, 1500));
        return new Response(body, { status: res.status, headers: res.headers }); }; }""")
    fake_review(ONE_WRONG)
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review()
    # Focus the Skip review button on the waiting page; it disappears when the
    # fix step arrives, so focus must move somewhere sensible (not body).
    page.evaluate("document.querySelector('.skip-review-btn').focus()")
    page.wait_for_selector("#review-left .steps", timeout=15000)
    focus_after_fix = page.evaluate("document.activeElement.id || document.activeElement.className")
    page.click("#review-desk .skip-to-review-btn"); page.wait_for_timeout(300)
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review()
    page.evaluate("document.querySelector('.skip-review-btn').focus()")
    page.wait_for_selector("#review-left .steps", timeout=15000)
    focus_after_skip = page.evaluate("document.activeElement.id || document.activeElement.className")
    check("waiting -> fix moves focus off the disappearing button (never to body)",
          focus_after_fix == "fix-page" and focus_after_skip == "fix-page",
          f"focus -> {focus_after_fix}, {focus_after_skip}")
    fake_review({"fixes": [], "phrases": []})
    if page.locator("#review-desk .skip-to-review-btn").count() > 0:
        page.click("#review-desk .skip-to-review-btn")
        page.wait_for_timeout(300)
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review()
    page.evaluate("document.querySelector('.skip-review-btn').focus()")
    page.wait_for_selector("#review-left .no-fixes", timeout=15000)
    check("a 0-fix arrival moves focus to the review's heading",
          page.evaluate("document.activeElement.id") == "review-heading")
    page.evaluate("() => { window.fetch = window.__origFetch; }")
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")

    # 5. Whitespace-only praise renders no box; a real praise renders trimmed.
    fake_review({**ONE_WRONG, "praise": {"said": "   ", "why": "   "}})
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.click("#review-desk .skip-to-review-btn"); page.wait_for_timeout(300)
    check("whitespace-only praise renders no box", page.locator("#review-left .praise-said").count() == 0)
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    fake_review({**ONE_WRONG, "praise": {"said": " 友達と話しました。 ", "why": " Good. "}})
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.click("#review-desk .skip-to-review-btn"); page.wait_for_timeout(300)
    check("a real praise shows, trimmed",
          page.locator("#review-left .praise-said").count() == 1
          and page.locator("#review-left .praise-said").inner_text() == "友達と話しました。"
          and page.locator("#review-left .praise-why").inner_text() == "Good.")

    # 6. The Cloud notice (visible: the server has a key, so the page starts on
    #    Cloud) is visible, readable, and does not cover the book or tabs.
    notice_box = page.evaluate("""() => {
        const n = document.getElementById('review-provider-notice');
        const nr = n.getBoundingClientRect();
        const book = document.getElementById('review-book').getBoundingClientRect();
        const tabs = document.getElementById('review-tabs').getBoundingClientRect();
        return { visible: !n.hidden && nr.width > 0,
                 aboveBook: nr.bottom <= book.top + 1,
                 atBookEdge: Math.abs(nr.left - book.left) <= 2,
                 clearOfTabs: tabs.width === 0 || nr.bottom <= tabs.top || nr.right <= tabs.left + 1
                   || nr.right <= document.getElementById('tab-review').getBoundingClientRect().left }; }""")
    check("Cloud notice is visible, readable, above the book, at its left edge, never over the tabs",
          notice_box["visible"] and notice_box["aboveBook"] and notice_box["atBookEdge"] and notice_box["clearOfTabs"],
          str(notice_box))

    # 7. Notebook layout: the book keeps one size in every state (point 1) and
    #    the tabs touch its top edge (point 2). Checked with box comparison.
    #    The review view keeps its scroll position across states, and earlier
    #    sections leave it scrolled, so every measurement resets scrollTop
    #    first (the book's place is measured from the top of the page).
    def book_box(with_tabs=False, with_desk=False):
        return page.evaluate("""(opts) => {
            const rv = document.getElementById('review-view');
            rv.scrollTop = 0;
            const b = document.getElementById('review-book').getBoundingClientRect();
            const out = { top: b.top, height: b.height, width: b.width };
            if (opts.tabs) {
                const t = document.getElementById('review-tabs').getBoundingClientRect();
                out.tabsBottom = t.bottom; out.tabsTop = t.top; }
            if (opts.desk) {
                const d = document.getElementById('review-desk').getBoundingClientRect();
                out.deskBottom = d.bottom; out.vh = window.innerHeight; }
            return out; }""", {"tabs": with_tabs, "desk": with_desk})

    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    fake_review(ONE_WRONG)
    page.set_viewport_size({"width": 1440, "height": 900})
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    book_try = book_box()
    rules_try = rules_through_text(page)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    book_answer = book_box()
    rules_answer = rules_through_text(page)
    check("notebook: no ruled line runs through a written line (trying, answer)",
          rules_try[0] >= 3 and rules_answer[0] >= 3 and not rules_try[1] and not rules_answer[1],
          f"try {rules_try}, answer {rules_answer}")
    # Lower window (1280x800): the book takes the height that is left.
    page.set_viewport_size({"width": 1280, "height": 800}); page.wait_for_timeout(250)
    book_answer800 = book_box()
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)  # See your review
    book_done800 = book_box(with_desk=True)
    # Back at 1440x900 for the mockup size and the tabs.
    page.set_viewport_size({"width": 1440, "height": 900}); page.wait_for_timeout(250)
    book_done = book_box(with_tabs=True)
    check("notebook: book keeps one size in trying, answer and finished (688 px at 78 px from the top at 1440x900)",
          abs(book_try["height"] - book_answer["height"]) <= 1
          and abs(book_try["height"] - book_done["height"]) <= 1
          and abs(book_try["top"] - book_done["top"]) <= 1
          and abs(book_done["height"] - 688) <= 2
          and abs(book_done["top"] - 78) <= 2,
          f"try {book_try['height']:.0f}px@{book_try['top']:.0f} answer {book_answer['height']:.0f}px done {book_done['height']:.0f}px@{book_done['top']:.0f}")
    check("notebook: tabs touch the book's top edge (overlap, not floating above)",
          book_done["tabsBottom"] > book_done["top"] + 4
          and book_done["tabsBottom"] < book_done["top"] + 20,
          f"tabs bottom {book_done['tabsBottom']:.0f} book top {book_done['top']:.0f}")
    check("notebook at 1280x800: the book takes the height that is left, same in every state, buttons in view",
          abs(book_answer800["height"] - book_done800["height"]) <= 1
          and abs(book_done800["height"] - 570) <= 2
          and book_done800["deskBottom"] <= book_done800["vh"],
          f"answer {book_answer800['height']:.0f}px done {book_done800['height']:.0f}px desk bottom {book_done800['deskBottom']:.0f}")
    page.set_viewport_size({"width": 1280, "height": 720})

    # 8. Finished page at 1280x800 with praise, two fixes, two phrases and the
    #    Cloud notice: both end buttons fully in view.
    FINISHED_FULL = {
        "fixes": TWO_WRONG["fixes"],
        "phrases": [
            {"text": {"text": "公園を散歩しました。",
                      "segments": [{"text": "公園", "reading": "こうえん"}, {"text": "を散歩しました。", "reading": None}]},
             "english": "I took a walk in the park."},
            {"text": {"text": "天気がよかったです。",
                      "segments": [{"text": "天気", "reading": "てんき"}, {"text": "がよかったです。", "reading": None}]},
             "english": "The weather was nice."},
        ],
        "praise": {"said": "友達と話しました。", "why": "You used と correctly for the person you talked with."},
    }
    if page.locator("#review-right .next-btn").count() > 0:
        page.click("#review-right .next-btn")
        page.wait_for_timeout(300)
    if page.locator(".new-btn").is_visible():
        page.click(".new-btn")
    page.wait_for_selector("#setup-view", state="visible")
    fake_review(FINISHED_FULL)
    page.set_viewport_size({"width": 1280, "height": 800})
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.click("#review-desk .skip-to-review-btn"); page.wait_for_timeout(400)
    end_rect = page.evaluate("""() => {
        const r = document.getElementById('review-desk').getBoundingClientRect();
        return { top: r.top, bottom: r.bottom, h: window.innerHeight,
                 notice: !document.getElementById('review-provider-notice').hidden,
                 praise: !!document.querySelector('#review-left .praise-said') }; }""")
    check("finished page at 1280x800: end buttons fully in view (praise, 2 fixes, 2 phrases, Cloud notice)",
          end_rect["notice"] and end_rect["praise"]
          and end_rect["top"] >= 0 and end_rect["bottom"] <= end_rect["h"], str(end_rect))
    page.screenshot(path=str(ROOT / "experiments" / "results" / "review-page" / "finished-1280x800-full.png"),
                    full_page=True)
    page.set_viewport_size({"width": 1280, "height": 720})
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")

    # End with only romaji goes straight to setup
    page.click("#start-btn"); wait_ready(); type_turn("sushi ga suki desu")
    page.click("#end-btn"); page.wait_for_timeout(500)
    check("End with only romaji goes to setup, no review",
          page.locator("#setup-view").is_visible() and page.locator("#review-view").is_hidden())

    # Real (unfaked) review: returns within the timeout and shows at most 3 fixes
    page.unroute("**/api/review")
    page.click("#start-btn"); wait_ready()
    hold(secs(CLIPS[4]) + 0.4, b64(CLIPS[4]))
    page.wait_for_function("document.querySelectorAll('.message.learner').length >= 1", timeout=90000)
    wait_ready()
    review_bodies.clear()
    end_to_review()
    try:
        page.wait_for_function("document.querySelector('#review-left .steps') || document.querySelector('#review-left .no-fixes')", timeout=120000)
        real_ok = True
    except PlaywrightTimeout:
        real_ok = False
    body = review_bodies[-1] if review_bodies else {}
    check("real review returns within the timeout and shows at most 3 fixes",
          real_ok and len(body.get("fixes", [])) <= 3, f"fixes: {len(body.get('fixes', []))}")

    # Real leave-early: start a real review, leave while it is in flight (Skip
    # review while waiting), then Try this scenario again; the new opening line
    # is spoken within 10 s and the page aborted the review request.
    # The stand-in cloud answers /api/review in ~0.5 s — too fast to leave
    # mid-flight — so the real request is held at the route layer for a
    # deterministic in-flight window. It still goes to the real endpoint when
    # released below; if the page failed to abort it, the late real answer
    # would arrive and no requestfailed would be recorded.
    leave_review()  # leave the real review page (fix step or finished) for setup
    page.wait_for_selector("#setup-view", state="visible")
    page.click("#start-btn"); wait_ready()
    hold(secs(CLIPS[5]) + 0.4, b64(CLIPS[5]))
    page.wait_for_function("document.querySelectorAll('.message.learner').length >= 1", timeout=90000)
    wait_ready()
    failed_before = len(failed_requests)
    held_review = {}

    def hold_real_review(route):
        held_review["route"] = route  # deliberately left pending

    page.route("**/api/review", hold_real_review)
    end_to_review()
    page.wait_for_timeout(1000)
    left_while_waiting = page.is_visible(".skip-review-btn")
    if left_while_waiting:
        try:
            page.click(".skip-review-btn", timeout=4000)  # leaving while the review is in flight
        except PlaywrightTimeout:
            left_while_waiting = False  # it arrived in that instant; walk out below
    # Release the held request: an aborted request has already failed with
    # net::ERR_ABORTED; a live one now reaches the real endpoint.
    if "route" in held_review:
        try:
            held_review["route"].continue_()
        except Exception:
            pass  # already aborted and failed
    page.unroute("**/api/review")
    if not page.is_visible(".again-btn"):
        # the review arrived before we left: walk out through the page's own
        # controls to a page with the end buttons (the abort check below then
        # reports that no in-flight request was aborted)
        for _ in range(20):
            if page.is_visible(".again-btn"):
                break
            try:
                if page.is_visible(".skip-review-btn"):
                    page.click(".skip-review-btn", timeout=2000)
                elif page.locator("#review-desk .skip-to-review-btn").count() > 0:
                    page.click("#review-desk .skip-to-review-btn", timeout=2000)
                elif page.locator("#review-right .next-btn").count() > 0:
                    page.click("#review-right .next-btn", timeout=2000)
                else:
                    page.wait_for_timeout(300)
                    continue
            except PlaywrightTimeout:
                pass
            page.wait_for_timeout(150)
    page.wait_for_timeout(300)
    plays0 = page.evaluate("window.__plays")
    t0 = time.time()
    page.click(".again-btn")
    page.wait_for_function(f"window.__plays > {plays0}", timeout=10000)
    opening_s = time.time() - t0
    check("real leave-early: Try this scenario again speaks the new opening line within 10 s",
          opening_s <= 10, f"{opening_s:.1f} s")
    check("real leave-early: the page aborted the /api/review request",
          left_while_waiting and any("/api/review" in u for u in failed_requests[failed_before:]),
          f"left while waiting: {left_while_waiting}; " + "; ".join(failed_requests[failed_before:][:2]))

    # ---------- Notebook review (spec 2026-12-30, job 1) ----------
    # The review screen is now an open notebook: the place picture behind
    # (blurred, dimmed), two paper pages in a blue cover, tabs "Review" and
    # "Conversation" on the finished page, buttons under the book. The red pen
    # strikes the wrong part (<del> + SVG wavy line) and writes the right part
    # above it in red (<ins>).

    # The leave-early check above ends on the chat view (Try this scenario
    # again); the notebook flows below start from setup.
    end_to_setup()
    page.wait_for_selector("#setup-view", state="visible")

    # --- Red pen: replacement, deletion, insertion, two-lines ---
    PEN_FIXES = {
        "fixes": [
            # replacement: を struck, に written above
            {"kind": "wrong", "said": "こうえんをいきました。",
             "better": {"text": "こうえんにいきました。", "segments": seg("こうえんにいきました。")},
             "why": "TEST WHY: replacement"},
            # deletion: です struck, nothing above
            {"kind": "wrong", "said": "みずをくださいです。",
             "better": {"text": "みずをください。", "segments": seg("みずをください。")},
             "why": "TEST WHY: deletion"},
            # insertion: に written above the gap, nothing struck
            {"kind": "wrong", "said": "こうえんいきました。",
             "better": {"text": "こうえんにいきました。", "segments": seg("こうえんにいきました。")},
             "why": "TEST WHY: insertion"},
            # two-lines: more than half changed
            {"kind": "wrong", "said": "あいうえお",
             "better": {"text": "かきくけこ", "segments": seg("かきくけこ")},
             "why": "TEST WHY: two-lines"},
        ],
        "phrases": [],
    }
    fake_review(PEN_FIXES)
    page.click("#start-btn"); wait_ready(); type_turn("こうえんをいきました。")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)

    # Fix 1: replacement — click Show me to reveal the red pen, then check
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    check("notebook red pen: replacement has del, ins and strike SVG",
          page.locator("#review-left .fix-said del").count() == 1
          and page.locator("#review-left .fix-said ins").count() == 1
          and page.locator("#review-left .fix-said .strike").count() == 1
          and page.locator("#review-left .fix-said ins").inner_text() == "に",
          f"del={page.locator('#review-left .fix-said del').count()} "
          f"ins={page.locator('#review-left .fix-said ins').count()} "
          f"strike={page.locator('#review-left .fix-said .strike').count()}")

    # Red text must not overlap its neighbours: compare bounding boxes.
    overlap = page.evaluate("""() => {
        const ins = document.querySelector("#review-left .fix-said ins");
        const del = document.querySelector("#review-left .fix-said del");
        if (!ins || !del) return "missing";
        const ir = ins.getBoundingClientRect();
        const dr = del.getBoundingClientRect();
        // The ins sits above the del; they may touch but the ins must not
        // overlap the text before or after the del.
        const line = document.querySelector("#review-left .fix-said");
        const lr = line.getBoundingClientRect();
        // Check the ins stays within the line's horizontal bounds
        return ir.left >= lr.left - 1 && ir.right <= lr.right + 1 ? "ok" : `ins ${ir.left}-${ir.right} vs line ${lr.left}-${lr.right}`;
    }""")
    check("notebook red pen: red text stays within the line (no overlap with neighbours)", overlap == "ok", overlap)

    # Screen reader gets the full better sentence once
    check("notebook red pen: screen reader gets the full better sentence",
          page.locator("#review-left .fix-said .visually-hidden").count() >= 1
          and "こうえんにいきました。" in page.locator("#review-left .fix-said .visually-hidden").first.inner_text())

    # Fix 2: deletion — next fix, Show me, then check
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    check("notebook red pen: deletion has del and strike, no ins",
          page.locator("#review-left .fix-said del").count() == 1
          and page.locator("#review-left .fix-said .strike").count() == 1
          and page.locator("#review-left .fix-said ins").count() == 0)

    # Fix 3: insertion — next fix, Show me, then check
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    check("notebook red pen: insertion has gap with ins, no del",
          page.locator("#review-left .fix-said .pen-gap ins").count() == 1
          and page.locator("#review-left .fix-said del").count() == 0
          and page.locator("#review-left .fix-said .pen-gap ins").inner_text() == "に")

    # Fix 4: two-lines — next fix, Show me, then check.
    # Point 8: do NOT strike the learner's sentence; show it small and grey.
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    check("notebook red pen: two-lines shows said small and grey (NOT struck), better under",
          page.locator("#review-left .fix-said.pen-two-lines").count() == 1
          and page.locator("#review-left .fix-said.pen-two-lines .said-small").count() == 1
          and page.locator("#review-left .fix-said.pen-two-lines del").count() == 0
          and page.locator("#review-left .fix-said.pen-two-lines .better-line").count() == 1)

    # --- Point 6: red pen spacing ---
    # A deletion has no gap around it; the red word is larger than the sentence
    # (1.12em); the struck part is widened only when the red text is wider.
    # (Checked on fix 1 = replacement, fix 2 = deletion from PEN_FIXES above.)
    # Go back to fix 1's answer to measure.
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)  # See your review
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    fake_review(PEN_FIXES)
    page.click("#start-btn"); wait_ready(); type_turn("こうえんをいきました。")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    pen_geom = page.evaluate("""() => {
        const ins = document.querySelector("#review-left .fix-said ins");
        const del = document.querySelector("#review-left .fix-said del");
        const mark = document.querySelector("#review-left .fix-said .pen-mark");
        if (!ins || !del || !mark) return null;
        const ir = ins.getBoundingClientRect(), dr = del.getBoundingClientRect();
        const cs = getComputedStyle(ins), csd = getComputedStyle(del);
        return { insFont: parseFloat(cs.fontSize), delFont: parseFloat(csd.fontSize),
                 insWidth: ir.width, delWidth: dr.width,
                 markPadding: parseFloat(getComputedStyle(mark).paddingLeft),
                 hasWide: mark.classList.contains("wide") }; }""")
    check("notebook red pen: red word is larger than the sentence (1.12em)",
          pen_geom and pen_geom["insFont"] > pen_geom["delFont"] * 1.05,
          str(pen_geom))
    # Fix 2 = deletion: no gap around the struck part
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)
    del_geom = page.evaluate("""() => {
        const mark = document.querySelector("#review-left .fix-said .pen-mark");
        if (!mark) return null;
        return { padding: parseFloat(getComputedStyle(mark).paddingLeft),
                 hasWide: mark.classList.contains("wide") }; }""")
    check("notebook red pen: deletion has no gap around the struck part",
          del_geom and del_geom["padding"] == 0 and not del_geom["hasWide"],
          str(del_geom))
    # Walk the remaining fixes (3 and 4) to the finished page.
    for _ in range(8):
        if page.is_visible(".new-btn"):
            break
        if page.is_visible("#review-right .show-btn"):
            page.click("#review-right .show-btn")
        elif page.is_visible("#review-right .next-btn"):
            page.click("#review-right .next-btn")
        page.wait_for_timeout(300)

    # --- Tabs by mouse and keyboard (we are on the finished page) ---
    check("notebook tabs: visible on finished page",
          page.locator("#review-tabs").is_visible()
          and page.locator("#tab-review").get_attribute("aria-selected") == "true"
          and page.locator("#tab-conversation").get_attribute("aria-selected") == "false")
    page.click("#tab-conversation"); page.wait_for_timeout(200)
    check("notebook tabs: mouse click switches to Conversation",
          page.locator("#tab-conversation").get_attribute("aria-selected") == "true"
          and page.locator(".conv-line").count() >= 1)
    page.evaluate("document.getElementById('tab-conversation').focus()")
    page.keyboard.press("ArrowLeft"); page.wait_for_timeout(200)
    check("notebook tabs: ArrowLeft switches back to Review",
          page.locator("#tab-review").get_attribute("aria-selected") == "true")
    page.keyboard.press("ArrowRight"); page.wait_for_timeout(200)
    check("notebook tabs: ArrowRight switches to Conversation",
          page.locator("#tab-conversation").get_attribute("aria-selected") == "true")

    # --- Point 9: conversation lines sit on the ruled lines ---
    # Each .conv-line box is exactly one rule pitch tall (no drift), "You"/
    # "Tutor" share the baseline of their sentence (measured with a zero-size
    # inline-block probe, whose bottom edge sits on the baseline), and the
    # text is 22 px at desktop width.
    conv_geom = page.evaluate("""() => {
        const lines = [...document.querySelectorAll("#review-view .conv-line")];
        if (!lines.length) return { err: "no conv lines" };
        const pg = lines[0].closest(".pg") || document.getElementById("review-left");
        const ruleH = parseFloat(getComputedStyle(pg).getPropertyValue("--rule-h")) || 40;
        const baselineOf = (el) => {
            // Prepend, not append: a wrapped sentence must be measured on its
            // FIRST line (the row's baseline), not its last.
            const s = document.createElement("span");
            s.style.cssText = "display:inline-block;width:0;height:0;vertical-align:baseline";
            el.prepend(s);
            const b = s.getBoundingClientRect().bottom;
            s.remove();
            return b;
        };
        const bad = [];
        for (const ln of lines) {
            const r = ln.getBoundingClientRect();
            const who = ln.querySelector(".conv-who"), txt = ln.querySelector(".conv-text");
            if (!who || !txt) { bad.push("missing who/text"); continue; }
            if (getComputedStyle(ln).alignItems !== "baseline") bad.push("align not baseline");
            const fs = parseFloat(getComputedStyle(txt).fontSize);
            if (Math.abs(fs - 22) > 0.6) bad.push(`font ${fs}`);
            const ratio = r.height / ruleH;
            if (Math.abs(ratio - Math.round(ratio)) > 0.05)
                bad.push(`height ${r.height.toFixed(1)} not a multiple of rule ${ruleH}`);
            if (Math.abs(baselineOf(who) - baselineOf(txt)) > 1)
                bad.push("who/text baselines differ");
        }
        return { n: lines.length, ruleH, bad: bad.slice(0, 3) };
    }""")
    check("notebook conversation: each line sits on a rule, who/text share the baseline, 22 px",
          conv_geom.get("n", 0) >= 1 and not conv_geom.get("bad") and not conv_geom.get("err"),
          str(conv_geom))
    page.click("#tab-review"); page.wait_for_timeout(200)

    # --- Ruled lines never cross text ---
    lines_n, crossed = rules_through_text(page)
    check("notebook: no ruled line runs through a written line (finished)",
          lines_n >= 5 and not crossed, f"{lines_n} lines, {crossed}")

    # --- Room background: missing picture falls back gracefully ---
    # Block the scene images. The app still sets the url, but a background
    # image that fails to load draws nothing, so the plain page background
    # (body's --bg) shows and the text stays readable.
    scene_failed = []
    page.on("requestfailed", lambda r: scene_failed.append(r.url) if "/scenes/" in r.url else None)
    page.route("**/scenes/*.webp", lambda r: r.abort())
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")
    fake_review({"fixes": [], "phrases": []})
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector("#review-left .no-fixes", timeout=15000)
    page.wait_for_timeout(500)
    heading_visible = page.locator("#review-heading").is_visible()
    plain_bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    check("notebook: missing place picture → plain background, text still readable",
          heading_visible and any("/scenes/" in u for u in scene_failed)
          and plain_bg not in ("rgba(0, 0, 0, 0)", "transparent"),
          f"failed={scene_failed[:1]} bodyBg={plain_bg}")
    page.unroute("**/scenes/*.webp")
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")

    # --- 390 px: no sideways scrolling on any review state ---
    # Point 7: 。、 never start a new line. Walk every character's box; when
    # the top jumps to a new line, that line's first character must not be
    # 。 or 、. Red-pen insertions (ins), furigana (rt/rp) and the strike SVG
    # float above the line and are skipped.
    WRAP_JS = """() => {
        const roots = [...document.querySelectorAll(
            "#review-view .fix-said, #review-view .li-said, #review-view .praise-said, #review-view .conv-text, #review-view .fix-better")];
        const bad = [];
        let chars = 0, seen = 0;
        for (const el of roots) {
            if (!el.getBoundingClientRect().height) continue;
            seen++;
            const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, {
                acceptNode: (n) => (n.parentElement && n.parentElement.closest("ins, rt, rp, svg"))
                    ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
            let lineTop = null, node;
            while ((node = walker.nextNode())) {
                const t = node.textContent;
                for (let i = 0; i < t.length; i++) {
                    const ch = t[i];
                    if (ch === " " || ch === "\\n" || ch === "　") continue;
                    const rg = document.createRange();
                    rg.setStart(node, i); rg.setEnd(node, i + 1);
                    const rect = rg.getBoundingClientRect();
                    if (!rect.height) continue;
                    chars++;
                    const top = Math.round(rect.top);
                    if (lineTop === null) { lineTop = top; continue; }
                    if (Math.abs(top - lineTop) > 2) {
                        if (ch === "。" || ch === "、")
                            bad.push(ch + " starts a line in " + el.textContent.slice(0, 20));
                        lineTop = top;
                    }
                }
            }
        }
        return { roots: seen, chars, bad: bad.slice(0, 3) };
    }"""
    def wrap_ok(res):
        return res and res["roots"] >= 1 and res["chars"] > 0 and not res["bad"]

    fake_review(TWO_FIXES)
    rules_390 = []
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    end_to_review(); page.wait_for_selector("#review-left .steps", timeout=15000)
    ok_try = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    wrap_try = page.evaluate(WRAP_JS); rules_390.append(rules_through_text(page))
    page.click("#review-right .show-btn"); page.wait_for_timeout(300)  # fix 1 answer
    ok_answer = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    wrap_answer = page.evaluate(WRAP_JS); rules_390.append(rules_through_text(page))
    # Fix 2 is misheard: no try step, the answer shows at once.
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)
    wrap_answer2 = page.evaluate(WRAP_JS); rules_390.append(rules_through_text(page))
    page.click("#review-right .next-btn"); page.wait_for_timeout(300)  # See your review
    ok_done = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    wrap_done = page.evaluate(WRAP_JS); rules_390.append(rules_through_text(page))
    page.click("#tab-conversation"); page.wait_for_timeout(200)
    ok_conv = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    wrap_conv = page.evaluate(WRAP_JS); rules_390.append(rules_through_text(page))
    check("notebook 390px: no ruled line runs through a written line (every state)",
          all(n >= 2 and not bad for n, bad in rules_390), str(rules_390))
    check("notebook 390px: 。、 never start a new line (try, answer, finished, conversation)",
          wrap_ok(wrap_try) and wrap_ok(wrap_answer) and wrap_ok(wrap_answer2)
          and wrap_ok(wrap_done) and wrap_ok(wrap_conv),
          f"try={wrap_try} answer={wrap_answer} answer2={wrap_answer2} done={wrap_done} conv={wrap_conv}")
    # Pages stacked (one under the other), no spine shadow in the middle
    stacked = page.evaluate("""() => {
        const l = document.getElementById("review-left").getBoundingClientRect();
        const r = document.getElementById("review-right").getBoundingClientRect();
        return r.top >= l.bottom - 5;
    }""")
    check("notebook 390px: no sideways scrolling on try, answer, finished, conversation",
          ok_try and ok_answer and ok_done and ok_conv,
          f"try={ok_try} answer={ok_answer} done={ok_done} conv={ok_conv}")
    check("notebook 390px: pages stacked one under the other", stacked)
    page.set_viewport_size({"width": 1280, "height": 720})
    page.click(".new-btn"); page.wait_for_selector("#setup-view", state="visible")

    # ---------- Your own .vrm (plan 4 task 5), through the real file picker ----------
    OWN_FAILED = "That file couldn't be loaded as a VRM avatar. Using the default."
    pc = browser.new_context(); pick = pc.new_page(); pick_errors = []
    pick.on("pageerror", lambda e: pick_errors.append(str(e)))
    pick.add_init_script(INIT)
    pick.route("**/api/mood", lambda r: r.fulfill(json={"mood": "happy"}))
    pick.goto(URL)
    # The credit is written asynchronously (the saved-avatar load settles after
    # goto), so wait for its text first; the assertion itself is unchanged.
    try:
        pick.wait_for_function(
            "() => document.getElementById('avatar-credit').textContent.includes('Student by HH')",
            timeout=10000)
    except PlaywrightTimeout:
        pass
    check("default avatar credit shown next to the voice credit",
          "Student by HH" in pick.inner_text("footer"))

    def pick_file(files):
        pick.set_input_files("#avatar-file", files)

    def pick_name_is(text, timeout=30000):
        try:
            pick.wait_for_function("t => document.getElementById('avatar-name').textContent === t", arg=text, timeout=timeout)
            return True
        except PlaywrightTimeout:
            return False

    def start_chat():
        pick.click("#start-btn")
        pick.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
        pick.wait_for_function("!document.getElementById('talk-btn').disabled", timeout=90000)
        pick.wait_for_function("!window.__lastAudio || window.__lastAudio.paused || window.__lastAudio.ended", timeout=60000)

    def leave_chat():
        pick.click("#end-btn")
        if pick.is_visible("#review-view"):
            pick.click(".new-btn")

    picked_exprs = {}
    for n, (name, path) in enumerate(AVATARS):
        if n == 0:
            continue  # the default is what the page starts with
        # The picker's option opens the file chooser; the file goes into #avatar-file
        with pick.expect_file_chooser() as fc:
            pick.select_option("#avatar-select", "load")
        fc.value.set_files(str(path))
        pick_name_is(path.name)
        start_chat()
        exprs = set(pick.evaluate("window.__avatar.expressions()"))
        picked_exprs[n] = exprs
        pick.evaluate(SAMPLE_SPEECH)
        pick.fill("#message-input", "すしがすきです。"); pick.keyboard.press("Enter")
        res = pick.evaluate("window.__sample")
        ok = res is not None and res["maxMouth"] > 0.2 and (res["maxHappy"] > 0.3 or "happy" not in exprs) \
            and not set(res["keys"]) - exprs
        check(f"[{name}] loaded through the file picker: lip sync and a faked mood move its weights", ok,
              f"mouth {res and round(res['maxMouth'], 2)}, happy {res and round(res['maxHappy'], 2)}")
        leave_chat()
        pick.reload()
        pick_name_is(path.name)
        start_chat()
        again = set(pick.evaluate("window.__avatar.expressions()"))
        check(f"[{name}] still in use after a reload", pick.input_value("#avatar-select") == "own" and again == exprs)
        leave_chat()
    check("test avatar (c) with missing expressions: no page errors", not pick_errors, "; ".join(pick_errors[:2]))

    pick_file({"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello"})
    check("a .txt file → 'Pick a .vrm file' message",
          pick_name_is("Pick a .vrm file (VRoid Studio and most VTuber tools export it).", timeout=5000),
          pick.inner_text("#avatar-name"))
    # Playwright can't hand over more than 50 MB from memory: a sparse 101 MB file on disk instead
    with tempfile.TemporaryDirectory() as tmp:
        huge = Path(tmp) / "huge.vrm"
        with huge.open("wb") as f:
            f.truncate(101 * 1024 * 1024)
        pick_file(str(huge))
    check("a 101 MB file → 'too big' message",
          pick_name_is("That file is too big (over 100 MB). Pick a smaller .vrm.", timeout=15000),
          pick.inner_text("#avatar-name"))

    pick_file({"name": "broken.vrm", "mimeType": "application/octet-stream", "buffer": os.urandom(200_000)})
    shown = pick_name_is(OWN_FAILED)
    # The app clears the saved avatar before showing the failure message, so the
    # reload below already finds empty storage. The credit is written
    # asynchronously after the reload (the default avatar and the stage load
    # first), so wait for its text, not a fixed delay.
    pick.reload()
    try:
        pick.wait_for_function(
            "() => document.getElementById('avatar-credit').textContent.includes('Student by HH')",
            timeout=10000)
    except PlaywrightTimeout:
        pass
    check("a broken .vrm → fallback message, and the default is back (also after a reload)",
          shown and pick.input_value("#avatar-select") == "default" and pick.inner_text("#avatar-name") == ""
          and "Student by HH" in pick.inner_text("#avatar-credit"))

    # A VRM with no expressions at all (Review Focus 3): shows, nothing throws, the chat works
    # Made from the pixiv model: the default avatar's licence does not allow changing its file.
    bare = without_expressions(AVATARS[1][1].read_bytes())
    errors0 = len(pick_errors)
    pick_file({"name": "no-expressions.vrm", "mimeType": "application/octet-stream", "buffer": bare})
    pick_name_is("no-expressions.vrm")
    start_chat()
    exprs = pick.evaluate("window.__avatar.expressions()")
    pick.evaluate(SAMPLE_SPEECH)
    pick.fill("#message-input", "ねこがすきです。"); pick.keyboard.press("Enter")
    res = pick.evaluate("window.__sample")
    share = page.evaluate(DRAWN_SHARE, b64(pick.locator("#avatar-canvas").screenshot()))
    check("a VRM with no expressions: shows, no weights written, no page errors, the chat works",
          exprs == [] and res is not None and res["keys"] == [] and share > 0.05 and len(pick_errors) == errors0,
          f"expressions {exprs}, drawn {share:.0%}, errors {pick_errors[errors0:][:2]}")
    leave_chat()

    def shows_within(expected, secs=30):
        """True once the drawn model's expressions equal expected (loads settle in order)."""
        try:
            pick.wait_for_function("e => { const x = window.__avatar.expressions(); return x && x.length === e.length && e.every(k => x.includes(k)); }",
                                   arg=sorted(expected), timeout=secs * 1000)
            return True
        except PlaywrightTimeout:
            return False

    # PR #31 review: pick a file, then Default before it has finished loading → the default shows
    default_exprs = set(page.evaluate("window.__avatar.expressions()"))  # the main page draws the default now
    pick_file(str(AVATARS[HEAVIEST_PICK][1])); pick.select_option("#avatar-select", "default")
    pick.wait_for_timeout(300); start_chat()
    check("pick a .vrm, then Default before it loaded → the default shows and stays chosen",
          shows_within(default_exprs) and pick.input_value("#avatar-select") == "default", pick.inner_text("#avatar-name"))
    leave_chat()

    # The default avatar's credit only while the avatar is on
    pick.select_option("#avatar-toggle", "off")
    off_credit = pick.inner_text("#avatar-credit")
    pick.select_option("#avatar-toggle", "on")
    check("default avatar credit hidden with Avatar off, back with it on",
          off_credit == "" and "Student by HH" in pick.inner_text("#avatar-credit"), repr(off_credit))
    pc.close()

    # PR #31 review: Start pressed while a picked .vrm is still loading (first conversation of a
    # visit, no avatar yet) → the picked model is drawn, not the default
    pc = browser.new_context(); pick = pc.new_page(); pick.add_init_script(INIT); pick.goto(URL)
    pick.set_input_files("#avatar-file", str(AVATARS[HEAVIEST_PICK][1]))
    pick.click("#start-btn")
    pick.wait_for_function("window.__avatar && window.__avatar.ready()", timeout=60000)
    check("Start while a picked .vrm is still loading → the picked model is drawn",
          picked_exprs[HEAVIEST_PICK] != default_exprs and shows_within(picked_exprs[HEAVIEST_PICK]), str(pick.evaluate("window.__avatar.expressions()"))[:80])
    pc.close()

    # ---------- Local/Cloud choice (Plan 7 Task 3) ----------
    # Cloud is faked through /api/health and the LLM routes; no real provider is called.
    def cloud_page(available):
        c = browser.new_context()
        pg = c.new_page()
        pg.add_init_script(INIT)
        serve_avatars(pg)
        pg.route("**/api/health", lambda r: r.fulfill(json={"cloud_available": available, "cloud_host": "cloud.example.com"}))
        return c, pg

    # No key on the server: Cloud is disabled with the plain hint, and Local is chosen.
    c_no, pg_std = cloud_page(False)
    pg_std.goto(URL)
    pg_std.wait_for_timeout(1000)
    no_key = pg_std.evaluate("""() => ({ value: document.getElementById('provider').value,
        disabled: document.querySelector('#provider option[value="cloud"]').disabled,
        hint: document.getElementById('provider-hint').textContent,
        noticeHidden: document.getElementById('provider-notice').hidden })""")
    check("cloud not set up: the Cloud option is disabled with a plain hint, Local chosen",
          no_key["value"] == "local" and no_key["disabled"] and "TUTOR_CLOUD_API_KEY" in no_key["hint"]
          and "TUTOR_CLOUD_MODEL" in no_key["hint"] and no_key["noticeHidden"], str(no_key))

    # The "How to set up Cloud" fold-out (spec 2026-12-16): visible and closed
    # while Cloud is unavailable, with the exact block per provider, a working
    # Copy button, and the select-and-copy fallback when the clipboard refuses.
    setup_errors = []
    pg_std.on("pageerror", lambda e: setup_errors.append(str(e)))
    pg_std.click("#model-change-btn")
    help_state = pg_std.evaluate("""() => ({ visible: document.getElementById('cloud-setup-help').checkVisibility(),
        open: document.getElementById('cloud-setup-help').open,
        hint: document.getElementById('provider-hint').textContent })""")
    check("cloud setup help: fold-out shown and closed while Cloud is unavailable, hint names all three variables",
          help_state["visible"] and not help_state["open"]
          and all(v in help_state["hint"] for v in ("TUTOR_CLOUD_BASE_URL", "TUTOR_CLOUD_API_KEY", "TUTOR_CLOUD_MODEL"))
          and "How to set up Cloud" in help_state["hint"], str(help_state))
    pg_std.click("#cloud-setup-help summary")
    pg_std.wait_for_function("document.getElementById('cloud-setup-help').open")

    def setup_block():
        return pg_std.evaluate("document.getElementById('cloud-setup-block').textContent")

    def key_link():
        return pg_std.evaluate("""() => { const a = document.getElementById('cloud-key-link');
            return { href: a.href, target: a.target, rel: a.rel, text: a.textContent }; }""")

    gemini_block = "\n".join([
        'export TUTOR_CLOUD_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"',
        'export TUTOR_CLOUD_API_KEY="your-key-here"',
        'export TUTOR_CLOUD_MODEL="gemini-3.6-flash"',
        "uv run japanese-tutor"])
    gemini_link = key_link()
    check("cloud setup help: Gemini picked shows the exact four-line block and the AI Studio key link",
          setup_block() == gemini_block
          and gemini_link["href"] == "https://aistudio.google.com/apikey"
          and gemini_link["target"] == "_blank" and "noopener" in gemini_link["rel"]
          and "noreferrer" in gemini_link["rel"], repr(gemini_link))
    pg_std.select_option("#cloud-provider-select", "openai")
    openai_link = key_link()
    check("cloud setup help: OpenAI shows its base URL block and key link",
          'TUTOR_CLOUD_BASE_URL="https://api.openai.com/v1"' in setup_block()
          and "your-key-here" in setup_block() and openai_link["href"].startswith("https://")
          and openai_link["target"] == "_blank" and "noopener" in openai_link["rel"], repr(openai_link))
    pg_std.select_option("#cloud-provider-select", "openrouter")
    or_link = key_link()
    check("cloud setup help: OpenRouter shows its base URL block and key link",
          'TUTOR_CLOUD_BASE_URL="https://openrouter.ai/api/v1"' in setup_block()
          and "your-key-here" in setup_block() and or_link["href"].startswith("https://")
          and or_link["target"] == "_blank" and "noopener" in or_link["rel"], repr(or_link))
    pg_std.select_option("#cloud-provider-select", "gemini")

    pg_std.evaluate("""() => { window.__copied = null;
        Object.defineProperty(navigator, 'clipboard', { configurable: true,
          value: { writeText: async (t) => { window.__copied = t; } } }); }""")
    pg_std.click("#cloud-copy-btn")
    pg_std.wait_for_function("window.__copied !== null", timeout=10000)
    copied = pg_std.evaluate("window.__copied")
    copied_label = pg_std.evaluate("document.getElementById('cloud-copy-btn').textContent")
    check("cloud setup help: Copy puts the exact block on the clipboard and says 'Copied'",
          copied == gemini_block and copied_label == "Copied", repr(copied_label))
    pg_std.evaluate("""() => { Object.defineProperty(navigator, 'clipboard', { configurable: true,
        value: { writeText: async () => { throw new Error('denied'); } } }); }""")
    pg_std.click("#cloud-copy-btn")
    pg_std.wait_for_function(
        "document.getElementById('cloud-copy-btn').textContent === 'Select and copy the text'", timeout=10000)
    check("cloud setup help: a refusing clipboard falls back to 'Select and copy the text' and nothing breaks",
          pg_std.evaluate("document.getElementById('cloud-setup-block').textContent") == gemini_block
          and not setup_errors, "; ".join(setup_errors[:2]))
    c_no.close()

    # Junk health (unexpected shape) counts as not set up: fold-out shown.
    c_junk = browser.new_context()
    pg_junk = c_junk.new_page()
    pg_junk.route("**/api/health", lambda r: r.fulfill(json={"unexpected": "shape"}))
    pg_junk.goto(URL)
    pg_junk.wait_for_timeout(1000)
    pg_junk.click("#model-change-btn")
    junk_state = pg_junk.evaluate("""() => ({
        visible: document.getElementById('cloud-setup-help').checkVisibility(),
        disabled: document.querySelector('#provider option[value="cloud"]').disabled })""")
    check("cloud setup help: junk health counts as not set up (fold-out shown, Cloud disabled)",
          junk_state["visible"] and junk_state["disabled"], str(junk_state))
    c_junk.close()

    # Cloud available (faked): the confirm, the notice, the header, then a cloud 4xx.
    c_cl, pg = cloud_page(True)
    clog_errors = []
    pg.on("pageerror", lambda e: clog_errors.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("!document.querySelector('#provider option[value=\"cloud\"]').disabled", timeout=10000)
    hint_on = pg.evaluate("document.getElementById('provider-hint').textContent")
    check("cloud available: Cloud can be chosen and no hint shows", hint_on == "", repr(hint_on))
    help_hidden = pg.evaluate("""() => { const el = document.getElementById('cloud-setup-help');
        return { hidden: el.hidden, visible: el.checkVisibility() }; }""")
    check("cloud setup help: fold-out hidden when Cloud is available",
          help_hidden["hidden"] and not help_hidden["visible"], str(help_hidden))

    setup_notice = pg.locator("#provider-notice").inner_text()
    pg.click("#model-change-btn")
    check("a key on the server: Cloud is chosen by itself and the notice names the host",
          pg.input_value("#provider") == "cloud"
          and pg.locator("#provider-buttons [aria-pressed='true']").inner_text() == "Cloud"
          and setup_notice == "Your conversation text is sent to cloud.example.com. Your voice stays on this computer.",
          repr(setup_notice))

    pg.select_option("#provider", "local")
    check("switching to Local hides the notice",
          pg.input_value("#provider") == "local" and pg.evaluate("document.getElementById('provider-notice').hidden"))
    pg.reload()
    pg.wait_for_function("!document.querySelector('#provider option[value=\"cloud\"]').disabled", timeout=10000)
    check("a reload starts on Cloud again (the choice is not saved)", pg.input_value("#provider") == "cloud")

    # Start pressed before the server has said whether there is a key: the first
    # LLM call waits for the answer, so the conversation begins on Cloud.
    c_slow, slow = cloud_page(True)
    slow.unroute("**/api/health")
    held = []
    slow.route("**/api/health", lambda r: held.append(r))
    first = []
    def slow_chat(route):
        first.append({k.lower(): v for k, v in route.request.headers.items()}.get("x-tutor-provider"))
        route.fulfill(json={"reply": {"text": "はい。", "segments": [{"text": "はい。", "reading": None}]}})
    slow.route("**/api/chat", slow_chat)
    slow.route("**/api/role", lambda r: r.fulfill(json={"role": None}))
    slow.route("**/api/mood", lambda r: r.fulfill(json={"mood": "neutral"}))
    slow.route("**/api/speak", lambda r: r.fulfill(status=503, json={"detail": "off"}))
    slow.goto(URL, wait_until="domcontentloaded")
    slow.click("#start-btn"); slow.wait_for_timeout(700)
    early = list(first)
    held[0].fulfill(json={"cloud_available": True, "cloud_host": "cloud.example.com"})
    slow.wait_for_selector(".message.tutor", timeout=15000)
    check("Start before the Local/Cloud answer: the first call waits and goes to Cloud",
          early == [] and first == ["cloud"], f"early {early}, then {first}")
    c_slow.close()

    seen_headers = {"chat": [], "mood": []}
    def fake_chat(route):
        seen_headers["chat"].append({k.lower(): v for k, v in route.request.headers.items()}.get("x-tutor-provider"))
        route.fulfill(json={"reply": {"text": "そうですね。", "segments": [{"text": "そうですね。", "reading": None}]}})
    def fake_mood(route):
        seen_headers["mood"].append({k.lower(): v for k, v in route.request.headers.items()}.get("x-tutor-provider"))
        route.fulfill(json={"mood": "neutral"})
    pg.route("**/api/chat", fake_chat)
    pg.route("**/api/speak", lambda r: r.fulfill(body=CLIPS[0], content_type="audio/wav"))
    pg.route("**/api/mood", fake_mood)
    pg.route("**/api/role", lambda r: r.fulfill(json={"role": None}))
    pg.click("#start-btn")
    pg.wait_for_selector(".message.tutor", timeout=30000)
    t0 = time.time()
    while time.time() - t0 < 20 and not seen_headers["mood"]:
        pg.wait_for_timeout(200)
    chat_notice = pg.locator("#chat-provider-notice").inner_text()
    check("switch works: /api/chat and /api/mood saw the cloud header, and the notice stays on the chat screen",
          seen_headers["chat"][:1] == ["cloud"] and seen_headers["mood"][:1] == ["cloud"]
          and chat_notice == "Your conversation text is sent to cloud.example.com. Your voice stays on this computer.",
          f"chat {seen_headers['chat']}, mood {seen_headers['mood']}, notice {chat_notice!r}")

    # Back to setup, then Local -> Cloud again.
    pg.click("#end-btn")
    if pg.is_visible("#review-view"):
        pg.click(".new-btn")
    pg.select_option("#provider", "local")
    pg.select_option("#provider", "cloud")
    check("Local -> Cloud again works", pg.input_value("#provider") == "cloud")

    # A cloud 4xx shows the server's plain message.
    pg.unroute("**/api/chat")
    pg.route("**/api/chat", lambda r: r.fulfill(status=400, json={"detail": "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart."}))
    pg.click("#start-btn")
    try:
        pg.wait_for_function(
            "() => document.querySelector('.message.error') && document.querySelector('.message.error').textContent.includes('TUTOR_CLOUD_API_KEY')",
            timeout=20000)
        cloud_err_ok = True
    except PlaywrightTimeout:
        cloud_err_ok = False
    check("cloud 4xx shows the server's plain message", cloud_err_ok,
          pg.locator("#messages").inner_text()[:120].replace("\n", " / "))

    # Ending a Cloud conversation sends the history to /api/review, so the review
    # screen must carry the same privacy notice while that send happens (and must
    # not carry it on Local). The review reply itself is faked.
    pg.unroute("**/api/chat")
    pg.route("**/api/chat", fake_chat)
    pg.route("**/api/review", lambda r: r.fulfill(json={"fixes": [], "phrases": []}))
    if pg.is_visible("#end-btn"):
        pg.click("#end-btn")
    if pg.is_visible("#review-view"):
        pg.click(".new-btn")

    def review_notice_after_end():
        pg.click("#start-btn")
        pg.wait_for_selector(".message.tutor", timeout=30000)
        pg.fill("#message-input", "すしが好きです")
        pg.keyboard.press("Enter")
        pg.wait_for_function(
            "() => document.querySelectorAll('.message.learner').length > 0", timeout=30000)
        pg.click("#end-btn")
        pg.wait_for_selector("#review-view", state="visible")
        pg.wait_for_selector(".no-fixes", timeout=15000)
        return pg.evaluate("""() => { const el = document.getElementById('review-provider-notice');
            return el ? { text: el.textContent, hidden: el.hidden,
                visible: el.checkVisibility ? el.checkVisibility() : !el.hidden } : null; }""")

    cloud_review_notice = review_notice_after_end()
    check("cloud on: End opens the review screen with the privacy notice naming the host",
          bool(cloud_review_notice) and cloud_review_notice["visible"]
          and not cloud_review_notice["hidden"]
          and cloud_review_notice["text"] == "Your conversation text is sent to cloud.example.com. Your voice stays on this computer.",
          repr(cloud_review_notice))
    pg.click(".new-btn")
    pg.select_option("#provider", "local")
    pg.wait_for_timeout(500)
    local_review_notice = review_notice_after_end()
    check("local on: End opens the review screen with no privacy notice",
          local_review_notice is None or local_review_notice["hidden"]
          or local_review_notice["text"] == "", repr(local_review_notice))
    pg.click(".new-btn")
    check("cloud flow: no page errors", not clog_errors, "; ".join(clog_errors[:2]))
    c_cl.close()

    check("no uncaught errors in the page", not page_errors, "; ".join(page_errors[:3]))
    check("no mic left on at the end", page.evaluate("window.__liveMics") == 0)
    browser.close()

good = [t for t in timings if t is not None]
print("\nTIMINGS", json.dumps(timings))
if good:
    print(f"median {statistics.median(good):.0f} ms, slowest {max(good)} ms, fastest {min(good)} ms")
passed = sum(ok for _, ok, _ in results)
print(f"{passed}/{len(results)} checks passed")
sys.exit(0 if passed == len(results) else 1)
