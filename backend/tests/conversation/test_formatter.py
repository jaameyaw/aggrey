"""Every reply matches `docs/Aggrey_Reply_Templates.md` word for word.

Each test runs the real interpreter and `decide` against the full mvp_v1_3 data, then
formats. Section numbers below are the templates document's.
"""

from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from aggrey.adapters.fake import FakeRepository
from aggrey.conversation.answer import decide
from aggrey.conversation.formatter import MULTI_STATION_MEALS, Reply, format_reply
from aggrey.conversation.interpreter import PendingMeal, interpret
from aggrey.domain.dates import to_local
from aggrey.domain.models import MealType, MenuScope, ServiceHours
from tests.conftest import run
from tests.domain.seed import HOLIDAYS, HOURS, MENUS, full_repository

NY = ZoneInfo("America/New_York")
MON, WED, SAT, SUN = date(2026, 10, 26), date(2026, 10, 28), date(2026, 10, 31), date(2026, 10, 25)
THANKSGIVING_WED, THANKSGIVING = date(2026, 11, 25), date(2026, 11, 26)
LABOR_DAY = date(2026, 9, 7)


def at(day: date, hour: int = 10, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=NY)


def say(text: str, now: datetime, pending: PendingMeal | None = None) -> Reply:
    reading = interpret(text, now, NY, pending)
    answer = run(decide(reading, now, NY, full_repository()))
    return format_reply(answer, to_local(now, NY).date())


def one(text: str, now: datetime) -> str:
    reply = say(text, now)
    assert len(reply) == 1, reply
    return reply[0]


MON_DINNER = "Herb-Roasted Chicken, Seasoned Rice, Steamed Green Beans, and Roasted Sweet Potatoes"
SAMPLE_DINNER = "Beef Stroganoff, Butter Egg Noodle, Steamed Broccoli, and Oregano Roasted Carrots"
PIZZAS = "Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza, and Margherita Pizza"
MON_LUNCH_LINES = (
    "Grill / sandwich: Beef Patty, All Beef Hot Dog, Turkey Patty, Veggie Burger, French Fries,"
    " Onion Rings, White Hamburger Bun\n"
    "Main hot-food: BBQ Chicken, Roasted Yellow Potatoes, Sauteed Spinach, Baked Beans\n"
    "Pasta: Buffalo Chicken Pasta\n"
    "Pizza: Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza, Margherita Pizza\n"
    "Special: Orange Chicken Stir Fry"
)
LITE_NOTE = "it comes after the main lunch, so most lunch food is usually finished."


# 2. Menu.


@pytest.mark.parametrize(
    ("text", "now", "expected"),
    [
        ("What's for dinner?", at(MON, 18), f"Right now dinner has {MON_DINNER}."),
        ("What's for dinner?", at(MON, 16), f"At dinner, they have {MON_DINNER}."),
        ("What's for dinner tomorrow?", at(SUN), f"At dinner tomorrow, they have {MON_DINNER}."),
    ],
)
def test_m1_one_station_meal(text: str, now: datetime, expected: str) -> None:
    assert one(text, now) == expected


@pytest.mark.parametrize(
    ("text", "now", "head"),
    [
        ("What's for lunch?", at(MON), "Lunch has 5 stations:"),
        ("What's for lunch?", at(MON, 12, 30), "Lunch is on now, with 5 stations:"),
        ("What's for lunch tomorrow?", at(SUN), "Lunch tomorrow has 5 stations:"),
    ],
)
def test_m2_every_station(text: str, now: datetime, head: str) -> None:
    assert one(text, now) == f"{head}\n{MON_LUNCH_LINES}"


@pytest.mark.parametrize(
    ("text", "now", "expected"),
    [
        (
            "What's at the pizza station?",
            at(MON, 12, 30),
            f"Right now the pizza station has {PIZZAS}.",
        ),
        ("What's at the pizza station?", at(MON), f"At lunch, the pizza station has {PIZZAS}."),
        (
            "What's at the pizza station tomorrow?",
            at(SUN),
            f"At lunch tomorrow, the pizza station has {PIZZAS}.",
        ),
    ],
)
def test_m3_one_station(text: str, now: datetime, expected: str) -> None:
    assert one(text, now) == expected


def test_m4_holiday_menu() -> None:
    reason = "It's the Thanksgiving Holiday schedule."
    assert one("What's for dinner?", at(THANKSGIVING, 14)) == (
        f"{reason} At dinner, they have {SAMPLE_DINNER}."
    )
    assert one("What's for dinner?", at(THANKSGIVING, 17)) == (
        f"{reason} Right now dinner has {SAMPLE_DINNER}."
    )
    assert one("What's for dinner tomorrow?", at(THANKSGIVING_WED, 9)) == (
        "Tomorrow is the Thanksgiving Holiday schedule."
        f" At dinner tomorrow, they have {SAMPLE_DINNER}."
    )


