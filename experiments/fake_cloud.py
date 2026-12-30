"""A stand-in for the cloud model (OpenAI-style API) for page tests: canned answers, no cost."""
import json, time, itertools
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
LINES = itertools.cycle(["そうですか。いいですね。きのうはなにをしましたか。", "わあ、たのしそうですね。だれといきましたか。", "なるほど。わたしもすきです。どこでたべましたか。", "おいしそうですね。飲みものはなにがすきですか。"])
def answer(body):
    schema = ((body.get("response_format") or {}).get("json_schema") or {}).get("schema") or {}
    props, msgs = schema.get("properties", {}), body["messages"]
    if "fixes" in props:
        said = [l.split("Learner: ", 1)[1] for l in msgs[-1]["content"].splitlines() if "Learner: " in l]
        good = said[-1] if said else ""
        fixes = [{"kind": "wrong", "said": s, "better": s.replace("をください", "をおねがいします", 1), "why": "Use おねがいします to be a little more polite."} for s in said[:1] if "をください" in s]
        return json.dumps({"fixes": fixes, "praise": {"said": good if not fixes or good != said[0] else "", "why": "You used です to end the sentence politely."}, "phrases": [{"text": "おすすめはなんですか。", "english": "What do you recommend?"}, {"text": "お会計をおねがいします。", "english": "The check, please."}, {"text": "とてもおいしかったです。", "english": "It was very delicious."}]})
    if "mood" in props: return json.dumps({"mood": "happy"})
    if "role" in props: return json.dumps({"role": "店員さん"})
    if "translat" in msgs[0]["content"][:300].lower(): return "I see. That sounds nice. What did you do yesterday?"
    return "こんにちは。きょうはなにをしますか。" if len([m for m in msgs if m["role"] == "assistant"]) == 0 else next(LINES)
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); time.sleep(0.5)
        out = json.dumps({"choices": [{"message": {"role": "assistant", "content": answer(body)}}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", 8009), H).serve_forever()
