"""What Aggrey decides to answer, against the full mvp_v1_3 data (spec sections 6 and 7).

Facts only: which meal, served or over, what is shown. The wording is the formatter's,
tested separately. Acceptance rows are roadmap section 6; rows 26-29 and 42-45 need the
handler or the Sendblue adapter and are tested there.
"""

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from aggrey.conversation.answer import (
    Answer,
    AskMealAnswer,
    ClosedForTodayAnswer,
    DateNotUnderstoodAnswer,
    DayHoursAnswer,
    FoodFoundAnswer,
    FoodNotFoundAnswer,
    HelpAnswer,
    LiteLunchAnswer,
    MealHoursAnswer,
    MealMenuAnswer,
    MealNotServedAnswer,
    MealOverAnswer,
    NoReplyAnswer,
    OpenNowAnswer,
    SkipLiteLunchAnswer,
    StationNotFoundAnswer,
    UnclearAnswer,
    decide,
)
from aggrey.conversation.interpreter import PendingMeal, interpret
from aggrey.domain.dates import UnrecognizedReason
from aggrey.domain.meals import MealState
from aggrey.domain.models import MealType, ScheduleType, ServiceHours
from tests.conftest import run
from tests.conversation.corpus import AnswersMeal, Phrase, load_corpus
from tests.domain.seed import full_repository

NY = ZoneInfo("America/New_York")
B, L, LL, D, BR = (
    MealType.BREAKFAST,
    MealType.LUNCH,
    MealType.LITE_LUNCH,
    MealType.DINNER,
    MealType.BRUNCH,
)


def at(day: date, hour: int = 10, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=NY)


MON, TUE, FRI, SAT, SUN = (
    date(2026, 10, 26),
    date(2026, 10, 27),
    date(2026, 10, 30),
    date(2026, 10, 31),
    date(2026, 10, 25),
)
THANKSGIVING_WED = date(2026, 11, 25)


def ask(text: str, now: datetime, pending: PendingMeal | None = None) -> Answer:
    reading = interpret(text, now, NY, pending)
    return run(decide(reading, now, NY, full_repository()))


def items(answer: Answer) -> list[str]:
    assert isinstance(answer, MealMenuAnswer), answer
    return [item for station in answer.menu.stations for item in station.items]


def stations(answer: Answer) -> list[str]:
    assert isinstance(answer, MealMenuAnswer), answer
    return [station.name for station in answer.menu.stations]


def hours(window: ServiceHours | None) -> tuple[time, time] | None:
    return None if window is None else (window.start_time, window.end_time)


# The corpus rows whose meal comes from the station or the time of day.

CORPUS = load_corpus()


def _chosen(answer: Answer) -> MealType | AnswersMeal:
    match answer:
        case MealMenuAnswer():
            return answer.menu.meal
        case MealOverAnswer() | StationNotFoundAnswer():
            return answer.meal
        case LiteLunchAnswer():
            return LL
        case SkipLiteLunchAnswer():
            return D  # Lite Lunch is skipped; dinner is the meal answered (N-41)
        case AskMealAnswer():
            return AnswersMeal.ASK
        case ClosedForTodayAnswer():
            return AnswersMeal.CLOSED
    raise AssertionError(f"no meal in {answer}")


@pytest.mark.parametrize(
    "phrase",
    [p for p in CORPUS.phrases if p.answers_meal is not None],
    ids=lambda p: f"{p.id}: {p.message}",
)
def test_corpus_answers_meal(phrase: Phrase) -> None:
    assert _chosen(ask(phrase.message, phrase.at, phrase.context)) == phrase.answers_meal


# Acceptance matrix, roadmap section 6.

LUNCH_STATIONS = ["Grill / sandwich", "Main hot-food", "Pasta", "Pizza", "Special"]


def test_row_1_monday_breakfast() -> None:
    answer = ask("What's for breakfast?", at(MON, 8))
    assert len(items(answer)) == 9
    assert items(answer)[0] == "Scrambled Eggs"
    assert items(answer)[-1] == "Classic Oatmeal"
    assert isinstance(answer, MealMenuAnswer) and answer.serving_now


def test_row_2_lunch_shows_every_station() -> None:
    answer = ask("What's for lunch?", at(MON))
    assert stations(answer) == LUNCH_STATIONS
    assert isinstance(answer, MealMenuAnswer) and not answer.serving_now


