import io
import tarfile

import httpx

from tutor.asr import MODEL_FILES, MODEL_FOLDER
from tutor.models import MODEL_URL, download


def make_tar_bz2() -> bytes:
    # The real archive holds the model folder with the four files we need plus many others.
    files = {name: f"content of {name}".encode() for name in MODEL_FILES}
    files["model.int8.onnx"] = b"extra file that must not be extracted"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:bz2") as t:
        for name, data in files.items():
            info = tarfile.TarInfo(f"{MODEL_FOLDER}/{name}")
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def test_download_extracts_only_the_four_model_files(tmp_path):
    calls = []

    def handler(req):
        calls.append(req)
        assert str(req.url) == MODEL_URL
        return httpx.Response(200, content=make_tar_bz2())

    dest = download(tmp_path, transport=httpx.MockTransport(handler))
    assert dest == tmp_path / MODEL_FOLDER
    assert sorted(p.name for p in dest.iterdir()) == sorted(MODEL_FILES)
    for name in MODEL_FILES:
        assert (dest / name).read_bytes() == f"content of {name}".encode()
    assert len(calls) == 1


def test_download_skips_when_already_present(tmp_path):
    dest = tmp_path / MODEL_FOLDER
    dest.mkdir()
    for name in MODEL_FILES:
        (dest / name).write_bytes(b"already here")

    def handler(req):
        raise AssertionError("no request expected when the model is already downloaded")

    assert download(tmp_path, transport=httpx.MockTransport(handler)) == dest
    for name in MODEL_FILES:
        assert (dest / name).read_bytes() == b"already here"


def test_download_again_after_first_download_makes_no_request(tmp_path):
    def handler(req):
        return httpx.Response(200, content=make_tar_bz2())

    transport = httpx.MockTransport(handler)
    download(tmp_path, transport=transport)
    calls = []
    dest = download(tmp_path, transport=httpx.MockTransport(lambda req: calls.append(req)))
    assert dest == tmp_path / MODEL_FOLDER
    assert calls == []


def test_download_leaves_no_archive_behind(tmp_path):
    # The ~700 MB archive is streamed to a temporary file, not held in memory, and removed afterwards.
    download(tmp_path, transport=httpx.MockTransport(lambda req: httpx.Response(200, content=make_tar_bz2())))
    assert [p.name for p in tmp_path.iterdir()] == [MODEL_FOLDER]


def test_download_failure_raises_and_keeps_no_partial_model(tmp_path):
    import pytest

    with pytest.raises(httpx.HTTPStatusError):
        download(tmp_path, transport=httpx.MockTransport(lambda req: httpx.Response(404)))
    assert not (tmp_path / MODEL_FOLDER / MODEL_FILES[0]).exists()
