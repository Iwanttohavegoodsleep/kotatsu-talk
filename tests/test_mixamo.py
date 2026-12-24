"""Tests for the /mixamo/<name>.fbx route: serves the developer's local Mixamo
clips, only *.fbx from that folder, no path tricks, plain 404 when missing."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import tutor.app as app_module
from tutor.app import app

client = TestClient(app)


@pytest.fixture
def mixamo_dir(tmp_path, monkeypatch):
    """A temporary Mixamo folder with two fake .fbx files and a non-fbx file."""
    d = tmp_path / "mixamo"
    d.mkdir()
    (d / "idle-weight.fbx").write_bytes(b"FAKE FBX idle")
    (d / "sad.fbx").write_bytes(b"FAKE FBX sad")
    (d / "notes.txt").write_bytes(b"not a clip")
    (d / ".hidden.fbx").write_bytes(b"hidden")
    monkeypatch.setenv("TUTOR_MIXAMO_DIR", str(d))
    yield d


def test_serves_an_fbx_file(mixamo_dir):
    r = client.get("/mixamo/idle-weight.fbx")
    assert r.status_code == 200
    assert r.content == b"FAKE FBX idle"


def test_serves_another_clip(mixamo_dir):
    r = client.get("/mixamo/sad.fbx")
    assert r.status_code == 200
    assert r.content == b"FAKE FBX sad"


def test_missing_file_is_404(mixamo_dir):
    r = client.get("/mixamo/nonexistent.fbx")
    assert r.status_code == 404


def test_missing_folder_is_404(tmp_path, monkeypatch):
    monkeypatch.setenv("TUTOR_MIXAMO_DIR", str(tmp_path / "does-not-exist"))
    r = client.get("/mixamo/idle-weight.fbx")
    assert r.status_code == 404


def test_non_fbx_extension_is_404(mixamo_dir):
    # The route pattern only matches .fbx; other types never reach the handler.
    r = client.get("/mixamo/notes.txt")
    assert r.status_code == 404


def test_path_traversal_dotdot_is_404(mixamo_dir):
    r = client.get("/mixamo/..%2F..%2Fetc%2Fpasswd.fbx")
    assert r.status_code == 404
    r = client.get("/mixamo/../secret.fbx")
    assert r.status_code == 404


def test_path_traversal_absolute_is_404(mixamo_dir):
    r = client.get("/mixamo/%2Fetc%2Fpasswd.fbx")
    assert r.status_code == 404


def test_backslash_traversal_is_404(mixamo_dir):
    r = client.get("/mixamo/..%5C..%5Csecret.fbx")
    assert r.status_code == 404


def test_subdirectory_is_404(mixamo_dir):
    sub = mixamo_dir / "sub"
    sub.mkdir()
    (sub / "clip.fbx").write_bytes(b"sub")
    r = client.get("/mixamo/sub/clip.fbx")
    assert r.status_code == 404


def test_dotfile_is_404(mixamo_dir):
    r = client.get("/mixamo/.hidden.fbx")
    assert r.status_code == 404


def test_symlink_escape_is_404(mixamo_dir, tmp_path, monkeypatch):
    """A symlink inside the folder pointing outside must not be served."""
    outside = tmp_path / "outside.fbx"
    outside.write_bytes(b"secret")
    link = mixamo_dir / "escape.fbx"
    link.symlink_to(outside)
    r = client.get("/mixamo/escape.fbx")
    assert r.status_code == 404


def test_default_mixamo_dir_in_config(monkeypatch):
    monkeypatch.delenv("TUTOR_MIXAMO_DIR", raising=False)
    from tutor.config import load_settings

    s = load_settings()
    assert s.mixamo_dir == Path.home() / ".local" / "share" / "japanese-tutor" / "mixamo"


def test_mixamo_dir_from_env(monkeypatch):
    monkeypatch.setenv("TUTOR_MIXAMO_DIR", "/tmp/custom-mixamo")
    from tutor.config import load_settings

    assert load_settings().mixamo_dir == Path("/tmp/custom-mixamo")


def test_index_lists_the_fbx_clips(mixamo_dir):
    # Only the plain *.fbx files: not notes.txt, not the dotfile.
    r = client.get("/mixamo/")
    assert r.status_code == 200
    assert r.json() == {"clips": ["idle-weight", "sad"]}


def test_index_missing_folder_is_an_empty_list(tmp_path, monkeypatch):
    # Not a 404: the page asks once and then requests nothing (no console errors).
    monkeypatch.setenv("TUTOR_MIXAMO_DIR", str(tmp_path / "does-not-exist"))
    r = client.get("/mixamo/")
    assert r.status_code == 200
    assert r.json() == {"clips": []}


def test_index_skips_symlink_escapes_and_fbx_directories(mixamo_dir, tmp_path):
    outside = tmp_path / "outside.fbx"
    outside.write_bytes(b"secret")
    (mixamo_dir / "escape.fbx").symlink_to(outside)
    (mixamo_dir / "dir.fbx").mkdir()
    r = client.get("/mixamo/")
    assert r.status_code == 200
    assert r.json() == {"clips": ["idle-weight", "sad"]}
