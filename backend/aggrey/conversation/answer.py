"""Decide what to answer (Intent and Logic Spec sections 6 and 7). Facts only, no wording.

`decide` takes an interpreter `Reading`, the current time, and the dining data, and
returns an `Answer`: which meal, whether it is being served or over, what to show.
The formatter turns an `Answer` into reply text using the approved templates.

Data errors (`RepositoryError`, `ScheduleDataError`) are not caught here; the caller
turns them into the "can't get dining info right now" reply (spec 6.7).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

from aggrey.adapters.repository import DiningRepository
from aggrey.conversation import vocabulary
from aggrey.conversation.interpreter import ALL_STATIONS, Intent, Reading
from aggrey.domain.dates import ResolvedDate, UnrecognizedDate, UnrecognizedReason, to_local
from aggrey.domain.meals import (
    MealState,
    check_meal,
    day_status,
    finished_meal,
    meal_state,
    meals_served,
)
from aggrey.domain.models import MealType, ScheduleType, ServiceHours
from aggrey.domain.schedule import DaySchedule, load_schedule
from aggrey.domain.text import normalize, words
from aggrey.services.food_search import FoodSearch, search_food
from aggrey.services.hours import HoursUnavailable, get_day_hours, get_meal_hours
from aggrey.services.menu import (
    MealMenu,
    MenuUnavailable,
    StationNotFound,
    UnavailableReason,
    get_meal_menu,
)


@dataclass(frozen=True, slots=True)
class Day:
    """The day an answer is about."""

    schedule: DaySchedule
    is_today: bool


# Menu (7.1).


@dataclass(frozen=True, slots=True)
class MealMenuAnswer:
    """A menu to show: a whole meal (every station for lunch and brunch) or one station."""

    day: Day
    menu: MealMenu
    # Today, and the meal is being served right now (template lead-in S10).
    serving_now: bool
    # The student named a station, or the 7.4 step 7 fallback chose one (template M3).
    station_named: bool = False


@dataclass(frozen=True, slots=True)
class LiteLunchAnswer:
    """Lite Lunch has hours but no menu (6.7)."""

    day: Day
    window: ServiceHours | None


@dataclass(frozen=True, slots=True)
class NoMenuAnswer:
    """A served meal with zero menu rows. Never fall back to another day (6.7)."""

    day: Day
    meal: MealType


@dataclass(frozen=True, slots=True)
class StationNotFoundAnswer:
    day: Day
    meal: MealType
    station: str
    available: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MealOverAnswer:
    """The N-14 rule: the meal is over today. `next_window` None: nothing more today."""

    day: Day
    meal: MealType
    next_window: ServiceHours | None


@dataclass(frozen=True, slots=True)
class SkipLiteLunchAnswer:
    """No meal named while Lite Lunch is next: Lite Lunch, then dinner (N-41)."""

    day: Day
    lite_lunch: ServiceHours
    dinner: ServiceHours | None
    dinner_menu: MealMenu | None


@dataclass(frozen=True, slots=True)
class ClosedForTodayAnswer:
    """No meal named and no meals left today (N-41)."""

    day: Day


@dataclass(frozen=True, slots=True)
class AskMealAnswer:
    """Ask which meal: for another day (N-41), or when two meals are named (3.1)."""

    day: Day
    options: tuple[MealType, ...]
    # Save a pending question so a bare meal word answers for this day (section 8).
    save_context: bool


# Hours (7.2) and open now (7.3).


@dataclass(frozen=True, slots=True)
class MealHoursAnswer:
    day: Day
    window: ServiceHours
    over_today: bool


@dataclass(frozen=True, slots=True)
class DayHoursAnswer:
    day: Day
    # Every served meal with hours, in start-time order.
    windows: tuple[ServiceHours, ...]
    missing: tuple[MealType, ...]


@dataclass(frozen=True, slots=True)
class NoHoursAnswer:
    day: Day
    meal: MealType


@dataclass(frozen=True, slots=True)
class OpenNowAnswer:
    """Today only. With a meal named, `state` says where that meal is."""

    day: Day
    meal: MealType | None
    state: MealState | None
    # The window being served now, if any.
    current: ServiceHours | None
    # The window being served now, otherwise the next one today; None if none is left.
    next_window: ServiceHours | None
    # "When" or "what time" was asked: answer with times, not yes or no.
    asks_when: bool


# Shared.


@dataclass(frozen=True, slots=True)
class MealNotServedAnswer:
    """6.3: the meal isn't on this day's schedule. `then` follows it, if anything does."""

    day: Day
    asked: MealType
    meals_today: tuple[MealType, ...]
    then: "Answer | None"


# Food lookup (7.4).


@dataclass(frozen=True, slots=True)
class FoodFoundAnswer:
    day: Day
    search: FoodSearch
    # Meals with a match that are already over today (N-44).
    over_meals: tuple[MealType, ...]
    # Meals with a match being served right now (template lead-in S10).
    serving_meals: tuple[MealType, ...] = ()


@dataclass(frozen=True, slots=True)
class FoodNotFoundAnswer:
    day: Day
    keyword: str
    meal_not_served: MealType | None


# Conversation.


@dataclass(frozen=True, slots=True)
class DateNotUnderstoodAnswer:
    """3.2: an unsupported or conflicting date. Ask to rephrase; never guess."""

    reason: UnrecognizedReason


@dataclass(frozen=True, slots=True)
class HelpAnswer:
    pass


@dataclass(frozen=True, slots=True)
class UnclearAnswer:
    pass


@dataclass(frozen=True, slots=True)
class NoReplyAnswer:
    """Carrier keywords: Sendblue handles them, Aggrey sends nothing (7.8)."""


type Answer = (
    MealMenuAnswer
    | LiteLunchAnswer
    | NoMenuAnswer
    | StationNotFoundAnswer
    | MealOverAnswer
    | SkipLiteLunchAnswer
    | ClosedForTodayAnswer
    | AskMealAnswer
    | MealHoursAnswer
    | DayHoursAnswer
    | NoHoursAnswer
    | OpenNowAnswer
    | MealNotServedAnswer
    | FoodFoundAnswer
    | FoodNotFoundAnswer
    | DateNotUnderstoodAnswer
    | HelpAnswer
    | UnclearAnswer
    | NoReplyAnswer
)


async def decide(
    reading: Reading, now: datetime, tz: ZoneInfo, repository: DiningRepository
) -> Answer:
    match reading.intent:
        case Intent.CARRIER_KEYWORD:
            return NoReplyAnswer()
        case Intent.HELP:
            return HelpAnswer()
        case Intent.UNCLEAR:
            return UnclearAnswer()
    if isinstance(reading.date, UnrecognizedDate):
        return DateNotUnderstoodAnswer(reading.date.reason)
    if not isinstance(reading.date, ResolvedDate):
        raise ValueError(f"{reading.intent} reading has no date")

    local = to_local(now, tz)
    schedule = await load_schedule(reading.date.day, repository)
    ctx = _Context(
        repository,
        Day(schedule, reading.date.day == local.date()),
        local.time(),
        (await get_day_hours(repository, schedule)).windows,
    )
    match reading.intent:
        case Intent.MENU | Intent.FOLLOW_UP:
            return await ctx.menu(reading.meals, reading.station)
        case Intent.HOURS:
            return await ctx.hours(reading.meals)
        case Intent.OPEN_NOW:
            if not ctx.day.is_today:
                return await ctx.hours(())  # 7.3: another day is answered as hours
            return await ctx.open_now(reading.meal, reading.asks_when)
        case Intent.FOOD_LOOKUP:
            if reading.keyword is None:
                raise ValueError("food_lookup reading has no keyword")
            return await ctx.food(reading.keyword, reading.meal)
    raise ValueError(f"unhandled intent {reading.intent}")


@dataclass(frozen=True, slots=True)
class _Context:
    repository: DiningRepository
    day: Day
    # Local time now; time-of-day rules use it only when the day is today (6.4).
    at: time
    # The day's serving windows, in start-time order.
    windows: tuple[ServiceHours, ...]

    @property
    def schedule(self) -> DaySchedule:
        return self.day.schedule

    # Menu (7.1).

    async def menu(self, meals: Sequence[MealType], station: str | None) -> Answer:
        named_station = station if station not in (None, ALL_STATIONS) else None
        if len(meals) > 1:
            return AskMealAnswer(self.day, tuple(meals), save_context=not self.day.is_today)
        meal = meals[0] if meals else None
        # The station rule comes before the no-meal rules (7.1).
        if meal is None and named_station is not None:
            return await self._station_without_meal(named_station)
        if meal is None:
            return await self._no_meal()
        check = check_meal(meal, self.schedule.schedule_type)
        if not check.served:
            then = None
            if check.substitute is not None:
                then = await self._served_meal(check.substitute, named_station)
            return MealNotServedAnswer(self.day, meal, check.meals_today, then)
        return await self._served_meal(meal, named_station)

    async def _served_meal(self, meal: MealType, station: str | None) -> Answer:
        if self.day.is_today:
            finished = finished_meal(meal, self.windows, self.at)
            if finished is not None:
                return MealOverAnswer(self.day, meal, finished.next)
        if meal is MealType.LITE_LUNCH:
            return LiteLunchAnswer(self.day, self._window(meal))
        result = await get_meal_menu(self.repository, self.schedule, meal, station)
        match result:
            case MealMenu():
                return MealMenuAnswer(
                    self.day, result, self._serving(meal), station_named=station is not None
                )
            case StationNotFound():
                return StationNotFoundAnswer(self.day, meal, result.station, result.available)
            case MenuUnavailable(reason=UnavailableReason.LITE_LUNCH):
                return LiteLunchAnswer(self.day, self._window(meal))
            case MenuUnavailable():
                return NoMenuAnswer(self.day, meal)

    async def _no_meal(self) -> Answer:
        if not self.day.is_today:
            return AskMealAnswer(self.day, self._menu_meals(), save_context=True)
        upcoming = day_status(self.windows, self.at).next
        if upcoming is None:
            return ClosedForTodayAnswer(self.day)
        if upcoming.meal_type is MealType.LITE_LUNCH:
            dinner = self._window(MealType.DINNER)
            menu = await get_meal_menu(self.repository, self.schedule, MealType.DINNER)
            return SkipLiteLunchAnswer(
                self.day, upcoming, dinner, menu if isinstance(menu, MealMenu) else None
            )
        return await self._served_meal(upcoming.meal_type, None)

    async def _station_without_meal(self, station: str) -> Answer:
        """7.1: use the meal that day whose menu has the station."""
        wanted = normalize(station)
        having: list[MealType] = []
        for meal in self._menu_meals():
            result = await get_meal_menu(self.repository, self.schedule, meal)
            if isinstance(result, MealMenu) and any(
                normalize(s.name) == wanted for s in result.stations
            ):
                having.append(meal)
        if not having:
            main = (
                MealType.LUNCH
                if self.schedule.schedule_type is ScheduleType.WEEKDAY
                else MealType.BRUNCH
            )
            return await self._served_meal(main, station)
        return await self._served_meal(self._pick(having), station)

    def _pick(self, meals: Sequence[MealType]) -> MealType:
        """One meal of several: the next one today, or the last if all are over."""
        if len(meals) == 1 or not self.day.is_today:
            return meals[0]
        for window in self.windows:
            if window.meal_type in meals and meal_state(window, self.at) is not MealState.OVER:
                return window.meal_type
        return meals[-1]

    # Hours (7.2) and open now (7.3).

    async def hours(self, meals: Sequence[MealType]) -> Answer:
        day_hours = await get_day_hours(self.repository, self.schedule)
        all_hours = DayHoursAnswer(self.day, day_hours.windows, day_hours.missing)
        if len(meals) != 1:
            return all_hours
        meal = meals[0]
        check = check_meal(meal, self.schedule.schedule_type)
        if not check.served:
            return MealNotServedAnswer(self.day, meal, check.meals_today, all_hours)
        result = await get_meal_hours(self.repository, self.schedule, meal)
        if isinstance(result, HoursUnavailable):
            return NoHoursAnswer(self.day, meal)
        over = self.day.is_today and meal_state(result.window, self.at) is MealState.OVER
        return MealHoursAnswer(self.day, result.window, over)

    async def open_now(self, meal: MealType | None, asks_when: bool) -> Answer:
        status = day_status(self.windows, self.at)
        if meal is None:
            return OpenNowAnswer(self.day, None, None, status.current, status.next, asks_when)
        check = check_meal(meal, self.schedule.schedule_type)
        if not check.served:
            return MealNotServedAnswer(self.day, meal, check.meals_today, None)
        window = self._window(meal)
        if window is None:
            return NoHoursAnswer(self.day, meal)
        state = meal_state(window, self.at)
        if state is MealState.OVER:
            # "Is lunch still open?" after lunch: the 6.4 finished-meal rule.
            return MealOverAnswer(self.day, meal, status.next)
        current = window if state is MealState.SERVING else None
        return OpenNowAnswer(self.day, meal, state, current, window, asks_when)

    # Food lookup (7.4).

    async def food(self, keyword: str, meal: MealType | None) -> Answer:
        search = await search_food(self.repository, self.schedule, keyword, meal)
        if search.matches:
            matched = tuple(dict.fromkeys(m.meal for m in search.matches))
            over = tuple(m for m in matched if self._over(m)) if self.day.is_today else ()
            serving = tuple(m for m in matched if self._serving(m))
            return FoodFoundAnswer(self.day, search, over, serving)
        # Step 7: a keyword that is exactly a station alias gives that station's menu.
        station = vocabulary.STATION_WORDS.get(tuple(words(keyword)))
        if station is not None:
            for searched in search.searched_meals:
                result = await get_meal_menu(self.repository, self.schedule, searched, station)
                if isinstance(result, MealMenu):
                    return await self._served_meal(searched, station)
        return FoodNotFoundAnswer(self.day, keyword, search.meal_not_served)

    # Helpers.

    def _menu_meals(self) -> tuple[MealType, ...]:
        """The day's meals that have a menu: Lite Lunch never does (N-41)."""
        served = meals_served(self.schedule.schedule_type)
        return tuple(m for m in served if m is not MealType.LITE_LUNCH)

    def _window(self, meal: MealType) -> ServiceHours | None:
        return next((w for w in self.windows if w.meal_type is meal), None)

    def _serving(self, meal: MealType) -> bool:
        window = self._window(meal)
        return (
            self.day.is_today
            and window is not None
            and meal_state(window, self.at) is MealState.SERVING
        )

    def _over(self, meal: MealType) -> bool:
        window = self._window(meal)
        return window is not None and meal_state(window, self.at) is MealState.OVER
