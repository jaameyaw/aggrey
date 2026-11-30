# Aggrey Reply Templates

**Status:** Approved November 29, 2026 by the project owner (roadmap N-18). M6's formatter uses this wording. Apart from the owner changes marked in section 1 (S4, S9, S10), nothing here changes behavior; it only fixes the wording of replies the Intent and Logic Spec already decides. To change a reply, change this document first, then the phrase corpus, then the code.
**Drafted:** November 20, 2026. **Revised:** November 24, 2026 (owner review: S4, S9, S10). **Approved:** November 29, 2026 (N-18), with four wording fixes listed in section 7.
**Dataset used for samples:** `mvp_v1_3`
**Sources:** `Aggrey_Intent_Logic_Spec.md` sections 6, 7, and 10; roadmap N-14, N-15, N-19, N-21, N-22, N-41 to N-44.

Each template gives the wording with `<placeholders>` and a sample built from the real data. Sample dates: Monday 2026-10-26 (weekday), Saturday 2026-10-31 (weekend), Thursday 2026-11-26 (Thanksgiving Holiday, break schedule). Unless a sample says otherwise, the student names no day, so the reply is about today.

---

## 1. Style choices

All eleven are decided (N-18). S4, S9, and S10 were set by the owner on 2026-11-24; the rest were approved as suggested on 2026-11-29. Every sample below uses them.

| # | Choice | Decided | Not chosen |
| --- | --- | --- | --- |
| S1 | Emojis | **None.** Replies may arrive as SMS (N-03), and plain text reads the same everywhere. | A few fixed emojis, for example one per meal |
| S2 | Tone | **Short, friendly, plain.** Matches the N-22 intro ("Hey, I'm Aggrey..."). Facts first, no filler, no exclamation marks. | More casual (slang), or more formal |
| S3 | Time format | **12-hour, minutes always shown:** "5:00 to 8:00 PM"; "11:00 AM to 2:00 PM" when AM/PM differ. | Drop ":00" ("5 to 8 PM") |
| S4 | Day in the reply | **Decided by owner (2026-11-24): name the day only when it isn't today.** A reply about today names no day: no "today", no "(Mon)", no date. A reply about another day uses the student's own word: "tomorrow" or the weekday name ("Friday"), never a weekday tag or date. Replaces the spec 10 rule "always name the day". | "today (Mon)" on every reply |
| S5 | Station layout | **One line per station** in multi-station replies: `Station: item, item, item`. | Station header line, then one item per line (much longer) |
| S6 | Single-station meals | **No station name** when the meal has only one station (breakfast, dinner). | Always show the station |
| S7 | Station order | **Alphabetical** (current default, spec section 10): Grill / sandwich, Main hot-food, Pasta, Pizza, Special. | Fixed order (needs a schema change) |
| S8 | Name for the cafeteria | **"the caf"**, as students say it and the N-22 intro does. | "the cafeteria", "dining hall" |
| S9 | Serving times | **Decided by owner (2026-11-24): only when the time matters to the question.** Hours and open-now replies, a finished meal pointing to the next one (N-14), Lite Lunch (it has no menu, so its time is the only information), and a no-meal question at 2:30 PM that skips to dinner (N-41). Menu and food-lookup replies leave the time out. Replaces the N-40 rule in spec 7.1. | Always include the time |
| S10 | Menu lead-in | **Decided by owner (2026-11-24): conversational, matched to the time.** While the meal is being served: "Right now the pizza station has ...". Otherwise (later today, or another day): "At lunch, the pizza station has ..." or "At lunch tomorrow, the pizza station has ...". In a sentence, station names are lowercase ("the pizza station", "the grill / sandwich station") and items end with "and" ("A, B, and C"). Station lines in a multi-station reply stay a list. | Neutral heading ("Pizza at lunch:") at any time |
| S11 | Holiday and break dates | **The override name appears as a reason, not a label**, in the first sentence: "It's the \<name\> schedule, so ...". Used when the override changes the answer: a sample menu, a meal not served, or different hours. | A label on every reply ("Thanksgiving Holiday:") |

