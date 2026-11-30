"""Turn an `Answer` into reply text (`docs/Aggrey_Reply_Templates.md`).

Every sentence here comes from the approved templates (sections 2 to 6, and 8 for the
cases added at M6 step 4b). To change a reply, change that document first, then the
tests, then this file.

A reply is one or more texts. Multi-station replies keep one station per line, so the
Sendblue adapter can split a long text between stations only (N-19).
"""

from collections.abc import Sequence
from datetime import date, time, timedelta

from aggrey.conversation.answer import (
    Answer,
    AskMealAnswer,
    ClosedForTodayAnswer,
    DateNotUnderstoodAnswer,
    Day,
    DayHoursAnswer,
    FoodFoundAnswer,
    FoodNotFoundAnswer,
    HelpAnswer,
    LiteLunchAnswer,
    MealHoursAnswer,
    MealMenuAnswer,
    MealNotServedAnswer,
    MealOverAnswer,
    NoHoursAnswer,
    NoMenuAnswer,
    NoReplyAnswer,
    OpenNowAnswer,
    SkipLiteLunchAnswer,
    StationNotFoundAnswer,
    UnclearAnswer,
)
from aggrey.domain.meals import MealState, meals_served
from aggrey.domain.models import MealType, ServiceHours
from aggrey.services.food_search import FoodMatch

type Reply = tuple[str, ...]

# Spec 7.6 (N-22), word for word, sent as its own text.
INTRO = (
    "Hey, I'm Aggrey. I text you about the caf. I'll tell you what's being served and if"
    " it's open, so you don't walk over just to find out it's closed or the food you"
    " wanted isn't there.\n\nhow may I help you?"
)
# Template C8.
DATA_UNAVAILABLE = "I can't get dining info right now. Try again in a few minutes."
HELP = (
    "I'm Aggrey. Text me about the caf and I'll tell you what's being served and when."
    ' Try "What\'s for dinner?", "Is the caf open?", or "Do they have pizza today?"'
)
UNCLEAR = (
    'Sorry, I didn\'t get that. Try "What\'s for lunch?", "Is the caf open?", or'
    ' "Do they have pizza today?"'
)
DATE_NOT_UNDERSTOOD = (
    "I can only check today, tonight, tomorrow, or a day of the week, like"
    ' "What\'s for dinner Friday?"'
)
LITE_LUNCH_NOTE = "it comes after the main lunch, so most lunch food is usually finished."

_MEAL_NAMES = {
    MealType.BREAKFAST: "breakfast",
    MealType.LUNCH: "lunch",
    MealType.LITE_LUNCH: "Lite Lunch",
    MealType.DINNER: "dinner",
    MealType.BRUNCH: "brunch",
}
# Meals with several stations, shown station by station (M2, M3). Breakfast and dinner
# have one station, so no station name is shown (S6); a test checks this against the data.
MULTI_STATION_MEALS = frozenset({MealType.LUNCH, MealType.BRUNCH})


def format_reply(answer: Answer, today: date) -> Reply:
    """The texts to send for `answer`. `today` is the local date, for "tomorrow" (S4)."""
    return _Writer(today).reply(answer)


