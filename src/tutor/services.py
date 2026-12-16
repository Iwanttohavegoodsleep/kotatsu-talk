"""Checks whether VOICEVOX and Ollama are running, and starts them on request.

Checking never starts anything. A service this app started is stopped when
the app exits; a service that was already running is left alone.
"""

import os
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

VOICE = "voice"
LOCAL_LLM = "local_llm"
SERVICE_NAMES = (VOICE, LOCAL_LLM)

START_TIMEOUT_S = 60.0
PROBE_TIMEOUT_S = 2.0

_LOG_NAMES = {VOICE: "voicevox.log", LOCAL_LLM: "ollama.log"}


def _port_of(url: str, fallback: int) -> int:
    try:
        return urlparse(url).port or fallback
    except ValueError:
        return fallback


def _real_spawn(args, log_path, ollama_port: int = 11434):
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    if Path(str(args[0])).name == "ollama":
        # Ollama takes its listen address from the environment; keep it local.
        env["OLLAMA_HOST"] = f"127.0.0.1:{ollama_port}"
    log = open(path, "ab")
    try:
        return subprocess.Popen(list(args), stdout=log, stderr=subprocess.STDOUT, env=env)
    finally:
        log.close()


class ServiceManager:
    def __init__(
        self,
        voicevox_url: str = "http://127.0.0.1:50021",
        voicevox_dir=None,
        ollama_url: str = "http://127.0.0.1:11434",
        model: str = "qwen3.5:9b",
        log_dir=None,
        transport=None,
        spawn=None,
        which=None,
    ) -> None:
        self.voicevox_url = voicevox_url.rstrip("/")
        self.voicevox_dir = Path(voicevox_dir) if voicevox_dir is not None else Path.home() / "opt" / "voicevox_engine"
        self.ollama_url = ollama_url.rstrip("/")
        self.model = model
        self.log_dir = Path(log_dir) if log_dir is not None else Path.home() / ".cache" / "japanese-tutor"
        self._transport = transport
        self._which = which if which is not None else shutil.which
        if spawn is not None:
            self._spawn_fn = spawn
        else:
            port = _port_of(self.ollama_url, 11434)
            self._spawn_fn = lambda args, log_path: _real_spawn(args, log_path, port)
        self._procs: dict[str, object] = {}
        self._started_at: dict[str, float] = {}
        self._spawn_failed: set[str] = set()

    # --- probes -----------------------------------------------------------

    async def _voice_up(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=PROBE_TIMEOUT_S, transport=self._transport) as client:
                r = await client.get(f"{self.voicevox_url}/version")
        except httpx.HTTPError:
            return False
        return 200 <= r.status_code < 300

    async def _ollama_models(self):
        """Model names if Ollama answers, else None."""
        try:
            async with httpx.AsyncClient(timeout=PROBE_TIMEOUT_S, transport=self._transport) as client:
                r = await client.get(f"{self.ollama_url}/api/tags")
        except httpx.HTTPError:
            return None
        if not (200 <= r.status_code < 300):
            return None
        try:
            data = r.json()
        except ValueError:
            return []
        names = []
        if isinstance(data, dict):
            for entry in data.get("models") or []:
                if isinstance(entry, dict):
                    for key in ("name", "model"):
                        value = entry.get(key)
                        if isinstance(value, str) and value:
                            names.append(value)
                            break
        return names

    def _voice_installed(self) -> bool:
        return (self.voicevox_dir / "run").is_file()

    def _ollama_installed(self) -> bool:
        return self._which("ollama") is not None

    def _started_state(self, name: str):
        """'starting'/'failed' if we spawned this service and it is not up, else None."""
        proc = self._procs.get(name)
        if proc is None:
            return "failed" if name in self._spawn_failed else None
        if proc.poll() is not None:
            return "failed"
        if time.monotonic() - self._started_at.get(name, 0.0) > START_TIMEOUT_S:
            return "failed"
        return "starting"

    async def status(self) -> dict[str, str]:
        if await self._voice_up():
            voice = "ok"
        else:
            voice = self._started_state(VOICE) or ("off" if self._voice_installed() else "not_installed")

        models = await self._ollama_models()
        if models is not None:
            local = "ok" if self._model_present(models) else "no_model"
        else:
            local = self._started_state(LOCAL_LLM) or ("off" if self._ollama_installed() else "not_installed")
        result: dict[str, str] = {VOICE: voice, LOCAL_LLM: local}
        if local == "no_model":
            # The model name is not secret, and the page needs it to show the
            # right "ollama pull ..." command for this configuration.
            result["model"] = self.model
        return result

    def _model_present(self, names) -> bool:
        for name in names:
            if name == self.model:
                return True
            # Ollama may list "qwen3.5:9b" with an implicit ":latest" dropped elsewhere;
            # accept the same model with a default tag either way.
            if self.model.endswith(":latest") and name == self.model[: -len(":latest")]:
                return True
            if name.endswith(":latest") and self.model == name[: -len(":latest")]:
                return True
        return False

    # --- starting ---------------------------------------------------------

    def _spawn(self, name: str, args) -> None:
        proc_old = self._procs.get(name)
        if proc_old is not None and proc_old.poll() is None:
            # A retry after the 60 s timeout: stop the stuck child first.
            try:
                proc_old.terminate()
            except Exception:
                pass
        self.log_dir.mkdir(parents=True, exist_ok=True)
        log_path = self.log_dir / _LOG_NAMES[name]
        try:
            proc = self._spawn_fn(list(args), log_path)
        except OSError:
            self._spawn_failed.add(name)
            self._procs.pop(name, None)
            self._started_at.pop(name, None)
            return
        self._spawn_failed.discard(name)
        self._procs[name] = proc
        self._started_at[name] = time.monotonic()

    def _already_started(self, name: str) -> bool:
        if self._started_state(name) == "starting":
            return True
        return False

    async def start(self, name: str) -> None:
        if name not in SERVICE_NAMES:
            raise ValueError(f"Unknown service '{name}'. Use 'voice' or 'local_llm'.")
        if name == VOICE:
            if await self._voice_up():
                return
            if not self._voice_installed():
                return
            if self._already_started(VOICE):
                return
            port = _port_of(self.voicevox_url, 50021)
            self._spawn(VOICE, [str(self.voicevox_dir / "run"), "--host", "127.0.0.1", "--port", str(port)])
        else:
            if await self._ollama_models() is not None:
                return
            path = self._which("ollama")
            if path is None:
                return
            if self._already_started(LOCAL_LLM):
                return
            self._spawn(LOCAL_LLM, [path, "serve"])

    def stop_started(self) -> None:
        for name, proc in list(self._procs.items()):
            try:
                if proc.poll() is not None:
                    continue
            except Exception:
                continue
            try:
                proc.terminate()
            except Exception:
                continue
            try:
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=5)
                except Exception:
                    pass
