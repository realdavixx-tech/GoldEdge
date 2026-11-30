"""GoldEdge V1 queue controller. Run as python -m automation.controller."""
import argparse
from contextlib import contextmanager
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from .model_router import load_routes, select_route
from .runner import CodexRunner, discover_codex

HERE = Path(__file__).resolve().parent
TASK_ID = re.compile(r"[a-z][a-z0-9-]{0,47}")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as handle:
        staged = Path(handle.name)
        try:
            json.dump(value, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)


@contextmanager
def session_lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    lock_path = directory / "worker.lock"
    if lock_path.is_symlink():
        raise ValueError("worker lock must not be redirected")
    with lock_path.open("a+b") as handle:
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield  # Closing releases the OS lock, including after a process crash.


def validate(config, queue):
    if not isinstance(config, dict) or set(config) != {
        "codex_path", "timeout_seconds", "max_attempts", "max_ai_invocations",
        "sandbox", "quota", "routes",
    }:
        raise ValueError("invalid config fields")
    if config["sandbox"] != "read-only" or config["quota"] != "disabled":
        raise ValueError("only read-only operation with quota integration disabled is qualified")
    for key, upper in (("timeout_seconds", 600), ("max_attempts", 2), ("max_ai_invocations", 20)):
        if type(config[key]) is not int or not 1 <= config[key] <= upper:
            raise ValueError("invalid controller limits")
    if config["codex_path"] is not None and not isinstance(config["codex_path"], str):
        raise ValueError("invalid executable override")
    routes = load_routes(config["routes"])
    seen = set()
    if not isinstance(queue, list):
        raise ValueError("queue must be an array")
    for task in queue:
        if not isinstance(task, dict):
            raise ValueError("invalid task")
        task_id = task.get("id")
        if not isinstance(task_id, str) or not TASK_ID.fullmatch(task_id) or task_id in seen:
            raise ValueError("invalid or duplicate task id")
        seen.add(task_id)
        if task.get("kind") == "python":
            if set(task) != {"id", "kind", "operation", "text"} or task["operation"] != "sha256_text":
                raise ValueError("unknown deterministic operation")
            if not isinstance(task["text"], str) or len(task["text"]) > 8192:
                raise ValueError("invalid deterministic input")
        elif task.get("kind") == "ai":
            required = {"id", "kind", "category", "prompt", "input_class"}
            if not required <= set(task) or set(task) - required - {"expected", "escalate_to"}:
                raise ValueError("invalid AI task fields")
            if task["input_class"] not in ("public", "synthetic"):
                raise ValueError("AI task inputs must be public or synthetic")
            if not isinstance(task["prompt"], str) or not 1 <= len(task["prompt"]) <= 8192:
                raise ValueError("invalid prompt")
            if "expected" in task and (not isinstance(task["expected"], str)
                                       or not 1 <= len(task["expected"]) <= 256):
                raise ValueError("invalid expected answer")
            if not isinstance(task["category"], str) or task["category"] not in routes:
                raise ValueError("unknown route")
            if "escalate_to" in task:
                target = task["escalate_to"]
                if not isinstance(target, str) or target not in routes or "expected" not in task:
                    raise ValueError("escalation requires a known route and exact answer contract")
                select_route(routes, task["category"], target)
        else:
            raise ValueError("unknown task kind")
    return routes


def fingerprint(task, routes):
    binding = [task]
    if task["kind"] == "ai":
        binding.append(asdict(routes[task["category"]]))
        if "escalate_to" in task:
            binding.append(asdict(routes[task["escalate_to"]]))
    return hashlib.sha256(json.dumps(binding, sort_keys=True).encode("utf-8")).hexdigest()


