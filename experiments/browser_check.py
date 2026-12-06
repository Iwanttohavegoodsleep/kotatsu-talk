"""Browser check: drives the real page in headless Chromium with a fake microphone.

The mic plays Japanese sentences that VOICEVOX speaks, so spoken turns are repeatable
and nobody has to click through by hand. It checks hold to talk, What I heard, the
tutor's voice, End/Start, speed, the mic-blocked and silence messages, and that the
mic is always turned off; it also times 10 spoken turns (letting go -> reply audio).

Needs the app (uv run japanese-tutor), Ollama and VOICEVOX running, and once:
  uv run playwright install chromium-headless-shell
Usage: uv run python experiments/browser_check.py [URL]   (default http://127.0.0.1:8000/)
Exit code 1 when any check fails. Paste the output into the PR.
"""

import base64
import contextlib
import io
import json
import re
import statistics
import time
import sys
import wave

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


def secs(data: bytes) -> float:
    with wave.open(io.BytesIO(data)) as w:
        return w.getnframes() / w.getframerate()


try:
    CLIPS = [synthesize(s) for s in SENTENCES]
except httpx.HTTPError as e:
    sys.exit(f"Can't make the test speech with VOICEVOX ({e}). Start VOICEVOX (see README) and try again.")


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


# Fake microphone: getUserMedia returns a stream playing window.__clip (base64 WAV), or silence.
# Also track the last played <audio> (did the tutor's voice stop?) and how many mics are live.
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
"""

results, timings, page_errors, console_errors = [], [], [], []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""), flush=True)

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context()
    page = ctx.new_page()
    page.add_init_script(INIT)
    console = []
    page.on("console", lambda m: console.append(m.text))
    page.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
    page.on("pageerror", lambda e: page_errors.append(str(e)))  # uncaught exceptions in the page
    requests = []
    page.on("request", lambda r: requests.append(r.url))

    page.goto(URL)
    page.evaluate("localStorage.clear()")
    page.reload()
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

    def end_to_setup():
        """End; if that opened a review (the chat had a Japanese line), leave it with New."""
        page.click("#end-btn")
        if page.is_visible("#review-view"):
            page.click("#new-btn")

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
        heard = page.locator(".message.learner").last.inner_text() if learner_count() > before else "(none)"
        ms = int(re.findall(r"(\d+)\s*ms", line)[0]) if line else None
        timings.append(ms)
        print(f"turn {i}: {ms} ms | heard: {heard.replace(chr(10), ' / ')}", flush=True)
        check(f"turn {i}: heard something and the reply was spoken", ms is not None and "What I heard" in heard)
        if i == 1:
            check("spoken turn shows 'What I heard'", "What I heard" in heard)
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
    check("timing: median at most 2000 ms (spec: ~1.5 s)", good and statistics.median(good) <= 2000,
          f"median {statistics.median(good):.0f} ms" if good else "no timings")
    check("timing: slowest under 3000 ms (spec)", good and max(good) < 3000, f"slowest {max(good)} ms" if good else "no timings")
    check("no console errors during normal use", not console_errors, "; ".join(console_errors[:3]))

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
    check("typed turn has no 'What I heard' label", "What I heard" not in page.locator(".message.learner").last.inner_text())
    wait_ready()

    # End while speaking stops audio; nothing old is spoken after a new Start
    page.wait_for_function("window.__lastAudio && !window.__lastAudio.paused", timeout=60000)
    page.click("#end-btn"); page.wait_for_timeout(200)
    check("End while speaking stops the audio", page.evaluate("window.__lastAudio.paused"))
    page.click("#new-btn")  # End with Japanese lines opens the review; New goes back to setup
    page.click("#start-btn"); plays0 = page.evaluate("window.__plays")
    page.wait_for_function(f"window.__plays > {plays0}", timeout=60000); page.wait_for_timeout(3000)
    check("after a new Start only the new opening line is spoken", page.evaluate("window.__plays") == plays0 + 1,
          f"plays after Start: {page.evaluate('window.__plays') - plays0}")

    # End during transcription: nothing from the old conversation appears
    wait_ready(); hold(secs(CLIPS[3]) + 0.4, b64(CLIPS[3])); page.click("#end-btn"); page.wait_for_timeout(4000)
    if page.is_visible("#review-view"):
        page.click("#new-btn")  # End opened a review (only if a Japanese line got through); New goes back to setup
    page.click("#start-btn"); page.wait_for_timeout(8000)
    txt = page.locator("#messages").inner_text()
    check("End during transcription: nothing old appears", "What I heard" not in txt, txt[:80].replace("\n", " / "))

    # Speed survives a reload
    page.click("#end-btn"); page.select_option("#speed", "slow"); page.reload()
    check("Slow speed survives a reload", page.input_value("#speed") == "slow")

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
    for api, action in (("chat", "type"), ("speak", "type"), ("transcribe", "talk")):
        page.route(f"**/api/{api}", lambda r: r.fulfill(status=503, json=detail))
        before = msgs().count("TEST ERROR")
        if action == "type":
            page.fill("#message-input", "すしがすきです"); page.keyboard.press("Enter")
        else:
            hold(secs(CLIPS[4]) + 0.4, b64(CLIPS[4]))
        wait_ready(); page.wait_for_timeout(1500)
        ok = msgs().count("TEST ERROR") > before and not page.evaluate("document.getElementById('talk-btn').disabled")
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
    chat_reqs = sum("/api/chat" in u for u in requests)
    tr_reqs = sum("/api/transcribe" in u for u in requests)
    end_to_review()
    page.wait_for_selector(".fix", timeout=15000)
    check("End with Japanese lines shows the review with the first fix",
          page.locator(".fix .fix-kind").inner_text() == "Wrong"
          and page.locator(".fix .fix-said").inner_text() == "すしをたべますた"
          and page.locator(".fix .review-talk-btn").count() == 1
          and page.locator(".fix .show-btn").count() == 1)

    # Try the fix with the space bar (works on the review screen while the try step shows)
    page.evaluate("c => { window.__clip = c; }", b64(CLIPS[4]))
    page.locator("body").click(position={"x": 5, "y": 5})
    page.keyboard.down("Space"); page.wait_for_timeout(1500)
    rec = page.evaluate("document.querySelector('.fix .review-talk-btn').classList.contains('recording')")
    page.keyboard.up("Space")
    check("space bar records a try on the review screen", rec)
    page.wait_for_selector(".fix .fix-better", timeout=90000)
    heard = page.locator(".fix .fix-heard").inner_text()
    check("try → I heard + better + why shown, and the try went to /api/transcribe only",
          heard.strip() != ""
          and "すしをたべました" in page.locator(".fix .fix-better").inner_text()
          and "TEST WHY" in page.locator(".fix .fix-why").inner_text()
          and sum("/api/transcribe" in u for u in requests) == tr_reqs + 1
          and sum("/api/chat" in u for u in requests) == chat_reqs,
          f"heard: {heard.strip()}")

    plays0 = page.evaluate("window.__plays")
    page.click(".fix .play-btn"); page.wait_for_timeout(2500)
    check("fix ▶ plays the better version", page.evaluate("window.__plays") > plays0)

    # Next → the misheard fix: no try step
    page.click(".fix .next-btn"); page.wait_for_timeout(300)
    check("misheard fix has no Hold to talk and shows the misheard text",
          page.locator(".fix .review-talk-btn").count() == 0
          and page.locator(".fix .fix-kind").inner_text() == "Misheard?"
          and "I may have misheard this. Did you mean" in page.locator(".fix").inner_text())
    plays0 = page.evaluate("window.__plays")
    page.click(".fix .play-btn"); page.wait_for_timeout(2500)
    check("misheard ▶ plays", page.evaluate("window.__plays") > plays0)
    page.click(".fix .next-btn"); page.wait_for_timeout(300)
    check("after the last fix the phrases are shown",
          page.locator(".fix").count() == 0 and page.locator(".phrase").count() == 1
          and "It looks delicious." in page.locator(".phrase").inner_text())
    plays0 = page.evaluate("window.__plays")
    page.click(".phrase .play-btn"); page.wait_for_timeout(2500)
    check("phrase ▶ plays", page.evaluate("window.__plays") > plays0)

    # Again → a fresh conversation with the same level and scenario
    page.click("#again-btn")
    page.wait_for_selector("#chat-view", state="visible")
    page.wait_for_function("document.querySelectorAll('#messages .message.tutor').length >= 1", timeout=60000)
    check("Again starts a new conversation with the same level and scenario",
          page.input_value("#level") == "N5" and page.input_value("#scenario") == "ラーメン屋で注文する")
    type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector(".fix", timeout=15000)
    page.click("#new-btn")
    check("New conversation shows setup", page.locator("#setup-view").is_visible() and page.locator("#review-view").is_hidden())

    # Skip while waiting: the review answer is held 3 s in the page (like the slow-reply
    # check above), so the waiting state is visible; after Skip the late answer is dropped.
    page.evaluate("""() => { window.__origFetch = window.fetch; window.fetch = async (u, o) => {
        if (!String(u).includes('/api/review')) return window.__origFetch(u, o);
        const res = await window.__origFetch(u, { ...o, signal: undefined });
        const body = await res.text();
        await new Promise(r => setTimeout(r, 3000));
        return new Response(body, { status: res.status, headers: res.headers }); }; }""")
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review()
    check("while waiting: 'Reviewing your conversation…' and Skip review shown",
          "Reviewing your conversation…" in page.locator("#review-status").inner_text()
          and page.locator("#skip-review-btn").is_visible())
    page.click("#skip-review-btn")
    page.wait_for_timeout(4000)  # the late faked answer has arrived by now
    check("Skip while waiting → end buttons, late answer not shown",
          page.locator("#again-btn").is_visible() and page.locator("#new-btn").is_visible()
          and page.locator(".fix").count() == 0 and page.locator("#review-body").inner_text().strip() == "")
    page.click("#new-btn")
    check("back at setup after New", page.locator("#setup-view").is_visible())

    # Leaving via Again also drops a late answer (Review Focus 4)
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review(); page.wait_for_timeout(300)
    page.click("#again-btn"); page.wait_for_selector("#chat-view", state="visible")
    page.wait_for_timeout(4000)
    check("leaving via Again drops the late review answer",
          page.locator("#review-view").is_hidden() and page.locator(".fix").count() == 0)

    # Review 503 → its detail shown with the end buttons
    page.evaluate("() => { window.fetch = window.__origFetch; }")
    fake_review({"detail": "TEST REVIEW ERROR: the review service is down."}, status=503)
    type_turn("みずをください")
    end_to_review(); page.wait_for_timeout(1000)
    check("review 503 → its detail shown, end buttons visible, skip hidden",
          "TEST REVIEW ERROR" in page.locator("#review-status").inner_text()
          and page.locator("#again-btn").is_visible() and page.locator("#skip-review-btn").is_hidden())
    page.click("#new-btn")

    # 0 fixes → "Nothing to fix this time."
    fake_review({"fixes": [], "phrases": [{"text": {"text": "またあした", "segments": seg("またあした")}, "english": "See you tomorrow."}]})
    page.click("#start-btn"); wait_ready(); type_turn("すしがすきです")
    end_to_review(); page.wait_for_selector(".no-fixes", timeout=15000)
    check("0 fixes → 'Nothing to fix this time.' plus phrases",
          "Nothing to fix this time." in page.locator("#review-body").inner_text() and page.locator(".phrase").count() == 1)

    # ▶ then leave at once (PR #23 review): /api/speak is held 1.5 s in the page; the late
    # audio must not play on the setup screen.
    page.evaluate("""() => { window.__origFetch = window.fetch; window.fetch = async (u, o) => {
        const res = await window.__origFetch(u, o);
        if (String(u).includes('/api/speak')) await new Promise(r => setTimeout(r, 1500));
        return res; }; }""")
    plays0 = page.evaluate("window.__plays")
    page.click(".phrase .play-btn"); page.wait_for_timeout(200)
    page.click("#new-btn"); page.wait_for_timeout(2500)
    check("▶ then New at once: the late audio is not played",
          page.evaluate("window.__plays") == plays0, f"plays after leaving: {page.evaluate('window.__plays') - plays0}")
    page.evaluate("() => { window.fetch = window.__origFetch; }")

    # Show me skips the try (no /api/transcribe call)
    fake_review({"fixes": [{"kind": "awkward", "said": "すしをたべますた",
                            "better": {"text": "すしをたべました", "segments": seg("すしをたべました")},
                            "why": "TEST WHY: awkward"}], "phrases": []})
    page.click("#start-btn"); wait_ready(); type_turn("すしをたべますた")
    end_to_review(); page.wait_for_selector(".fix", timeout=15000)
    tr_reqs = sum("/api/transcribe" in u for u in requests)
    page.click(".fix .show-btn"); page.wait_for_timeout(500)
    check("Show me skips the try and reveals better + why",
          "すしをたべました" in page.locator(".fix .fix-better").inner_text()
          and "TEST WHY" in page.locator(".fix .fix-why").inner_text()
          and page.locator(".fix .fix-heard").count() == 0
          and sum("/api/transcribe" in u for u in requests) == tr_reqs)
    page.click("#new-btn")

    # An HTML-looking learner line is shown as text, never as an element (Review Focus 3)
    fake_review({"fixes": [{"kind": "wrong", "said": "<B>すし</B>",
                            "better": {"text": "すしです", "segments": seg("すしです")}, "why": "TEST WHY: html"}],
                 "phrases": []})
    page.click("#start-btn"); wait_ready(); type_turn("<B>すし</B>")
    end_to_review(); page.wait_for_selector(".fix", timeout=15000)
    said = page.locator(".fix .fix-said")
    check("HTML-looking learner line shown as text",
          said.inner_text() == "<B>すし</B>" and said.locator("*").count() == 0)
    page.click("#new-btn")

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
        page.wait_for_function("document.querySelector('.fix') || document.querySelector('.no-fixes')", timeout=120000)
        real_ok = True
    except PlaywrightTimeout:
        real_ok = False
    body = review_bodies[-1] if review_bodies else {}
    check("real review returns within the timeout and shows at most 3 fixes",
          real_ok and len(body.get("fixes", [])) <= 3, f"fixes: {len(body.get('fixes', []))}")

    # Real leave-early: start a real review, press Try this scenario again after 1 s;
    # the new opening line is spoken within 10 s and the page aborted the review request
    page.click("#new-btn")
    page.click("#start-btn"); wait_ready()
    hold(secs(CLIPS[5]) + 0.4, b64(CLIPS[5]))
    page.wait_for_function("document.querySelectorAll('.message.learner').length >= 1", timeout=90000)
    wait_ready()
    failed_before = len(failed_requests)
    end_to_review()
    page.wait_for_timeout(1000)
    plays0 = page.evaluate("window.__plays")
    t0 = time.time()
    page.click("#again-btn")
    page.wait_for_function(f"window.__plays > {plays0}", timeout=10000)
    opening_s = time.time() - t0
    check("real leave-early: Try this scenario again speaks the new opening line within 10 s",
          opening_s <= 10, f"{opening_s:.1f} s")
    check("real leave-early: the page aborted the /api/review request",
          any("/api/review" in u for u in failed_requests[failed_before:]),
          "; ".join(failed_requests[failed_before:][:2]))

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
