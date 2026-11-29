"""Load the phrase corpus (`phrases.yaml`) into typed rows.

The corpus is the spec section 12 table as test data. Loading checks every field
against the allowed values, so a typo in the YAML fails loudly instead of quietly
testing the wrong thing.
"""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import yaml

from aggrey.domain.models import MealType
from tests.conversation.sources import seed_stations

CORPUS_PATH = Path(__file__).with_name("phrases.yaml")


class Intent(StrEnum):
    """Spec section 4. M6's interpreter defines its own type; this one is for the data."""

    MENU = "menu"
    HOURS = "hours"
    OPEN_NOW = "open_now"
    FOOD_LOOKUP = "food_lookup"
    FOLLOW_UP = "follow_up"
    HELP = "help"
    CARRIER_KEYWORD = "carrier_keyword"
    UNCLEAR = "unclear"


class AnswersMeal(StrEnum):
    """`answers_meal` values that are not a meal."""

    ASK = "ask"
    CLOSED = "closed"


class DateReading(StrEnum):
    """`date` values that are not a date."""

    UNSUPPORTED = "unsupported"
    CONFLICTING = "conflicting"


ALL_STATIONS = "all"

# Intents that take no date: the reply doesn't depend on a day.
DATELESS = frozenset({Intent.HELP, Intent.CARRIER_KEYWORD, Intent.UNCLEAR})

_FIELDS = frozenset(
    {"id", "message", "at", "context", "intent", "meal", "answers_meal", "date"}
    | {"station", "keyword", "note"}
)


@dataclass(frozen=True, slots=True)
class PendingMeal:
    """The N-41 which-meal question, saved for `date` (spec section 8)."""

    date: date


@dataclass(frozen=True, slots=True)
class Phrase:
    id: int
    message: str
    at: datetime
    context: PendingMeal | None
    intent: Intent
    meal: MealType | None
    answers_meal: MealType | AnswersMeal | None
    date: date | DateReading | None
    station: str | None
    keyword: str | None
    note: str | None


@dataclass(frozen=True, slots=True)
class Corpus:
    clock: datetime
    phrases: tuple[Phrase, ...]


class CorpusError(ValueError):
    pass


def load_corpus(path: Path = CORPUS_PATH) -> Corpus:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    tz = ZoneInfo(_text(raw, "timezone", "corpus"))
    clock = _local(_text(raw, "clock", "corpus"), tz, "corpus")
    phrases = tuple(_phrase(row, clock, tz) for row in raw["phrases"])
    ids = [p.id for p in phrases]
    if ids != list(range(1, len(ids) + 1)):
        raise CorpusError(f"row ids must run 1..{len(ids)} in order, got {ids}")
    return Corpus(clock, phrases)


def _phrase(row: dict[str, Any], clock: datetime, tz: ZoneInfo) -> Phrase:
    where = f"row {row.get('id')}"
    unknown = set(row) - _FIELDS
    if unknown:
        raise CorpusError(f"{where}: unknown fields {sorted(unknown)}")

    intent = Intent(_text(row, "intent", where))
    meal = _meal(row.get("meal"), where)
    answers_meal = _answers_meal(row.get("answers_meal"), where)
    if answers_meal is not None and meal is not None:
        raise CorpusError(f"{where}: answers_meal is only for messages that name no meal")
    day = _date(row.get("date"), where)
    if (day is None) != (intent in DATELESS):
        raise CorpusError(f"{where}: date must be null exactly for {sorted(DATELESS)}")
    keyword = _optional_text(row, "keyword", where)
    if (keyword is None) == (intent is Intent.FOOD_LOOKUP):
        raise CorpusError(f"{where}: keyword is required for food_lookup and only for it")
    station = _optional_text(row, "station", where)
    if station is not None and station != ALL_STATIONS and station not in seed_stations():
        raise CorpusError(f"{where}: station {station!r} is not a station in db/seed.sql")
    context = _context(row.get("context"), where)
    if (context is None) == (intent is Intent.FOLLOW_UP):
        raise CorpusError(f"{where}: context is required for follow_up and only for it")

    at = row.get("at")
    return Phrase(
        id=int(row["id"]),
        message=_text(row, "message", where),
        at=clock if at is None else _local(str(at), tz, where),
        context=context,
        intent=intent,
        meal=meal,
        answers_meal=answers_meal,
        date=day,
        station=station,
        keyword=keyword,
        note=_optional_text(row, "note", where),
    )


def _meal(value: object, where: str) -> MealType | None:
    if value is None:
        return None
    try:
        return MealType(str(value))
    except ValueError:
        raise CorpusError(f"{where}: unknown meal {value!r}") from None


def _answers_meal(value: object, where: str) -> MealType | AnswersMeal | None:
    if value is None:
        return None
    text = str(value)
    if text in AnswersMeal:
        return AnswersMeal(text)
    return _meal(text, where)


def _date(value: object, where: str) -> date | DateReading | None:
    if value is None:
        return None
    text = str(value)
    if text in DateReading:
        return DateReading(text)
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise CorpusError(f"{where}: date {text!r} is not ISO or a known reading") from None


def _context(value: object, where: str) -> PendingMeal | None:
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or value.get("pending") != "meal"
        or set(value)
        != {
            "pending",
            "date",
        }
    ):
        raise CorpusError(f"{where}: context must be {{pending: meal, date: <ISO date>}}")
    return PendingMeal(date.fromisoformat(str(value["date"])))


def _local(text: str, tz: ZoneInfo, where: str) -> datetime:
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is not None:
        raise CorpusError(f"{where}: give local times without an offset, got {text!r}")
    return parsed.replace(tzinfo=tz)


def _text(row: dict[str, Any], key: str, where: str) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value:
        raise CorpusError(f"{where}: {key} must be a non-empty string")
    return value


def _optional_text(row: dict[str, Any], key: str, where: str) -> str | None:
    return None if row.get(key) is None else _text(row, key, where)
