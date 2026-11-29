"""Read the two documents the phrase corpus must agree with.

- The spec's section 12 table (`docs/Aggrey_Intent_Logic_Spec.md`), which the corpus copies.
- The station names in the dining data (`db/seed.sql`), the only valid station values.
"""

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SPEC_PATH = REPO_ROOT / "docs" / "Aggrey_Intent_Logic_Spec.md"
SEED_PATH = REPO_ROOT / "db" / "seed.sql"

# A menus row: (menu_scope, day_of_week, meal_type, station, food_item, display_order).
_MENU_ROW = re.compile(r"\('(?:weekly|holiday_sample)', (?:\d+|NULL), '[a-z_]+', '([^']+)', ")
# "I don't know *(after a lunch menu)*": the italic part describes the situation.
_SITUATION = re.compile(r"\s*\*\([^)]*\)\*\s*$")


@dataclass(frozen=True, slots=True)
class SpecRow:
    """One row of the spec section 12 table, cells as written."""

    id: int
    message: str
    intent: str
    meal: str
    date: str
    station: str
    keyword: str


@cache
def seed_stations() -> frozenset[str]:
    stations = frozenset(_MENU_ROW.findall(SEED_PATH.read_text(encoding="utf-8")))
    if not stations:
        raise ValueError(f"no menu rows found in {SEED_PATH}")
    return stations


def spec_corpus_rows() -> list[SpecRow]:
    text = SPEC_PATH.read_text(encoding="utf-8")
    start = text.index("\n## 12. Phrase corpus")
    end = text.index("\n## 13.", start)
    rows = []
    for line in text[start:end].splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells[0].isdigit():
            continue  # heading, prose, header row, or separator
        number, message, intent, meal, day, station, keyword = cells[:7]
        rows.append(
            SpecRow(int(number), _SITUATION.sub("", message), intent, meal, day, station, keyword)
        )
    return rows
