# Japanese Tutor

A local, spoken Japanese conversation tutor. You pick a JLPT level, type a
scenario (or leave it empty for free chat), and hold a conversation with an
in-character Japanese tutor running on your own computer. Tutor replies show
furigana over the kanji and a "Show English" toggle. Everything runs locally;
nothing you say leaves your machine.

## Requirements

- Linux
- [Ollama](https://ollama.com) installed and running (`ollama serve`)
- [uv](https://docs.astral.sh/uv/) (manages the pinned Python 3.12)
- Node 22 (only to run the JavaScript tests)

## Setup

```bash
ollama pull qwen3.5:9b   # the default tutor model (6.6 GB)
uv sync
```

## Run

```bash
uv run japanese-tutor
```

Then open http://127.0.0.1:8000 (the server binds to localhost only).

## Tests

```bash
uv run pytest          # Python API tests (no Ollama needed)
node --test web/*.test.js   # JavaScript ruby-rendering tests
```

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `TUTOR_OLLAMA_URL` | `http://127.0.0.1:11434` | Where Ollama is listening |
| `TUTOR_MODEL` | `qwen3.5:9b` | The tutor model (`ollama pull <name>` first) |
| `TUTOR_LLM_TIMEOUT` | `60` | Seconds to wait for a tutor reply |

## Credits

VOICEVOX voice and avatar credits will be listed here (Plans 2 and 5).