class _Writer:
    def __init__(self, today: date) -> None:
        self.today = today

    def reply(self, answer: Answer) -> Reply:
        match answer:
            case NoReplyAnswer():
                return ()
            case HelpAnswer():
                return (HELP,)
            case UnclearAnswer():
                return (UNCLEAR,)
            case DateNotUnderstoodAnswer():
                return (DATE_NOT_UNDERSTOOD,)
        return (self.text(answer),)

    def text(self, answer: Answer, *, reason_given: bool = False) -> str:
        match answer:
            case MealMenuAnswer():
                return self.menu(answer, reason_given=reason_given)
            case LiteLunchAnswer():
                return self.lite_lunch(answer)
            case NoMenuAnswer():
                return f"I don't have the {_meal(answer.meal)} menu{self.for_day(answer.day)}."
            case NoHoursAnswer():
                return f"I don't have {_meal(answer.meal)} hours{self.for_day(answer.day)}."
            case StationNotFoundAnswer():
                return self.station_not_found(answer)
            case MealOverAnswer():
                return self.lead(answer.day, _over(answer.meal, answer.next_window), reason_given)
            case SkipLiteLunchAnswer():
                return self.skip_lite_lunch(answer)
            case ClosedForTodayAnswer():
                return "The caf's closed for the rest of today."
            case AskMealAnswer():
                return self.ask_meal(answer)
            case MealHoursAnswer():
                return self.meal_hours(answer)
            case DayHoursAnswer():
                return self.day_hours(answer)
            case OpenNowAnswer():
                return self.lead(answer.day, _open_now(answer), reason_given)
            case MealNotServedAnswer():
                return self.not_served(answer)
            case FoodFoundAnswer():
                return self.food_found(answer)
            case FoodNotFoundAnswer():
                return self.food_not_found(answer)
        raise ValueError(f"no text for {type(answer).__name__}")

    # Day words (S4) and the override reason (S11, A4).

    def day_word(self, day: Day) -> str | None:
        """None for today; "tomorrow"; otherwise the weekday name ("Friday")."""
        if day.is_today:
            return None
        if day.schedule.day == self.today + timedelta(days=1):
            return "tomorrow"
        return day.schedule.day.strftime("%A")

    def after(self, day: Day) -> str:
        word = self.day_word(day)
        return f" {word}" if word else ""

    def for_day(self, day: Day) -> str:
        word = self.day_word(day)
        return f" for {word}" if word else ""

    def reason(self, day: Day) -> str | None:
        override = day.schedule.override
        if override is None:
            return None
        word = self.day_word(day)
        subject = "It's" if word is None else f"{_cap(word)} is"
        return f"{subject} the {override.name} schedule, so "

    def reason_sentence(self, day: Day) -> str | None:
        """The override reason on its own: "It's the Labor Day schedule." (M4, B3)."""
        reason = self.reason(day)
        return reason.removesuffix(", so ") + "." if reason else None

    def lead(self, day: Day, clause: str, reason_given: bool = False) -> str:
        """Start with the override reason on holiday and break days (A4)."""
        reason = None if reason_given else self.reason(day)
        return reason + clause if reason else _cap(clause)

    # Menu (section 2).

    def menu(self, answer: MealMenuAnswer, *, reason_given: bool = False) -> str:
        menu, day = answer.menu, answer.day
        meal = _meal(menu.meal)
        now = answer.serving_now
        if answer.station_named and menu.meal in MULTI_STATION_MEALS:
            station = menu.stations[0]
            items = _and(station.items)
            if now:
                body = f"Right now the {station.name.lower()} station has {items}."
            else:
                body = (
                    f"At {meal}{self.after(day)}, the {station.name.lower()} station has {items}."
                )
        elif len(menu.stations) > 1:
            count = len(menu.stations)
            head = (
                f"{_cap(meal)} is on now, with {count} stations:"
                if now
                else f"{_cap(meal)}{self.after(day)} has {count} stations:"
            )
            lines = [f"{s.name}: {', '.join(s.items)}" for s in menu.stations]
            body = "\n".join([head, *lines])
        else:
            items = _and([item for s in menu.stations for item in s.items])
            body = (
                f"Right now {meal} has {items}."
                if now
                else f"At {meal}{self.after(day)}, they have {items}."
            )
        # No sample label for now (owner, 2026-11-29); the reason says the day is different.
        reason = None if reason_given else self.reason_sentence(day)
        return _join(reason, body) if reason else body

    def lite_lunch(self, answer: LiteLunchAnswer) -> str:
        if answer.window is None:
            return "I don't have a Lite Lunch menu."
        return (
            f"Lite Lunch{self.after(answer.day)} is {_range(answer.window)}, but I don't have"
            f" a Lite Lunch menu. {_cap(LITE_LUNCH_NOTE)}"
        )

    def station_not_found(self, answer: StationNotFoundAnswer) -> str:
        meal = _meal(answer.meal)
        return (
            f"There's no {answer.station.lower()} station at {meal}{self.after(answer.day)}."
            f" {_cap(meal)} has {_and(answer.available)}."
        )

    def skip_lite_lunch(self, answer: SkipLiteLunchAnswer) -> str:
        first = (
            f"Lite Lunch is on until {_clock(answer.lite_lunch.end_time)}, but {LITE_LUNCH_NOTE}"
        )
        if answer.dinner is None:
            return first
        dinner = f"Dinner is {_range(answer.dinner)}"
        if answer.dinner_menu is None:
            return f"{first} {dinner}."
        items = _and([i for s in answer.dinner_menu.stations for i in s.items])
        return f"{first} {dinner}, and they'll have {items}."

    def ask_meal(self, answer: AskMealAnswer) -> str:
        options = _and([_meal(m) for m in answer.options], "or")
        word = self.day_word(answer.day)
        return f"{_cap(word)}: {options}?" if word else f"{_cap(options)}?"

    def not_served(self, answer: MealNotServedAnswer) -> str:
        day, then = answer.day, answer.then
        if isinstance(then, DayHoursAnswer) and not then.missing:
            others = _and([f"{_meal(w.meal_type)} {_range(w)}" for w in then.windows])
        else:
            others = _and([_meal(m) for m in answer.meals_today])
        first = self.not_served_sentence(day, answer.asked, others)
        if isinstance(then, MealMenuAnswer):
            return f"{first}\n{self.text(then, reason_given=True)}"
        if then is not None and not isinstance(then, DayHoursAnswer):
            return f"{first} {self.text(then, reason_given=True)}"
        return first

    def not_served_sentence(self, day: Day, asked: MealType, others: str) -> str:
        meal = _meal(asked)
        reason = self.reason(day)
        if reason:
            return f"{reason}there's no {meal}, only {others}."
        word = self.day_word(day)
        if asked is MealType.BRUNCH:
            return (
                f"Brunch is only on weekends, holidays, and breaks."
                f" {_cap(word or 'today')} it's {others}."
            )
        if word is None:
            return f"{_cap(meal)} isn't served on weekends, only {others}."
        return f"{_cap(meal)} isn't served on weekends. {_cap(word)} it's {others}."

    # Hours (section 3).

    def meal_hours(self, answer: MealHoursAnswer) -> str:
        window, meal = answer.window, _meal(answer.window.meal_type)
        if answer.over_today:
            clause = f"{meal} was {_range(window)}, so it's over for today."
        else:
            clause = f"{meal}{self.after(answer.day)} is {_range(window)}."
        if window.meal_type is MealType.LITE_LUNCH:
            clause += f" {_cap(LITE_LUNCH_NOTE)}"
        return self.lead(answer.day, clause)

    def day_hours(self, answer: DayHoursAnswer) -> str:
        reason = self.reason(answer.day)
        word = self.day_word(answer.day)
        if reason:
            head = f"{reason}the hours are:"
        elif word is None:
            head = "Today's hours:"
        else:
            head = f"Hours {word}:"
        if not answer.windows:
            # 6.7, no hours at all (owner, 2026-11-29).
            missing = f"I don't have {self.day_word(answer.day) or 'today'}'s hours."
            first = self.reason_sentence(answer.day)
            return f"{first} {missing}" if first else missing
        lines = [f"{_cap(_meal(w.meal_type))} {_range(w)}" for w in answer.windows]
        if answer.missing:
            # 6.7, some hours missing: name them after the list (owner, 2026-11-29).
            names = _and([_meal(m) for m in answer.missing], "or")
            lines.append(f"I don't have {names} hours.")
        return "\n".join([head, *lines])

    # Food lookup (section 5).

    def food_found(self, answer: FoodFoundAnswer) -> str:
        search, day = answer.search, answer.day
        prefix = self.food_prefix(answer.day, search.meal_not_served)
        over = set(answer.over_meals)
        remaining = [m for m in search.matches if m.meal not in over]
        if not remaining:
            body = self.food_all_over(search.matches)
        else:
            groups = _groups(remaining)
            if len(groups) == 1:
                (meal, station), items = next(iter(groups.items()))
                body = self.food_one_group(day, meal, station, items, meal in answer.serving_meals)
            else:
                lines = [
                    f"{_cap(_meal(meal))}"
                    + (f" ({station.lower()})" if meal in MULTI_STATION_MEALS else "")
                    + f": {', '.join(items)}"
                    for (meal, station), items in groups.items()
                ]
                body = "\n".join(["Yes:", *lines])
        if not prefix:
            return body
        return _join(prefix, body)

    def food_one_group(
        self, day: Day, meal: MealType, station: str, items: Sequence[str], now: bool
    ) -> str:
        listed = _and(items)
        if meal in MULTI_STATION_MEALS:
            where = f"the {station.lower()} station has {listed}"
        else:
            where = f"they have {listed}" if not now else f"{_meal(meal)} has {listed}"
        if now:
            return f"Yes, right now {where}."
        return f"Yes, at {_meal(meal)}{self.after(day)} {where}."

    def food_all_over(self, matches: Sequence[FoodMatch]) -> str:
        groups = _groups(matches)
        if len(groups) == 1:
            (meal, station), items = next(iter(groups.items()))
            where = f" ({station.lower()} station)" if meal in MULTI_STATION_MEALS else ""
            name = _meal(meal)
            return f"{_and(items)} were at {name}{where}, but {name} is over for today."
        meals = list(dict.fromkeys(meal for meal, _ in groups))
        verb = "is" if len(meals) == 1 else "are"
        return f"{_cap(_and([_meal(m) for m in meals]))} {verb} over for today."

    def food_not_found(self, answer: FoodNotFoundAnswer) -> str:
        prefix = self.food_prefix(answer.day, answer.meal_not_served)
        body = f"No {answer.keyword} on the menu I have{self.for_day(answer.day)}."
        return f"{prefix} {body}" if prefix else body

    def food_prefix(self, day: Day, meal_not_served: MealType | None) -> str:
        """The not-served sentence (7.4 step 3), else the override reason (B3)."""
        if meal_not_served is not None:
            others = _and([_meal(m) for m in meals_served(day.schedule.schedule_type)])
            return self.not_served_sentence(day, meal_not_served, others)
        return self.reason_sentence(day) or ""


