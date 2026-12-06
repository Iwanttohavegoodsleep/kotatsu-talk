"""Downloads the ReazonSpeech speech model (Apache-2.0) that /api/transcribe uses.

Run with: uv run japanese-tutor-models
The archive is downloaded once into the user's cache folder; only the four
int8/tokens files the recognizer needs are extracted.
"""

import sys
import tarfile
import tempfile
from pathlib import Path

import httpx

from tutor.asr import MODEL_FILES, MODEL_FOLDER
from tutor.config import load_settings

MODEL_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01.tar.bz2"


class ModelDownloadError(Exception):
    """The downloaded archive didn't contain the model files. str(error) is plain and says what to do."""


def download(dest_parent: Path, transport: httpx.BaseTransport | None = None) -> Path:
    """Extract the model into dest_parent/<model folder> and return that folder.

    Skips the download entirely when the four files are already there.
    """
    dest = dest_parent / MODEL_FOLDER
    if all((dest / f).is_file() for f in MODEL_FILES):
        return dest
    dest_parent.mkdir(parents=True, exist_ok=True)
    wanted = {f"{MODEL_FOLDER}/{name}": name for name in MODEL_FILES}
    # The archive is ~700 MB: stream it to a temporary file instead of holding it in memory.
    with tempfile.TemporaryFile(dir=dest_parent) as archive:
        with httpx.Client(transport=transport, timeout=300, follow_redirects=True) as client:
            with client.stream("GET", MODEL_URL) as r:
                r.raise_for_status()
                for chunk in r.iter_bytes(1 << 20):
                    archive.write(chunk)
        archive.seek(0)
        dest.mkdir(exist_ok=True)
        with tarfile.open(fileobj=archive, mode="r:bz2") as t:
            for member in t.getmembers():
                name = wanted.get(member.name)
                if name is not None and member.isfile():
                    # Write to <name>.part and rename only when complete, so a crash never
                    # leaves a file the "already downloaded" check accepts.
                    part = dest / f"{name}.part"
                    with t.extractfile(member) as src, open(part, "wb") as out:
                        out.write(src.read())
                    part.rename(dest / name)
    missing = [f for f in MODEL_FILES if not (dest / f).is_file()]
    if missing:
        for part in dest.glob("*.part"):
            part.unlink()
        raise ModelDownloadError(
            f"The downloaded archive is missing model files ({', '.join(missing)}). "
            "The model's download address may have changed: check MODEL_URL in src/tutor/models.py."
        )
    return dest


def main() -> None:
    dest_parent = load_settings().asr_model_dir.parent
    print(f"Downloading the speech model (~700 MB download, ~150 MB kept) from\n  {MODEL_URL}")
    try:
        folder = download(dest_parent)
    except ModelDownloadError as e:
        print(str(e))
        sys.exit(1)
    except httpx.HTTPError as e:
        print(f"The model download failed ({e}). Check your internet connection and try again.")
        sys.exit(1)
    print(f"Done. Model files are in {folder}")
    print("Start the app with: uv run japanese-tutor")


if __name__ == "__main__":
    main()
