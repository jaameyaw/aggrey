# Aggrey Intent and Logic Specification

**Status:** Approved October 24, 2026 by Johnson Addo Ameyaw, project owner (roadmap N-40). Items still marked **Open (N-xx)** are not covered by this approval; see section 11.
**Drafted:** October 24, 2026
**Approved:** October 24, 2026 (N-40). Review fixes applied before approval are listed in section 14.
**Dataset:** `mvp_v1_3`
**Sources:** `Aggrey_MVP_PRD.md`, `Aggrey_MVP_Database_Schema.md`, `Aggrey_Technical_Architecture.md`, `roadmap.md` Section 1 answers, and the dining data.

Aggrey is rule-based. This document is the complete list of what Aggrey understands and how it answers. If a behavior is not written here, Aggrey does not support it. Code, tests, and the phrase corpus must match this document. To change behavior, change this document first, then the corpus, then the code.

### How to read the status tags

Every rule carries one of these tags:

- **Decided** — confirmed by the PRD, the schema doc, or an answered roadmap item. The source is named.
- **Decided (N-40)** — proposed in the draft and approved at sign-off on 2026-10-24.
- **Open (N-xx)** — waiting on a roadmap question. Code must not assume an answer. Where a suggested behavior is shown, it is a suggestion only.

Example times in this document come from dataset `mvp_v1_3`. Code always reads times, menus, stations, and holidays from the database and never hard-codes them.

---

## Contents

