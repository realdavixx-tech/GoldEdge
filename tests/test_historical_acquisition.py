import csv
import io
import json
import lzma
from datetime import UTC, datetime, timedelta
import os
import socket
import struct
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError

from goldedge.historical_acquisition import (
    RECORD, AdaptiveRequestController, PersistentHTTPTransport,
    _reservoir_push, _retry_after_seconds, _write_parquet_unit, compare_jforex, decode_bi5,
    fx_units, historical_zone, obtain_interval, interval, plan_for, RunLock,
    qualify_us100, _retry_delay, run_recoverable_workstream, _compact_qa_summary,
    second_tuesday, us100_units, RestrictionError, StopFileEvent,
    request_acquisition_pause, acquisition_heartbeat, _SocketDeadline, EndpointError,
)


def bi5(rows):
    payload = b"".join(RECORD.pack(*row) for row in rows)
    return lzma.compress(payload)


class FakeResponse:
    def __init__(self, data, status=200, headers=None):
        self.data = data
        self.status = status
        self.headers = headers or {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self, size=-1):
        return self.data if size < 0 else self.data[:size]


class HistoricalAcquisitionTests(unittest.TestCase):
    def test_bi5_field_order_scale_and_volumes(self):
        data = bi5([(1234, 108765, 108760, 0.75, 0.5)])
        rows = decode_bi5(data, "EURUSD", "2015-02-10", 8)
        self.assertEqual(len(rows), 1)
        stamp, bid, ask, bid_volume, ask_volume = rows[0]
        self.assertEqual(stamp, datetime(2015, 2, 10, 8, 0, 1, 234000, tzinfo=UTC))
        self.assertAlmostEqual(bid, 1.08760)
        self.assertAlmostEqual(ask, 1.08765)
        self.assertEqual((bid_volume, ask_volume), (0.5, 0.75))

    def test_bi5_rejects_bad_order_time_and_quotes(self):
        for values in (
            [(3_600_000, 100_001, 100_000, 1.0, 1.0)],
            [(2, 100_000, 100_001, 1.0, 1.0)],
            [(1, 100_001, 100_000, -1.0, 1.0)],
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                decode_bi5(bi5(values), "EURUSD", "2015-02-10", 8)

    def test_bi5_rejects_wrong_price_scale(self):
        with self.assertRaisesRegex(ValueError, "scale"):
            decode_bi5(bi5([(1, 108_765, 108_760, 0.75, 0.5)]),
                       "US100", "2015-02-10", 8)

    def test_spread_reservoir_is_bounded_and_keeps_exact_extrema(self):
        import random
        from array import array
        state = {"count": 0, "spreads": array("d"), "bps": array("d"),
                 "min_spread": float("inf"), "max_spread": -float("inf"),
                 "min_bps": float("inf"), "max_bps": -float("inf")}
        rng = random.Random(2026)
        for value in (1.0, 3.0, 2.0, 5.0):
            _reservoir_push(state, value, value * 10, rng, limit=2)
        self.assertEqual(state["count"], 4)
        self.assertEqual(len(state["spreads"]), 2)
        self.assertEqual((state["min_spread"], state["max_spread"]), (1.0, 5.0))
        self.assertEqual((state["min_bps"], state["max_bps"]), (10.0, 50.0))

    def test_london_window_tracks_historical_dst(self):
        units = {u["date"]: u for u in fx_units(plan_for("fx-london"))}
        self.assertEqual([x["hour_utc"] for x in units["2021-03-26"]["hours"]], [6, 7, 8, 9])
        self.assertEqual([x["hour_utc"] for x in units["2021-03-29"]["hours"]], [5, 6, 7, 8])
        self.assertEqual(units["2021-03-29"]["start_utc"], "2021-03-29T05:55:00+00:00")
        self.assertEqual(units["2021-03-29"]["end_utc"], "2021-03-29T08:35:00+00:00")
        self.assertNotEqual(historical_zone("Europe/London").utcoffset(
            datetime(2021, 3, 26, 7, tzinfo=historical_zone("Europe/London"))),
            historical_zone("Europe/London").utcoffset(
                datetime(2021, 3, 29, 7, tzinfo=historical_zone("Europe/London"))))

    def test_us100_session_uses_chicago_dst_and_discovery_only(self):
        units = {u["session_open_date"]: u for u in us100_units(plan_for("us100"))}
        winter = units["2021-03-11"]
        summer = units["2021-03-14"]
        self.assertEqual(winter["start_utc"], "2021-03-11T23:00:00+00:00")
        self.assertEqual(summer["start_utc"], "2021-03-14T22:00:00+00:00")
        self.assertTrue(all("2022" not in i["date"] for u in units.values() for i in u["intervals"]))
        self.assertEqual(second_tuesday(2021), datetime(2021, 2, 9).date())

    def test_exact_jforex_reconciliation(self):
        rows = decode_bi5(bi5([(1000, 108765, 108760, 0.75, 0.5)]),
                          "EURUSD", "2015-02-10", 8)
        with tempfile.TemporaryDirectory() as folder:
            reference = Path(folder) / "reference.csv"
            with reference.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=("timestamp_utc", "bid", "ask", "bid_volume", "ask_volume"))
                writer.writeheader()
                writer.writerow({"timestamp_utc": "2015-02-10T08:00:01.000+00:00",
                                 "bid": "1.0876", "ask": "1.08765",
                                 "bid_volume": "0.5", "ask_volume": "0.75"})
            result = compare_jforex(rows, reference, 100000)
        self.assertTrue(result["equivalent"])

    def test_validated_bi5_converts_to_existing_parquet_schema(self):
        import polars as pl
        row = interval("US100", "2015-02-10", 8)
        payload = bi5([(1000, 10_000_100, 10_000_000, 1.25, 1.0),
                       (2000, 10_000_200, 10_000_100, 1.5, 1.25)])
        unit = {"id": "2015-02-10", "session_open_date": "2015-02-10",
                "start_utc": "2015-02-10T08:00:00+00:00",
                "end_utc": "2015-02-10T09:00:00+00:00",
                "interval_ids": [row["id"]], "intervals": [row]}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            obtain_interval(row, root, opener=lambda *_a, **_k: FakeResponse(payload))
            result = _write_parquet_unit("us100", unit, root)
            target = root / "parquet" / "US100" / "2015" / "2015-02-10" / "ticks.parquet"
            df = pl.read_parquet(target)
        self.assertEqual(result["symbols"]["US100"]["ticks"], 2)
        self.assertEqual(df.schema, {"timestamp_utc": pl.Datetime("ms", "UTC"),
                                     "bid": pl.Float64, "ask": pl.Float64,
                                     "bid_volume": pl.Float64, "ask_volume": pl.Float64})
        self.assertEqual(df["bid"].to_list(), [10000.0, 10000.1])

    def test_cache_integrity_and_retry_backoff(self):
        row = interval("EURUSD", "2015-02-10", 8)
        payload = bi5([(1000, 108765, 108760, 0.75, 0.5)])
        calls = []
        delays = []

        def opener(request, timeout):
            calls.append(request.full_url)
            if len(calls) < 3:
                raise HTTPError(request.full_url, 503, "busy", {"Retry-After": "2"}, None)
            return FakeResponse(payload)

        with tempfile.TemporaryDirectory() as folder:
            data, meta = obtain_interval(row, Path(folder), opener=opener, sleeper=delays.append)
            self.assertEqual(data, payload)
            self.assertEqual(meta["origin"], "download")
            self.assertEqual(delays, [2, 2])
            self.assertEqual(obtain_interval(row, Path(folder), opener=lambda *_a, **_k: self.fail("cache miss"))[1]["origin"], "cache")
            raw = Path(folder) / "raw" / "EURUSD" / "2015-02-10" / "08.bi5"
            raw.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                obtain_interval(row, Path(folder))

    def test_adaptive_download_records_verified_bytes_latency_and_retry_telemetry(self):
        row = interval("EURUSD", "2015-02-10", 8)
        payload = bi5([(1000, 108765, 108760, 0.75, 0.5)])
        controller = AdaptiveRequestController(worker_cap=2)
        telemetry = {"attempt_count": 0, "retry_count": 0, "request_latency_ms": [],
                     "http_statuses": [], "retry_delays_seconds": []}
        with tempfile.TemporaryDirectory() as folder:
            data, meta = obtain_interval(row, Path(folder), opener=lambda *_a, **_k: FakeResponse(payload),
                                         controller=controller, telemetry=telemetry)
        self.assertEqual(data, payload)
        self.assertEqual(meta["transport"]["attempt_count"], 1)
        self.assertEqual(controller.snapshot()["verified_bytes"], len(payload))
        self.assertEqual(controller.snapshot()["verified_ticks"], 1)
        self.assertEqual(controller.snapshot()["requests_started"], 1)
        self.assertEqual(telemetry["http_statuses"], [200])

    def test_http_retry_without_provider_hint_uses_bounded_backoff(self):
        self.assertEqual([_retry_delay({}, i) for i in range(5)], [10, 20, 40, 80, 120])
        self.assertEqual(_retry_delay({"Retry-After": "3"}, 0), 3)

    def test_adaptive_controller_ramps_on_verified_data_and_reduces_on_overload(self):
        controller = AdaptiveRequestController(worker_cap=4, healthy_window=2)
        for _ in range(2):
            started = controller.acquire()
            controller.complete(started, status=200, outcome="verified",
                                verified_bytes=50, verified_ticks=5, latency_ms=3)
        self.assertEqual(controller.concurrency, 2)
        self.assertEqual(controller.snapshot()["verified_bytes"], 100)
        first = controller.acquire()
        second = controller.acquire()
        controller.complete(first, status=429, outcome="retryable", retry_after=0)
        self.assertEqual(controller.concurrency, 1)
        controller.complete(second, status=200, outcome="verified", latency_ms=5)
        snapshot = controller.snapshot()
        self.assertEqual(snapshot["retryable_errors"], 1)
        self.assertEqual(snapshot["status_counts"]["429"], 1)

    def test_adaptive_controller_honors_long_retry_after_and_stops_on_restriction(self):
        self.assertEqual(_retry_after_seconds({"Retry-After": "601"}), 601.0)
        controller = AdaptiveRequestController(worker_cap=2)
        started = controller.acquire()
        controller.complete(started, status=503, outcome="retryable", retry_after=601)
        self.assertGreater(controller._cooldown_until - __import__("time").monotonic(), 600)
        restricted = AdaptiveRequestController(worker_cap=2)
        started = restricted.acquire()
        restricted.complete(started, status=403, outcome="restricted")
        with self.assertRaisesRegex(RestrictionError, "explicit provider restriction"):
            restricted.acquire()

    def test_acquisition_pause_is_a_cross_process_checkpoint_file(self):
        with tempfile.TemporaryDirectory() as folder:
            data_root = Path(folder)
            event = StopFileEvent(data_root / ".acquisition-pause.request")
            self.assertFalse(event.is_set())
            created = request_acquisition_pause(data_root)
            self.assertTrue(event.is_set())
            self.assertEqual(created, event.path)

    def test_persistent_transport_reuses_thread_local_https_connection(self):
        from email.message import Message
        from unittest.mock import patch

        class FakeSocket:
            def settimeout(self, _timeout):
                pass

        class FakeHTTPResponse:
            status, reason = 200, "OK"
            def __init__(self):
                self.headers = Message()
                self.body = b"BI5"
                self.closed = False
            def read(self, size=-1):
                if size < 0:
                    result, self.body = self.body, b""
                else:
                    result, self.body = self.body[:size], self.body[size:]
                if not self.body:
                    self.closed = True
                return result
            def isclosed(self):
                return self.closed
            def close(self):
                self.closed = True
            def getheader(self, _name):
                return None

        class FakeConnection:
            def __init__(self, *_args, **_kwargs):
                self.sock = None
                self.requests = []
            def connect(self):
                self.sock = FakeSocket()
            def request(self, method, path, body=None, headers=None):
                self.requests.append((method, path, body, headers))
            def getresponse(self):
                return FakeHTTPResponse()
            def close(self):
                self.sock = None

        created = []
        def factory(*args, **kwargs):
            connection = FakeConnection(*args, **kwargs)
            created.append(connection)
            return connection

        transport = PersistentHTTPTransport()
        with patch("goldedge.historical_acquisition.http.client.HTTPSConnection", side_effect=factory):
            for hour in (8, 9):
                request = __import__("urllib.request", fromlist=["Request"]).Request(
                    f"https://www.dukascopy.com/datafeed/EURUSD/2015/01/10/{hour:02}h_ticks.bi5")
                with transport(request, timeout=30) as response:
                    self.assertEqual(response.read(), b"BI5")
        self.assertEqual(len(created), 1)
        self.assertEqual(len(created[0].requests), 2)
        self.assertEqual(transport.snapshot()["connections_reused"], 1)

    def test_persistent_transport_rejects_redirect_outside_provider_domain(self):
        from email.message import Message
        from unittest.mock import patch

        class FakeResponse:
            status, reason = 302, "Found"
            headers = Message()
            def read(self, _size=-1):
                return b""
            def isclosed(self):
                return True
            def close(self):
                pass
            def getheader(self, name):
                return "https://example.net/data" if name == "Location" else None

        class FakeConnection:
            sock = None
            def __init__(self, *_args, **_kwargs):
                pass
            def connect(self):
                self.sock = self
            def settimeout(self, _timeout):
                pass
            def request(self, *_args, **_kwargs):
                pass
            def getresponse(self):
                return FakeResponse()
            def close(self):
                pass

        transport = PersistentHTTPTransport()
        request = __import__("urllib.request", fromlist=["Request"]).Request(
            "https://www.dukascopy.com/datafeed/EURUSD/2015/01/10/08h_ticks.bi5")
        with patch("goldedge.historical_acquisition.http.client.HTTPSConnection", FakeConnection):
            with self.assertRaisesRegex(URLError, "Unexpected BI5 redirect"):
                transport(request, timeout=30)

    def test_deadline_interrupts_socket_read(self):
        first, second = socket.socketpair()
        with first, second:
            # On Winsock a pending select can complete at its bounded idle timeout.
            first.settimeout(0.2)
            deadline = _SocketDeadline(first, 0.05)
            try:
                try:
                    self.assertEqual(first.recv(1), b"")
                except (ConnectionError, TimeoutError):
                    pass
                self.assertTrue(deadline.expired.is_set())
            finally:
                deadline.close()

    def test_heartbeat_reports_active_requests_before_first_completion(self):
        controller = AdaptiveRequestController(worker_cap=2)
        controller.acquire(interval_id="EURUSD|2015-02-10|08")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with acquisition_heartbeat(root, controller, ["fx-london"], "adaptive"):
                live = json.loads((root / "acquisition-live.json").read_text())
                self.assertTrue(live["running"])
                self.assertEqual(live["active_requests"][0]["interval"], "EURUSD|2015-02-10|08")
                self.assertEqual(live["verified_intervals_per_second"], 0)
            self.assertFalse(json.loads((root / "acquisition-live.json").read_text())["running"])

    def test_429_cooldown_survives_restart_and_pause(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cooldown = root / "provider-cooldown.json"
            controller = AdaptiveRequestController(worker_cap=4, cooldown_path=cooldown)
            started = controller.acquire()
            controller.complete(started, status=429, outcome="retryable", retry_after=600)
            fresh = AdaptiveRequestController(worker_cap=4, paced=True, cooldown_path=cooldown)
            live = fresh.snapshot()
            self.assertGreater(live["provider_cooldown_seconds_remaining"], 590)
            self.assertFalse(live["stall_detected"])
            stop = StopFileEvent(request_acquisition_pause(root))
            with self.assertRaisesRegex(RuntimeError, "checkpoint was requested"):
                fresh.acquire(stop)

    def test_insecure_redirect_is_recorded_and_stops_both_workstreams(self):
        requests = []

        def redirect(request, timeout):
            requests.append(request.full_url)
            raise EndpointError(301, "http://datafeed.dukascopy.com")

        controller = AdaptiveRequestController(worker_cap=2)
        row = interval("EURUSD", "2015-02-10", 8)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(RestrictionError, "Unexpected BI5 redirect"):
                obtain_interval(row, Path(folder), opener=redirect, controller=controller)
        self.assertEqual(len(requests), 1)
        self.assertTrue(requests[0].startswith("https://datafeed.dukascopy.com/"))
        live = controller.snapshot()
        self.assertEqual(live["status_counts"], {"301": 1})
        self.assertEqual(live["retries"], 0)
        self.assertIn("http://datafeed.dukascopy.com", live["last_failure"]["detail"])
        self.assertTrue(controller.restricted)

    def test_automatic_resume_uses_bounded_backoff_and_stops_after_recovery(self):
        calls, delays = [], []

        def runner(workstream, data_root, action, **kwargs):
            calls.append(action)
            if len(calls) < 3:
                return {"attempt": str(len(calls)), "status": "inconclusive", "network_paused": True,
                        "missing_intervals": [{"status": "transient_failed",
                                                "detail": "Bounded retries exhausted for url: HTTP 503"}]}
            return {"attempt": str(len(calls)), "status": "inconclusive", "network_paused": False,
                    "missing_intervals": [{"status": "empty_response_unverified"}]}

        result = run_recoverable_workstream(
            "fx-london", Path("synthetic"), "start", max_resumes=3,
            backoff_base_seconds=2, backoff_max_seconds=3, runner=runner, sleeper=delays.append)
        self.assertEqual(calls, ["start", "resume", "resume"])
        self.assertEqual(delays, [2, 3])
        self.assertEqual(result["automatic_recovery"]["status"], "no_retryable_network_failure")
        self.assertEqual(result["automatic_recovery"]["resume_rounds_used"], 2)

    def test_automatic_resume_honors_retry_after_and_does_not_repeat_restrictions(self):
        delays = []
        calls = []

        def runner(workstream, data_root, action, **kwargs):
            calls.append(action)
            if len(calls) == 1:
                return {"attempt": "1", "status": "inconclusive", "network_paused": True,
                        "missing_intervals": [{"status": "transient_failed",
                                                "detail": "Bounded retries exhausted for url: HTTP 429; Retry-After=10"}]}
            return {"attempt": "2", "status": "inconclusive", "network_paused": True,
                    "missing_intervals": [{"status": "restricted", "error_type": "RestrictionError"}]}

        result = run_recoverable_workstream(
            "us100", Path("synthetic"), "resume", max_resumes=4,
            backoff_base_seconds=2, backoff_max_seconds=3, runner=runner, sleeper=delays.append)
        self.assertEqual(calls, ["resume", "resume"])
        self.assertEqual(delays, [10])
        self.assertEqual(result["automatic_recovery"]["status"], "no_retryable_network_failure")

    def test_automatic_resume_stops_for_nonretryable_and_long_retry_after(self):
        for detail in ("Provider returned non-retryable HTTP 410",
                       "Provider Retry-After exceeds five minutes; stop and resume after that interval"):
            calls, delays = [], []

            def runner(workstream, data_root, action, **kwargs):
                calls.append(action)
                return {"attempt": "1", "status": "inconclusive", "network_paused": True,
                        "missing_intervals": [{"status": "transient_failed", "detail": detail}]}

            run_recoverable_workstream("fx-london", Path("synthetic"), "resume",
                runner=runner, sleeper=delays.append)
            self.assertEqual(calls, ["resume"])
            self.assertEqual(delays, [])

    def test_404_is_explicit_unresolved_not_a_closure(self):
        row = interval("GBPUSD", "2015-02-10", 8)

        def missing(request, timeout):
            raise HTTPError(request.full_url, 404, "not found", {}, None)

        with tempfile.TemporaryDirectory() as folder:
            _, meta = obtain_interval(row, Path(folder), opener=missing)
            self.assertEqual(meta["status"], "not_found_unverified")
            self.assertIn("not classified as a market closure", meta["classification"])

    def test_empty_http_response_is_unresolved_and_retryable(self):
        row = interval("EURUSD", "2015-01-01", 6)
        valid = bi5([(1000, 120_001, 120_000, 1.0, 0.75)])
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder)
            _, empty = obtain_interval(row, data_dir, opener=lambda *_a, **_k: FakeResponse(b""))
            self.assertEqual(empty["status"], "empty_response_unverified")
            self.assertEqual(empty["sha256"], "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
            self.assertIn("not classified", empty["classification"])
            cached = obtain_interval(row, data_dir, opener=lambda *_a, **_k: self.fail("unexpected retry"))
            self.assertEqual(cached[1]["status"], "empty_response_unverified")
            _, recovered = obtain_interval(row, data_dir, retry_missing=True,
                opener=lambda *_a, **_k: FakeResponse(valid))
            self.assertEqual(recovered["status"], "downloaded")

    def test_invalid_provider_payload_records_hash_and_reason(self):
        row = interval("EURUSD", "2015-01-01", 7)
        body = b"not a BI5 response"
        with tempfile.TemporaryDirectory() as folder:
            _, result = obtain_interval(row, Path(folder), opener=lambda *_a, **_k: FakeResponse(body))
            self.assertEqual(result["status"], "invalid_payload")
            self.assertEqual(result["sha256"], __import__("hashlib").sha256(body).hexdigest())
            self.assertIn("LZMA", result["error_type"])
            self.assertIn("not classified", result["classification"])

    def test_run_lock_recovers_dead_process_after_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "acquisition.lock"
            path.write_text(json.dumps({"pid": 2**31 - 1, "started_utc": "stale"}), encoding="utf-8")
            with RunLock(path):
                lock = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(lock["pid"], os.getpid())
                self.assertIn("recovered_stale_lock", lock)
            self.assertFalse(path.exists())

    def test_us100_qualification_handles_all_intervals_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            report = qualify_us100(Path(folder))
        self.assertEqual(report["status"], "inconclusive")
        self.assertEqual(report["verified_hour_files"], 0)
        self.assertEqual(len(report["missing_intervals"]), 41_998)
        self.assertTrue(all(row["fresh_minute_coverage_pct"] == 0 for row in report["annual"]))

    def test_us100_missing_hour_total_includes_sessions_without_parquet(self):
        from unittest.mock import patch

        rows = [
            {"id": f"USATECHIDXUSD|2015-01-02|{hour:02}", "feed": "USATECHIDXUSD",
             "date": "2015-01-02", "hour_utc": hour}
            for hour in (8, 9)
        ]
        unit = {"session_open_date": "2015-01-02", "start_utc": "2015-01-02T08:00:00+00:00",
                "end_utc": "2015-01-02T10:00:00+00:00", "intervals": rows,
                "interval_ids": [row["id"] for row in rows]}
        with tempfile.TemporaryDirectory() as folder, \
             patch("goldedge.historical_acquisition.us100_units", return_value=[unit]), \
             patch("goldedge.historical_acquisition.intervals_for", return_value=rows), \
             patch("goldedge.historical_acquisition._interval_status", return_value={"status": "pending", "ticks": 0}):
            report = qualify_us100(Path(folder), write_report=False)
        self.assertEqual(report["totals"]["missing_hour_files"], 2)
        self.assertEqual(report["annual"][0]["missing_hour_files"], 2)
        self.assertEqual(len(report["missing_intervals"]), 2)

    def test_manifest_qa_summary_does_not_duplicate_full_inventories(self):
        summary = _compact_qa_summary({"days": [1], "sessions": [2], "missing_intervals": [3],
                                       "annual": [{"year": 2015}], "totals": {"ticks": 1}})
        self.assertEqual(summary, {"annual": [{"year": 2015}], "totals": {"ticks": 1}})


if __name__ == "__main__":
    unittest.main()