def test_row_3_pizza_alone() -> None:
    answer = ask("Pizza", at(MON))
    assert stations(answer) == ["Pizza"]
    assert items(answer) == [
        "Cheese Pizza",
        "Pepperoni Pizza",
        "Roasted Vegetable Pizza",
        "Margherita Pizza",
    ]


def test_row_4_show_everything() -> None:
    assert stations(ask("Show me everything for lunch", at(MON))) == LUNCH_STATIONS


def test_row_5_saturday_brunch() -> None:
    answer = ask("What's for brunch?", at(SAT))
    assert len(items(answer)) == 22
    assert len(stations(answer)) == 4


def test_row_6_tuesday_special() -> None:
    answer = ask("What's the special today?", at(TUE))
    assert stations(answer) == ["Special"]
    assert items(answer) == ["Taco Bar"]


def test_row_7_lunch_on_saturday_gives_brunch() -> None:
    answer = ask("What's for lunch?", at(SAT))
    assert isinstance(answer, MealNotServedAnswer)
    assert answer.asked is L
    assert answer.meals_today == (BR, D)
    assert len(items(answer.then)) == 22  # type: ignore[arg-type]


def test_row_8_breakfast_on_saturday() -> None:
    answer = ask("What's for breakfast?", at(SAT))
    assert isinstance(answer, MealNotServedAnswer)
    assert answer.meals_today == (BR, D)
    assert answer.then is None


def test_row_9_sunday_brunch_hours() -> None:
    answer = ask("What time is brunch?", at(date(2026, 11, 1)))
    assert isinstance(answer, MealHoursAnswer)
    assert hours(answer.window) == (time(10, 30), time(13, 30))


def test_row_10_lunch_on_thanksgiving_break() -> None:
    answer = ask("What's for lunch?", at(THANKSGIVING_WED, 9))
    assert isinstance(answer, MealNotServedAnswer)
    assert answer.day.schedule.schedule_type is ScheduleType.BREAK
    assert answer.day.schedule.override is not None
    assert answer.day.schedule.override.name == "Thanksgiving Holiday"
    assert isinstance(answer.then, MealMenuAnswer)
    assert answer.then.menu.meal is BR
    assert answer.then.menu.sample


def test_row_11_break_dinner_is_the_sample() -> None:
    answer = ask("What's for dinner?", at(THANKSGIVING_WED, 9))
    assert isinstance(answer, MealMenuAnswer)
    assert answer.menu.sample
    assert set(items(answer)) == {
        "Beef Stroganoff",
        "Butter Egg Noodle",
        "Steamed Broccoli",
        "Oregano Roasted Carrots",
    }


def test_row_12_virtual_classes_dinner_hours() -> None:
    answer = ask("What time is dinner?", at(date(2026, 12, 1)))
    assert isinstance(answer, MealHoursAnswer)
    assert hours(answer.window) == (time(16), time(18))


def test_row_13_mlk_day_brunch_hours() -> None:
    answer = ask("What time is brunch?", at(date(2027, 1, 18)))
    assert isinstance(answer, MealHoursAnswer)
    assert hours(answer.window) == (time(10, 30), time(13, 30))


def test_row_14_breakfast_on_labor_day() -> None:
    answer = ask("What's for breakfast?", at(date(2026, 9, 7)))
    assert isinstance(answer, MealNotServedAnswer)
    assert answer.day.schedule.schedule_type is ScheduleType.HOLIDAY
    assert answer.meals_today == (BR, D)


def test_row_15_lite_lunch_hours() -> None:
    answer = ask("What time is Lite Lunch?", at(MON))
    assert isinstance(answer, MealHoursAnswer)
    assert hours(answer.window) == (time(14), time(15))


def test_row_16_lite_lunch_has_no_menu() -> None:
    answer = ask("What's for Lite Lunch?", at(MON))
    assert isinstance(answer, LiteLunchAnswer)
    assert hours(answer.window) == (time(14), time(15))


def test_row_17_wings_not_found() -> None:
    answer = ask("Do they have wings today?", at(MON))
    assert isinstance(answer, FoodNotFoundAnswer)
    assert answer.keyword == "wings"


def test_row_18_onion_rings_found() -> None:
    answer = ask("Do they have onion rings?", at(MON))
    assert isinstance(answer, FoodFoundAnswer)
    assert [(m.meal, m.station, m.food_item) for m in answer.search.matches] == [
        (L, "Grill / sandwich", "Onion Rings")
    ]
    assert answer.over_meals == ()


