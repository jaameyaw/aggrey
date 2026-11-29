"""The `mvp_v1_3` rows from db/seed.sql, for domain and conversation tests.

Hours and holidays are written out by hand; menus are read from the seed file itself.
"""

import re
from datetime import date, time
from pathlib import Path

from aggrey.adapters.fake import FakeRepository
from aggrey.domain.models import (
    HolidayPeriod,
    MealType,
    MenuItem,
    MenuScope,
    ScheduleType,
    ServiceHours,
)

SEED_SQL = Path(__file__).resolve().parents[3] / "db" / "seed.sql"
# A menus row: (menu_scope, day_of_week, meal_type, station, food_item, display_order).
_MENU_ROW = re.compile(
    r"^\s*\('(weekly|holiday_sample)', (\d+|NULL), '([a-z_]+)', '([^']+)', '([^']+)', (\d+)\)",
    re.MULTILINE,
)

W, E, H, B = ScheduleType.WEEKDAY, ScheduleType.WEEKEND, ScheduleType.HOLIDAY, ScheduleType.BREAK

HOURS = [
    ServiceHours(W, MealType.BREAKFAST, time(7, 30), time(9, 30)),
    ServiceHours(W, MealType.LUNCH, time(11), time(14)),
    ServiceHours(W, MealType.LITE_LUNCH, time(14), time(15)),
    ServiceHours(W, MealType.DINNER, time(17), time(20)),
    ServiceHours(E, MealType.BRUNCH, time(10, 30), time(13, 30)),
    ServiceHours(E, MealType.DINNER, time(17), time(20)),
    ServiceHours(H, MealType.BRUNCH, time(10, 30), time(13, 30)),
    ServiceHours(H, MealType.DINNER, time(17), time(20)),
    ServiceHours(B, MealType.BRUNCH, time(10), time(11)),
    ServiceHours(B, MealType.DINNER, time(16), time(18)),
]


def _holiday(name: str, start: date, end: date, kind: ScheduleType, status: str) -> HolidayPeriod:
    return HolidayPeriod(name, start, end, kind, status, None)


HOLIDAYS = [
    _holiday("Labor Day", date(2026, 9, 7), date(2026, 9, 7), H, "calendar_date; mvp_hours"),
    _holiday(
        "Thanksgiving Holiday",
        date(2026, 11, 25),
        date(2026, 11, 27),
        B,
        "calendar_date; user_confirmed_hours",
    ),
    _holiday(
        "Virtual Classes, Reading Day & Exams",
        date(2026, 11, 30),
        date(2026, 12, 12),
        B,
        "pending_confirmation",
    ),
    _holiday(
        "Martin Luther King Jr. Holiday",
        date(2027, 1, 18),
        date(2027, 1, 18),
        H,
        "calendar_date; mvp_hours",
    ),
]


def windows(schedule: ScheduleType) -> list[ServiceHours]:
    return [h for h in HOURS if h.schedule_type == schedule]


def repository() -> FakeRepository:
    return FakeRepository(hours=HOURS, holidays=HOLIDAYS, metadata={"timezone": "America/New_York"})


def _menus() -> list[MenuItem]:
    rows = _MENU_ROW.findall(SEED_SQL.read_text(encoding="utf-8"))
    return [
        MenuItem(
            MenuScope(scope),
            None if day == "NULL" else int(day),
            MealType(meal),
            station,
            food,
            int(order),
        )
        for scope, day, meal, station, food, order in rows
    ]


MENUS = _menus()


def full_repository() -> FakeRepository:
    """Every mvp_v1_3 row: menus, hours, and holidays."""
    return FakeRepository(
        menus=MENUS,
        hours=HOURS,
        holidays=HOLIDAYS,
        metadata={"timezone": "America/New_York"},
    )
