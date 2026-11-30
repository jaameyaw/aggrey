"""The interpreter reads every corpus message the way spec section 12 says.

`answers_meal` (the meal picked from a station, from the time of day, or "ask which
meal" for another day) needs the dining data, so M6 step 4 tests it, not this file.
"""

from datetime import date
from itertools import product
from zoneinfo import ZoneInfo

import pytest

from aggrey.conversation import vocabulary
from aggrey.conversation.interpreter import (
    ALL_STATIONS,
    Intent,
    PendingMeal,
    Reading,
    interpret,
)
from aggrey.domain.dates import ResolvedDate, UnrecognizedDate
from aggrey.domain.food_match import compile_query, singular_forms
from aggrey.domain.models import MealType
from tests.conversation.corpus import AnswersMeal, DateReading, Phrase, load_corpus
from tests.conversation.sources import seed_stations

NY = ZoneInfo("America/New_York")
CORPUS = load_corpus()
MONDAY_10AM = CORPUS.clock


def _ids(phrase: Phrase) -> str:
    return f"{phrase.id}: {phrase.message}"


def read(text: str, pending: PendingMeal | None = None) -> Reading:
    return interpret(text, MONDAY_10AM, NY, pending)


@pytest.mark.parametrize("phrase", CORPUS.phrases, ids=_ids)
def test_corpus_row(phrase: Phrase) -> None:
    reading = interpret(phrase.message, phrase.at, NY, phrase.context)

    assert reading.intent == phrase.intent
    if phrase.answers_meal is AnswersMeal.ASK and phrase.date == phrase.at.date():
        # Two meals named ("lunch or dinner?", spec 3.1). The other "ask" rows are
        # about another day and are step 4's.
        assert len(reading.meals) >= 2
    else:
        assert reading.meal == phrase.meal
    assert _date(reading) == phrase.date
    assert reading.station == phrase.station
    assert _same_keyword(reading.keyword, phrase.keyword), reading.keyword


def _date(reading: Reading) -> date | DateReading | None:
    match reading.date:
        case ResolvedDate(day=day):
            return day
        case UnrecognizedDate(reason=reason):
            return DateReading(reason.value)
        case None:
            return None


def _same_keyword(read_keyword: str | None, corpus_keyword: str | None) -> bool:
    """The corpus writes the matching form ("wing", "fry", "mac and cheese"); the
    interpreter keeps the student's words ("wings", "fries", "mac n cheese")."""
    if read_keyword is None or corpus_keyword is None:
        return read_keyword == corpus_keyword
    read_words, corpus_words = read_keyword.split(), corpus_keyword.split()
    if len(read_words) == len(corpus_words) and all(
        want in singular_forms(got) | {got}
        for got, want in zip(read_words, corpus_words, strict=True)
    ):
        return True
    return compile_query(read_keyword).alternatives == compile_query(corpus_keyword).alternatives


# Edges the corpus doesn't cover.


@pytest.mark.parametrize(
    ("text", "meal"),
    [
        ("whats for breakfast", MealType.BREAKFAST),
        ("bfast?", MealType.BREAKFAST),
        ("whats for lunch", MealType.LUNCH),
        ("whats for dinner", MealType.DINNER),
        ("whats for supper", MealType.DINNER),
        ("whats for brunch", MealType.BRUNCH),
    ],
)
def test_each_meal_word(text: str, meal: MealType) -> None:
    # Spec 3.1, one word at a time, with no "tonight" to imply dinner.
    assert read(text).meals == (meal,)


@pytest.mark.parametrize("text", ["What's for lite lunch?", "light lunch"])
def test_lite_lunch_is_never_lunch(text: str) -> None:
    assert read(text).meals == (MealType.LITE_LUNCH,)


def test_breakfast_station_is_the_station_not_the_meal() -> None:
    reading = read("What's at the breakfast station?")
    assert reading.intent is Intent.MENU
    assert reading.station == "Breakfast"
    assert reading.meals == ()


