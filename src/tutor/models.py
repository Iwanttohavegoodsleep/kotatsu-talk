"""Downloads the ReazonSpeech speech model (Apache-2.0) that /api/transcribe uses.

Run with: uv run japanese-tutor-models
The archive is downloaded once into the user's cache folder; only the four
int8/tokens files the recognizer needs are extracted.
"""

import io
import tarfile
from pathlib import Path

import httpx

from tutor.asr import MODEL_FILES, MODEL_FOLDER
from tutor.config import load_settings

MODEL_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01.tar.bz2"


def download(dest_parent: Path, transport: httpx.BaseTransport | None = None) -> Path:
    """Extract the model into dest_parent/<model folder> and return that folder.

    Skips the download entirely when the four files are already there.
    """
    dest = dest_parent / MODEL_FOLDER
    if all((dest / f).is_file() for f in MODEL_FILES):
        return dest
    dest.mkdir(parents=True, exist_ok=True)
    with httpx.Client(transport=transport, timeout=300, follow_redirects=True) as client:
        r = client.get(MODEL_URL)
    r.raise_for_status()
    wanted = {f"{MODEL_FOLDER}/{name}": name for name in MODEL_FILES}
    with tarfile.open(fileobj=io.BytesIO(r.content), mode="r:bz2") as t:
        for member in t.getmembers():
            name = wanted.get(member.name)
            if name is not None and member.isfile():
                with t.extractfile(member) as src, open(dest / name, "wb") as out:
                    out.write(src.read())
    return dest


def main() -> None:
    dest_parent = load_settings().asr_model_dir.parent
    print(f"Downloading the speech model (~150 MB) from\n  {MODEL_URL}")
    folder = download(dest_parent)
    print(f"Done. Model files are in {folder}")
    print("Start the app with: uv run japanese-tutor")


if __name__ == "__main__":
    main()