@pytest.mark.parametrize(
    "text",
    ["What's for dinner?", "What's for brunch?", "What's for lunch?", "Any chicken?", "wings?"],
)
def test_no_sample_label_for_now(text: str) -> None:
    # Owner, 2026-11-29: holiday replies carry no "sample ... may change" label.
    for reply in say(text, at(THANKSGIVING, 9)):
        assert "sample" not in reply.lower()
        assert "may change" not in reply


def test_m5_lunch_on_saturday_then_brunch() -> None:
    lines = one("What's for lunch?", at(SAT, 9)).split("\n")
    assert lines[0] == "Lunch isn't served on weekends, only brunch and dinner."
    assert lines[1] == "Brunch has 4 stations:"
    assert lines[4] == "Main hot-food: Blackened Chicken, Creamy Penne Alfredo, Marinated Spinach"
    assert lines[5] == "Pizza: Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza"


@pytest.mark.parametrize(
    ("text", "now", "expected"),
    [
        (
            "What's for breakfast?",
            at(SAT),
            "Breakfast isn't served on weekends, only brunch and dinner.",
        ),
        (
            "What's for breakfast Saturday?",
            at(WED),
            "Breakfast isn't served on weekends. Saturday it's brunch and dinner.",
        ),
        (
            "What's for brunch?",
            at(MON),
            "Brunch is only on weekends, holidays, and breaks. Today it's breakfast, lunch,"
            " Lite Lunch, and dinner.",
        ),
    ],
)
def test_m5_meal_not_served(text: str, now: datetime, expected: str) -> None:
    assert one(text, now) == expected


def test_m5_lunch_on_thanksgiving_then_brunch_b5() -> None:
    lines = one("What's for lunch?", at(THANKSGIVING, 9)).split("\n")
    assert lines[0] == (
        "It's the Thanksgiving Holiday schedule, so there's no lunch, only brunch and dinner."
    )
    # The reason isn't repeated before the brunch menu.
    assert lines[1].startswith("Brunch has ") and lines[1].endswith(" stations:")


def test_m6_lite_lunch() -> None:
    assert one("What's for Lite Lunch?", at(MON)) == (
        "Lite Lunch is 2:00 to 3:00 PM, but I don't have a Lite Lunch menu. It comes after"
        " the main lunch, so most lunch food is usually finished."
    )


@pytest.mark.parametrize(
    ("text", "now", "expected"),
    [
        (
            "What's for lunch?",
            at(MON, 14, 30),
            f"Lunch is over. Lite Lunch is on until 3:00 PM, but {LITE_NOTE}",
        ),
        ("What's for lunch?", at(MON, 15, 30), "Lunch is over. Dinner is 5:00 to 8:00 PM."),
        ("What's for dinner?", at(MON, 20, 30), "Dinner is over for today."),
    ],
)
def test_m7_meal_is_over(text: str, now: datetime, expected: str) -> None:
    assert one(text, now) == expected


def test_m8_no_meal_named() -> None:
    assert one("What's on the menu?", at(MON, 14, 30)) == (
        f"Lite Lunch is on until 3:00 PM, but {LITE_NOTE} Dinner is 5:00 to 8:00 PM, and"
        f" they'll have {MON_DINNER}."
    )
    assert one("What's on the menu?", at(MON, 21)) == "The caf's closed for the rest of today."
    assert one("What's on the menu tomorrow?", at(SUN)) == "Tomorrow: breakfast, lunch, or dinner?"
    assert one("What's on the menu Saturday?", at(MON)) == "Saturday: brunch or dinner?"


# 3. Hours.


@pytest.mark.parametrize(
    ("text", "now", "expected"),
    [
        ("What time is dinner?", at(MON), "Dinner is 5:00 to 8:00 PM."),
        ("What time is brunch Saturday?", at(WED), "Brunch Saturday is 10:30 AM to 1:30 PM."),
        (
            "What time is lunch?",
            at(MON, 15, 30),
            "Lunch was 11:00 AM to 2:00 PM, so it's over for today.",
        ),
        (
            "When is Lite Lunch?",
            at(MON),
            "Lite Lunch is 2:00 to 3:00 PM. It comes after the main lunch, so most lunch food"
            " is usually finished.",
        ),
        (
            "What time is breakfast Saturday?",
            at(WED),
            "Breakfast isn't served on weekends. Saturday it's brunch 10:30 AM to 1:30 PM and"
            " dinner 5:00 to 8:00 PM.",
        ),
        (
            "What time is brunch?",
            at(THANKSGIVING),
            "It's the Thanksgiving Holiday schedule, so brunch is 10:00 to 11:00 AM.",
        ),
    ],
)
def test_section_3_hours(text: str, now: datetime, expected: str) -> None:
    assert one(text, now) == expected


