"""The phrase corpus matches the spec table, and its dates match the M4 date rules.

The interpreter tests (M6 step 2) read every row of this corpus. These tests make
sure the corpus itself is right first: same rows as spec section 12, valid values,
and dates that the existing `resolve_date` agrees with.
"""

import re
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from aggrey.conversation.interpreter import ALL_STATIONS, Intent
from aggrey.domain.dates import WEEKDAY_WORDS, ResolvedDate, UnrecognizedDate, resolve_date
from aggrey.domain.models import MealType
from aggrey.domain.text import words
from tests.conversation.corpus import (
    AnswersMeal,
    DateReading,
    Phrase,
    load_corpus,
)
from tests.conversation.sources import SpecRow, seed_stations, spec_corpus_rows

NY = ZoneInfo("America/New_York")
CORPUS = load_corpus()
SPEC = {row.id: row for row in spec_corpus_rows()}

# Spec meal cells that describe a choice made at reply time, not a meal value.
_DESCRIBED_MEALS = {"next meal": None, "lunch or brunch": {MealType.LUNCH, MealType.BRUNCH}}
_NEXT_WEEKDAY = re.compile(r"next (\w+) \(today if \1\)")


def _ids(phrase: Phrase) -> str:
    return f"{phrase.id}: {phrase.message}"


def test_corpus_has_every_spec_row() -> None:
    assert [p.id for p in CORPUS.phrases] == sorted(SPEC)


def test_clock_is_a_monday_morning() -> None:
    assert CORPUS.clock.tzinfo == NY
    assert CORPUS.clock.date() == date(2026, 10, 26)
    assert CORPUS.clock.isoweekday() == 1


def test_seed_has_the_spec_stations() -> None:
    # Spec 3.3 lists these as the stations in the data.
    assert seed_stations() == {
        "Breakfast",
        "Dinner / turntable",
        "Grill / sandwich",
        "Main hot-food",
        "Pasta",
        "Pizza",
        "Special",
    }


@pytest.mark.parametrize("phrase", CORPUS.phrases, ids=_ids)
def test_row_matches_spec(phrase: Phrase) -> None:
    spec = SPEC[phrase.id]
    assert phrase.message == spec.message
    assert phrase.intent == Intent(spec.intent)
    assert phrase.station == (spec.station or None)
    assert phrase.keyword == (spec.keyword or None)
    _check_meal(phrase, spec)
    _check_date(phrase, spec)


@pytest.mark.parametrize(
    "phrase",
    [p for p in CORPUS.phrases if isinstance(p.date, date) and p.context is None],
    ids=_ids,
)
def test_date_matches_resolve_date(phrase: Phrase) -> None:
    resolved = resolve_date(words(phrase.message), phrase.at, NY)
    assert isinstance(resolved, ResolvedDate)
    assert resolved.day == phrase.date
    if resolved.implies_dinner:  # "tonight" (spec 3.2)
        assert phrase.meal is MealType.DINNER


@pytest.mark.parametrize(
    "phrase", [p for p in CORPUS.phrases if isinstance(p.date, DateReading)], ids=_ids
)
def test_unanswerable_date_matches_resolve_date(phrase: Phrase) -> None:
    resolved = resolve_date(words(phrase.message), phrase.at, NY)
    assert isinstance(resolved, UnrecognizedDate)
    assert resolved.reason.value == phrase.date


def test_follow_up_uses_the_saved_date() -> None:
    follow_ups = [p for p in CORPUS.phrases if p.intent is Intent.FOLLOW_UP]
    assert follow_ups
    for phrase in follow_ups:
        assert phrase.context is not None
        assert phrase.date == phrase.context.date


def test_every_intent_is_covered() -> None:
    assert {p.intent for p in CORPUS.phrases} == set(Intent)


def test_show_everything_is_the_only_all_stations_row() -> None:
    assert [p.id for p in CORPUS.phrases if p.station == ALL_STATIONS] == [14]


def _check_meal(phrase: Phrase, spec: SpecRow) -> None:
    if phrase.answers_meal is None:
        assert phrase.meal == (MealType(spec.meal) if spec.meal else None)
        return
    if spec.meal in _DESCRIBED_MEALS:
        allowed = _DESCRIBED_MEALS[spec.meal]
        assert allowed is None or phrase.answers_meal in allowed
    elif spec.meal == "":
        assert phrase.answers_meal is AnswersMeal.CLOSED
    else:
        assert phrase.answers_meal == spec.meal


def _check_date(phrase: Phrase, spec: SpecRow) -> None:
    today = phrase.at.date()
    match spec.date:
        case "":
            assert phrase.date is None
        case "today":
            assert phrase.date == today
        case "tomorrow":
            assert phrase.date == today + timedelta(days=1)
        case "saved":
            assert phrase.context is not None
            assert phrase.date == phrase.context.date
        case "unsupported":
            # The spec groups "two different dates" here too (row 54); M4 calls it conflicting.
            assert isinstance(phrase.date, DateReading)
        case _:
            found = _NEXT_WEEKDAY.fullmatch(spec.date)
            assert found, f"unknown spec date cell {spec.date!r}"
            assert isinstance(phrase.date, date)
            assert phrase.date.isoweekday() == WEEKDAY_WORDS[found[1].lower()]
            assert 0 <= (phrase.date - today).days < 7


def test_loader_rejects_a_bad_row(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text(
        'clock: "2026-10-26T10:00"\ntimezone: America/New_York\nphrases:\n'
        '  - {id: 1, message: "hi", intent: help, meal: snack, date: null}\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unknown meal 'snack'"):
        load_corpus(path)
