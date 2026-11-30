"""Synthetic tests. No installed Codex or account is used."""
from dataclasses import asdict
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from automation import controller, runner
from automation.model_router import Route

ROOT = Path(__file__).resolve().parents[1]
CONFIG = controller.read_json(ROOT / "automation/config.json")
QUEUE = controller.read_json(ROOT / "automation/queue.json")


def stream(*extra):
    events = [
        {"type": "thread.started", "thread_id": "private"},
        {"type": "turn.started"},
        *extra,
        {"type": "item.completed", "item": {"type": "agent_message", "text": "private"}},
        {"type": "turn.completed", "usage": {"input_tokens": 7, "cached_input_tokens": 2,
                                             "output_tokens": 3, "reasoning_output_tokens": 0}},
    ]
    return b"\n".join(json.dumps(event).encode() for event in events)


class RunnerTests(unittest.TestCase):
    def test_mocked_cli_success_and_policy(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "secret", "CODEX_ACCESS_TOKEN": "secret",
                                     "OPENAI_BASE_URL": "https://elsewhere.example"}):
            self.assertFalse({"OPENAI_API_KEY", "CODEX_ACCESS_TOKEN", "OPENAI_BASE_URL"}
                             & runner.child_env().keys())

        def fake(args, directory, stop, timeout):
            if "login" in args:
                return "exited", 0, b"Logged in using ChatGPT\n", b""
            self.assertFalse((Path(directory) / ".git").exists())
            self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
            self.assertIn("--ignore-user-config", args)
            self.assertIn('forced_login_method="chatgpt"', args)
            self.assertIn('model_provider="openai"', args)
            self.assertIn('model_reasoning_effort="medium"', args)
            self.assertIn("gpt-6-luna", args)
            self.assertIn("--json", args)
            self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", args)
            Path(args[args.index("-o") + 1]).write_bytes(b"OK\n")
            return "exited", 0, stream(), b"secret"
        with patch.object(runner, "capture", side_effect=fake):
            result = runner.CodexRunner("mock", 1, lambda: False).run(
                Route("gpt-6-luna", "medium"), "synthetic", "OK")
        self.assertEqual(result.outcome, "completed")
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.usage["cached_input_tokens"], 2)
        self.assertEqual(result.usage["reasoning_output_tokens"], 0)
        self.assertEqual(result.final_sha256, hashlib.sha256(b"OK\n").hexdigest())
        self.assertIsNone(result.actual_model)
        self.assertIsNone(result.actual_effort)

    def test_api_or_ambiguous_login_blocks_exec(self):
        for status in (b"Logged in using an API key", b"ChatGPT", b""):
            with patch.object(runner, "capture", return_value=("exited", 0, status, b"")) as mock:
                result = runner.CodexRunner("mock", 1, lambda: False).run(Route("gpt-6-luna", "low"), "x", "x")
            self.assertEqual(result.outcome, "auth_denied")
            self.assertEqual(mock.call_count, 1)

    def test_invalid_jsonl_and_tool_events(self):
        for data in (b"{broken", b'{"type":"turn.completed"}',
                     stream({"type": "item.started", "item": {"type": "command_execution"}}),
                     stream({"type": "error", "message": "private"})):
            with self.subTest(data=data), self.assertRaises(ValueError):
                runner.parse_turn(data)

    def test_nonzero_exit_blocks_even_with_completion(self):
        with patch.object(runner, "capture", side_effect=[
            ("exited", 0, b"Logged in using ChatGPT", b""),
            ("exited", 7, stream(), b"private"),
        ]):
            result = runner.CodexRunner("mock", 1, lambda: False).run(Route("gpt-6-luna", "low"), "x", "x")
        self.assertEqual((result.outcome, result.exit_code), ("cli_failed", 7))

    def test_missing_final_file_blocks(self):
        with patch.object(runner, "capture", side_effect=[
            ("exited", 0, b"Logged in using ChatGPT", b""),
            ("exited", 0, stream(), b""),
        ]):
            result = runner.CodexRunner("mock", 1, lambda: False).run(Route("gpt-6-luna", "low"), "x", "x")
        self.assertEqual(result.outcome, "invalid_output")

    def test_timeout_and_emergency_stop_terminate_synthetic_child(self):
        with tempfile.TemporaryDirectory() as path:
            args = [sys.executable, "-c", "import time; time.sleep(10)"]
            result = runner.capture(args, path, lambda: False, 0.1)
            self.assertEqual(result[0], "timeout")
            self.assertIsNotNone(result[1])
            checks = iter((False, False, True))
            result = runner.capture(args, path, lambda: next(checks), 3)
            self.assertEqual(result[0], "stopped")
            self.assertIsNotNone(result[1])


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.events = []
        self.routes = []
        self.config = copy.deepcopy(CONFIG)

    def state(self, task):
        return controller.read_json(self.directory / "state.json")["tasks"][task]

    def execute(self, queue, outcomes=(), **kwargs):
        pending = iter(outcomes)
        outer = self

        class MockRunner:
            def __init__(self, executable, timeout, stop):
                pass

            def run(self, route, prompt, expected):
                outer.routes.append(asdict(route))
                next_result = next(pending)
                if isinstance(next_result, Exception):
                    raise next_result
                return runner.Result(next_result, final_text="private response")

        with patch.object(controller, "discover_codex", return_value="mock") as discover:
            code = controller.run_queue(self.config, queue, self.directory,
                                        runner_factory=MockRunner, emit=self.events.append, **kwargs)
            if not kwargs.get("enable_ai"):
                discover.assert_not_called()
            return code

    def test_python_only_then_resume(self):
        self.assertEqual(self.execute(QUEUE), 0)
        self.assertEqual(self.state("demo-python-v1")["status"], "completed")
        self.assertEqual(self.routes, [])
        self.assertEqual(self.execute(QUEUE, ["completed"], enable_ai=True), 0)
        self.assertEqual(self.execute(QUEUE, enable_ai=True), 0)
        self.assertEqual(len(self.routes), 1)

    def test_explicit_escalation_and_two_attempts_total(self):
        task = {**QUEUE[1], "escalate_to": "complex_engineering"}
        self.assertEqual(self.execute([task], ["contract_mismatch", "contract_mismatch"], enable_ai=True), 1)
        self.assertEqual(self.execute([task], enable_ai=True), 1)
        self.assertEqual(self.routes, [{"model": "gpt-6-luna", "effort": "low"},
                                       {"model": "gpt-6.2-sol", "effort": "medium"}])
        self.assertEqual(len(self.state(task["id"])["history"]), 2)
        self.assertNotIn("private response", (self.directory / "state.json").read_text())
        self.assertNotIn("private response", str(self.events))

    def test_cap_and_resume_with_checkpoint(self):
        tasks = [{**QUEUE[1], "id": f"demo-{i}"} for i in range(6)]
        self.assertEqual(self.execute(tasks, ["completed"] * 5, enable_ai=True), 4)
        self.assertEqual(self.execute(tasks, ["completed"], enable_ai=True), 0)
        self.assertEqual(len(self.routes), 6)

    def test_escalation_checkpoint_survives_session_cap(self):
        self.config["max_ai_invocations"] = 1
        task = {**QUEUE[1], "escalate_to": "documentation"}
        self.assertEqual(self.execute([task], ["contract_mismatch"], enable_ai=True), 4)
        self.assertEqual(self.state(task["id"])["status"], "retry")
        self.assertEqual(self.execute([task], ["completed"], enable_ai=True), 0)
        self.assertEqual(self.routes[-1]["effort"], "medium")

    def test_crash_blocks_until_explicit_recovery(self):
        task = QUEUE[1]
        with self.assertRaises(RuntimeError):
            self.execute([task], [RuntimeError("private")], enable_ai=True)
        self.assertEqual(self.state(task["id"])["status"], "running")
        with self.assertRaises(ValueError):
            self.execute([task], enable_ai=True)
        stop = self.directory / "STOP"
        stop.touch()
        self.assertEqual(self.execute([task], recover=task["id"]), 0)
        self.assertEqual(self.execute([task], enable_ai=True), 3)
        stop.unlink()
        self.assertEqual(self.execute([task], ["completed"], enable_ai=True), 0)
        self.assertEqual(len(self.state(task["id"])["history"]), 2)

    def test_attempted_task_is_bound_to_input(self):
        self.execute(QUEUE)
        with self.assertRaises(ValueError):
            self.execute([{**QUEUE[0], "text": "changed"}])

    def test_timeout_is_terminal_and_stops_session(self):
        tasks = [QUEUE[1], {**QUEUE[1], "id": "later"}]
        self.assertEqual(self.execute(tasks, ["timeout"], enable_ai=True), 1)
        self.assertEqual(self.state(QUEUE[1]["id"])["status"], "failed")
        self.assertEqual(len(self.routes), 1)

    def test_concurrent_session_rejected(self):
        with controller.session_lock(self.directory), self.assertRaises(OSError):
            self.execute(QUEUE, enable_ai=True)

    def test_policy_rejects_paths_and_write_mode(self):
        with self.assertRaises(ValueError):
            self.execute([{**QUEUE[1], "path": "reserved.csv"}])
        self.config["sandbox"] = "workspace-write"
        with self.assertRaises(ValueError):
            self.execute(QUEUE)

    def test_freeform_result_is_separate_from_log(self):
        task = {key: value for key, value in QUEUE[1].items() if key != "expected"}
        self.assertEqual(self.execute([task], ["completed"], enable_ai=True), 0)
        self.assertEqual(controller.read_json(self.directory / (task["id"] + ".result.json")),
                         {"answer": "private response"})
        self.assertNotIn("private response", str(self.events))
        self.assertNotIn("private response", (self.directory / "state.json").read_text())


if __name__ == "__main__":
    unittest.main()