def test_section_3_hours_tomorrow() -> None:
    assert one("What are the hours tomorrow?", at(SUN)) == (
        "Hours tomorrow:\nBreakfast 7:30 to 9:30 AM\nLunch 11:00 AM to 2:00 PM\n"
        "Lite Lunch 2:00 to 3:00 PM\nDinner 5:00 to 8:00 PM"
    )


# 4. Open now.


@pytest.mark.parametrize(
    ("hour", "minute", "text", "expected"),
    [
        (12, 0, "Is the caf open?", "Yes, lunch is being served until 2:00 PM."),
        (14, 30, "Is the caf open?", f"Yes, Lite Lunch is on until 3:00 PM, but {LITE_NOTE}"),
        (15, 30, "Is the caf open?", "No, the caf is closed right now. Dinner starts at 5:00 PM."),
        (
            6,
            45,
            "Is the caf open?",
            "No, the caf is closed right now. Breakfast starts at 7:30 AM.",
        ),
        (21, 0, "Is the caf open?", "No, the caf is closed for the rest of today."),
        (13, 0, "Is lunch still open?", "Yes, lunch is being served until 2:00 PM."),
        (12, 0, "When does the caf close?", "Lunch is served until 2:00 PM."),
        (
            15,
            30,
            "What time does the caf open?",
            "Nothing is being served right now. Dinner is 5:00 to 8:00 PM.",
        ),
        (21, 0, "When does the caf open?", "The caf is closed for today."),
    ],
)
def test_section_4_open_now(hour: int, minute: int, text: str, expected: str) -> None:
    assert one(text, at(MON, hour, minute)) == expected


# 5. Food lookup.


@pytest.mark.parametrize(
    ("text", "now", "expected"),
    [
        (
            "Do they have onion rings?",
            at(MON),
            "Yes, at lunch the grill / sandwich station has Onion Rings.",
        ),
        (
            "Do they have onion rings?",
            at(MON, 12, 30),
            "Yes, right now the grill / sandwich station has Onion Rings.",
        ),
        (
            "Do they have onion rings tomorrow?",
            at(SUN),
            "Yes, at lunch tomorrow the grill / sandwich station has Onion Rings.",
        ),
        (
            "Do they have burgers?",
            at(MON),
            "Yes, at lunch the grill / sandwich station has Beef Patty, Turkey Patty, and"
            " Veggie Burger.",
        ),
        (
            "Do they have onion rings?",
            at(MON, 15, 30),
            "Onion Rings were at lunch (grill / sandwich station), but lunch is over for today.",
        ),
        ("Do they have wings?", at(MON), "No wings on the menu I have."),
        ("Do they have wings tomorrow?", at(SUN), "No wings on the menu I have for tomorrow."),
        (
            "Do they have sandwiches?",
            at(MON),
            "At lunch, the grill / sandwich station has Beef Patty, All Beef Hot Dog, Turkey"
            " Patty, Veggie Burger, French Fries, Onion Rings, and White Hamburger Bun.",
        ),
    ],
)
def test_section_5_food(text: str, now: datetime, expected: str) -> None:
    assert one(text, now) == expected


def test_section_5_found_in_several_meals() -> None:
    assert one("Any chicken?", at(MON, 7)) == (
        "Yes:\nLunch (main hot-food): BBQ Chicken\nLunch (pasta): Buffalo Chicken Pasta\n"
        "Lunch (special): Orange Chicken Stir Fry\nDinner: Herb-Roasted Chicken"
    )


# 6. Conversation messages.


def test_c2_help_and_c3_unclear_and_c4_date() -> None:
    assert one("hi", at(MON)) == (
        "I'm Aggrey. Text me about the caf and I'll tell you what's being served and when."
        ' Try "What\'s for dinner?", "Is the caf open?", or "Do they have pizza today?"'
    )
    assert one("asdfgh", at(MON)) == (
        'Sorry, I didn\'t get that. Try "What\'s for lunch?", "Is the caf open?", or'
        ' "Do they have pizza today?"'
    )
    assert one("What's for dinner 11/25?", at(MON)) == (
        "I can only check today, tonight, tomorrow, or a day of the week, like"
        ' "What\'s for dinner Friday?"'
    )


def test_c5_station_not_at_that_meal() -> None:
    assert one("What's at the pasta station?", at(SAT)) == (
        "There's no pasta station at brunch. Brunch has Breakfast, Grill / sandwich,"
        " Main hot-food, and Pizza."
    )


def test_c10_carrier_keyword_sends_nothing() -> None:
    assert say("STOP", at(MON)) == ()


