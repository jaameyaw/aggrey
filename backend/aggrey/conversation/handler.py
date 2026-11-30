"""One incoming message in, the texts to send back out (spec section 1, 7.6, 7.8, 8).

The Sendblue adapter (M7) calls `Conversation.reply` and sends what it returns. Nothing
here logs message text or phone numbers (architecture section 8).
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from aggrey.adapters.repository import DiningRepository, RepositoryError
from aggrey.conversation.answer import AskMealAnswer, decide
from aggrey.conversation.context import ContextStore, InMemoryContextStore
from aggrey.conversation.formatter import DATA_UNAVAILABLE, INTRO, Reply, format_reply
from aggrey.conversation.interpreter import Intent, PendingMeal, interpret
from aggrey.conversation.senders import InMemorySenderLog, SenderLog
from aggrey.domain.dates import to_local
from aggrey.domain.schedule import ScheduleDataError


class Conversation:
    def __init__(
        self,
        repository: DiningRepository,
        tz: ZoneInfo,
        *,
        contexts: ContextStore | None = None,
        senders: SenderLog | None = None,
    ) -> None:
        self._repository = repository
        self._tz = tz
        self._contexts = contexts if contexts is not None else InMemoryContextStore()
        self._senders = senders if senders is not None else InMemorySenderLog()

    async def reply(self, sender: str, text: str, now: datetime) -> Reply:
        # 7.8: carrier keywords get nothing, no intro, and leave the context alone.
        if interpret(text, now, self._tz).intent is Intent.CARRIER_KEYWORD:
            return ()
        new = self._senders.first_time(sender)
        reading = interpret(text, now, self._tz, self._contexts.take(sender, now))
        # 7.6: a first greeting or help gets only the intro.
        if new and reading.intent is Intent.HELP:
            return (INTRO,)
        try:
            answer = await decide(reading, now, self._tz, self._repository)
        except (RepositoryError, ScheduleDataError):
            texts: Reply = (DATA_UNAVAILABLE,)
        else:
            if isinstance(answer, AskMealAnswer) and answer.save_context:
                self._contexts.save(sender, PendingMeal(answer.day.schedule.day), now)
            texts = format_reply(answer, to_local(now, self._tz).date())
        return (INTRO, *texts) if new else texts
