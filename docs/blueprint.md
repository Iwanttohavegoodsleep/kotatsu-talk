# Blueprint: japanese-tutor

What the main parts are and how data flows between them (C4 container view).
Keep it current when parts change.

```mermaid
flowchart LR
    Learner(["Learner<br/>(mic + speakers)"])

    subgraph PC["Learner's computer (everything binds to 127.0.0.1)"]
        subgraph Page["Container: Page (web/, plain JS)"]
            UI["Setup / chat / review screens<br/>app.js, chat-state.js, provider.js"]
            Avatar["Avatar: three.js + three-vrm<br/>avatar.js, motion.js, mouth.js, gestures.js"]
        end
        subgraph Server["Container: Server (src/tutor/, FastAPI)"]
            API["app.py<br/>/api/chat, review, mood, role, translate<br/>/api/speak, voice, transcribe, health"]
            Logic["prompts.py, review.py, mood.py, role.py<br/>cleanup.py (no romaji), furigana.py"]
            LLM["llm.py<br/>OllamaClient | OpenAIClient"]
            ASR["asr.py: ReazonSpeech<br/>(CPU, in process)"]
            Voice["voice.py: VOICEVOX client"]
        end
        Ollama[("Ollama: qwen3.5:9b<br/>(GPU, default)")]
        VV[("VOICEVOX engine<br/>(CPU, :50021)")]
    end
    Cloud[("Cloud LLM, OpenAI-style API<br/>(opt-in, learner's own key)")]

    Learner -->|"hold to talk (audio)"| UI
    UI -->|"JSON + X-Tutor-Provider: local or cloud"| API
    UI -->|"WAV"| API
    API --> Logic --> LLM
    API --> ASR
    API --> Voice -->|"text"| VV
    LLM -->|"local (default)"| Ollama
    LLM -.->|"cloud: conversation text only"| Cloud
    API -->|"reply + furigana, mood, audio + mouth timeline"| UI
    UI --> Avatar
    UI -->|"speech"| Learner
```

- Voice (audio in, audio out) never leaves the computer. Only in cloud mode does conversation **text** go to the provider the learner chose; the page then shows a notice.
- The cloud key is an environment variable read by the server; the page only learns `cloud_available` and the provider host from `/api/health`.
- Checks: `tests/` (pytest, LLM mocked with `httpx.MockTransport`), `web/*.test.js` (node), `experiments/browser_check.py` (real page, fake mic), `experiments/model_check.py` (scores the real model).