# 8.1 Decided by the owner, 2026-11-29.


def test_a1_meal_not_started() -> None:
    assert one("Is dinner open?", at(MON, 15)) == "Not yet. Dinner is 5:00 to 8:00 PM."


def test_a2_todays_hours() -> None:
    assert one("What are the hours today?", at(MON)) == (
        "Today's hours:\nBreakfast 7:30 to 9:30 AM\nLunch 11:00 AM to 2:00 PM\n"
        "Lite Lunch 2:00 to 3:00 PM\nDinner 5:00 to 8:00 PM"
    )


def test_a3_finished_meals_left_out() -> None:
    assert one("Any chicken?", at(MON, 15, 30)) == "Yes, at dinner they have Herb-Roasted Chicken."


def test_a4_reason_on_override_days() -> None:
    assert one("What time is brunch?", at(LABOR_DAY)) == (
        "It's the Labor Day schedule, so brunch is 10:30 AM to 1:30 PM."
    )


# 8.2 Built from the templates, for owner review.


def test_b1_two_meals_named() -> None:
    assert one("lunch or dinner?", at(MON)) == "Lunch or dinner?"


def test_b2_all_hours_on_an_override_day() -> None:
    assert one("What are the hours today?", at(THANKSGIVING)) == (
        "It's the Thanksgiving Holiday schedule, so the hours are:\n"
        "Brunch 10:00 to 11:00 AM\nDinner 4:00 to 6:00 PM"
    )


def test_b3_food_on_an_override_day() -> None:
    assert one("Do they have beef stroganoff?", at(THANKSGIVING, 9)) == (
        "It's the Thanksgiving Holiday schedule. Yes, at dinner they have Beef Stroganoff."
    )
    assert one("Do they have wings?", at(THANKSGIVING, 9)) == (
        "It's the Thanksgiving Holiday schedule. No wings on the menu I have."
    )


def test_b4_food_only_at_finished_meals() -> None:
    assert one("Any chicken?", at(MON, 20, 30)) == "Lunch and dinner are over for today."


def test_b6_open_now_on_an_override_day() -> None:
    assert one("Is the caf open?", at(THANKSGIVING, 10, 30)) == (
        "It's the Thanksgiving Holiday schedule, so yes, brunch is being served until 11:00 AM."
    )


def test_how_long_open_drops_the_yes() -> None:
    # Owner, 2026-11-29.
    assert one("how long is lunch open", at(MON, 12)) == "Lunch is being served until 2:00 PM."
    assert one("Is lunch still open?", at(MON, 12)) == "Yes, lunch is being served until 2:00 PM."


# 6.7 missing hours: a closing sentence after the list (owner, 2026-11-29, option B).


def say_with_hours(text: str, now: datetime, hours: list[ServiceHours]) -> Reply:
    repository = FakeRepository(
        menus=MENUS, hours=hours, holidays=HOLIDAYS, metadata={"timezone": "America/New_York"}
    )
    answer = run(decide(interpret(text, now, NY), now, NY, repository))
    return format_reply(answer, to_local(now, NY).date())


def test_day_hours_names_the_missing_meal() -> None:
    no_dinner = [h for h in HOURS if h.meal_type is not MealType.DINNER]
    assert say_with_hours("What are the hours today?", at(MON), no_dinner) == (
        "Today's hours:\nBreakfast 7:30 to 9:30 AM\nLunch 11:00 AM to 2:00 PM\n"
        "Lite Lunch 2:00 to 3:00 PM\nI don't have dinner hours.",
    )


def test_day_hours_with_no_hours_at_all() -> None:
    assert say_with_hours("What are the hours today?", at(MON), []) == (
        "I don't have today's hours.",
    )
    assert say_with_hours("What are the hours tomorrow?", at(SUN), []) == (
        "I don't have tomorrow's hours.",
    )
    assert say_with_hours("What are the hours today?", at(THANKSGIVING), []) == (
        "It's the Thanksgiving Holiday schedule. I don't have today's hours.",
    )


def test_not_served_with_missing_hours_names_the_meals() -> None:
    assert say_with_hours("What time is breakfast Saturday?", at(MON), []) == (
        "Breakfast isn't served on weekends. Saturday it's brunch and dinner.",
    )


# Data assumptions the formatter relies on.


def test_single_station_meals_match_the_data() -> None:
    # S6: breakfast and dinner have one station on every day; lunch and brunch have several.
    stations: dict[tuple[MenuScope, int | None, MealType], set[str]] = defaultdict(set)
    for item in MENUS:
        stations[(item.menu_scope, item.day_of_week, item.meal_type)].add(item.station)
    for (_, _, meal), names in stations.items():
        assert (len(names) > 1) == (meal in MULTI_STATION_MEALS), (meal, names)