---

## 2. Menu (`menu`, spec 7.1)

Every menu template has two lead-ins (S10): **now** while the meal is being served, **later** for later today or another day. `<day>` is left out for today and is "tomorrow" or a weekday name otherwise (S4).

### M1. One meal, one station (breakfast, dinner)

| Lead-in | Template | Sample |
| --- | --- | --- |
| Now | Right now \<meal\> has \<item\>, \<item\>, and \<item\>. | Mon 6:00 PM, "What's for dinner?": Right now dinner has Herb-Roasted Chicken, Seasoned Rice, Steamed Green Beans, and Roasted Sweet Potatoes. |
| Later | At \<meal\> \<day\>, they have \<item\>, \<item\>, and \<item\>. | Mon 4:00 PM, "What's for dinner?": At dinner, they have Herb-Roasted Chicken, Seasoned Rice, Steamed Green Beans, and Roasted Sweet Potatoes. |
| Later, another day | Same | Sun, "What's for dinner tomorrow?": At dinner tomorrow, they have Herb-Roasted Chicken, Seasoned Rice, Steamed Green Beans, and Roasted Sweet Potatoes. |

### M2. Every station (weekday lunch, weekend brunch; N-42)

Template:
```
Now:   <Meal> is on now, with <n> stations:
Later: <Meal> <day> has <n> stations:
<Station>: <item>, <item>
<Station>: <item>, <item>
```

Sample, "What's for lunch?" on Monday at 10:00 AM (at 12:30 PM the first line is "Lunch is on now, with 5 stations:"; asked on Sunday about tomorrow, it is "Lunch tomorrow has 5 stations:"):
```
Lunch has 5 stations:
Grill / sandwich: Beef Patty, All Beef Hot Dog, Turkey Patty, Veggie Burger, French Fries, Onion Rings, White Hamburger Bun
Main hot-food: BBQ Chicken, Roasted Yellow Potatoes, Sauteed Spinach, Baked Beans
Pasta: Buffalo Chicken Pasta
Pizza: Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza, Margherita Pizza
Special: Orange Chicken Stir Fry
```

If the reply is longer than Sendblue's limit (M7 step 1), it is split only between station lines (N-19). The first text keeps the intro line.

### M3. One station named

| Lead-in | Template | Sample, "What's at the pizza station?" |
| --- | --- | --- |
| Now | Right now the \<station\> station has \<item\>, \<item\>, and \<item\>. | Mon 12:30 PM: Right now the pizza station has Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza, and Margherita Pizza. |
| Later | At \<meal\> \<day\>, the \<station\> station has \<item\>, \<item\>, and \<item\>. | Mon 10:00 AM: At lunch, the pizza station has Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza, and Margherita Pizza. |
| Later, another day | Same | Sun, "...tomorrow?": At lunch tomorrow, the pizza station has Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza, and Margherita Pizza. |

### M4. Holiday or break menu (6.5, 6.6, S11)

Template: the override reason as its own sentence, then M1 or M2. No sample label (owner, 2026-11-29).
```
It's the <name> schedule. <M1 or M2 sentence>
```

Sample, "What's for dinner?" on Thanksgiving (Thu 2026-11-26) at 2:00 PM:
```
It's the Thanksgiving Holiday schedule. At dinner, they have Beef Stroganoff, Butter Egg Noodle, Steamed Broccoli, and Oregano Roasted Carrots.
```

During the meal, the second sentence is "Right now dinner has Beef Stroganoff, ...". Asked on Wednesday about tomorrow: "Tomorrow is the Thanksgiving Holiday schedule. At dinner tomorrow, they have ...".

### M5. Meal not served that day (6.3)

