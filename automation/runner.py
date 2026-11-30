"""Run one tool-free Codex turn and retain only allowlisted execution metadata."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass, field

TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
MAX_CAPTURE = 1024 * 1024
SAFE_ENV = {
    "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATH", "PATHEXT",
    "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "HOME", "APPDATA", "LOCALAPPDATA",
    "TEMP", "TMP", "TMPDIR", "PROGRAMFILES", "PROGRAMW6432", "PROGRAMFILES(X86)",
}
POLICY = [
    "--ignore-user-config", "--ignore-rules", "-c", 'forced_login_method="chatgpt"',
    "-c", 'model_provider="openai"', "-c", 'approval_policy="never"',
    "-c", 'web_search="disabled"', "--disable", "shell_tool", "--disable", "unified_exec",
    "--disable", "hooks", "--disable", "plugins", "--disable", "skill_search",
    "--disable", "remote_plugin", "--disable", "multi_agent",
    "--disable", "multi_agent_v2", "--disable", "enable_mcp_apps",
]
PROMPT_PREFIX = (
    "Answer using only the public or synthetic text below. Do not use tools, "
    "read files, use network tools, delegate, or take external actions.\n\n"
)


@dataclass
class Result:
    outcome: str
    exit_code: int | None = None
    usage: dict = field(default_factory=dict)
    final_sha256: str | None = None
    actual_model: str | None = None
    actual_effort: str | None = None
    elapsed_ms: int | None = None
    final_text: str | None = field(default=None, repr=False)


def discover_codex(override=None):
    if override:
        path = Path(override)
        if not path.is_absolute() or not path.is_file():
            raise ValueError("Codex override must be an absolute executable path")
        if os.name == "nt" and path.suffix.lower() != ".exe":
            raise ValueError("Codex override must point to an .exe")
        return str(path)
    path = shutil.which("codex.exe" if os.name == "nt" else "codex")
    if not path:
        raise ValueError("Codex not on PATH. Use the PowerShell launcher or set codex_path")
    return str(Path(path).resolve())


def child_env():
    return {key: value for key, value in os.environ.items() if key.upper() in SAFE_ENV}


def kill_child(process):
    if process.poll() is not None:
        return
    if os.name == "nt":
        taskkill = Path(os.environ["SystemRoot"]) / "System32" / "taskkill.exe"
        try:
            subprocess.run([str(taskkill), "/PID", str(process.pid), "/T", "/F"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=5, check=True)
        except (OSError, subprocess.SubprocessError):
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)
            raise RuntimeError("process tree cleanup unconfirmed") from None
    else:
        os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=5)


def capture(args, directory, stop, timeout):
    """Use temporary files to avoid pipe deadlocks and never log child output."""
    if stop():
        return "stopped", None, b"", b""
    start = time.monotonic()
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        with subprocess.Popen(args, cwd=directory, env=child_env(), stdin=subprocess.DEVNULL,
                              stdout=stdout, stderr=stderr,
                              start_new_session=os.name != "nt") as child:
            outcome = "exited"
            try:
                while child.poll() is None:
                    if stop():
                        outcome = "stopped"
                    elif time.monotonic() - start >= timeout:
                        outcome = "timeout"
                    elif any(os.fstat(f.fileno()).st_size > MAX_CAPTURE for f in (stdout, stderr)):
                        outcome = "output_limit"
                    if outcome != "exited":
                        break
                    time.sleep(0.05)
            finally:
                kill_child(child)
            stdout.seek(0)
            stderr.seek(0)
            out, err = stdout.read(MAX_CAPTURE + 1), stderr.read(MAX_CAPTURE + 1)
            if outcome == "exited" and max(len(out), len(err)) > MAX_CAPTURE:
                outcome = "output_limit"
            return outcome, child.returncode, out, err


def parse_turn(raw):
    """Require a complete tool-free turn. JSONL provides no verified model fields."""
    events = []
    failed = False
    usage = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        event = json.loads(line.decode("utf-8"))
        if not isinstance(event, dict):
            raise ValueError("invalid event")
        kind = event.get("type")
        if kind in ("error", "turn.failed"):
            failed = True
        elif kind in ("item.started", "item.updated", "item.completed"):
            item = event.get("item")
            if not isinstance(item, dict) or item.get("type") not in ("agent_message", "reasoning"):
                raise ValueError("unexpected tool or item")
        elif kind in ("thread.started", "turn.started", "turn.completed"):
            events.append(kind)
            if kind == "turn.completed":
                counts = event.get("usage")
                if not isinstance(counts, dict):
                    raise ValueError("missing usage")
                if not set(TOKEN_FIELDS[:3]) <= counts.keys():
                    raise ValueError("missing token count")
                for key in TOKEN_FIELDS:
                    if key in counts:
                        if type(counts[key]) is not int or counts[key] < 0:
                            raise ValueError("invalid token count")
                        usage[key] = counts[key]
        else:
            raise ValueError("unknown event")
    if failed or events != ["thread.started", "turn.started", "turn.completed"]:
        raise ValueError("turn did not complete")
    return usage


class CodexRunner:
    def __init__(self, executable, timeout, stop):
        self.executable = executable
        self.timeout = timeout
        self.stop = stop

    def run(self, route, prompt, expected):
        start = time.monotonic()
        result = self._run(route, prompt, expected)
        result.elapsed_ms = int((time.monotonic() - start) * 1000)
        return result

    def _run(self, route, prompt, expected):
        with tempfile.TemporaryDirectory(prefix="goldedge-codex-") as temp:
            outcome, code, stdout, stderr = capture(
                [self.executable, "-c", 'forced_login_method="chatgpt"',
                 "login", "status"], temp, self.stop, min(20, self.timeout),
            )
            if outcome != "exited":
                return Result(outcome)
            status = (stdout + b"\n" + stderr).decode("utf-8", errors="replace")
            if code != 0 or "Logged in using ChatGPT" not in status.splitlines():
                return Result("auth_denied")
            final = Path(temp) / "final.txt"
            args = [self.executable, "exec", *POLICY, "--json", "--ephemeral",
                    "--sandbox", "read-only", "--skip-git-repo-check", "-C", temp, "-o", str(final),
                    "--model", route.model, "-c", f'model_reasoning_effort="{route.effort}"',
                    "--", PROMPT_PREFIX + prompt]
            outcome, code, stdout, _ = capture(args, temp, self.stop, self.timeout)
            if outcome != "exited":
                return Result(outcome, code)
            if code != 0:
                return Result("cli_failed", code)
            try:
                usage = parse_turn(stdout)
                with final.open("rb") as handle:
                    output = handle.read(MAX_CAPTURE + 1)
                if not output.strip() or len(output) > MAX_CAPTURE:
                    raise ValueError("invalid final")
                final_text = output.decode("utf-8").strip()
            except (ValueError, OSError):
                return Result("invalid_output", code)
            outcome = "completed" if expected is None or final_text == expected else "contract_mismatch"
            return Result(outcome, code, usage, hashlib.sha256(output).hexdigest(), final_text=final_text)