def run_queue(config, queue, directory, *, enable_ai=False, override=None, recover=None,
              runner_factory=CodexRunner, emit=print):
    routes = validate(config, queue)
    stop_path = directory / "STOP"

    def stopped():
        try:
            stop_path.lstat()
        except FileNotFoundError:
            return False
        return True

    state_path = directory / "state.json"
    with session_lock(directory):
        # Missing state is normal. Invalid state raises and prevents execution.
        if state_path.is_symlink():
            raise ValueError("state must not be redirected")
        try:
            state = read_json(state_path)
        except FileNotFoundError:
            state = {"version": 1, "tasks": {}}
        if not isinstance(state, dict) or state.get("version") != 1 or not isinstance(state.get("tasks"), dict):
            raise ValueError("invalid state schema")
        records = state["tasks"]
        allowed = {"running", "completed", "failed", "retry", "interrupted"}
        for task_id, record in records.items():
            if (not TASK_ID.fullmatch(task_id) or not isinstance(record, dict)
                    or record.get("status") not in allowed
                    or not isinstance(record.get("history"), list)
                    or len(record["history"]) > 2
                    or not isinstance(record.get("fingerprint"), str)
                    or (record["status"] != "completed" and not record["history"])):
                raise ValueError("invalid task checkpoint")

        if recover:
            if not stopped() or recover not in records or records[recover]["status"] != "running":
                raise ValueError("recovery requires STOP and a matching running checkpoint")
            record = records[recover]
            record["history"][-1]["outcome"] = "operator_recovered"
            record["status"] = "interrupted"
            atomic_json(state_path, state)
            return 0
        if any(r["status"] == "running" for r in records.values()):
            raise ValueError("interrupted worker requires operator recovery")
        for task in queue:
            if task["id"] in records and records[task["id"]]["fingerprint"] != fingerprint(task, routes):
                raise ValueError("attempted task or route changed; assign a new task ID")

        invocations = 0
        runner = None
        failed = False
        for task in queue:
            if stopped():
                emit("STOP is active")
                return 3
            task_id = task["id"]
            record = records.get(task_id)
            if record and record["status"] in ("completed", "failed"):
                failed |= record["status"] == "failed"
                continue
            if task["kind"] == "python":
                digest = hashlib.sha256(task["text"].encode("utf-8")).hexdigest()
                records[task_id] = {"fingerprint": fingerprint(task, routes),
                                    "status": "completed", "history": [], "result_sha256": digest}
                atomic_json(state_path, state)
                emit(json.dumps({"task": task_id, "outcome": "completed", "sha256": digest}))
                continue
            if not enable_ai:
                continue
            while invocations < config["max_ai_invocations"]:
                if stopped():
                    return 3
                if record and len(record["history"]) >= config["max_attempts"]:
                    record["status"] = "failed"
                    atomic_json(state_path, state)
                    failed = True
                    break
                if runner is None:
                    runner = runner_factory(discover_codex(override or config["codex_path"]),
                                            config["timeout_seconds"], stopped)
                if record is None:
                    record = {"fingerprint": fingerprint(task, routes), "history": []}
                    records[task_id] = record
                prior = record["history"]
                escalation = task.get("escalate_to") if (
                    record.get("status") == "retry" or (prior and prior[-1]["escalated"])
                ) else None
                route = select_route(routes, task["category"], escalation)
                attempt = {"requested": asdict(route), "escalated": escalation is not None,
                           "outcome": "started"}
                prior.append(attempt)
                record["status"] = "running"
                atomic_json(state_path, state)
                invocations += 1
                result = runner.run(route, task["prompt"], task.get("expected"))
                result_text = result.final_text
                metadata = asdict(result)
                del metadata["final_text"]
                attempt.update(metadata)
                if result.outcome == "completed":
                    if "expected" not in task:
                        # Separate local result from redacted state and console logs.
                        atomic_json(directory / (task_id + ".result.json"), {"answer": result_text})
                    record["status"] = "completed"
                elif result.outcome == "stopped":
                    record["status"] = "interrupted"
                elif (result.outcome == "contract_mismatch" and task.get("escalate_to")
                      and len(prior) < config["max_attempts"]):
                    record["status"] = "retry"
                else:
                    record["status"] = "failed"
                atomic_json(state_path, state)
                emit(json.dumps({"task": task_id, "attempt": len(prior), **attempt}))
                if record["status"] == "retry":
                    continue
                if record["status"] != "completed":
                    return 3 if result.outcome == "stopped" else 1
                break
            else:
                emit("Session AI invocation limit reached")
                return 4
        return int(failed)


def runtime_directory():
    local = os.environ.get("LOCALAPPDATA")
    if not local or not Path(local).is_absolute():
        raise ValueError("LOCALAPPDATA must name an absolute per-user directory")
    root = Path(local) / "GoldEdge" / "controller-v1"
    for ancestor in (root, *root.parents):
        if (ancestor / ".git").exists():
            raise ValueError("runtime directory must be outside Git checkouts")
    for path in (root.parent, root):
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError("runtime directory must not be redirected")
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--enable-ai", action="store_true")
    mode.add_argument("--recover", metavar="TASK_ID")
    parser.add_argument("--codex-path")
    args = parser.parse_args()
    try:
        return run_queue(read_json(HERE / "config.json"), read_json(HERE / "queue.json"),
                         runtime_directory(), enable_ai=args.enable_ai, override=args.codex_path,
                         recover=args.recover)
    except KeyboardInterrupt:
        print("Controller interrupted. Check the state before resuming.", file=sys.stderr)
        return 3
    except (ValueError, OSError, RuntimeError, KeyError, TypeError) as error:
        # Never print exception payloads that might contain paths, prompts or credentials.
        print(f"Controller blocked ({type(error).__name__}). Check local configuration and state.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
