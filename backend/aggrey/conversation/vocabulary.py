"""The words Aggrey understands (Intent and Logic Spec sections 3, 4, and 8).

Every list here is copied from the spec. Code must not add words the spec does not
list; to change one, change the spec first, then the phrase corpus, then this file.
All entries are in normalized form (spec section 2), split into words.
"""

from aggrey.domain.models import MealType

type Phrase = tuple[str, ...]


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


def _phrases(*texts: str) -> frozenset[Phrase]:
    return frozenset(tuple(text.split()) for text in texts)


# Spec 3.1. "lite lunch" and "light lunch" are longer than "lunch", so the
# longest-first match never reads them as lunch.
MEAL_WORDS: dict[Phrase, MealType] = {
    ("breakfast",): MealType.BREAKFAST,
    ("bfast",): MealType.BREAKFAST,
    ("lunch",): MealType.LUNCH,
    ("lite", "lunch"): MealType.LITE_LUNCH,
    ("light", "lunch"): MealType.LITE_LUNCH,
    ("dinner",): MealType.DINNER,
    ("supper",): MealType.DINNER,
    ("brunch",): MealType.BRUNCH,
}

# Spec 3.3: aliases, then each station's full name normalized. The single word
# "breakfast" is always the meal, so the Breakfast station needs "breakfast station".
STATION_WORDS: dict[Phrase, str] = {
    **{
        phrase: "Main hot-food"
        for phrase in _phrases("main", "main hot food", "hot food", "main line")
    },
    **{phrase: "Special" for phrase in _phrases("special", "specials", "todays special")},
    **{
        phrase: "Grill / sandwich"
        for phrase in _phrases(
            "grill", "grill sandwich", "sandwich", "sandwiches", "burger", "burgers"
        )
    },
    ("pasta",): "Pasta",
    **{phrase: "Pizza" for phrase in _phrases("pizza", "pizzas")},
    ("breakfast", "station"): "Breakfast",
    ("turntable",): "Dinner / turntable",
    ("dinner", "turntable"): "Dinner / turntable",
}

# Spec 3.4. Meal words, date words, and "<alias> station" are removed as well; see
# the interpreter.
FILLER_WORDS = _words(
    "the a an any some they there them is are do does have has got get serving served"
    " anything something food stuff you yall guys today tonight tomorrow caf cafe"
    " cafeteria dining hall at for on in of to please pls yo hey still now"
)

# Spec 3.5: the whole message, after normalization.
CARRIER_KEYWORDS = _phrases(
    "stop", "unsubscribe", "cancel", "opt out", "revoke", "end", "quit", "start"
)
HELP_PHRASES = _phrases(
    "help", "what can you do", "how does this work", "commands", "hi", "hello", "hey", "yo"
)

# Section 4 trigger phrases.
OPEN_NOW_TRIGGERS = _phrases(
    "open", "closed", "close", "closing", "still going", "serving now", "being served"
)
# With a meal word, these make an open_now trigger an hours question (section 5, rule 6).
WHEN_WORDS = _phrases("what time", "when")
# With an open_now trigger, the reply drops its "yes" (owner, 2026-11-29).
HOW_LONG_WORDS = _phrases("how long")
HOURS_TRIGGERS = _phrases(
    "what time",
    "when",
    "hours",
    "until",
    "start",
    "starts",
    "end",
    "ends",
    "how late",
    "how long",
)
FOOD_TRIGGERS = _phrases(
    "do they have",
    "is there",
    "are there",
    "they got",
    "any",
    "do yall have",
    "are they serving",
)
# "is <x> on the menu": the message starts with "is" and has "on the menu".
FOOD_MENU_PATTERN: tuple[str, Phrase] = ("is", ("on", "the", "menu"))
MENU_TRIGGERS = _phrases(
    "whats for",
    "what is for",
    "menu",
    "whats at",
    "what are they serving",
    "whats being served",
    "whats good",
)

# Spec 7.1: a weekday lunch "everything" question shows every station.
EVERYTHING_WORDS = _phrases("everything", "all", "full menu")

# Spec section 8: a follow-up is a meal word, optionally with these.
FOLLOW_UP_EXTRAS = frozenset({"the", "please", "pls"})

# Trigger words that are not filler but are not food either.
NOT_FOOD_WORDS = frozenset({"menu", "station"})
