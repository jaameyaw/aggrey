"""Pending conversation context per sender (Intent and Logic Spec section 8).

The only context is the N-41 "which meal?" question for a day other than today. It
lives in memory for a single server instance (architecture section 7): it is lost on
restart and not shared between instances. Phone numbers are kept here only and are
never logged.
"""

from collections import OrderedDict
from datetime import datetime, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo

from aggrey.conversation.interpreter import PendingMeal
from aggrey.domain.dates import to_local

_UTC = ZoneInfo("UTC")

# N-20: a pending question lasts 10 minutes from when it was saved.
CONTEXT_TTL = timedelta(minutes=10)
# Owner decision, 2026-11-29: at most 10,000 senders; when full, drop the oldest.
MAX_SENDERS = 10_000


class ContextStore(Protocol):
    def take(self, sender: str, now: datetime) -> PendingMeal | None:
        """The sender's pending question, if still valid. Always clears it: the message
        either answers it (a follow-up) or is read as a new message (spec section 8)."""
        ...

    def save(self, sender: str, pending: PendingMeal, now: datetime) -> None:
        """Save a new pending question, replacing any earlier one for this sender."""
        ...


class InMemoryContextStore:
    """Bounded, in-memory `ContextStore`. Single process; no awaits, so no lock."""

    def __init__(self, ttl: timedelta = CONTEXT_TTL, max_senders: int = MAX_SENDERS) -> None:
        if ttl <= timedelta(0) or max_senders < 1:
            raise ValueError("ttl must be positive and max_senders at least 1")
        self._ttl = ttl
        self._max = max_senders
        # Oldest saved first, so eviction pops from the front.
        self._entries: OrderedDict[str, tuple[PendingMeal, datetime]] = OrderedDict()

    def take(self, sender: str, now: datetime) -> PendingMeal | None:
        now = _aware(now)
        entry = self._entries.pop(sender, None)
        if entry is None:
            return None
        pending, saved_at = entry
        # More than 10 minutes later, the question has expired (N-20).
        return None if now - saved_at > self._ttl else pending

    def save(self, sender: str, pending: PendingMeal, now: datetime) -> None:
        now = _aware(now)
        self._entries.pop(sender, None)
        self._drop_expired(now)
        while len(self._entries) >= self._max:
            self._entries.popitem(last=False)
        self._entries[sender] = (pending, now)

    def __len__(self) -> int:
        return len(self._entries)

    def __repr__(self) -> str:
        # Never show phone numbers.
        return f"InMemoryContextStore(entries={len(self._entries)})"

    def _drop_expired(self, now: datetime) -> None:
        # Entries are in save order, so expired ones are at the front.
        while self._entries:
            _, (_, saved_at) = next(iter(self._entries.items()))
            if now - saved_at <= self._ttl:
                break
            self._entries.popitem(last=False)


def _aware(now: datetime) -> datetime:
    # Same rule as the date code: naive datetimes are rejected.
    return to_local(now, _UTC)
