"""The web server: JSON API under /api, and the web page from web/."""

from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

WEB_DIR = Path(__file__).resolve().parents[2] / "web"

app = FastAPI(title="Japanese Tutor")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Mounted last so it doesn't shadow the /api routes.
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")


def main() -> None:
    # 127.0.0.1 only: the app must never be reachable from other computers.
    uvicorn.run("tutor.app:app", host="127.0.0.1", port=8000)
