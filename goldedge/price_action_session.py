"""Session-scoped BOOK-010 replay primitive.

Synthetic qualification only. Accepts already supplied Quote events;
no market-data loader, registry writer, broker connection or CLI.
"""
from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from .execution import Quote, check
from .price_action_engine import SignalEvent
from .price_action_execution import (
    SyntheticExecution, ExecutionConfig, EntryIntent, TradeResult,
    GapCensoredPosition,
)
from .price_action_management import ExitObservation, TipUpdate


@dataclass(frozen=True)
class SessionClock:
    start_ms: int
    entry_start_ms: int
    entry_end_ms: int
    exit_ms: int
    end_ms: int

    def __post_init__(self):
        values = (
            self.start_ms, self.entry_start_ms, self.entry_end_ms,
            self.exit_ms, self.end_ms
        )
        check(all(type(v) is int and v >= 0 for v in values),
              "Invalid session clock")
        check(all(a < b for a, b in zip(values, values[1:])),
              "Unordered session clock")

    @classmethod
    def london_discovery(cls, day):
        check(type(day) is date and 2015 <= day.year <= 2021
              and day.weekday() < 5, "Outside discovery weekdays")
        zone = ZoneInfo("Europe/London")

        def clock(hour, minute):
            return int(datetime.combine(
                day, time(hour, minute), tzinfo=zone
            ).timestamp() * 1000)

        return cls(clock(6, 55), clock(8, 30), clock(9, 25),
                   clock(9, 30), clock(9, 35))


@dataclass(frozen=True)
class TerminalPosition:
    intent: EntryIntent
    entry_price: str
    entry_ms: int
    entry_seq: int
    tip_trigger: int | None
    tip_updates: tuple[TipUpdate, ...]
    exit_observation: ExitObservation | None
    emergency_seen: bool


@dataclass(frozen=True)
class SessionResult:
    trades: tuple[TradeResult, ...]
    censored_positions: tuple[GapCensoredPosition, ...]
    censored_entries: tuple
    expired_entries: tuple[EntryIntent, ...]
    pending_entry: EntryIntent | None
    terminal_position: TerminalPosition | None
    raw_events: int
    chart_events: int
    first_exit_quote_delay_ms: int | None
    gap_count: int
    outside_window_signals: int

    @property
    def complete_accounting(self):
        return (
            self.raw_events > 0
            and self.first_exit_quote_delay_ms is not None
            and self.first_exit_quote_delay_ms <= 5000
            and not self.censored_positions
            and not self.censored_entries
            and self.pending_entry is None
            and self.terminal_position is None
        )


class SessionReplay(SyntheticExecution):
    """Separate DD/FB execution ledgers and raw/chart event clocks."""

    def __init__(self, config, clock, family, event_policy="all_updates"):
        check(isinstance(config, ExecutionConfig), "Invalid execution config")
        check(isinstance(clock, SessionClock), "Invalid session")
        check(family in ("DD", "FB"), "Invalid family")
        check(event_policy in ("all_updates", "price_changes"),
              "Invalid chart policy")
        check(config.entry_latency_ms + config.entry_window_ms
              <= clock.exit_ms - clock.entry_end_ms,
              "Entry service can extend past scheduled exit")
        check(clock.exit_ms + config.exit_latency_ms < clock.end_ms,
              "Scheduled exit cannot become eligible in session")
        super().__init__(config)
        self.clock = clock
        self.family = family
        self.event_policy = event_policy
        self.previous_raw = None
        self.raw_events = 0
        self.chart_events = 0
        self.first_exit_quote_delay_ms = None
        self.outside_window_signals = 0
        self.finished = False

    def select_intent(self, event):
        selected = SignalEvent(
            dd=event.dd if self.family == "DD" else None,
            fb=event.fb if self.family == "FB" else None,
        )
        intent = super().select_intent(selected)
        if intent is None:
            return None
        if not self.clock.entry_start_ms <= intent.decision_ms < self.clock.entry_end_ms:
            self.outside_window_signals += 1
            return None
        return intent

    def scheduled_exit(self, quote, seq):
        # The clock is known before the day begins; no quote from
        # the future is used to submit the session close order.
        ready = self.clock.exit_ms + self.config.exit_latency_ms
        if self.position is not None and quote.ts >= ready:
            return (ready, 2, "session_exit")
        return None

    def step(self, quote, seq):
        check(not self.finished, "Session finished")
        check(isinstance(quote, Quote), "Invalid quote")
        check(self.clock.start_ms <= quote.ts < self.clock.end_ms,
              "Quote outside session")
        prev = self.previous_raw
        chart_event = (
            self.event_policy == "all_updates"
            or prev is None
            or quote.ts - prev.ts > self.config.max_gap_ms
            or quote.bid != prev.bid
            or quote.ask != prev.ask
        )
        event = super().step(quote, seq, chart_event=chart_event)
        self.raw_events += 1
        self.chart_events += int(chart_event)
        self.previous_raw = quote
        if (self.first_exit_quote_delay_ms is None
                and quote.ts >= self.clock.exit_ms):
            self.first_exit_quote_delay_ms = quote.ts-self.clock.exit_ms
        return event

    def finish(self):
        """End without inventing fills or zero-valuing missing exposure."""
        self.finished = True
        m = self.position
        terminal = None if m is None else TerminalPosition(
            self.position_intent, str(m.fill_price), m.fill_ms,
            m.fill_seq, m.tip_trigger, tuple(m.tip_updates),
            m.exit_observation, self.emergency_seen
        )
        return SessionResult(
            trades=tuple(self.trades),
            censored_positions=tuple(self.censored_positions),
            censored_entries=tuple(self.censored_entries),
            expired_entries=tuple(self.expired_entries),
            pending_entry=self.pending_entry,
            terminal_position=terminal,
            raw_events=self.raw_events,
            chart_events=self.chart_events,
            first_exit_quote_delay_ms=self.first_exit_quote_delay_ms,
            gap_count=len(self.signals.gap_log),
            outside_window_signals=self.outside_window_signals
        )