"What's for lunch?" on Saturday at 9:00 AM (then the brunch menu, as in M2):
```
Lunch isn't served on weekends, only brunch and dinner.
Brunch has 4 stations:
Breakfast: Scrambled Eggs, Scrambled Eggs with Cheese, Pork Sausage Link, Turkey Sausage Patty, Veggie Sausage Patty, Tater Tots, Blueberry Pancakes, Grits, Classic Oatmeal
Grill / sandwich: Beef Patty, All Beef Hot Dog, Turkey Patty, Veggie Burger, French Fries, Onion Rings, White Hamburger Bun
Main hot-food: Blackened Chicken, Creamy Penne Alfredo, Marinated Spinach
Pizza: Cheese Pizza, Pepperoni Pizza, Roasted Vegetable Pizza
```

| Message | Reply |
| --- | --- |
| "What's for breakfast?" (Sat) | Breakfast isn't served on weekends, only brunch and dinner. |
| "What's for breakfast Saturday?" (Wed) | Breakfast isn't served on weekends. Saturday it's brunch and dinner. |
| "What's for brunch?" (Mon) | Brunch is only on weekends, holidays, and breaks. Today it's breakfast, lunch, Lite Lunch, and dinner. |
| "What's for lunch?" (Thanksgiving) | It's the Thanksgiving Holiday schedule, so there's no lunch, only brunch and dinner. Then the brunch menu (M2), with no second reason line. |

In the brunch row, "today" stays because it contrasts today with weekends; it is the only place a today reply names the day.

### M6. Lite Lunch (6.7)

```
Lite Lunch is 2:00 to 3:00 PM, but I don't have a Lite Lunch menu. It comes after the main lunch, so most lunch food is usually finished.
```

### M7. Meal is over (6.4, N-14)

| Time (Mon) | Message | Reply |
| --- | --- | --- |
| 2:30 PM | What's for lunch? | Lunch is over. Lite Lunch is on until 3:00 PM, but it comes after the main lunch, so most lunch food is usually finished. |
| 3:30 PM | What's for lunch? | Lunch is over. Dinner is 5:00 to 8:00 PM. |
| 8:30 PM | What's for dinner? | Dinner is over for today. |

"For today" stays in the last row: without it, "Dinner is over" could read as the end of dinner service in general.

### M8. No meal named (N-41)

Today, the next meal is Lite Lunch (Mon 2:30 PM, "What's on the menu?"):
```
Lite Lunch is on until 3:00 PM, but it comes after the main lunch, so most lunch food is usually finished. Dinner is 5:00 to 8:00 PM, and they'll have Herb-Roasted Chicken, Seasoned Rice, Steamed Green Beans, and Roasted Sweet Potatoes.
```

Today, no meals left (Mon 9:00 PM):
```
The caf's closed for the rest of today.
```

Another date (asks which meal; saves the pending question for 10 minutes, N-20):
```
Tomorrow: breakfast, lunch, or dinner?
```
```
Saturday: brunch or dinner?
```

---

## 3. Hours (`hours`, spec 7.2)

| Case | Message | Reply |
| --- | --- | --- |
| Meal named | What time is dinner? (Mon) | Dinner is 5:00 to 8:00 PM. |
| Meal named, another day | What time is brunch Saturday? (Wed) | Brunch Saturday is 10:30 AM to 1:30 PM. |
| Meal named, over | What time is lunch? (Mon 3:30 PM) | Lunch was 11:00 AM to 2:00 PM, so it's over for today. |
| Lite Lunch | When is Lite Lunch? (Mon) | Lite Lunch is 2:00 to 3:00 PM. It comes after the main lunch, so most lunch food is usually finished. |
| Meal not served | What time is breakfast Saturday? (Wed) | Breakfast isn't served on weekends. Saturday it's brunch 10:30 AM to 1:30 PM and dinner 5:00 to 8:00 PM. |
| Override date | What time is brunch? (Thanksgiving) | It's the Thanksgiving Holiday schedule, so brunch is 10:00 to 11:00 AM. |

No meal named, "What are the hours tomorrow?" on Sunday:
```
Hours tomorrow:
Breakfast 7:30 to 9:30 AM
Lunch 11:00 AM to 2:00 PM
Lite Lunch 2:00 to 3:00 PM
Dinner 5:00 to 8:00 PM
```