# Sentences without a day.


def _over(meal: MealType, next_window: ServiceHours | None) -> str:
    name = _meal(meal)
    if next_window is None:
        return f"{name} is over for today."
    if next_window.meal_type is MealType.LITE_LUNCH:
        end = _clock(next_window.end_time)
        return f"{name} is over. Lite Lunch is on until {end}, but {LITE_LUNCH_NOTE}"
    return f"{name} is over. {_cap(_meal(next_window.meal_type))} is {_range(next_window)}."


def _open_now(answer: OpenNowAnswer) -> str:
    if answer.meal is not None and answer.state is MealState.NOT_STARTED and answer.next_window:
        # A1 (owner, 2026-11-29).
        return f"not yet. {_cap(_meal(answer.meal))} is {_range(answer.next_window)}."
    current = answer.current
    if answer.asks_when and answer.meal is None:
        if current is not None:
            text = f"{_meal(current.meal_type)} is served until {_clock(current.end_time)}."
            if current.meal_type is MealType.LITE_LUNCH:
                text += f" {_cap(LITE_LUNCH_NOTE)}"
            return text
        if answer.next_window is not None:
            upcoming = answer.next_window
            return (
                f"nothing is being served right now. {_cap(_meal(upcoming.meal_type))}"
                f" is {_range(upcoming)}."
            )
        return "the caf is closed for today."
    if current is not None:
        # "How long is lunch open?" gets no "yes" (owner, 2026-11-29).
        yes = "" if answer.asks_when else "yes, "
        if current.meal_type is MealType.LITE_LUNCH:
            return f"{yes}Lite Lunch is on until {_clock(current.end_time)}, but {LITE_LUNCH_NOTE}"
        return f"{yes}{_meal(current.meal_type)} is being served until {_clock(current.end_time)}."
    if answer.next_window is not None:
        upcoming = answer.next_window
        return (
            f"no, the caf is closed right now. {_cap(_meal(upcoming.meal_type))}"
            f" starts at {_clock(upcoming.start_time)}."
        )
    return "no, the caf is closed for the rest of today."