def test_row_19_no_beef_patty_on_friday() -> None:
    assert isinstance(ask("Is there a beef patty at lunch?", at(FRI)), FoodNotFoundAnswer)


def test_row_20_caf_closed_between_meals() -> None:
    answer = ask("Is the caf open?", at(MON, 15, 30))
    assert isinstance(answer, OpenNowAnswer)
    assert answer.current is None
    assert answer.next_window is not None and answer.next_window.meal_type is D


def test_row_21_lunch_being_served() -> None:
    answer = ask("Is the caf still open?", at(MON, 12))
    assert isinstance(answer, OpenNowAnswer)
    assert answer.current is not None and answer.current.meal_type is L
    assert answer.current.end_time == time(14)


def test_row_22_monday_lunch_asked_on_sunday() -> None:
    answer = ask("What's for lunch tomorrow?", at(SUN))
    assert isinstance(answer, MealMenuAnswer)
    assert answer.day.schedule.day == MON
    assert not answer.day.is_today
    assert stations(answer) == LUNCH_STATIONS


def test_row_23_tomorrow_is_thanksgiving_break() -> None:
    answer = ask("What's for lunch tomorrow?", at(date(2026, 11, 24)))
    assert isinstance(answer, MealNotServedAnswer)
    assert answer.day.schedule.schedule_type is ScheduleType.BREAK


def test_row_24_unclear() -> None:
    assert isinstance(ask("asdfgh", at(MON)), UnclearAnswer)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("What's for dinner 11/25?", UnrecognizedReason.UNSUPPORTED),
        ("lunch today or tomorrow?", UnrecognizedReason.CONFLICTING),
    ],
)
def test_row_25_date_not_understood(text: str, reason: UnrecognizedReason) -> None:
    assert ask(text, at(MON)) == DateNotUnderstoodAnswer(reason)


@pytest.mark.parametrize("text", ["STOP", "opt out", "Revoke", "START"])
def test_row_29_carrier_keyword_gets_no_reply(text: str) -> None:
    assert isinstance(ask(text, at(MON)), NoReplyAnswer)


def test_help_gets_the_help_reply() -> None:
    assert isinstance(ask("HELP", at(MON)), HelpAnswer)


def test_row_30_lunch_over_dinner_next() -> None:
    answer = ask("What's for lunch?", at(MON, 15, 30))
    assert isinstance(answer, MealOverAnswer)
    assert answer.meal is L
    assert hours(answer.next_window) == (time(17), time(20))


def test_row_31_lunch_over_lite_lunch_next() -> None:
    answer = ask("What's for lunch?", at(MON, 14, 30))
    assert isinstance(answer, MealOverAnswer)
    assert answer.next_window is not None and answer.next_window.meal_type is LL


def test_row_35_dinner_over_for_today() -> None:
    answer = ask("What's for dinner?", at(MON, 20, 30))
    assert answer == MealOverAnswer(answer.day, D, None)  # type: ignore[union-attr]


def test_row_32_tomorrow_uses_new_york_not_utc() -> None:
    # Monday 22:00 in New York is Tuesday 02:00 UTC.
    now = datetime(2026, 10, 27, 2, 0, tzinfo=UTC)
    answer = ask("What's for lunch tomorrow?", now)
    assert isinstance(answer, MealMenuAnswer)
    assert answer.day.schedule.day == TUE


def test_row_33_dinner_is_today() -> None:
    answer = ask("What's for dinner?", at(MON, 8))
    assert isinstance(answer, MealMenuAnswer)
    assert answer.day.schedule.day == MON
    assert answer.day.is_today


def test_row_34_break_brunch_is_the_sample() -> None:
    answer = ask("What's for brunch?", at(THANKSGIVING_WED, 9))
    assert isinstance(answer, MealMenuAnswer)
    assert answer.menu.sample


def test_row_36_menu_today_at_8_is_breakfast() -> None:
    answer = ask("What's on the menu today?", at(MON, 8))
    assert isinstance(answer, MealMenuAnswer)
    assert answer.menu.meal is B
    assert len(items(answer)) == 9


