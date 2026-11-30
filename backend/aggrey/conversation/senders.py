"""Numbers that have texted Aggrey before, for the first-message intro (spec 7.6, N-22).

In memory for a single server instance, like the context store (architecture section
7): after a restart a returning student may see the intro once more. Phone numbers are
kept here only and are never logged.
"""

from collections import OrderedDict
from typing import Protocol

# Owner decision, 2026-11-29: at most 10,000 numbers; when full, forget the oldest.
MAX_KNOWN_SENDERS = 10_000


class SenderLog(Protocol):
    def first_time(self, sender: str) -> bool:
        """True the first time `sender` is seen; records the sender either way."""
        ...


class InMemorySenderLog:
    def __init__(self, max_senders: int = MAX_KNOWN_SENDERS) -> None:
        if max_senders < 1:
            raise ValueError("max_senders must be at least 1")
        self._max = max_senders
        # Least recently seen first, so the oldest is forgotten first.
        self._seen: OrderedDict[str, None] = OrderedDict()

    def first_time(self, sender: str) -> bool:
        if sender in self._seen:
            self._seen.move_to_end(sender)
            return False
        while len(self._seen) >= self._max:
            self._seen.popitem(last=False)
        self._seen[sender] = None
        return True

    def __len__(self) -> int:
        return len(self._seen)

    def __repr__(self) -> str:
        # Never show phone numbers.
        return f"InMemorySenderLog(senders={len(self._seen)})"
