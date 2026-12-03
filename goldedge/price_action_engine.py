"""BOOK-010 synthetic signal orchestration.

Automatically connects impulse, pullback, DD and FB
components. No historical loaders, orders or registry.
"""
from dataclasses import dataclass, replace

from .price_action_baseline import AUTHOR, DD, FEATURES
from .execution import Quote, check
from .price_action import signal_pips

from .price_action_context import (
    ContextTracker,
    ContextSnapshot,
)

from .price_action_dd import (
    detect_dd,
    ArmedDD,
    DDSignal,
)

from .price_action_fb import (
    FirstBreak,
    FBDecision,
)


@dataclass(frozen=True)
class GateRequest:
    strategy_id: str
    direction: int
    trigger: int
    invalidation: int
    snapshot: ContextSnapshot


@dataclass(frozen=True)
class SignalEvent:
    dd: DDSignal | None = None
    fb: FBDecision | None = None


class SignalEngine:

    def __init__(self, gate_provider=None):
        check(
            gate_provider is None or callable(gate_provider),
            "Invalid gate provider"
        )

        self.context = ContextTracker()
        self.gate_provider = gate_provider

        self.impulse_id = None
        self.dd = None
        self.fb = None

        self.dd_consumed = False
        self.dd_floor_seq = -1

    def gates(
        self, strategy_id, direction,
        trigger, invalidation, snapshot
    ):
        if self.gate_provider is None:
            return None, None

        request = GateRequest(
            strategy_id,
            direction,
            trigger,
            invalidation,
            snapshot
        )

        result = self.gate_provider(request)

        check(
            isinstance(result, tuple)
            and len(result) == 2
            and all(
                v is None or type(v) is bool
                for v in result
            ),
            "Invalid synthetic gate result"
        )

        return result

    def reset_detectors(self, impulse_id=None):
        self.impulse_id = impulse_id
        self.dd = None
        self.fb = None
        self.dd_consumed = False
        self.dd_floor_seq = -1

    @staticmethod
    def small_bar(bar):
        width = bar.high-bar.low
        body = abs(bar.close-bar.open)

        return (
            width <= DD["small_range_pips"]
            or body / width <= DD["body_fraction_max"]
        )

    def dd_group(self):
        """Longest consecutive qualifying suffix.

        Groups exceeding six bars are rejected in
        this conservative prototype.
        """

        group = []

        for bar in reversed(self.context.pullback):
            if not self.small_bar(bar):
                break

            group.append(bar)

            if len(group) > DD["group_max"]:
                return ()

        group.reverse()

        if len(group) < DD["group_min"]:
            return ()

        if group[0].start_seq <= self.dd_floor_seq:
            return ()

        return tuple(group)

    def refresh_dd(self, snapshot):
        """Arm only after completed bars become available."""

        self.dd = None

        if self.dd_consumed:
            return

        group = self.dd_group()

        if not group:
            return

        # Geometry preview only. Never arm this
        # temporary candidate without actual gates.
        preview = detect_dd(
            group,
            snapshot.impulse.median_range,
            snapshot.dd_context(True, True)
        )

        if preview is None:
            return

        path, stop = self.gates(
            preview.strategy_id,
            preview.direction,
            preview.trigger,
            preview.invalidation,
            snapshot
        )

        candidate = detect_dd(
            group,
            snapshot.impulse.median_range,
            snapshot.dd_context(path, stop)
        )

        if candidate is not None:
            self.dd = ArmedDD(candidate)

    def step(self, quote, seq):
        check(isinstance(quote, Quote), "Invalid quote")

        # Capture pre-event context. The event may
        # close a bar, but that newly closed bar
        # cannot inform its own signal.
        previous_snapshot = self.context.snapshot
        previous_impulse = self.context.active_impulse
        previous_partial = self.context.builder.partial

        snapshot = self.context.step(quote, seq)
        impulse = self.context.active_impulse

        closed = (
            self.context.history[-1]
            if self.context.history
            and self.context.history[-1].end_seq == seq
            else None
        )

        if impulse is None:
            self.reset_detectors()
            return SignalEvent()

        if impulse.impulse_id != self.impulse_id:
            self.reset_detectors(impulse.impulse_id)

        prior_valid = (
            previous_snapshot is not None
            and previous_impulse == impulse
        )

        # A previous completed snapshot cannot erase an adverse
        # excursion already observed in the still-forming bar.
        # Only the pre-event partial is used for crossing decisions.
        intrabar_depth_ok = True
        if prior_valid and previous_partial is not None:
            d = impulse.direction
            extreme = previous_partial.low if d == 1 else previous_partial.high
            depth = d * (impulse.end-extreme) / (d * (impulse.end-impulse.start))
            intrabar_depth_ok = depth <= FEATURES["pullback_depth_core"][1]

        price = signal_pips(quote)

        fb_result = None
        dd_result = None

        # Process existing FB state against the
        # preceding completed bar.
        if self.fb is not None:
            ctx = None

            if (
                prior_valid
                and self.fb.status == "tracking"
                and impulse.direction * (
                    price-self.fb.trigger
                ) >= 0
            ):
                b = self.fb.previous_bar

                tip = (
                    b.low if impulse.direction == 1
                    else b.high
                )

                path, stop = self.gates(
                    "BV010-S02",
                    impulse.direction,
                    self.fb.trigger,
                    tip-impulse.direction*AUTHOR["tip_break_pips"],
                    previous_snapshot
                )

                ctx = previous_snapshot.fb_context(
                    path, stop
                )
                if not intrabar_depth_ok:
                    ctx = replace(
                        ctx, straight_substantial_pullback=False,
                        ema_lag=False
                    )

            fb_result = self.fb.step(
                quote, seq, ctx
            )

            if fb_result is not None:
                check(
                    self.context.first_break_seq == seq,
                    "First-break clock disagreement"
                )

            elif (
                closed is not None
                and self.fb.status == "tracking"
            ):
                check(
                    self.fb.previous_bar == closed,
                    "FB bar clock disagreement"
                )

        # Evaluate an already armed DD before
        # replacing it with a newly completed group.
        if self.dd is not None:
            c = self.dd.candidate

            valid = (
                prior_valid
                and previous_snapshot.core_pullback
                and intrabar_depth_ok
                and previous_snapshot.ema_near
            )

            crossing = (
                c.direction * (price-c.trigger) >= 0
            )

            if valid and crossing:
                path, stop = self.gates(
                    c.strategy_id,
                    c.direction,
                    c.trigger,
                    c.invalidation,
                    previous_snapshot
                )

                valid = (
                    path is True and stop is True
                )

            dd_result = self.dd.step(
                quote,
                seq,
                context_valid=valid,
                bar_closed=closed is not None
            )

            if dd_result is not None:
                self.dd_consumed = True

            if self.dd.status != "armed":
                self.dd_floor_seq = seq
                self.dd = None

        # Only now publish new detector state.
        if (
            closed is not None
            and snapshot is not None
            and snapshot.as_of_seq == seq
        ):
            if self.fb is None:
                self.fb = FirstBreak(
                    impulse.direction,
                    impulse.impulse_id,
                    closed
                )

            self.refresh_dd(snapshot)

        return SignalEvent(
            dd=dd_result,
            fb=fb_result
        )