def test_row_37_menu_today_skips_lite_lunch() -> None:
    answer = ask("What's on the menu today?", at(MON, 14, 30))
    assert isinstance(answer, SkipLiteLunchAnswer)
    assert answer.lite_lunch.end_time == time(15)
    assert hours(answer.dinner) == (time(17), time(20))
    assert answer.dinner_menu is not None and len(answer.dinner_menu.stations[0].items) == 4


def test_row_38_menu_today_after_last_meal() -> None:
    assert isinstance(ask("What's on the menu today?", at(MON, 20, 30)), ClosedForTodayAnswer)


def test_row_39_menu_tomorrow_asks_then_follow_up() -> None:
    answer = ask("What's on the menu tomorrow?", at(SUN))
    assert isinstance(answer, AskMealAnswer)
    assert answer.options == (B, L, D)
    assert answer.save_context
    follow_up = ask("dinner", at(SUN, 10, 5), PendingMeal(answer.day.schedule.day))
    assert isinstance(follow_up, MealMenuAnswer)
    assert follow_up.menu.meal is D
    assert follow_up.day.schedule.day == MON


def test_row_40_tomorrow_is_break_asks_brunch_or_dinner() -> None:
    answer = ask("What's on the menu tomorrow?", at(date(2026, 11, 24)))
    assert isinstance(answer, AskMealAnswer)
    assert answer.options == (BR, D)


def test_row_41_onion_rings_after_lunch() -> None:
    answer = ask("Do they have onion rings today?", at(MON, 15, 30))
    assert isinstance(answer, FoodFoundAnswer)
    assert answer.over_meals == (L,)


# Edges the matrix doesn't cover.


def test_at_exactly_2pm_lunch_is_over_and_lite_lunch_is_on() -> None:
    lunch = ask("Is lunch still open?", at(MON, 14))
    assert isinstance(lunch, MealOverAnswer)
    assert lunch.next_window is not None and lunch.next_window.meal_type is LL
    caf = ask("Is the caf open?", at(MON, 14))
    assert isinstance(caf, OpenNowAnswer)
    assert caf.current is not None and caf.current.meal_type is LL


def test_meal_named_not_started_yet() -> None:
    answer = ask("Is dinner open?", at(MON, 15))
    assert isinstance(answer, OpenNowAnswer)
    assert answer.state is MealState.NOT_STARTED
    assert answer.current is None


def test_when_does_the_caf_close_asks_when() -> None:
    answer = ask("When does the caf close?", at(MON, 12))
    assert isinstance(answer, OpenNowAnswer)
    assert answer.asks_when


def test_open_tomorrow_is_answered_as_hours() -> None:
    answer = ask("Is the caf open tomorrow?", at(SUN))
    assert isinstance(answer, DayHoursAnswer)
    assert [w.meal_type for w in answer.windows] == [B, L, LL, D]


def test_station_not_at_that_meal() -> None:
    answer = ask("What's at the pasta station?", at(SAT))
    assert isinstance(answer, StationNotFoundAnswer)
    assert answer.meal is BR
    assert "Pasta" not in answer.available


def test_sandwiches_fall_back_to_the_grill_station() -> None:
    answer = ask("Do they have sandwiches?", at(MON))
    assert stations(answer) == ["Grill / sandwich"]


def test_two_meals_named_today_asks_without_saving() -> None:
    answer = ask("lunch or dinner?", at(MON))
    assert answer == AskMealAnswer(answer.day, (L, D), save_context=False)  # type: ignore[union-attr]


def test_lunch_hours_after_lunch_say_over() -> None:
    answer = ask("What time is lunch?", at(MON, 15, 30))
    assert isinstance(answer, MealHoursAnswer)
    assert answer.over_today


def test_breakfast_hours_on_a_weekend_list_the_day() -> None:
    answer = ask("What time is breakfast Saturday?", at(MON))
    assert isinstance(answer, MealNotServedAnswer)
    assert isinstance(answer.then, DayHoursAnswer)
    assert [w.meal_type for w in answer.then.windows] == [BR, D]


def test_weekend_lunch_after_brunch_ends() -> None:
    # 6.3: the finished-meal rule applies to the substitute brunch.
    answer = ask("What's for lunch?", at(SAT, 15))
    assert isinstance(answer, MealNotServedAnswer)
    assert isinstance(answer.then, MealOverAnswer)
    assert answer.then.meal is BR


def test_help() -> None:
    assert isinstance(ask("hi", at(MON)), HelpAnswer)
