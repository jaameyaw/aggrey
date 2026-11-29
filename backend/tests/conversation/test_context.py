"""The pending-question store (spec section 8, N-20, owner decision 2026-11-29)."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from aggrey.conversation.context import (
    CONTEXT_TTL,
    MAX_SENDERS,
    ContextStore,
    InMemoryContextStore,
)
from aggrey.conversation.interpreter import Intent, PendingMeal, interpret
from aggrey.domain.dates import ResolvedDate
from aggrey.domain.models import MealType

NY = ZoneInfo("America/New_York")
SUNDAY_NOON = datetime(2026, 10, 25, 12, 0, tzinfo=NY)
MONDAY = PendingMeal(date(2026, 10, 26))
TUESDAY = PendingMeal(date(2026, 10, 27))
# Made-up test numbers (555), never real ones.
ANA, BEN, CAL, DEE = "+15555550101", "+15555550102", "+15555550103", "+15555550104"


def later(**kwargs: float) -> datetime:
    return SUNDAY_NOON + timedelta(**kwargs)


@pytest.fixture
def store() -> InMemoryContextStore:
    return InMemoryContextStore()


def test_store_matches_the_interface(store: InMemoryContextStore) -> None:
    _: ContextStore = store


def test_defaults_are_the_decided_limits() -> None:
    assert timedelta(minutes=10) == CONTEXT_TTL
    assert MAX_SENDERS == 10_000


def test_take_with_nothing_saved(store: InMemoryContextStore) -> None:
    assert store.take(ANA, SUNDAY_NOON) is None


def test_take_returns_it_once(store: InMemoryContextStore) -> None:
    store.save(ANA, MONDAY, SUNDAY_NOON)
    assert store.take(ANA, later(minutes=2)) == MONDAY
    # Every message uses it up: answered or read as new (section 8).
    assert store.take(ANA, later(minutes=3)) is None
    assert len(store) == 0


def test_exactly_ten_minutes_still_counts(store: InMemoryContextStore) -> None:
    store.save(ANA, MONDAY, SUNDAY_NOON)
    assert store.take(ANA, later(minutes=10)) == MONDAY


def test_more_than_ten_minutes_has_expired(store: InMemoryContextStore) -> None:
    store.save(ANA, MONDAY, SUNDAY_NOON)
    assert store.take(ANA, later(minutes=10, seconds=1)) is None


def test_acceptance_row_44_expired_question(store: InMemoryContextStore) -> None:
    # Sun 12:00 "What's on the menu tomorrow?", then "dinner" at 12:11 -> Sunday dinner.
    store.save(ANA, MONDAY, SUNDAY_NOON)
    now = later(minutes=11)
    reading = interpret("dinner", now, NY, store.take(ANA, now))
    assert reading.intent is Intent.MENU
    assert reading.meal is MealType.DINNER
    assert reading.date == ResolvedDate(date(2026, 10, 25))


def test_follow_up_within_ten_minutes(store: InMemoryContextStore) -> None:
    # The spec 8 example: within 10 minutes, "dinner" gives Monday dinner.
    store.save(ANA, MONDAY, SUNDAY_NOON)
    now = later(minutes=4)
    reading = interpret("dinner", now, NY, store.take(ANA, now))
    assert reading.intent is Intent.FOLLOW_UP
    assert reading.date == ResolvedDate(date(2026, 10, 26))


def test_new_prompt_replaces_the_old(store: InMemoryContextStore) -> None:
    store.save(ANA, MONDAY, SUNDAY_NOON)
    store.save(ANA, TUESDAY, later(minutes=1))
    assert len(store) == 1
    assert store.take(ANA, later(minutes=2)) == TUESDAY


def test_replacing_restarts_the_ten_minutes(store: InMemoryContextStore) -> None:
    store.save(ANA, MONDAY, SUNDAY_NOON)
    store.save(ANA, TUESDAY, later(minutes=8))
    assert store.take(ANA, later(minutes=15)) == TUESDAY


def test_senders_are_kept_apart(store: InMemoryContextStore) -> None:
    store.save(ANA, MONDAY, SUNDAY_NOON)
    store.save(BEN, TUESDAY, SUNDAY_NOON)
    assert store.take(BEN, later(minutes=1)) == TUESDAY
    assert store.take(ANA, later(minutes=1)) == MONDAY


def test_full_store_drops_the_oldest() -> None:
    store = InMemoryContextStore(max_senders=3)
    for minute, sender in enumerate([ANA, BEN, CAL]):
        store.save(sender, MONDAY, later(minutes=minute))
    store.save(DEE, MONDAY, later(minutes=3))
    assert len(store) == 3
    assert store.take(ANA, later(minutes=4)) is None
    assert store.take(BEN, later(minutes=4)) == MONDAY


def test_saving_again_for_a_sender_is_not_a_new_sender() -> None:
    store = InMemoryContextStore(max_senders=2)
    store.save(ANA, MONDAY, SUNDAY_NOON)
    store.save(BEN, MONDAY, later(minutes=1))
    store.save(BEN, TUESDAY, later(minutes=2))
    assert store.take(ANA, later(minutes=3)) == MONDAY


def test_expired_entries_go_before_anyone_is_dropped() -> None:
    store = InMemoryContextStore(max_senders=2)
    store.save(ANA, MONDAY, SUNDAY_NOON)
    store.save(BEN, MONDAY, later(minutes=5))
    # At 12:11 ANA's question has expired, so it goes, not BEN's.
    store.save(CAL, MONDAY, later(minutes=11))
    assert len(store) == 2
    assert store.take(BEN, later(minutes=12)) == MONDAY


def test_naive_time_is_rejected(store: InMemoryContextStore) -> None:
    naive = datetime(2026, 10, 25, 12, 0)  # noqa: DTZ001
    with pytest.raises(ValueError, match="timezone-aware"):
        store.save(ANA, MONDAY, naive)
    with pytest.raises(ValueError, match="timezone-aware"):
        store.take(ANA, naive)


def test_repr_hides_phone_numbers(store: InMemoryContextStore) -> None:
    store.save(ANA, MONDAY, SUNDAY_NOON)
    assert ANA not in repr(store)
    assert "5555550101" not in repr(store)


@pytest.mark.parametrize(("ttl", "size"), [(timedelta(0), 10), (CONTEXT_TTL, 0)])
def test_limits_must_be_positive(ttl: timedelta, size: int) -> None:
    with pytest.raises(ValueError, match="positive"):
        InMemoryContextStore(ttl=ttl, max_senders=size)