---

## 4. Open now (`open_now`, spec 7.3, N-15)

| Time (Mon) | Message | Reply |
| --- | --- | --- |
| 12:00 PM | Is the caf open? | Yes, lunch is being served until 2:00 PM. |
| 2:30 PM | Is the caf open? | Yes, Lite Lunch is on until 3:00 PM, but it comes after the main lunch, so most lunch food is usually finished. |
| 3:30 PM | Is the caf open? | No, the caf is closed right now. Dinner starts at 5:00 PM. |
| 6:45 AM | Is the caf open? | No, the caf is closed right now. Breakfast starts at 7:30 AM. |
| 9:00 PM | Is the caf open? | No, the caf is closed for the rest of today. |
| 1:00 PM | Is lunch still open? | Yes, lunch is being served until 2:00 PM. |
| 12:00 PM | When does the caf close? | Lunch is served until 2:00 PM. |
| 3:30 PM | What time does the caf open? | Nothing is being served right now. Dinner is 5:00 to 8:00 PM. |
| 9:00 PM | When does the caf open? | The caf is closed for today. |

---

## 5. Food lookup (`food_lookup`, spec 7.4, 9)

| Case | Message (Mon) | Reply |
| --- | --- | --- |
| Found, one match, later | Do they have onion rings? (10:00 AM) | Yes, at lunch the grill / sandwich station has Onion Rings. |
| Found, one match, now | Do they have onion rings? (12:30 PM) | Yes, right now the grill / sandwich station has Onion Rings. |
| Found, another day | Do they have onion rings tomorrow? (Sun) | Yes, at lunch tomorrow the grill / sandwich station has Onion Rings. |
| Found, several matches | Do they have burgers? (10:00 AM) | Yes, at lunch the grill / sandwich station has Beef Patty, Turkey Patty, and Veggie Burger. |
| Found in several meals | Any chicken? (7:00 AM) | Yes: <br>Lunch (main hot-food): BBQ Chicken <br>Lunch (pasta): Buffalo Chicken Pasta <br>Lunch (special): Orange Chicken Stir Fry <br>Dinner: Herb-Roasted Chicken |
| Found, meal over (N-44) | Do they have onion rings? (3:30 PM) | Onion Rings were at lunch (grill / sandwich station), but lunch is over for today. |
| Not found | Do they have wings? | No wings on the menu I have. |
| Not found, another day | Do they have wings tomorrow? | No wings on the menu I have for tomorrow. |
| Station fallback | Do they have sandwiches? (10:00 AM) | At lunch, the grill / sandwich station has Beef Patty, All Beef Hot Dog, Turkey Patty, Veggie Burger, French Fries, Onion Rings, and White Hamburger Bun. |

The not-found template is "No \<keyword\> on the menu I have[ for \<day\>]." It uses the student's own word and needs no "is" or "are", so it reads right for "wings" and "pizza" alike. It keeps the decided phrase "on the menu I have" (spec section 10), never "not served".

`<br>` marks a line break in the text. Whether "chicken" matches each item above follows spec section 9; the sample only shows layout.

---

## 6. Conversation and system messages

