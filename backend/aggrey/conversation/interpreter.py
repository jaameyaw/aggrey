"""Read a student's message (Intent and Logic Spec sections 2 to 5 and 8). No AI model.

The interpreter reads only the words. Choices that need the clock and the dining data,
such as the meal a station belongs to or the next meal today, are made later.
"""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from zoneinfo import ZoneInfo

from aggrey.conversation import vocabulary as v
from aggrey.domain.dates import (
    TODAY_WORDS,
    TOMORROW_WORDS,
    TONIGHT_WORDS,
    WEEKDAY_WORDS,
    ResolvedDate,
    UnrecognizedDate,
    resolve_date,
)
from aggrey.domain.models import MealType
from aggrey.domain.text import words as split_words

ALL_STATIONS = "all"

_DATE_WORDS = TODAY_WORDS | TONIGHT_WORDS | TOMORROW_WORDS | frozenset(WEEKDAY_WORDS)


class Intent(StrEnum):
    """Spec section 4."""

    MENU = "menu"
    HOURS = "hours"
    OPEN_NOW = "open_now"
    FOOD_LOOKUP = "food_lookup"
    FOLLOW_UP = "follow_up"
    HELP = "help"
    CARRIER_KEYWORD = "carrier_keyword"
    UNCLEAR = "unclear"


@dataclass(frozen=True, slots=True)
class PendingMeal:
    """A which-meal question Aggrey asked about `date` (N-41), still within 10 minutes."""

    date: date


@dataclass(frozen=True, slots=True)
class Reading:
    intent: Intent
    # Every distinct meal the message names, in message order. Two or more means
    # Aggrey asks which one (spec 3.1).
    meals: tuple[MealType, ...] = ()
    # None for help, carrier_keyword, and unclear, which take no date.
    date: ResolvedDate | UnrecognizedDate | None = None
    # A station name as in the data, ALL_STATIONS for "everything", or None. Menu only.
    station: str | None = None
    # The student's food words with filler removed. food_lookup only.
    keyword: str | None = None
    # "when" or "what time" is in the message. open_now then answers with times,
    # not yes or no (spec 7.3).
    asks_when: bool = False

    @property
    def meal(self) -> MealType | None:
        return self.meals[0] if len(self.meals) == 1 else None


def interpret(
    text: str, now: datetime, tz: ZoneInfo, pending: PendingMeal | None = None
) -> Reading:
    words = tuple(split_words(text))
    # Section 5, rules 1 to 3.
    if not words:
        return Reading(Intent.UNCLEAR)
    if words in v.CARRIER_KEYWORDS:
        return Reading(Intent.CARRIER_KEYWORD)
    if words in v.HELP_PHRASES:
        return Reading(Intent.HELP)
    # Rule 4: a short answer to a pending which-meal question (section 8).
    if pending is not None:
        answer = tuple(word for word in words if word not in v.FOLLOW_UP_EXTRAS)
        if answer in v.MEAL_WORDS:
            meal = v.MEAL_WORDS[answer]
            return Reading(Intent.FOLLOW_UP, (meal,), ResolvedDate(pending.date))

    stations = _find(words, v.STATION_WORDS)
    station_spans = frozenset(i for span, _ in stations for i in span)
    meal_matches = _find(words, v.MEAL_WORDS, skip=station_spans)
    meals = tuple(dict.fromkeys(meal for _, meal in meal_matches))
    day = resolve_date(words, now, tz)
    if not meals and isinstance(day, ResolvedDate) and day.implies_dinner:
        meals = (MealType.DINNER,)

    # Rules 6 to 9.
    asks_when = _has_any(words, v.WHEN_WORDS)
    if _has_any(words, v.OPEN_NOW_TRIGGERS) and not (meals and asks_when):
        # "How long is lunch open?" stays open_now but answers without yes or no.
        how_long = _has_any(words, v.HOW_LONG_WORDS)
        return Reading(Intent.OPEN_NOW, meals, day, asks_when=asks_when or how_long)
    if _has_any(words, v.HOURS_TRIGGERS):
        return Reading(Intent.HOURS, meals, day, asks_when=asks_when)
    if _is_food_question(words):
        used = frozenset(i for span, _ in meal_matches for i in span)
        keyword = _keyword(words, used)
        if keyword:
            return Reading(Intent.FOOD_LOOKUP, meals, day, keyword=keyword)
    if meals or stations or _has_any(words, v.MENU_TRIGGERS):
        station = stations[0][1] if stations else None
        if station is None and _has_any(words, v.EVERYTHING_WORDS):
            station = ALL_STATIONS
        return Reading(Intent.MENU, meals, day, station=station)
    # Rule 10.
    return Reading(Intent.UNCLEAR)


def _is_food_question(words: Sequence[str]) -> bool:
    first, menu_phrase = v.FOOD_MENU_PATTERN
    return _has_any(words, v.FOOD_TRIGGERS) or (
        bool(words) and words[0] == first and _contains(words, menu_phrase)
    )


def _keyword(words: Sequence[str], meal_spans: Collection[int]) -> str:
    """The food words: everything except filler, meals, dates, and "<alias> station"."""
    drop = set(meal_spans)
    for index, word in enumerate(words):
        if word == "station" and index > 0:
            drop.update({index, index - 1})
    kept = (
        word
        for index, word in enumerate(words)
        if index not in drop
        and word not in v.FILLER_WORDS
        and word not in _DATE_WORDS
        and word not in v.NOT_FOOD_WORDS
    )
    return " ".join(kept)


def _find[T](
    words: Sequence[str], phrases: Mapping[v.Phrase, T], skip: Collection[int] = ()
) -> list[tuple[range, T]]:
    """Non-overlapping phrase matches, left to right, longest phrase first."""
    by_length = sorted(phrases, key=len, reverse=True)
    found: list[tuple[range, T]] = []
    index = 0
    while index < len(words):
        for phrase in by_length:
            span = range(index, index + len(phrase))
            if tuple(words[span.start : span.stop]) == phrase and not any(i in skip for i in span):
                found.append((span, phrases[phrase]))
                index = span.stop
                break
        else:
            index += 1
    return found


def _has_any(words: Sequence[str], phrases: Iterable[v.Phrase]) -> bool:
    return any(_contains(words, phrase) for phrase in phrases)


def _contains(words: Sequence[str], phrase: v.Phrase) -> bool:
    size = len(phrase)
    return any(tuple(words[i : i + size]) == phrase for i in range(len(words) - size + 1))