# Small helpers.


def _meal(meal: MealType) -> str:
    return _MEAL_NAMES[meal]


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _and(items: Sequence[str], word: str = "and") -> str:
    """ "A", "A and B", or "A, B, and C" (S10)."""
    if len(items) <= 2:
        return f" {word} ".join(items)
    return f"{', '.join(items[:-1])}, {word} {items[-1]}"


def _clock(at: time) -> str:
    """12-hour time with minutes always shown (S3): "5:00 PM"."""
    return f"{at.hour % 12 or 12}:{at.minute:02d} {'AM' if at.hour < 12 else 'PM'}"


def _range(window: ServiceHours) -> str:
    """ "5:00 to 8:00 PM", or "11:00 AM to 2:00 PM" when AM and PM differ (S3)."""
    start, end = _clock(window.start_time), _clock(window.end_time)
    if start[-2:] == end[-2:]:
        start = start[:-3]
    return f"{start} to {end}"


def _join(first: str, body: str) -> str:
    """A lead sentence, then the body: on its own line when the body is a list."""
    return f"{first}\n{body}" if "\n" in body else f"{first} {body}"


def _groups(matches: Sequence[FoodMatch]) -> dict[tuple[MealType, str], list[str]]:
    groups: dict[tuple[MealType, str], list[str]] = {}
    for match in matches:
        groups.setdefault((match.meal, match.station), []).append(match.food_item)
    return groups