1. [Processing order](#1-processing-order)
2. [Text normalization](#2-text-normalization)
3. [Vocabulary](#3-vocabulary)
4. [Intents](#4-intents)
5. [Intent priority](#5-intent-priority)
6. [Shared logic](#6-shared-logic)
7. [Intent behavior](#7-intent-behavior)
8. [Conversation context](#8-conversation-context)
9. [Food matching](#9-food-matching)
10. [Reply rules](#10-reply-rules)
11. [Open items](#11-open-items)
12. [Phrase corpus](#12-phrase-corpus)
13. [Traceability to the acceptance tests](#13-traceability-to-the-acceptance-tests)
14. [Sign-off record](#14-sign-off-record)

---

## 1. Processing order

**Decided** (schema doc section 15, roadmap M4–M6). Every inbound message goes through these steps in order:

1. Normalize the text (section 2).
2. Check for a pending conversation context for this sender (section 8).
3. Detect the intent using the priority order (section 5).
4. Extract slots: meal, date, station, food keyword (section 3).
5. Resolve the date. No date means today in `America/New_York` (section 6.1).
6. Resolve the schedule: holiday or break override first, then weekend, then weekday (section 6.2).
7. Validate the meal against the schedule (section 6.3).
8. Apply time-of-day rules if the date is today (section 6.4).
9. Query the data through the M5 services.
10. Apply missing-data rules (section 6.7).
11. Format the reply (section 10).

---

## 2. Text normalization

**Decided (N-40).** Before matching, the message is normalized:

1. Lowercase.
2. Replace curly quotes and apostrophes with straight ones, then remove apostrophes ("what's" becomes "whats").
3. Replace `&` with ` and `.
4. Replace every character that is not a letter or digit with a space. Keep `/` and `-` only between digits, so dates like `11/25` and `11-25` can be recognized and rejected (section 3.2).
5. Collapse repeated spaces and trim.

Matching works on whole words after normalization, not on substrings. For example, "caf" must not match inside "cafeteria" by accident; both are listed as separate words where needed.

---

## 3. Vocabulary

### 3.1 Meal words

**Decided (N-40).** These words identify a meal. Anything not listed is not a meal word.

| Meal (`meal_type`) | Words and phrases |
| --- | --- |
| `breakfast` | breakfast, bfast |
| `lunch` | lunch |
| `lite_lunch` | lite lunch, light lunch |
| `dinner` | dinner, supper |
| `brunch` | brunch |

Rules:

- "lite lunch" and "light lunch" are matched before "lunch," so "What's for lite lunch?" is never read as lunch.
- "tonight" with no meal word means dinner (section 3.2).
- If a message names two or more different meals ("lunch or dinner?"), Aggrey asks which one. **Decided (N-40).**

### 3.2 Date phrases

| Phrase | Meaning | Status |
| --- | --- | --- |
| *(no date phrase)* | Today in `America/New_York` | **Decided** (N-12) |
| today | Today | **Decided** (N-13) |
| tonight | Today. If no meal is named, the meal is dinner. | Phrase **Decided** (N-13); "dinner" default **Decided (N-40)** |
| tomorrow, tmrw, tmr, tomorow | Today plus one day | Phrase **Decided** (N-13); spelling variants **Decided (N-40)** |
| Weekday names: monday, mon, tuesday, tue, tues, wednesday, wed, weds, thursday, thu, thur, thurs, friday, fri, saturday, sat, sunday, sun. No plural forms ("mondays"). | The next upcoming day with that name: today if today has that name, otherwise the next one. Never a past date. | **Decided** (N-13); abbreviations **Decided (N-40)**; full word list **Decided** (owner, 2026-10-27) |
| Explicit dates (11/25, nov 25, november 25th) | Not supported in the first version | **Decided** (N-13) |

**Recognized but unsupported.** If the message contains any of the following, Aggrey asks the student to rephrase and lists the supported date words. It never answers for a different date. **Decided (N-40).**

- yesterday, last night
- month names and abbreviations. "may" counts only when a number is right before or after it ("may 3," "3 may"), so "May I see the menu?" is not a date. Other month names and abbreviations count on their own.
- numeric dates (`11/25`, `11-25`)
- "next week," "this week," "this weekend," "weekend"

This matters because "What's for lunch on 11/25?" must not be answered with today's lunch.

**Two different dates.** If the supported date phrases in one message point to different days ("lunch today or tomorrow?"), Aggrey treats the date as unrecognized and asks the student to name one day, exactly like an unsupported phrase. Phrases that land on the same day ("today tonight", or "tuesday tomorrow" sent on a Monday) are not a conflict. **Decided** (owner, 2026-10-27).

### 3.3 Station aliases

**Decided** (PRD, roadmap M5): station names come from the menu data for the requested day and meal, never from a hard-coded list.

**Decided (N-40)** aliases. Each alias points to a station name in the data. An alias only works if that station exists in the menu for the requested day and meal.

| Station in data | Aliases (normalized) |
| --- | --- |
| Main hot-food | main, main hot food, hot food, main line |
| Special | special, specials, todays special |
| Grill / sandwich | grill, grill sandwich, sandwich, sandwiches, burger, burgers |
| Pasta | pasta |
| Pizza | pizza, pizzas |
| Breakfast | breakfast station *(the single word "breakfast" is always the meal)* |
| Dinner / turntable | turntable |

The full station name, normalized ("grill sandwich," "main hot food"), always works as well.

### 3.4 Filler words

**Decided (N-40).** These words are ignored when extracting a food keyword (section 9.1): the, a, an, any, some, they, there, them, is, are, do, does, have, has, got, get, serving, served, anything, something, food, stuff, you, yall, guys, today, tonight, tomorrow, caf, cafe, cafeteria, dining, hall, at, for, on, in, of, to, please, pls, yo, hey, still, now, meal names, and station aliases from section 3.3 when they are used with "station."

### 3.5 Control keywords

| Keyword (whole message, after normalization) | Meaning | Status |
| --- | --- | --- |
| stop, unsubscribe, cancel, opt out, revoke, end, quit | Carrier keyword (opt out) | **Decided (N-11):** Sendblue handles it; Aggrey sends nothing (7.8) |
| start | Carrier keyword (opt back in) | **Decided (N-11, 2026-11-29):** Sendblue handles it; Aggrey sends nothing (7.8) |
| help | Help | **Decided (N-11, changed 2026-11-29):** Sendblue's docs don't list HELP, so Aggrey answers it (7.6) |
| what can you do, how does this work, commands | Help | **Decided (N-40)** |
| hi, hello, hey, yo | Greeting | **Decided (N-40):** treated as help |

---

## 4. Intents

**Decided (N-40)** final list (resolves roadmap Section 2, item 9). PRD FR-2 names four dining intents. This spec keeps those four and splits "hours lookup" into two cases. It also adds three conversation intents that are not dining questions.

| Intent | What it means | PRD FR-2 category |
| --- | --- | --- |
| `menu` | What food is served for a meal, or at a station | menu lookup |
| `hours` | When a meal starts or ends, or the day's serving times | hours lookup |
| `open_now` | Is anything being served right now | hours lookup |
| `food_lookup` | Is a specific food on the menu | food-item lookup |
| `follow_up` | A short reply to a question Aggrey just asked (which meal, N-41) | conversation control |
| `help` | What Aggrey can do, or a greeting | unsupported/unclear (FR-10) |
| `carrier_keyword` | STOP, START, and the other section 3.5 carrier keywords, handled by Sendblue | not in PRD; N-11 |
| `unclear` | Anything else | unsupported/unclear (FR-10) |

If you approve this list, the PRD's FR-2 should note that `open_now` is part of hours lookup, and that `follow_up`, `help`, and `carrier_keyword` are conversation controls.

### Trigger phrases

**Decided (N-40).** Checked on the normalized text.

| Intent | Triggers |
| --- | --- |
| `open_now` | "open," "closed," "close," "closing," "still going," "serving now," "being served" — with no "what time" or "when" next to a meal word |
| `hours` | "what time," "when," "hours," "until," "start," "starts," "end," "ends," "how late," "how long" |
| `food_lookup` | "do they have," "is there," "are there," "they got," "any," "do yall have," "is \<x\> on the menu," "are they serving \<x\>" — followed by a food keyword |
| `menu` | "whats for," "what is for," "menu," "whats at," "what are they serving," "whats being served," "whats good," a meal word on its own ("lunch?"), a station alias with "station" or "at the" |

---

## 5. Intent priority

**Decided (N-40).** A message can match more than one intent. Aggrey checks these rules in order and uses the first that applies.

| Order | Rule | Example | Result |
| --- | --- | --- | --- |
| 1 | Empty message, or only emoji or punctuation | "??" | `unclear` |
| 2 | Whole message is a carrier keyword (section 3.5) | "STOP", "opt out" | `carrier_keyword` |
| 3 | Whole message is a help phrase or greeting | "help", "what can you do", "hi" | `help` |
| 4 | A context is pending and the message is a short answer to it (section 8) | "dinner" after the which-meal question | `follow_up` |
| 5 | Unsupported date phrase present (section 3.2) | "What's for lunch 11/25?" | Intent is still detected by rules 6–9, but the reply asks the student to rephrase the date |
| 6 | `open_now` trigger, and no "what time" or "when" next to a meal word | "Is the caf open?", "Is lunch still going?" | `open_now` |
| 7 | `hours` trigger | "What time is brunch?", "When does lunch end?" | `hours` |
| 8 | `food_lookup` trigger with a food keyword left after removing filler words | "Do they have wings today?" | `food_lookup` |
| 9 | `menu` trigger, a meal word, or a station alias | "What's for dinner?", "What's at the grill?" | `menu` |
| 10 | Nothing matched | "asdfgh" | `unclear` |

Notes:

- Rule 6 before rule 7: "Is the caf open?" is `open_now`; "When does the caf close?" also goes to `open_now` because no meal word is named, and gets the "when" reply in 7.3. "When does lunch end?" goes to `hours`.
- Rule 8 before rule 9: "Is there pizza at lunch?" is a food lookup, not a station menu. The answer lists items whose names contain "pizza." This is not always the full Pizza station: on Thursday it does not include Buffalo Chicken Calzone. If a keyword is exactly a station alias (3.3) and matches no item, Aggrey answers with that station's menu instead of "not on the menu" (7.4 step 7).
- A food lookup trigger with nothing left after removing filler words ("Do they have anything?") falls through to `menu` if a meal word is present, otherwise `unclear`.

---

## 6. Shared logic

### 6.1 Date

- **Decided** (N-12): no date phrase means today in `America/New_York`, read from `metadata.timezone`. "Today" and "tomorrow" are computed from local time, never from the server's UTC date. Example: Monday 10:00 PM in New York is Tuesday 2:00 AM UTC; "tomorrow" means Tuesday.
- **Decided** (roadmap 3.3): the current time is passed in, never read from the system clock inside the rules, so tests can fix any date and time.

### 6.2 Schedule

**Decided** (schema doc section 8, PRD FR-5):

1. If the date falls inside a `holidays` row (start and end dates inclusive), use that row's `schedule_type` (`holiday` or `break`). If more than one row matches, stop with a data error. Do not pick one.
2. Otherwise Saturday or Sunday is `weekend`.
3. Otherwise `weekday`.

Keep the override's `name`, `verification_status`, and `notes` for the reply.

### 6.3 Meals served per schedule

**Decided** (schema doc section 9):

| Schedule | Meals |
| --- | --- |
| `weekday` | breakfast, lunch, lite_lunch, dinner |
| `weekend`, `holiday`, `break` | brunch, dinner |

**Asked for a meal that is not served that day:**

| Asked for | Schedule | Reply meaning | Status |
| --- | --- | --- | --- |
| lunch | weekend, holiday, break | Lunch isn't served today; brunch and dinner are. Then the brunch menu. | **Decided** (PRD 3; acceptance rows 7, 10) |
| breakfast | weekend, holiday, break | Breakfast isn't served today; brunch and dinner are the meals. No menu. | **Decided** (PRD 3; acceptance rows 8, 14) |
| lite lunch | weekend, holiday, break | Lite Lunch isn't served today; brunch and dinner are the meals. No menu. | **Decided (N-40)** |
| brunch | weekday | Brunch is only on weekends, holidays, and breaks; today's meals are breakfast, lunch, Lite Lunch, and dinner. No menu. | **Decided (N-40)** |

When the substitute meal (brunch, for a weekend lunch question) is already over, the finished-meal rule in 6.4 applies to the substitute. **Decided (N-40).** Example: Saturday 3:00 PM, "What's for lunch?" gives: Lunch isn't served on weekends. Brunch is over for today. Dinner is served 5:00 to 8:00 PM.

### 6.4 Time of day (only when the date is today)

**Decided (N-40)** window boundaries: a meal is being served from its start time up to, but not including, its end time. At exactly 2:00 PM on a weekday, lunch is over and Lite Lunch is being served.

For any meal on today's schedule, the meal is in one of three states:

| State | Test |
| --- | --- |
| Not started | now is before the start time |
| Being served | now is at or after the start time, and before the end time |
| Over | now is at or after the end time |

**The next meal** is the meal being served right now if there is one, otherwise the first meal that starts later today. "Today" uses today's schedule only.

**Finished meal rule — Decided** (N-14, answered 2026-10-24). When the asked-about meal is over today:

| Situation | Reply meaning |
| --- | --- |
| Another meal is being served or starts later today | "\<Meal\> is over. \<Next meal\> is served \<start\> to \<end\>." Time only; no menu for either meal. |
| The next meal is Lite Lunch | Same, plus: Lite Lunch comes after the main lunch, so most lunch food is usually finished. |
| No more meals today | "\<Meal\> is over for today." Nothing about tomorrow. |

Examples on a weekday (Monday 2026-10-26):

| Time | Message | Reply meaning |
| --- | --- | --- |
| 2:30 PM | What's for lunch? | Lunch is over. Lite Lunch is being served until 3:00 PM; most lunch food is usually finished by then. |
| 3:30 PM | What's for lunch? | Lunch is over. Dinner is served 5:00 to 8:00 PM. |
| 8:30 PM | What's for dinner? | Dinner is over for today. |

The finished-meal rule only applies when the date is today. "What's for lunch tomorrow?" always shows tomorrow's lunch.

**Lite Lunch note — Decided** (owner, 2026-10-24): whenever a reply mentions Lite Lunch as being served or coming next, it adds that Lite Lunch comes after the main lunch, so most lunch food is usually finished. This is fixed reply copy, not menu data.

### 6.5 Provisional data

- **Decided** (PRD 3): provisional hours and menus must never be presented as confirmed.
- **Decided (owner, 2026-11-29), replaces the sample-menu label (PRD 3, N-16) for now:** replies from the holiday brunch and dinner menus (`menu_scope = 'holiday_sample'`) carry no "sample menu" label. They still start with the override reason ("It's the Thanksgiving Holiday schedule.", `Aggrey_Reply_Templates.md` A4 and M4), so students know the day is different. To revisit when the real holiday menu arrives (N-26).
- **Decided (N-43, 2026-10-30):** for the pilot and testing, every override's hours are treated as confirmed, whatever its `verification_status`, including `pending_confirmation` (the Virtual Classes, Reading Day & Exams period, 2026-11-30 to 2026-12-12). Replies give those hours without a "not yet confirmed" label. This will be revisited when the real hours arrive (N-25). The sample-menu label above is not affected.

### 6.6 Holiday and break menus

- **Brunch — Decided** (PRD FR-6, roadmap Section 2 item 7): query `menu_scope = 'holiday_sample'` only. Never query or copy Saturday (`day_of_week = 6`) rows. The metadata key `holiday_brunch_source = saturday_sample` records where the sample came from and is never used to choose rows.
- **Dinner — Decided** (N-16, answered 2026-10-24): the holiday and break dinner is a copy of Saturday dinner, stored as `holiday_sample` dinner rows (dataset `mvp_v1_3`). Query `menu_scope = 'holiday_sample'` and `meal_type = 'dinner'` only, exactly like brunch. Never query Saturday's `weekly` rows at runtime, and never use the calendar weekday's dinner. The metadata key `holiday_dinner_source = saturday_sample` records where the sample came from and is never used to choose rows. The reply carries no sample-menu label (6.5).

### 6.7 Missing data

**Decided** (schema doc section 13, PRD FR-9):

| Case | Reply meaning |
| --- | --- |
| Lite Lunch menu (always) | Lite Lunch is served \<start\> to \<end\>, but I don't have a Lite Lunch menu. Plus the Lite Lunch note (6.4). |
| Valid meal, zero menu rows | Menu information isn't available for that meal. Never fall back to another day. |
| Valid meal, zero hours rows | Hours aren't available for that meal. |
| Database can't be reached | I can't get dining info right now. Never a guessed answer. |
| Station named but not in that day's menu | There's no \<station\> station at \<meal\> on \<day\>. Then list the stations that are there. **Decided (N-40)** |

---

## 7. Intent behavior

### 7.1 `menu`

**Slots:** meal (optional), date (optional), station (optional).

| Case | Behavior | Status |
| --- | --- | --- |
| No meal named, date is today | The next meal (6.4): the meal being served now, otherwise the first meal that starts later today. Then reply as if that meal had been named, so weekday lunch shows every station (N-42). | **Decided (N-41)** |
| No meal named, today, the next meal is Lite Lunch | Skip Lite Lunch: say Lite Lunch is being served until its end time, with the Lite Lunch note (6.4), then show dinner's menu with its serving time. | **Decided (N-41)** |
| No meal named, today, no more meals today | A short, natural reply that the cafeteria is closed for the rest of today, "The caf's closed for the rest of today." (wording per `Aggrey_Reply_Templates.md`, N-18). No menu and nothing about tomorrow (same as the N-14 rule). | **Decided (N-41)** |
| No meal named, any other date ("tomorrow," "Friday") | Resolve the date (6.1) and its schedule (6.2), then ask which meal, listing only that day's meals that have a menu: weekday "breakfast, lunch, or dinner" (Lite Lunch is left out because it has no menu); weekend, holiday, or break "brunch or dinner". Save a pending meal question (section 8). | **Decided (N-41)** |
| "tonight" with no meal | Dinner | **Decided (N-40)** |
| Meal not served on that schedule | Section 6.3 | **Decided** as marked there |
| Date is today and meal is over | Section 6.4 finished-meal rule | **Decided** (N-14) |
| Lite Lunch | Section 6.7 | **Decided** |
| Weekday lunch, no station named | Every station, grouped by station, after the station intro line (below). No station question. | **Decided (N-42)**, replaces the PRD FR-12 station question |
| Weekday lunch, station named | That station's items only. No station question. | **Decided** (PRD FR-12) |
| Weekday lunch, "everything," "all," "full menu" | Same as no station named: every station, grouped by station, after the station intro line | **Decided** (PRD FR-12, N-19, N-42) |
| Brunch (weekend) | All brunch items grouped by station, after the station intro line. No station question. | **Decided (N-42)** |
| Brunch (holiday or break) | `holiday_sample` items grouped by station, after the override reason; no sample label (6.5) | **Decided** (6.6) |
| Dinner (holiday or break) | `holiday_sample` dinner items, after the override reason; no sample label (6.5) | **Decided** (6.6, N-16) |
| Breakfast, dinner (weekday or weekend) | All items for that day and meal | **Decided** (PRD FR-6) |
| Station named for a non-lunch meal ("What's at the grill for brunch?") | That station's items for that meal | **Decided (N-40)** |
| Station named, no meal named ("What's the special today?", "What's at the turntable?") | Use the meal on that day's schedule whose menu has the station (weekday: Pizza is lunch, Dinner / turntable is dinner; weekend: Pizza is brunch). In the current data each station appears in only one meal per day. If data ever puts a station in more than one meal that day, use the next meal (6.4), or the last one if all are over, then apply the finished-meal rule. If none does, use the 6.7 station rule for the day's main meal (lunch on weekdays, brunch otherwise). This rule comes before the N-41 no-meal rules. | **Decided (N-40)** |

**Station intro line — Decided (N-42, 2026-10-30):** a weekday lunch or brunch reply that lists every station opens with one line built from the data that says how many stations there are, for example "Lunch has 5 stations today:". Many students don't know the cafeteria has stations, so the reply shows them instead of asking. Station names and the count come from that day's menu rows, never a fixed list. Long replies are split only between stations (N-19).

**Decided (N-18, 2026-11-24), replaces the N-40 rule:** menu and food-lookup replies do not include serving times, for example "At dinner, they have ...". A time is given only when it matters to the question: hours and open-now replies (7.2, 7.3), a finished meal pointing to the next one (6.4), Lite Lunch, which has no menu (6.7), and the no-meal reply that skips Lite Lunch to dinner (N-41, above).

### 7.2 `hours`

**Slots:** meal (optional), date (optional).

| Case | Reply meaning | Status |
| --- | --- | --- |
| Meal named and served that day | "\<Meal\> \<day\>: \<start\> to \<end\>." No provisional label on hours (6.5, N-43). | **Decided** (PRD FR-7) |
| Meal named, today, already over | Same, plus "(over for today)" | **Decided (N-40)** |
| Lite Lunch on a weekday | Its hours, plus the Lite Lunch note (6.4) | **Decided** (PRD, acceptance row 15; note from owner) |
| Meal named but not served that day | Not served that day, then the day's meals with their times | **Decided (N-40)** |
| No meal named ("What are the hours tomorrow?") | Every meal on that day's schedule with its times, in start-time order | **Decided (N-40)** |
| Zero hours rows | Hours aren't available | **Decided** (6.7) |
| No meal named, some meals have no hours rows | The meals that have hours, then "I don't have \<meal\> hours." after the list. With no hours at all, only "I don't have \<day\>'s hours." (after the override reason, if any). A meal named but not served that day lists the day's meals by name instead of times. | **Decided** (owner, 2026-11-29; 6.7) |

### 7.3 `open_now`

**Slots:** meal (optional), date (optional).

If the message names a date other than today ("Is the caf open tomorrow?"), Aggrey answers as `hours` with no meal: every meal that day with its times. **Decided (N-40).**

For today, using section 6.4:

| Situation | Reply meaning | Status |
| --- | --- | --- |
| A meal is being served | "Yes, \<meal\> is being served until \<end\>." | **Decided** (N-15) |
| Lite Lunch is being served | Same, plus the Lite Lunch note | **Decided** (owner note) |
| Between meals | "No, the caf is closed right now. \<Next meal\> starts at \<start\>." | **Decided** (N-15) |
| Before the first meal | "No, the caf is closed right now. \<First meal\> starts at \<start\>." | **Decided** (N-15) |
| After the last meal | "No, the caf is closed." Nothing about tomorrow. | **Decided** (N-15 example of 9 PM; matches N-14) |
| Meal named ("Is lunch still open?") | Answer for that meal only: being served until \<end\>, not started yet, or over (then the 6.4 rule) | **Decided (N-40)** |
| "How long" with a meal and an `open_now` trigger ("How long is lunch open?") | Same as a meal named, without "yes": "\<Meal\> is being served until \<end\>." With no meal, as "when" with no meal (next row). | **Decided** (owner, 2026-11-29) |
| "When" or "what time" with no meal ("When does the caf close?", "What time does the caf open?") | Answer with times, not "yes" or "no": while a meal is being served, "\<Meal\> is served until \<end\>." Otherwise, "Nothing is being served right now. \<Next meal\> is served \<start\> to \<end\>." After the last meal, "The caf is closed for today." | **Decided (N-40)** |

The `hours` table stores serving windows, not building hours (schema doc section 20). Aggrey treats "the caf is open" as "a meal is being served": yes while a serving window is running, "closed" outside every window. It never claims the caf is open outside the stored windows. **Decided** (N-15, answered 2026-10-24).

### 7.4 `food_lookup`

**Slots:** food keyword (required), meal (optional), date (optional).

| Step | Rule | Status |
| --- | --- | --- |
| 1. Keyword | Remove trigger phrases, date words, meal words, and filler words (3.4). What is left is the keyword. If nothing is left, see section 5 notes. | **Decided (N-40)** |
| 2. Scope | Search only meals served on that day's schedule. If a meal is named, search only that meal. Weekday and weekend use `weekly` rows for that weekday. Holiday and break brunch and dinner use `holiday_sample` (6.6). Lite Lunch has no data and is never searched. | **Decided** (schema doc section 12, PRD FR-8) |
| 3. Named meal not served | Say that meal isn't served that day, then search the meals that are | **Decided (N-40)** |
| 4. Match | Section 9 | **Decided** that rules live here (N-17); rules themselves **Decided (N-40)** |
| 5. Found | List every match as meal, station, and item, grouped by meal then station | **Decided** (PRD FR-8) |
| 6. Found, but that meal is over today | Report the match and say the meal is over for today, for example "Onion Rings were at lunch (Grill / sandwich), but lunch is over for today." Only applies when the date is today. | **Decided (N-44)** |
| 7. Not found | If the keyword is exactly a station alias (3.3) and that station is on a searched meal's menu, give that station's menu. Example: no item name contains "sandwich," so "Do they have sandwiches?" gives the Grill / sandwich menu. Otherwise: "No \<keyword\> on the menu I have[ for \<day\>]." (wording per `Aggrey_Reply_Templates.md`, N-18). Never "not served" and never "they don't have it." | Wording **Decided** (schema doc section 13); station fallback **Decided (N-40)** |

Example (Monday): "Do they have onion rings?" gives Onion Rings at lunch, Grill / sandwich. "Do they have wings today?" gives: No wings on the menu I have.

### 7.5 `follow_up`

Used only when a context is pending (section 8).

**No station question — Decided (N-42, 2026-10-30).** Weekday lunch no longer asks which station (7.1), so there is no pending station question. Its follow-ups ("I don't know," "everything," and similar) are withdrawn. Station descriptions beyond the data (such as "Main hot-food is a plate with sides") would still be new content that you would need to supply.

**Pending meal question** (after a "which meal" prompt, N-41): a meal word replies with that meal's menu for the saved date, as if the meal had been named (weekday lunch shows every station). Anything else clears the context and is read as a new message. **Decided (N-41).**

**A station alias with no pending context** ("Pizza" on its own): read as `menu` for that station today, choosing the meal by the 7.1 "station named, no meal named" rule. **Decided (N-40).**

### 7.6 `help` and greetings

**Decided (N-40).** Reply with one line about what Aggrey does and 2–3 example questions taken from the phrase corpus, for example "What's for dinner?", "Is the caf open?", "Do they have pizza today?". Exact wording in `Aggrey_Reply_Templates.md` (C2, N-18). The examples must name food that is in the data.

**First message from a new number — Decided (N-22, 2026-11-14).** The first time a number texts Aggrey, Aggrey sends this intro as its own text, word for word:

> Hey, I'm Aggrey. I text you about the caf. I'll tell you what's being served and if it's open, so you don't walk over just to find out it's closed or the food you wanted isn't there.
>
> how may I help you?

- If the first message is a greeting or `help` (for example "hi"), the intro is the whole reply. The usual help reply is not sent as well.
- Otherwise the message is read as usual, and its normal reply (menu, hours, food lookup, `unclear`, and so on) follows as a second text, right after the intro. Example: "What's for dinner?" gets the intro, then tonight's dinner menu.
- After that, the number is no longer new, and Aggrey just answers.
- "New" means Aggrey has no record of the number. Like the context in section 8, that record is kept in memory for a single server instance, so after a restart a returning student may see the intro once more. The record holds at most 10,000 numbers; when it is full, the least recently seen number is forgotten, and that student sees the intro once more too. **Decided** (owner, 2026-11-29).
- STOP, START, and the other carrier keywords (7.8, N-11) are handled first and never get the intro.

### 7.7 `unclear`

**Decided** (PRD FR-10): never guess. Reply asking the student to rephrase, with 2–3 example questions.

Unsupported date phrase (section 3.2): ask the student to rephrase using a supported date word, and list those words. **Decided (N-40).**

### 7.8 `carrier_keyword`

**Decided (N-11, 2026-11-20; changed 2026-11-29).** Sendblue handles opt-out and opt-in. When the whole message is one of the carrier keywords in section 3.5 (stop, unsubscribe, cancel, opt out, revoke, end, quit, start), Aggrey sends nothing. The list matches the opt-out words in Sendblue's Security & Compliance docs, plus "start", which opts back in. The keyword does not get the first-message intro (7.6) and does not clear or set context.

"help" is not a carrier keyword. Sendblue's docs don't list it, so Aggrey answers it with the 7.6 reply, like "what can you do" and "hi". Still to confirm with Sendblue support (roadmap M7 step 1): whether Sendblue texts its own reply to STOP and START, whether it answers HELP, and whether it still forwards these messages to Aggrey.

---

## 8. Conversation context

**Decided** (roadmap M6 step 4, architecture section 7): context is kept in memory per sender, bounded in size, for a single server instance.

| Field | Meaning |
| --- | --- |
| sender | The student's phone number. Kept in memory only; never logged. |
| awaiting | `meal` (after a "which meal" prompt for a date other than today, N-41). There is no station prompt (N-42). |
| date | The resolved date the question was about |
| created_at | When the context was saved |

Rules:

- **Decided (N-20, 2026-11-15):** a context lasts 10 minutes from `created_at`. A message that arrives more than 10 minutes later ignores it and is read as a new message. Example: after "What's on the menu tomorrow?" on Sunday, "dinner" within 10 minutes gives Monday dinner; "dinner" 11 minutes later gives today's (Sunday) dinner.
- A sender has at most one context. A new prompt replaces the old one. **Decided (N-40).**
- The store holds at most 10,000 senders. When it is full, the oldest context is dropped, after expired ones are cleared; that student's next message is read as new. **Decided** (owner, 2026-11-29).
- The context is cleared after a `follow_up` is answered or when the next message is read as a new message. **Decided (N-40).**
- "Short answer to a pending context" (section 5, rule 4) means the whole message is a meal word, optionally with "the," "please," or "pls." **Decided (N-40)**, narrowed by N-42 when the station question was withdrawn.

---

## 9. Food matching

**Decided** (N-17): the matching rules and synonym list live in this section, and code must not add any that are not written here. The rules below are **Decided (N-40)**.

### 9.1 Steps

1. Normalize the keyword and every food item name the same way (section 2). `&` becomes `and`.
2. Split each into words.
3. Reduce each word to a simple singular form:
   - ends in "ies" (and longer than 4 letters): the word has two forms, ending in "y" and ending in "ie" (fries → fry or frie; veggies → veggy or veggie). Either form counts as a match.
   - ends in "oes," "xes," "zes," "ches," or "shes": drop "es" (potatoes → potato)
   - ends in "s" but not "ss" (and longer than 3 letters): drop "s" (wings → wing, sausages → sausage, cheeses → cheese)
4. Apply the synonym list (9.3) to the keyword.
5. A food item matches when **every** keyword word appears among the item's words. Word order doesn't matter, and the item may have extra words.
6. Apply the exclusions (9.3). An excluded item never matches that keyword, even if step 5 says it does.

Whole-word matching avoids false hits from plain substring search, such as "ham" matching "White Hamburger Bun."

### 9.2 Results against the current data

Checked against all 223 menu rows of `mvp_v1_2` on 2026-10-24. The four holiday dinner rows added in `mvp_v1_3` repeat Saturday dinner items, so these results are unchanged. Rows marked † changed at sign-off (N-40); the sign-off rules and synonyms are applied.

| Keyword | Matches (any day) | Comment |
| --- | --- | --- |
| wings | none | Acceptance row 17 |
| onion rings | Onion Rings | |
| mac, mac and cheese, mac & cheese | THS Baked Mac & Cheese | |
| hot dogs | All Beef Hot Dog | |
| pancakes | Blueberry Pancakes, Buttermilk Pancake Mix, Maple Pancakes, Pancake | |
| tacos | Taco Bar | |
| potato | Candied Sweet Potato, Mashed Potatoes, Roasted Red / Sweet / Yellow Potatoes | |
| ham | none | Substring search would wrongly match "Hamburger Bun" |
| burgers † | Beef Patty, Turkey Patty, Veggie Burger | Synonym (9.3); the bun is excluded |
| hamburger † | Beef Patty, Turkey Patty, Veggie Burger | Synonym (9.3); White Hamburger Bun is excluded |
| fries † | French Fries | Orange Chicken Stir Fry is excluded (9.3) |
| eggs | Scrambled Eggs, Scrambled Eggs with Cheese, Butter Egg Noodle | Egg noodle kept at sign-off (9.4) |
| greens | Vegetarian Collard Greens, Steamed Green Beans, Western Green Beans | Green beans kept at sign-off (9.4) |
| veggies † | Veggie Sausage Patty, Veggie Burger | Needs the "ie" form (9.1 step 3) |
| sausages † | Pork Sausage Link, Pork Sausage Patty, Turkey Sausage, Turkey Sausage Patty, Veggie Sausage Patty | Needs the plain "s" rule (9.1 step 3) |
| hash brown | Hash Brown Patty | Does not match Sunday's "Hashbrowns"; see 9.3 |
| hashbrowns | Hashbrowns | Does not match "Hash Brown Patty"; see 9.3 |

### 9.3 Synonym list

**Decided (N-40).** Each entry rewrites the whole keyword (after step 3) before matching. "A **or** B" means an item matching either one counts. Only these entries are supported.

| Student writes | Treated as | Why |
| --- | --- | --- |
| mac n cheese, mac n chz, mac and chz | mac and cheese | Common spellings |
| hashbrown, hashbrowns, hash browns | hash brown **or** hashbrown | The data spells it both ways |
| hotdog, hotdogs | hot dog | Common spelling |
| burger, burgers, hamburger, hamburgers | beef patty **or** turkey patty **or** veggie burger, where the item has exactly those words (so Turkey Sausage Patty does not match) | 9.4 question 1 |

**Exclusions — Decided (N-40):**

| Keyword (after step 4) | Never matches | Why |
| --- | --- | --- |
| beef patty, turkey patty, veggie burger (from the burger entry) | Items whose last word is "bun" | 9.4 question 1 |
| fries | Items whose original name does not contain the word "fries" (excludes Orange Chicken Stir Fry) | 9.4 question 2 |

**Decided (N-40):** who maintains these lists after launch. The project owner approves additions. Developers add them to this section, the phrase corpus, and the tests in the same pull request.

### 9.4 Sign-off decisions

**Decided** by the project owner at sign-off (N-40, 2026-10-24):

1. **"burger" and "hamburger":** both match Beef Patty, Turkey Patty, and Veggie Burger. Items whose last word is "bun" are excluded (9.3).
2. **"fries" matching "Stir Fry":** excluded. "fries" matches only items whose name contains "fries" (9.3).
3. **"eggs" and "greens":** left as is. They are real words in those items, and the reply names the exact item, so the student can tell.
4. **Wings:** no synonym. "Not on the menu" is the honest answer.

---

## 10. Reply rules

| Rule | Status |
| --- | --- |
| Name the day only when it isn't today: a reply about today names no day; another day uses the student's word ("tomorrow," "Friday"), never a weekday tag or date. On an override date, give the override name as the reason when it changes the answer ("It's the Thanksgiving Holiday schedule, so ..."). Wording in `Aggrey_Reply_Templates.md` (S4, S11). | **Decided (N-18, 2026-11-24)**, replaces "always name the day" (roadmap M6 step 5) |
| 12-hour times with minutes always shown: "5:00 to 8:00 PM", or "11:00 AM to 2:00 PM" when AM and PM differ. | **Decided (N-18, 2026-11-29)**, template S3 |
| Holiday sample menus carry no "sample menu" label for now; the reply starts with the override reason instead. Hours carry no "not yet confirmed" label (N-43). | **Decided** (owner, 2026-11-29; N-43) |
| Missing food is "not on the menu I have," never "not served." | **Decided** (schema doc section 13) |
| Multi-station replies are grouped by station. If a reply is longer than Sendblue's limit (roadmap M7 step 1), split it between stations, never inside a station. | **Decided** (N-19) |
| Station order: the data has no station-order column, so stations are listed alphabetically, as the schema doc's queries do. This puts "Grill / sandwich" before "Main hot-food." A different order would need a schema change. | **Decided (N-40)**, confirmed by N-18 (2026-11-29), template S7 |
| Items within a station follow `display_order`. | **Decided** (schema doc section 10) |
| No emojis. Short, friendly, plain tone with no exclamation marks. The cafeteria is "the caf". Multi-station replies use one line per station; a meal with one station shows no station name. Exact wording of every reply is in `Aggrey_Reply_Templates.md`. | **Decided (N-18, 2026-11-29)**, templates S1, S2, S5, S6, S8 |
| Message text and phone numbers are never written to logs. | **Decided** (architecture section 8) |

---

## 11. Open items

None. Every roadmap question this spec waited on is answered. A new question goes in roadmap Section 1 and is listed here until it is answered.

N-40 (sign-off) was answered on 2026-10-24 and N-41 (menu question with no meal) N-42 (no station question), N-43 (override hours treated as confirmed), and N-44 (food lookup for a finished meal) on 2026-10-30, N-22 (first message from a new number) on 2026-11-14, N-20 (how long a pending question lasts) on 2026-11-15, N-11 (STOP and HELP) on 2026-11-20, and N-18 (reply wording) on 2026-11-29; see section 14.

---

## 12. Phrase corpus

Expected readings for the test suite. The test copy is `backend/tests/conversation/phrases.yaml` (added 2026-11-29). It pins a clock (Monday 2026-10-26, 10:00 AM) so every date and time-of-day meal is a concrete value, and a test fails if it stops matching this table. Rows marked with an open item will change when it is answered. "Today" means no date phrase was given.

| # | Message | Intent | Meal | Date | Station | Food keyword | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | What's for dinner? | menu | dinner | today | | | README example |
| 2 | Is the caf still open? | open_now | | today | | | README example |
| 3 | Do they have wings today? | food_lookup | | today | | wing | README example |
| 4 | What's for lunch tomorrow? | menu | lunch | tomorrow | | | README example |
| 5 | What's for lunch today? | menu | lunch | today | | | PRD example |
| 6 | whats for breakfast | menu | breakfast | today | | | |
| 7 | What's for brunch? | menu | brunch | today | | | |
| 8 | lunch? | menu | lunch | today | | | Meal word alone |
| 9 | What's for supper tonight | menu | dinner | today | | | |
| 10 | What's for tonight? | menu | dinner | today | | | "tonight" implies dinner |
| 11 | What's at the pizza station? | menu | lunch | today | Pizza | | Direct station |
| 12 | What's the special today? | menu | lunch | today | Special | | Acceptance row 6 |
| 13 | What's on the grill for brunch? | menu | brunch | today | Grill / sandwich | | |
| 14 | Show me everything for lunch | menu | lunch | today | all | | |
| 15 | What's for Lite Lunch? | menu | lite_lunch | today | | | Menu unavailable |
| 16 | What's for light lunch | menu | lite_lunch | today | | | Spelling variant |
| 17 | What's on the menu today? | menu | next meal | today | | | Meal from the time of day (7.1, N-41) |
| 18 | What time is brunch? | hours | brunch | today | | | |
| 19 | When does lunch end? | hours | lunch | today | | | PRD user story |
| 20 | What time is Lite Lunch? | hours | lite_lunch | today | | | |
| 21 | What time is dinner tomorrow | hours | dinner | tomorrow | | | |
| 22 | What are the hours today? | hours | | today | | | All windows |
| 23 | Is the caf open? | open_now | | today | | | |
| 24 | When does the caf close? | open_now | | today | | | No meal named |
| 25 | Is lunch still going? | open_now | lunch | today | | | |
| 26 | Is the caf open tomorrow? | open_now | | tomorrow | | | Answered as hours |
| 27 | Do they have onion rings? | food_lookup | | today | | onion ring | |
| 28 | Is there a beef patty at lunch? | food_lookup | lunch | today | | beef patty | |
| 29 | do they have mac n cheese | food_lookup | | today | | mac and cheese | Synonym |
| 30 | Is there pizza at lunch? | food_lookup | lunch | today | | pizza | Food lookup wins over station |
| 31 | any chicken tomorrow? | food_lookup | | tomorrow | | chicken | |
| 32 | Pizza | menu | lunch | today | Pizza | | Station alone; no context needed (7.5, N-42) |
| 33 | I don't know *(after a lunch menu)* | unclear | | | | | No pending question since N-42 |
| 34 | everything *(no pending question)* | unclear | | | | | No meal word and no context (N-42) |
| 35 | grill *(no pending question)* | menu | lunch or brunch | today | Grill / sandwich | | Section 7.5 |
| 36 | What's for lunch Friday? | menu | lunch | next Friday (today if Friday) | | | N-13 |
| 37 | What's for dinner 11/25? | menu | dinner | unsupported | | | Ask to rephrase (N-13) |
| 38 | What was for lunch yesterday | menu | lunch | unsupported | | | Ask to rephrase |
| 39 | lunch or dinner? | menu | ask | today | | | Two meals named |
| 40 | asdfgh | unclear | | | | | |
| 41 | hi | help | | | | | Greeting |
| 42 | help | help | | | | | Aggrey answers; Sendblue doesn't list HELP (N-11, changed 2026-11-29) |
| 43 | STOP | carrier_keyword | | | | | Sendblue replies; Aggrey sends nothing (N-11) |
| 44 | Do they have veggies? | food_lookup | | today | | veggie | "ie" form (9.1) |
| 45 | any sausages for breakfast | food_lookup | breakfast | today | | sausage | Plain "s" rule (9.1) |
| 46 | Do they have burgers? | food_lookup | | today | | burger | Beef Patty, Turkey Patty, Veggie Burger; not the bun (9.3) |
| 47 | Do they have fries? | food_lookup | | today | | fry | French Fries only, not Stir Fry (9.3) |
| 48 | Do they have sandwiches? | food_lookup | | today | | sandwich | No item match, so the Grill / sandwich menu (7.4 step 7) |
| 49 | Do they have anything? | unclear | | | | | Nothing left after filler words, no meal word (section 5) |
| 50 | May I see the dinner menu? | menu | dinner | today | | | "may" with no number is not a date (3.2) |
| 51 | What's for dinner 11-25? | menu | dinner | unsupported | | | Ask to rephrase (3.2) |
| 52 | What's at the turntable? | menu | dinner | today | Dinner / turntable | | Meal chosen from the station (7.1) |
| 53 | When does the caf close? *(Mon 15:30)* | open_now | | today | | | "Nothing is being served right now. Dinner is served 5:00 to 8:00 PM." (7.3) |
| 54 | lunch today or tomorrow? | menu | lunch | unsupported | | | Two different dates; ask to rephrase (3.2) |
| 55 | dinner thurs | menu | dinner | next Thursday (today if Thursday) | | | Weekday abbreviation (3.2) |
| 56 | What's on the menu today? *(Mon 14:30)* | menu | dinner | today | | | Lite Lunch skipped; Lite Lunch note, then dinner (7.1, N-41) |
| 57 | What's on the menu today? *(Mon 20:30)* | menu | | today | | | Cafeteria closed for the rest of today (7.1, N-41) |
| 58 | What's on the menu tomorrow? *(Sun)* | menu | ask | tomorrow | | | Asks breakfast, lunch, or dinner (7.1, N-41) |
| 59 | What's on the menu tomorrow? *(Fri)* | menu | ask | tomorrow | | | Asks brunch or dinner (7.1, N-41) |
| 60 | dinner *(after meal question)* | follow_up | dinner | saved | | | Section 7.5 |
| 61 | Do they have onion rings today? *(Mon 15:30)* | food_lookup | | today | | onion ring | Found at lunch, which is over (7.4 step 6, N-44) |
| 62 | opt-out | carrier_keyword | | | | | Sendblue's opt-out word; Aggrey sends nothing (N-11) |
| 63 | START | carrier_keyword | | | | | Sendblue's opt-in word; Aggrey sends nothing (N-11) |

---

## 13. Traceability to the acceptance tests

Every row in `roadmap.md` Section 6 maps to a rule here.

| Acceptance rows | Spec sections |
| --- | --- |
| 1, 33 | 6.1, 7.1 (menu for a valid meal, no date given) |
| 2, 3, 4, 5, 22 | 7.1 weekday lunch and brunch, station intro line (N-42), 7.5 station named alone |
| 6 | 3.3 station aliases, 7.1 station named |
| 7, 8, 14 | 6.3 meal not served |
| 9, 13, 15 | 7.2 hours |
| 10, 23, 34 | 6.2 schedule, 6.3, 6.6 holiday brunch |
| 11 | 6.6 holiday dinner |
| 12 | 6.5 override hours treated as confirmed (N-43) |
| 16 | 6.7 Lite Lunch menu |
| 17, 18, 19, 41 | 7.4, 9 food matching; 41 is 7.4 step 6 (N-44) |
| 20, 21 | 6.4 states, 7.3 open now |
| 24, 25 | 7.7 unclear, 3.2 unsupported dates |
| 26 | 6.7 database unreachable |
| 27, 28 | Outside this spec (roadmap M7, webhook handling) |
| 29 | 7.8 carrier keywords (N-11) |
| 30, 31, 35 | 6.4 finished-meal rule (N-14) |
| 36, 37, 38, 39, 40 | 6.4 next meal, 7.1 no meal named (N-41), 7.5 pending meal question |
| 44 | 8 context lasts 10 minutes (N-20) |
| 32 | 6.1 local date vs UTC |
| 42, 43 | 7.6 first message from a new number (N-22) |

---

## 14. Sign-off record

**Approved** October 24, 2026 by Johnson Addo Ameyaw, project owner (roadmap N-40). Every rule that was **Proposed** in the draft is now **Decided (N-40)**. Items marked **Open (N-xx)** are not covered and stay open (section 11).

The draft was checked against the acceptance matrix (roadmap Section 6) and `db/seed.sql` (`mvp_v1_3`). These fixes were made before approval:

| # | Section | Problem in the draft | Fix |
| --- | --- | --- | --- |
| 1 | 9.1 | "ies → y" turned "veggies" into "veggy", which misses every Veggie item | "ies" words also try the "ie" form |
| 2 | 9.1 | "ses → drop es" turned "sausages" into "sausag", which misses every Sausage item | "ses" removed from the "es" list; the plain "s" rule applies |
| 3 | 2, 3.2 | Normalization removed "-", so `11-25` could not be detected | Keep "-" between digits |
| 4 | 3.2 | Month abbreviation "may" read "May I see the menu?" as a date | "may" counts only next to a number |
| 5 | 3.4 | "anything" was not a filler word, so "Do they have anything?" became a food lookup | Added anything, something, food, stuff, you, yall, guys |
| 6 | 7.1, 7.5 | No meal was defined for a station question with no meal (corpus rows 11, 12; "What's at the turntable?") | Meal is chosen from the station on that day's schedule |
| 7 | 5, 7.4 | The note claimed the "pizza" lookup gives the same items as the Pizza station (false on Thursday: Calzone). "sandwiches" matched no item | Note corrected; a keyword that is a station alias and matches no item gives that station's menu |
| 8 | 7.3 | "When does the caf close?" got a yes/no reply | "When"/"what time" with no meal gets a times reply |
| 9 | 12 | Corpus path referred to a `backend/` that did not exist yet | Path updated to `backend/tests/conversation/phrases.yaml` |

Section 9.4 decisions: "burger"/"hamburger" match the patties and Veggie Burger, not the bun; "fries" no longer matches Stir Fry; egg noodle and green beans hits stay; no wings synonym. Corpus rows 44–53 cover the fixes.

**Amendment, October 27, 2026** (project owner, during M4): section 3.2 now lists every accepted weekday word (the approved row ended in "..."), and a message whose date phrases point to different days is treated as an unrecognized date. Corpus rows 54–55 cover both.

**Amendment, October 30, 2026** (project owner, N-41): a menu question with no meal uses the time of day when the date is today (the next meal, skipping Lite Lunch to dinner, or "the cafeteria's closed for the rest of today" when no meals are left), and asks which meal for any other date, listing only that day's meals that have a menu. Sections 7.1, 7.5, and 8 updated. Corpus rows 17 and 56–60 cover it.

**Amendment, October 30, 2026** (project owner, N-42): many students don't know the cafeteria has stations, so weekday lunch and weekend brunch no longer ask which station. They show every station grouped by station, after a one-line station intro built from the data. A station named directly still returns only that station. The pending station question and its follow-ups are withdrawn. Sections 4, 5, 7.1, 7.5, and 8 updated; corpus rows 32–34 changed.

**Amendment, October 30, 2026** (project owner, N-43): for the pilot and testing, all override hours are treated as confirmed, including `pending_confirmation`, and replies carry no "not yet confirmed" label. Holiday sample menus are still labeled as sample menus. To revisit when the real virtual-period hours arrive (N-25). Sections 6.5, 7.2, and 10 updated.

**Amendment, October 30, 2026** (project owner, N-44): a food lookup that matches a meal already over today reports the match and says that meal is over for today. Section 7.4 step 6 updated; corpus row 61 covers it.

**Amendment, November 14, 2026** (project owner, N-22): the first message from a new number gets a fixed intro, sent as its own text. A greeting or help gets only the intro; any other message gets the intro, then its normal reply as a second text. Section 7.6 updated; acceptance rows 42 and 43 cover it.

**Amendment, November 15, 2026** (project owner, N-20): a pending context lasts 10 minutes. After that, the next message is read as a new message. Section 8 updated; acceptance row 44 covers it.

**Amendment, November 20, 2026** (project owner, N-11): Sendblue handles STOP and HELP. Aggrey sends nothing to the section 3.5 carrier keywords, and the intent `opt_out` is renamed `carrier_keyword` because it now covers HELP too. Other help phrases still get the 7.6 reply. Sections 3.5, 4 (with its order table), 7.8, 11, and 12 updated; corpus rows 42 and 43 changed.

**Amendment, November 29, 2026** (project owner, N-18): reply wording approved in `Aggrey_Reply_Templates.md`. A reply about today names no day; menu and food-lookup replies leave out serving times unless the time matters; no emojis; 12-hour times with minutes; one line per station; "the caf". Not-found food lookups read "No \<keyword\> on the menu I have." The help examples name food that is in the data. Sections 6, 7.1, 7.4, 7.6, 10, and 11 updated.

**Amendment, November 29, 2026** (project owner, during M6 step 3): the context store holds at most 10,000 senders; when full, the oldest context is dropped after expired ones are cleared. Section 8 updated.

**Amendment, November 29, 2026** (project owner, during M6 step 4b): the record of numbers seen before holds at most 10,000; when full, the least recently seen is forgotten (section 7.6). Reply wording for four cases the templates didn't cover is decided in `Aggrey_Reply_Templates.md` section 8.1: a named meal that hasn't started, today's hours, food found at a finished meal and a later one, and the holiday reason on every override-day reply. Section 8.2 there lists six more built from the templates for owner review.

**Amendment, November 29, 2026** (project owner, during M6 step 4b): for now, replies from the holiday and break sample menus carry no "sample menu and may change" label; they start with the override reason instead. This replaces the sample-label rule from PRD section 3 and N-16 (sections 6.5, 6.6, 7.1, and 10 updated). To revisit when the real holiday menu arrives (N-26).

**Amendment, November 29, 2026** (project owner, N-11, after reading Sendblue's docs): the carrier keywords now match Sendblue's opt-out list (stop, unsubscribe, cancel, opt out, revoke, end, quit) plus "start", which opts back in. "help" is no longer a carrier keyword, because Sendblue's docs don't list it; it gets Aggrey's help reply. Sections 3.5, 4, 5, 7.6, and 7.8 updated; corpus row 42 changed and rows 62–63 added.
