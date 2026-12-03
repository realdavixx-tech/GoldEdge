import json
import unittest

from decimal import Decimal

from goldedge.price_action_baseline import (
    BASELINE,
    BASELINE_PATH,
    EXPECTED_FINGERPRINT,
    AUTHOR,
    CHART,
    FEATURES,
    SYNTHETIC,
    fingerprint,
    validate_baseline,
)

from goldedge.price_action import (
    EventBarBuilder,
    ClosedBarEMA,
    PIP,
)

from goldedge.price_action_filters import (
    FilteredSignalEngine,
)

from goldedge.price_action_execution import (
    ExecutionConfig,
)


class BaselineTests(unittest.TestCase):

    def raw(self):
        return json.loads(
            BASELINE_PATH.read_text(
                encoding="utf-8-sig"
            )
        )

    def test_fingerprint_matches(self):
        self.assertEqual(
            fingerprint(self.raw()),
            EXPECTED_FINGERPRINT
        )

    def test_parameter_tampering_rejected(self):
        data = self.raw()

        data["dd"]["group_min"] = 3

        with self.assertRaises(RuntimeError):
            validate_baseline(data)

    def test_historical_release_blocked(self):
        for field in (
            "historical_execution_allowed",
            "reserved_validation_allowed",
            "live_execution_allowed"
        ):
            self.assertIs(BASELINE[field], False)

            data = self.raw()
            data[field] = True

            with self.assertRaises(RuntimeError):
                validate_baseline(data)

    def test_configuration_immutable(self):
        with self.assertRaises(TypeError):
            AUTHOR["event_count"] = 140

        with self.assertRaises(TypeError):
            FEATURES["pullback_depth_core"][0] = 0.3

    def test_engine_defaults_match_baseline(self):
        builder = EventBarBuilder()
        ema = ClosedBarEMA()
        filtered = FilteredSignalEngine()

        execution = ExecutionConfig(
            0, 0, 1000, 1,
            Decimal("0.2")
        )

        self.assertEqual(
            builder.event_count,
            AUTHOR["event_count"]
        )

        self.assertEqual(
            ema.period,
            AUTHOR["ema_period"]
        )

        self.assertEqual(
            ema.warmup,
            CHART["warmup_bars"]
        )

        self.assertEqual(
            filtered.max_gap_ms,
            SYNTHETIC["max_gap_ms"]
        )

        self.assertEqual(
            execution.max_gap_ms,
            SYNTHETIC["max_gap_ms"]
        )

        self.assertEqual(
            PIP, Decimal(str(CHART["pip"]))
        )


if __name__ == "__main__":
    unittest.main()