| ID | When | Reply | Decided in |
| --- | --- | --- | --- |
| C1 | First message from a new number | Fixed intro, word for word, as its own text (spec 7.6). Not part of this review. | N-22 |
| C2 | `help` or greeting | I'm Aggrey. Text me about the caf and I'll tell you what's being served and when. Try "What's for dinner?", "Is the caf open?", or "Do they have pizza today?" | 7.6 |
| C3 | `unclear` | Sorry, I didn't get that. Try "What's for lunch?", "Is the caf open?", or "Do they have pizza today?" | 7.7 |
| C4 | Unsupported date phrase | I can only check today, tonight, tomorrow, or a day of the week, like "What's for dinner Friday?" | 7.7, N-13 |
| C5 | Station not on that day's menu | "What's at the pasta station?" (Sat): There's no pasta station at brunch. Brunch has Breakfast, Grill / sandwich, Main hot-food, and Pizza. | 6.7 |
| C6 | Meal has zero menu rows (hypothetical; the current data has none) | I don't have the dinner menu for Friday. | 6.7 |
| C7 | Meal has zero hours rows (hypothetical) | I don't have dinner hours for Friday. | 6.7 |
| C8 | Database unreachable | I can't get dining info right now. Try again in a few minutes. | 6.7 |
| C9 | Rate limit, 6th message in 60 seconds (sent once) | You're sending messages too fast. Give me a minute, then try again. | N-21 |
| C10 | STOP, START, and other carrier keywords | No reply from Aggrey; Sendblue handles them. "help" is not one of them: it gets the C2 help reply. | N-11 |

---

## 7. Approval record

**November 29, 2026** (project owner, N-18): style choices S1 to S11 and every template in sections 2 to 6 approved, with four wording fixes made at approval:

1. C2 (help): the example "Do they have wings today?" became "Do they have pizza today?". Wings are not in the data, so the old example led to a not-found reply.
2. Food lookup, not found: "I don't see wings on the menu." became "No wings on the menu I have." to keep the decided phrase "on the menu I have" (spec section 10).
3. Open now at 9:00 PM: "No, the caf is closed." became "No, the caf is closed for the rest of today." so it doesn't read as closed for good, matching M8.
4. Food lookup across several meals: "Lunch, Main hot-food: ..." became "Lunch (main hot-food): ...".

Spec section 10 now points to this document for wording, emojis, tone, time format, and station layout.

---

## 8. Added at M6 step 4b

### 8.1 Decided by the owner (2026-11-29)

| # | Case | Wording |
| --- | --- | --- |
| A1 | A named meal that hasn't started ("Is dinner open?" at 3:00 PM) | Not yet. Dinner is 5:00 to 8:00 PM. |
| A2 | All of today's hours ("What are the hours today?") | Header `Today's hours:`, then one meal per line as in section 3. Like the brunch row in M5, "today" stays here because a bare "Hours:" reads oddly. |
| A3 | Food found at a meal that's over and at a later one ("Any chicken?" at 3:30 PM) | Show only the meals still to come today. The finished meal is left out. A single match at a finished meal still gets the N-44 reply in section 5. |
| A4 | Holiday and break days (S11) | Every menu, hours, open-now, and food reply on an override day starts with the reason: "It's the \<name\> schedule, so ...", or "Tomorrow is ..." / "\<Weekday\> is ..." for another day. Example: "It's the Labor Day schedule, so brunch is 10:30 AM to 1:30 PM." |
| A5 | All hours with some meals missing (6.7) | The list, then "I don't have dinner hours." on its own line. No hours at all: "I don't have today's hours." |
| A6 | "How long is lunch open?" while lunch is on | Lunch is being served until 2:00 PM. (no "Yes") |

### 8.2 Built from the approved templates, approved by the owner (2026-11-29)

These follow the patterns above for cases the samples don't show. Claude wrote them for PR #38 and the owner approved them as written.

| # | Case | Wording |
| --- | --- | --- |
| B1 | Two meals named today ("lunch or dinner?") | Lunch or dinner? (M8 without a day) |
| B2 | All hours on an override day | It's the \<name\> schedule, so the hours are: then one meal per line |
| B3 | Food lookup on an override day, found or not | It's the \<name\> schedule. Then the section 5 reply |
| B4 | Food found only at meals that are over, more than one | \<Meal\> and \<meal\> are over for today. |
| B5 | Lunch asked on a holiday or break, then the brunch menu | The M5 holiday line, then the brunch menu (M2), so the reason isn't repeated |
| B6 | Open now on an override day | The section 4 reply after "It's the \<name\> schedule, so ", first word lowercase ("..., so yes, brunch is being served until 11:00 AM.") |
