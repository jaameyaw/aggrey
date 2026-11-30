"""A message in, texts out: the conversation handler and the sender log.

Acceptance rows from roadmap section 6 that need more than one message, the intro,
or a failing database. Rows 27, 28, and 45 (duplicates, webhook secret, rate limit)
belong to the Sendblue adapter (M7).
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from aggrey.adapters.fake import FakeRepository
from aggrey.adapters.repository import RepositoryError
from aggrey.conversation.context import InMemoryContextStore
from aggrey.conversation.formatter import DATA_UNAVAILABLE, INTRO
from aggrey.conversation.handler import Conversation
from aggrey.conversation.interpreter import PendingMeal
from aggrey.conversation.senders import MAX_KNOWN_SENDERS, InMemorySenderLog
from aggrey.domain.models import MealType, ScheduleType
from tests.conftest import run
from tests.domain.seed import full_repository

NY = ZoneInfo("America/New_York")
MON, SUN = date(2026, 10, 26), date(2026, 10, 25)
# Made-up test numbers (555), never real ones.
ANA, BEN = "+15555550101", "+15555550102"
DINNER_ITEMS = (
    "Herb-Roasted Chicken, Seasoned Rice, Steamed Green Beans, and Roasted Sweet Potatoes."
)
MON_DINNER = f"At dinner, they have {DINNER_ITEMS}"


def at(day: date, hour: int = 10, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=NY)


class BrokenRepository(FakeRepository):
    async def get_hours(self, schedule: ScheduleType, meal: MealType) -> None:
        raise RepositoryError("database unreachable")


@pytest.fixture
def chat() -> Conversation:
    return Conversation(full_repository(), NY)


def known(chat: Conversation, *senders: str) -> Conversation:
    """Mark senders as seen, so replies come without the intro."""
    for sender in senders:
        run(chat.reply(sender, "hi", at(MON)))
    return chat


def test_row_42_first_hi_gets_only_the_intro(chat: Conversation) -> None:
    assert run(chat.reply(ANA, "hi", at(MON))) == (INTRO,)


def test_row_43_first_question_gets_intro_then_answer(chat: Conversation) -> None:
    assert run(chat.reply(ANA, "What's for dinner?", at(MON, 16))) == (INTRO, MON_DINNER)
    assert run(chat.reply(ANA, "What's for dinner?", at(MON, 16, 5))) == (MON_DINNER,)


def test_intro_is_the_spec_text_word_for_word() -> None:
    assert INTRO == (
        "Hey, I'm Aggrey. I text you about the caf. I'll tell you what's being served and if"
        " it's open, so you don't walk over just to find out it's closed or the food you"
        " wanted isn't there.\n\nhow may I help you?"
    )


def test_hi_after_the_intro_gets_help(chat: Conversation) -> None:
    known(chat, ANA)
    (reply,) = run(chat.reply(ANA, "hi", at(MON)))
    assert reply.startswith("I'm Aggrey.")


def test_first_help_gets_the_intro_then_help_gets_help(chat: Conversation) -> None:
    assert run(chat.reply(ANA, "help", at(MON))) == (INTRO,)
    (reply,) = run(chat.reply(ANA, "Help", at(MON)))
    assert reply.startswith("I'm Aggrey.")


def test_row_29_carrier_keyword_gets_nothing_not_even_the_intro(chat: Conversation) -> None:
    assert run(chat.reply(ANA, "STOP", at(MON))) == ()
    # STOP didn't count as a first message: the next one still gets the intro.
    assert run(chat.reply(ANA, "hi", at(MON))) == (INTRO,)


def test_carrier_keyword_leaves_the_pending_question(chat: Conversation) -> None:
    known(chat, ANA)
    run(chat.reply(ANA, "What's on the menu tomorrow?", at(SUN)))
    assert run(chat.reply(ANA, "start", at(SUN, 10, 1))) == ()
    (reply,) = run(chat.reply(ANA, "dinner", at(SUN, 10, 2)))
    assert reply == f"At dinner tomorrow, they have {DINNER_ITEMS}"


def test_row_39_which_meal_then_follow_up(chat: Conversation) -> None:
    known(chat, ANA)
    asked = run(chat.reply(ANA, "What's on the menu tomorrow?", at(SUN)))
    assert asked == ("Tomorrow: breakfast, lunch, or dinner?",)
    (reply,) = run(chat.reply(ANA, "dinner", at(SUN, 10, 4)))
    assert reply.startswith("At dinner tomorrow, they have Herb-Roasted Chicken")


def test_row_44_expired_question_reads_as_new(chat: Conversation) -> None:
    known(chat, ANA)
    run(chat.reply(ANA, "What's on the menu tomorrow?", at(SUN, 12)))
    (reply,) = run(chat.reply(ANA, "dinner", at(SUN, 12, 11)))
    # Sunday's dinner, not Monday's: no day named, so it is about today.
    assert reply.startswith("At dinner, they have ")


def test_follow_up_is_used_once(chat: Conversation) -> None:
    known(chat, ANA)
    run(chat.reply(ANA, "What's on the menu tomorrow?", at(SUN)))
    run(chat.reply(ANA, "dinner", at(SUN, 10, 1)))
    (reply,) = run(chat.reply(ANA, "dinner", at(SUN, 10, 2)))
    assert reply.startswith("At dinner, they have ")


def test_two_meals_today_saves_nothing() -> None:
    contexts = InMemoryContextStore()
    chat = known(Conversation(full_repository(), NY, contexts=contexts), ANA)
    assert run(chat.reply(ANA, "lunch or dinner?", at(MON))) == ("Lunch or dinner?",)
    assert len(contexts) == 0


def test_senders_have_their_own_questions(chat: Conversation) -> None:
    known(chat, ANA, BEN)
    run(chat.reply(ANA, "What's on the menu tomorrow?", at(SUN)))
    (reply,) = run(chat.reply(BEN, "dinner", at(SUN, 10, 1)))
    assert reply.startswith("At dinner, they have ")


def test_row_26_database_unavailable() -> None:
    chat = known(Conversation(BrokenRepository(), NY), ANA)
    assert run(chat.reply(ANA, "What's for dinner?", at(MON))) == (DATA_UNAVAILABLE,)
    assert DATA_UNAVAILABLE == "I can't get dining info right now. Try again in a few minutes."


def test_database_unavailable_on_a_first_message_still_gets_the_intro() -> None:
    chat = Conversation(BrokenRepository(), NY)
    assert run(chat.reply(ANA, "What's for dinner?", at(MON))) == (INTRO, DATA_UNAVAILABLE)


def test_unclear_needs_no_database() -> None:
    chat = known(Conversation(BrokenRepository(), NY), ANA)
    (reply,) = run(chat.reply(ANA, "asdfgh", at(MON)))
    assert reply.startswith("Sorry, I didn't get that.")


def test_pending_question_saved_for_the_asked_day() -> None:
    contexts = InMemoryContextStore()
    chat = known(Conversation(full_repository(), NY, contexts=contexts), ANA)
    run(chat.reply(ANA, "What's on the menu Saturday?", at(MON)))
    assert contexts.take(ANA, at(MON, 10, 1)) == PendingMeal(date(2026, 10, 31))


# The sender log.


def test_sender_log_first_time_once() -> None:
    log = InMemorySenderLog()
    assert log.first_time(ANA)
    assert not log.first_time(ANA)
    assert log.first_time(BEN)


def test_sender_log_forgets_the_least_recently_seen() -> None:
    log = InMemorySenderLog(max_senders=2)
    log.first_time(ANA)
    log.first_time(BEN)
    log.first_time(ANA)  # ANA seen again, so BEN is now the oldest
    log.first_time("+15555550103")
    assert len(log) == 2
    assert not log.first_time(ANA)
    assert log.first_time(BEN)


def test_sender_log_default_and_repr() -> None:
    assert MAX_KNOWN_SENDERS == 10_000
    log = InMemorySenderLog()
    log.first_time(ANA)
    assert "5555550101" not in repr(log)
    with pytest.raises(ValueError, match="at least 1"):
        InMemorySenderLog(max_senders=0)


def test_reply_texts_are_never_empty(chat: Conversation) -> None:
    known(chat, ANA)
    now = at(MON, 7)
    for minutes in range(0, 15 * 60, 30):
        texts = run(chat.reply(ANA, "Is the caf open?", now + timedelta(minutes=minutes)))
        assert texts and all(texts)