def test_breakfast_alone_is_the_meal() -> None:
    reading = read("breakfast")
    assert reading.meals == (MealType.BREAKFAST,)
    assert reading.station is None


def test_meal_word_without_pending_question_is_a_new_menu_question() -> None:
    reading = read("dinner")
    assert reading.intent is Intent.MENU
    assert reading.date == ResolvedDate(MONDAY_10AM.date())


@pytest.mark.parametrize("text", ["the dinner please", "Dinner pls", "lite lunch"])
def test_follow_up_allows_the_and_please(text: str) -> None:
    pending = PendingMeal(date(2026, 10, 27))
    reading = read(text, pending)
    assert reading.intent is Intent.FOLLOW_UP
    assert reading.date == ResolvedDate(date(2026, 10, 27))


def test_pending_question_with_another_message_is_read_as_new() -> None:
    reading = read("What time is dinner?", PendingMeal(date(2026, 10, 27)))
    assert reading.intent is Intent.HOURS
    assert reading.date == ResolvedDate(MONDAY_10AM.date())


@pytest.mark.parametrize("text", ["", "??", "🍕🍕", "   "])
def test_nothing_to_read_is_unclear(text: str) -> None:
    assert read(text) == Reading(Intent.UNCLEAR)


def test_when_with_a_meal_is_hours_without_a_meal_is_open_now() -> None:
    assert read("When does lunch close?").intent is Intent.HOURS
    assert read("When does the caf close?").intent is Intent.OPEN_NOW
    assert read("What time does the caf open?").intent is Intent.OPEN_NOW


def test_food_trigger_with_no_food_falls_through_to_menu() -> None:
    reading = read("Do they have anything for dinner?")
    assert reading.intent is Intent.MENU
    assert reading.meals == (MealType.DINNER,)
    assert reading.keyword is None


def test_is_x_on_the_menu_is_a_food_lookup() -> None:
    reading = read("Is pizza on the menu?")
    assert reading.intent is Intent.FOOD_LOOKUP
    assert reading.keyword == "pizza"


def test_alias_with_station_is_not_food() -> None:
    reading = read("Do they have chicken at the pizza station?")
    assert reading.intent is Intent.FOOD_LOOKUP
    assert reading.keyword == "chicken"


def test_everything_needs_a_meal_or_menu_word() -> None:
    assert read("full menu for brunch").station == ALL_STATIONS
    assert read("everything").intent is Intent.UNCLEAR


def test_carrier_keywords_only_as_the_whole_message() -> None:
    assert read("STOP").intent is Intent.CARRIER_KEYWORD
    assert read("Opt-out").intent is Intent.CARRIER_KEYWORD
    assert read("start").intent is Intent.CARRIER_KEYWORD
    assert read("When does lunch end?").intent is Intent.HOURS
    assert read("When does lunch start?").intent is Intent.HOURS


@pytest.mark.parametrize(
    "text", ["help", "HELP!", "what can you do", "How does this work?", "hello", "yo"]
)
def test_help_phrases(text: str) -> None:
    assert read(text) == Reading(Intent.HELP)


def test_unsupported_date_keeps_the_intent() -> None:
    reading = read("What time is dinner on 11/25?")
    assert reading.intent is Intent.HOURS
    assert isinstance(reading.date, UnrecognizedDate)


def test_every_station_alias_is_a_station_in_the_data() -> None:
    assert set(vocabulary.STATION_WORDS.values()) == seed_stations()


def test_every_meal_has_a_word() -> None:
    assert set(vocabulary.MEAL_WORDS.values()) == set(MealType)


def test_keyword_check_rejects_a_different_food() -> None:
    # Guard for the test helper itself.
    assert not _same_keyword("wings", "chicken")
    assert not _same_keyword("fries", "onion ring")
    assert all(
        _same_keyword(got, want)
        for got, want in product(["burgers", "burger", "hamburgers"], ["burger"])
    )
