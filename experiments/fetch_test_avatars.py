"""Fetch the test avatars listed in experiments/avatars.json into ~/.cache/japanese-tutor/test-avatars/.

They are not committed (size, and they are other people's files). The default avatar is
committed (web/avatars/default.vrm) and is skipped. A .zip download is unpacked: its one
.vrm file is kept. Files already there are left alone.

Usage: uv run python experiments/fetch_test_avatars.py
"""

import io
import json
import zipfile
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    entries = json.loads((ROOT / "experiments" / "avatars.json").read_text(encoding="utf-8"))
    for e in entries:
        if not e["file"].startswith("~"):
            continue  # committed with the repo
        dest = Path(e["file"]).expanduser()
        if dest.is_file():
            print(f"have  {dest}")
            continue
        print(f"fetch {e['url']}", flush=True)
        r = httpx.get(e["url"], follow_redirects=True, timeout=300)
        r.raise_for_status()
        data = r.content
        if data[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                vrms = [n for n in z.namelist() if n.lower().endswith(".vrm")]
                if len(vrms) != 1:
                    raise SystemExit(f"Expected one .vrm in {e['url']}, found {vrms}")
                data = z.read(vrms[0])
        if data[:4] != b"glTF":
            raise SystemExit(f"{e['url']} did not give a .vrm file (no glTF header)")
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(dest)
        print(f"saved {dest} ({len(data) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
