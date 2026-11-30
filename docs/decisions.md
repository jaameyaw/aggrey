# Aggrey Decision Log

**Last updated:** Nov 29, 2026

This file lists every decision made about Aggrey, in plain words, grouped by topic. Each decision has a short card:

- **Decided:** when
- **What:** the decision
- **Why:** the reason, when one was given
- **Ref:** the roadmap ID (N-xx) and where the full wording lives

The full wording in `roadmap.md` Section 1, the Intent and Logic Spec, the reply templates, and the ADRs is still the source of truth. If this file disagrees with them, fix this file.

**Adding a decision:** write the full answer in `roadmap.md` Section 1 (if it has an N-ID), then add a card here in the same pull request. If a decision changes, keep the card and add a **Changed** line.

---

## At a glance

- **Decided:** about 74 decisions across 11 topics (below)
- **Please confirm:** 6 things Claude assumed that you never said yes to ([jump](#please-confirm))
- **Still to decide:** 21 open questions ([jump](#still-to-decide))
- **Docs out of date:** places that still say the old thing ([jump](#docs-that-are-out-of-date))
- **Known issues:** 5 small reply and handler bugs left for a follow-up PR after #38 ([jump](#known-issues-to-fix-after-pr-38))

Topics:
[Big picture](#1-big-picture) ·
[Texting basics](#2-texting-basics) ·
[Dates](#3-dates) ·
[Menus](#4-menus) ·
[Hours and "is the caf open?"](#5-hours-and-is-the-caf-open) ·
[Food matching](#6-food-matching) ·
[Reply style](#7-reply-style) ·
[Spec sign-off](#8-spec-sign-off) ·
[Data and database](#9-data-and-database) ·
[Tech stack and tools](#10-tech-stack-and-tools) ·
[Repo and team](#11-repo-and-team)

---

## 1. Big picture

### Aggrey is rule-based for now; an AI agent comes in MVP2
- **Decided:** Nov 29, 2026
- **What:** The MVP uses fixed rules to understand texts, not an AI model. Replacing the conversation layer with an AI agent is planned for MVP2.
- **Why:** You looked at the AI-agent idea on Nov 24 because the rules were getting complex. You chose to finish the rule-based version first.
- **Ref:** no N-ID yet

### Write the rules down before coding them
- **Decided:** Oct 24, 2026 (repeated Oct 30, 2026)
- **What:** Behavior is decided in the Intent and Logic Spec first, then coded. Open questions get answered before code is written, with no "working defaults" in the meantime.
- **Why:** On Oct 30 you said "wait let's answer the questions first" before M6 started.
- **Ref:** roadmap MS; `CONTRIBUTING.md`

### Never invent a value
- **Decided:** Oct 24, 2026
- **What:** If a value, credential, behavior, or data fact isn't written in the project docs, nobody guesses it. They record a question and wait for an answer.
- **Ref:** roadmap intro; `CONTRIBUTING.md`

### The workbook is the source of truth for dining data
- **Decided:** Oct 24, 2026
- **What:** `data/Aggrey_MVP_Data.xlsx` is the real data. The Markdown copy and `db/seed.sql` are generated from it and CI checks they match.
- **Ref:** roadmap M2; `db/README.md`

---

## 2. Texting basics

### Students without iPhones are supported
- **Decided:** Oct 24, 2026
- **What:** Sendblue falls back to SMS when the student doesn't use iMessage. Public copy says "text," not "iMessage."
- **Ref:** N-03 (partial; account details still open)

### Sendblue handles STOP and START; Aggrey answers HELP
- **Decided:** Nov 20, 2026
- **What:** For the exact words stop, unsubscribe, cancel, end, quit, and help, Aggrey sends nothing. Sendblue replies, so the student never gets two texts. Other help phrases ("what can you do", "hi") still get Aggrey's own help reply.
- **Changed:** Nov 29, 2026. Sendblue's docs list the opt-out words as stop, unsubscribe, cancel, opt out, revoke, end, and quit, with "start" to opt back in. They don't list HELP. Aggrey now sends nothing to exactly those eight words, and "help" gets Aggrey's help reply so nobody gets silence. Sendblue support still needs to confirm whether they text a reply to STOP and START.
- **Ref:** N-11; spec 3.5, 7.6, 7.8

### Free Sendblue plan to build, AI Agent plan for the pilot
- **Decided:** Nov 29, 2026
- **What:** Build and test on a free Sendblue account (number +1 504-908-1262). Move to the AI Agent plan before the pilot.
- **Why:** The free plan only delivers texts from contacts added by hand, so students couldn't just text the number. The AI Agent plan is built for people texting first: 1,000 new contacts per line per day, with unlimited replies within 24 hours.
- **Ref:** N-03

### Group chats are ignored; picture-only texts get help
- **Decided:** Nov 29, 2026
- **What:** If someone adds Aggrey to a group chat, Aggrey stays silent there. A text that's only a picture gets the usual help reply.
- **Ref:** roadmap M7 step 2

### First text from a new number gets an intro
- **Decided:** Nov 14, 2026
- **What:** Aggrey sends this intro as its own text, word for word:
  > Hey, I'm Aggrey. I text you about the caf. I'll tell you what's being served and if it's open, so you don't walk over just to find out it's closed or the food you wanted isn't there.
  >
  > how may I help you?
- If the first text is a greeting or "help," the intro is the whole reply. Otherwise the normal answer follows as a second text.
- **Ref:** N-22; spec 7.6

### Aggrey remembers up to 10,000 numbers for the intro
- **Decided:** Nov 29, 2026
- **What:** To know who's new, Aggrey keeps the numbers that have texted it, in memory only, up to 10,000. When the list is full, the oldest number is forgotten, and that student gets the intro once more. A server restart has the same effect.
- **Why:** The intro needs this list, but no doc gave it a size. You picked the same limit as the pending-question memory.
- **Ref:** N-22; spec 7.6; M6 step 4

### Rate limit: 5 texts a minute per number
- **Decided:** Nov 15, 2026
- **What:** The 6th text in 60 seconds gets one reply: "You're sending messages too fast. Give me a minute, then try again." After that, Aggrey stays quiet until the number is back under 5.
- **Ref:** N-21; reply templates C9

### Usage counts use scrambled phone numbers
- **Decided:** Nov 29, 2026
- **What:** Aggrey logs the kind of question and a salted hash of the phone number, never the message text or the real number. The salt (`USAGE_HASH_SALT`) stays the same for the whole pilot, or returning students would count as new.
- **Why:** The PRD wants counts of questions, unique testers, and top intents.
- **Ref:** N-37; roadmap M7 step 4

### Aggrey remembers a pending question for 10 minutes
- **Decided:** Nov 15, 2026
- **What:** When Aggrey asks "which meal?", the student's answer counts for 10 minutes. After that, the next text is read as a new message.
- **Ref:** N-20; spec 8

### Up to 10,000 pending questions at once
- **Decided:** Nov 29, 2026
- **What:** The memory for pending "which meal?" questions holds up to 10,000 students. When it's full, the oldest pending question is dropped, so that student's next "dinner" is read as today's dinner instead of the saved day.
- **Why:** The memory needs a size limit and no doc gave one. Each entry is tiny, so 10,000 uses only a few MB.
- **Ref:** N-20; spec 8; M6 step 3 (PR #36)

### Long replies are split only between stations
- **Decided:** Oct 24, 2026
- **What:** Replies listing several stations are grouped by station. If a reply is too long for one text, it's split between stations, never in the middle of one.
- **Changed:** Oct 30, 2026. The "which station?" question was dropped (see N-42 in Menus).
- **Ref:** N-19

---

## 3. Dates

### No date means today, Eastern time
- **Decided:** Oct 24, 2026
- **What:** "What's for dinner?" means today in `America/New_York`, never the server's UTC date.
- **Ref:** N-12

### Supported date words
- **Decided:** Oct 24, 2026 (follow-up Oct 27, 2026)
- **What:**
  - "today," "tonight," "tomorrow," and weekday names.
  - Short forms: mon, tue, tues, wed, weds, thu, thur, thurs, fri, sat, sun.
  - A weekday means the next one, counting today. Never a past date.
  - Explicit dates like "11/25" or "Nov 25" aren't supported yet.
  - If one text names two different days ("today or tomorrow"), Aggrey asks the student to rephrase.
- **Ref:** N-13; spec 3.2

---

## 4. Menus

### Menu question with no meal named
- **Decided:** Oct 30, 2026
- **What:**
  - **Today:** answer with the meal being served now, or the next one. If that's Lite Lunch, say Lite Lunch is on (with the Lite Lunch note) and show dinner instead.
  - **No meals left today:** say the caf is closed for the rest of today. Nothing about tomorrow.
  - **Another day:** ask which meal, listing only that day's meals ("breakfast, lunch, or dinner" on a weekday; "brunch or dinner" on a weekend or holiday).
- **Why:** "we're talking about the thing being able to check for the date and the time."
- **Ref:** N-41; spec 7.1, 7.5, 8

### Show every station for lunch and brunch
- **Decided:** Oct 30, 2026
- **What:** "What's for lunch?" or brunch shows every station, grouped, after one intro line ("Lunch has 5 stations today:"). There's no "which station?" question. Naming a station still returns only that station.
- **Why:** "a lot of people don't know the caf has stations."
- **Ref:** N-42; spec 7.1; PRD FR-12

### Holiday and break dinner uses Saturday's dinner as a sample
- **Decided:** Oct 24, 2026
- **What:** Saturday dinner was copied into the data as the holiday dinner and is labeled as a sample menu, like holiday brunch. Replace it if a real holiday menu arrives.
- **Changed (Nov 29, 2026):** replies no longer label holiday menus as samples. They start with the schedule reason instead ("It's the Thanksgiving Holiday schedule. ..."). Revisit when a real holiday menu arrives (N-26).
- **Ref:** N-16; dataset `mvp_v1_3`

### Holiday menus come only from the holiday sample rows
- **Decided:** Oct 24, 2026
- **What:** On holidays and breaks, code reads only the `holiday_sample` rows. It never pulls Saturday's weekly rows directly.
- **Ref:** roadmap Section 2 item 7

### The Lite Lunch note
- **Decided:** Oct 24, 2026
- **What:** Any reply that says Lite Lunch is being served or coming next adds: Lite Lunch comes after the main lunch, so most lunch food is usually finished. Lite Lunch itself has no menu.
- **Ref:** spec 6.4, 6.7

### Food asked about after its meal is over
- **Decided:** Oct 30, 2026
- **What:** At 3:30 PM, "Do they have onion rings today?" reports the match and says lunch is over for today.
- **Ref:** N-44; spec 7.4

### Food found at a finished meal and a later one
- **Decided:** Nov 29, 2026
- **What:** If a food is at a meal that's over and at one still to come, the reply shows only the meal still to come. "Any chicken?" at 3:30 PM gets "Yes: Dinner: Herb-Roasted Chicken" and leaves out lunch.
- **Why:** You chose to show only food the student can still get. The "meal is over" reply above still applies when the only match is at a finished meal.
- **Ref:** M6 step 4b; reply templates

---

## 5. Hours and "is the caf open?"

### "Is the caf open?"
- **Decided:** Oct 24, 2026
- **What:**
  - During a meal: "Yes, lunch is being served until 2:00 PM."
  - Between meals or before the first: closed, plus when the next meal starts ("No, the caf is closed right now. Lunch starts at 11:00 AM.").
  - After the last meal: "No, the caf is closed for the rest of today."
- **Changed:** Nov 29, 2026. "for the rest of today" was added so it doesn't sound closed for good.
- Asking about another day ("Is the caf open tomorrow?") gets that day's hours.
- **Ref:** N-15; spec 7.3; reply templates section 7

### Asking about a meal that hasn't started yet
- **Decided:** Nov 29, 2026
- **What:** "Is dinner open?" at 3 PM gets "Not yet. Dinner is 5:00 to 8:00 PM."
- **Why:** You picked the full serving window because it's a little friendlier than just the start time.
- **Ref:** M6 step 4b; reply templates

### "What are the hours today?" starts with "Today's hours:"
- **Decided:** Nov 29, 2026
- **What:** Today's hours list opens with "Today's hours:", then one meal per line. This is a small exception to the "don't name today" rule, because a bare "Hours:" reads oddly.
- **Ref:** M6 step 4b; reply templates; rule S4

### A meal that's already over
- **Decided:** Oct 24, 2026
- **What:**
  - Say it's over and give the next meal's time (time only, no menu).
  - Between 2:00 and 3:00 PM on a weekday, the next meal is Lite Lunch, with the Lite Lunch note.
  - After the last meal, just say it's over for today. Nothing about tomorrow.
  - At exactly 2:00 PM, lunch is over and Lite Lunch has started.
- **Ref:** N-14; spec 6.4

### Holiday and break hours count as confirmed
- **Decided:** Oct 30, 2026
- **What:** For the pilot, all stored override hours are used as if confirmed, including ones marked `pending_confirmation`. No "not yet confirmed" label. Revisit when the real hours arrive.
- **Why:** "we are just using it for testing purposes."
- **Ref:** N-43; spec 6.5

### Missing hours are named after the list
- **Decided:** Nov 29, 2026
- **What:** If some meals have no hours in the data, the hours reply lists the ones it has, then says "I don't have dinner hours." With no hours at all: "I don't have today's hours." A meal that isn't served that day lists the day's meals by name instead of times.
- **Why:** the old reply left dinner out without saying so, or came out blank.
- **Ref:** spec 6.7 and 7.2; templates A5; PR #38 review

### "How long is lunch open?" gets no "yes"
- **Decided:** Nov 29, 2026
- **What:** "How long is lunch open?" while lunch is on gets "Lunch is being served until 2:00 PM." "Is lunch still open?" keeps its "Yes, ...".
- **Ref:** spec 7.3; templates A6; PR #38 review

### Thanksgiving and Christmas use Fall Break hours
- **Decided:** before Oct 24, 2026
- **What:** Brunch 10:00 to 11:00 AM, dinner 4:00 to 6:00 PM. Marked `user_confirmed_hours` in the data.
- **Ref:** `data/Aggrey_MVP_Data.md` holidays sheet

---

## 6. Food matching

### Matching rules come only from the spec
- **Decided:** Oct 24, 2026
- **What:** Code can't add its own matching rules or synonyms. New synonyms need your approval and go into spec 9.3, the phrase corpus, and the tests in the same pull request.
- **Ref:** N-17; spec 9.3

### Specific matches you signed off
- **Decided:** Oct 24, 2026
- **What:**
  - "burger" and "hamburger" match the patties and Veggie Burger, not the bun.
  - "fries" doesn't match Stir Fry.
  - Egg noodle and green bean matches stay.
  - No "wings" synonym.
- **Ref:** N-40; spec 9.4

### "Not on the menu I have," never "not served"
- **Decided:** Oct 24, 2026 (wording set Nov 29, 2026)
- **What:** A food with no match gets "No wings on the menu I have." Aggrey never claims the caf doesn't serve something.
- **Ref:** spec 10; reply templates section 7

---

## 7. Reply style

### Reply templates approved
- **Decided:** Nov 24 and Nov 29, 2026
- **What:**
  - No emojis. Short, friendly, plain tone, with no exclamation marks.
  - Times look like "5:00 to 8:00 PM."
  - One line per station, alphabetical. A meal with only one station shows no station name.
  - Call it "the caf."
  - A reply about today doesn't name the day. Another day uses the student's word ("tomorrow," "Friday").
  - Give a serving time only when it matters to the question.
  - Menu replies open conversationally ("Right now dinner has ...").
  - Holidays are given as the reason ("It's the Thanksgiving Holiday schedule, so ...").
- **Why:** "i don't like the fact that the day is in the answer," and you wanted time shown only when it's important.
- **Ref:** N-18; `Aggrey_Reply_Templates.md`

### Six more replies approved (B1–B6)
- **Decided:** Nov 29, 2026
- **What:** Claude wrote these from the approved patterns for cases the samples didn't show, and you approved them as written:
  - **B1:** two meals named: "Lunch or dinner?"
  - **B2:** all hours on a holiday: "It's the Thanksgiving Holiday schedule, so the hours are:" then the list.
  - **B3:** food on a holiday menu: "It's the Thanksgiving Holiday schedule. Yes, at dinner they have Beef Stroganoff."
  - **B4:** food found only at finished meals: "Lunch and dinner are over for today."
  - **B5:** lunch asked on a holiday: "It's the Thanksgiving Holiday schedule, so there's no lunch, only brunch and dinner." then the brunch menu.
  - **B6:** "Is the caf open?" on a holiday: "It's the Thanksgiving Holiday schedule, so yes, brunch is being served until 11:00 AM."
- **Ref:** N-18; `Aggrey_Reply_Templates.md` section 8.2; PR #38

### Holiday and break replies always give the reason
- **Decided:** Nov 29, 2026
- **What:** On a holiday or break day, every menu, hours, and "is it open" reply starts with the reason, even a plain hours question. Example: "It's the Labor Day schedule, so brunch is 10:30 AM to 1:30 PM."
- **Why:** Every holiday in the data has different meals or hours, and the reason tells students why there's no breakfast on a Monday.
- **Ref:** rule S11; M6 step 4b

### Holiday menus aren't called "sample" in replies
- **Decided:** Nov 29, 2026
- **What:** No holiday or break reply says "sample menu" or "may change." Replies start with the holiday name instead, for example "It's the Thanksgiving Holiday schedule. At dinner, they have Beef Stroganoff, ..." A test makes sure the words don't come back.
- **Why:** You asked for the "sample and may change" part to be removed from all holiday replies, for now. This replaces the PRD's rule that holiday menus are always labeled as samples. Revisit when a real holiday menu arrives (N-26).
- **Ref:** N-16; spec 6.5; reply templates; PR #38

### Four wording fixes made at approval
- **Decided:** Nov 29, 2026
- **What:**
  1. The help example uses "Do they have pizza today?" instead of wings, because wings aren't in the data.
  2. Not found: "No wings on the menu I have."
  3. 9 PM: "No, the caf is closed for the rest of today."
  4. Several meals: "Lunch (main hot-food): ..."
- **Ref:** reply templates section 7

---

## 8. Spec sign-off

### Intent and Logic Spec approved
- **Decided:** Oct 24, 2026
- **What:** The spec that defines what Aggrey understands and how it answers is approved. Every "Proposed" rule became "Decided." Nine fixes were made first:
  1. "veggies" matches Veggie items.
  2. "sausages" matches Sausage items.
  3. "11-25" keeps its dash so it can be detected.
  4. "May I see the menu?" isn't read as a date.
  5. Filler words ignored: anything, something, food, stuff, you, yall, guys.
  6. A station question with no meal takes its meal from that day's schedule.
  7. A station word that matches no food ("sandwiches") returns that station's menu.
  8. "When does the caf close?" gets times, not yes or no.
  9. The phrase corpus lives at `backend/tests/conversation/phrases.yaml`.
- **Ref:** N-40; spec section 14

---

## 9. Data and database

### Backend reads the database with a read-only role
- **Decided:** Oct 24, 2026
- **What:** FastAPI connects straight to Postgres through the Supabase pooler as `aggrey_readonly`, which can only read. It doesn't use the Supabase client or the secret key. You left the call to the database developer.
- **Why:** The secret key can write and delete data, and the bot only needs to read.
- **Ref:** N-33; `docs/adr/0001-database-access-method.md`

### Changing data needs a version bump
- **Decided:** Oct 26, 2026
- **What:** The seed generator is locked to the dataset version (`mvp_v1_3`). Changing the data means editing the workbook and bumping the version and expected row counts in one reviewed change.
- **Ref:** `db/README.md`

### Full re-sync of data is deferred
- **Decided:** Oct 27, 2026
- **What:** Right now the seed doesn't remove deleted or renamed foods. A full-sync approach will be proposed before the first real menu change (M11).
- **Ref:** roadmap M2 step 6

### Tests never touch Supabase
- **Decided:** Oct 27, 2026
- **What:** Integration tests run against a local Postgres 16 (Docker, port 5439) or the CI Postgres service. They never run against the real Supabase project.
- **Ref:** `README.md`; N-35

---

## 10. Tech stack and tools

### Languages and package managers
- **Decided:** Oct 24, 2026
- **What:** Python 3.13 with `uv`; Node.js 24 with `pnpm`.
- **Ref:** N-34

### Landing page stack
- **Decided:** Oct 24, 2026
- **What:** Next.js 16 with the App Router, CSS Modules, strict TypeScript, ESLint, and Prettier. The page uses only README copy until branding (N-09) and privacy (N-10) are answered.
- **Ref:** roadmap M8 step 1

### Code-quality tools
- **Decided:** Oct 24, 2026
- **What:** ruff for lint and format, mypy in strict mode, pytest, pre-commit hooks, and weekly Dependabot updates.
- **Ref:** `backend/pyproject.toml`; `.pre-commit-config.yaml`

---

## 11. Repo and team

### Official repo is private
- **Decided:** Oct 24, 2026
- **What:** `jaameyaw/aggrey` is the official repo, and it's private.
- **Ref:** N-01

### Repo moved out of OneDrive
- **Decided:** Oct 24, 2026
- **What:** The working copy lives at `C:\dev\aggrey`, with GitHub as the backup. At first you kept it in OneDrive, then moved it the same day after venv problems.
- **Ref:** N-31

### Folder layout
- **Decided:** Oct 24, 2026
- **What:** `backend/`, `frontend/` (not `web/`), `db/`, `data/`, `docs/`.
- **Ref:** N-32

### Two developers, one approval per pull request
- **Decided:** Oct 24, 2026
- **What:** You lead and have final say on product. A second developer owns the database work (M1, M2). Every pull request needs green CI and one approval from the other developer. You merge pull requests yourself.
- **Ref:** N-39; `CONTRIBUTING.md`

### Branch protection by agreement
- **Decided:** Nov 29, 2026
- **What:** No paid GitHub plan. On a free private repo, GitHub can't force "pull requests only," so both developers follow the rule by agreement.
- **Ref:** roadmap M0 step 8

### Git habits
- **Decided:** Oct 24, 2026
- **What:** Change `main` only through pull requests. Use Conventional Commits (`feat:`, `fix:`, `docs:`). Use short branches named by module (`m5/...`, `ms/...`). Mention roadmap IDs in pull requests.
- **Ref:** roadmap 3.1; `CONTRIBUTING.md`

### M6 is built in small pull requests
- **Decided:** Nov 29, 2026
- **What:** The conversation layer goes in one step at a time: phrase corpus (PR #33), interpreter (PR #35), context store (PR #36), deciding the answer (PR #37), then reply wording, the intro, and the full message handler (PR #38). Step 4 is split in two. 4a works out the answer as facts with no wording; 4b writes the reply wording, the intro, and the end-to-end tests.
- **Why:** Step 4 was the biggest piece of M6, and smaller pull requests are easier to review.
- **Ref:** roadmap M6

---

## Please confirm

Claude suggested or assumed these, and you never said yes outright. Change any that are wrong, or reply "all fine."

- [ ] **Rate limit details (N-21):** the 60 seconds is a rolling window, only one warning is sent, and ignored texts still count (so a looping bot stays blocked).
- [ ] **Intent rename (N-11):** the internal name `opt_out` became `carrier_keyword`, since it covers START (opting back in) as well as opting out.
- [ ] **Not-found wording (N-18):** "No wings on the menu I have." rather than "I don't see wings on the menu."
- [ ] **Station names (N-18):** station names come straight from the data ("Grill / sandwich"), with no nicer display name like "the grill."
- [ ] **10-minute edge (N-20):** an answer at exactly 10 minutes still counts; one second later, it's read as a new message.
- [ ] **Bad hours data (M4):** if two meal times overlap in the data, Aggrey treats it as a data error and doesn't pick one.

---

## Still to decide

**Accounts**
- **N-02:** Supabase project region and who owns the account.
- **N-03:** Upgrade Sendblue to the AI Agent plan before the pilot (the free account, number, and keys are done).
- **N-11 follow-up:** Ask Sendblue support whether they text a reply to STOP and START, and whether they answer HELP.
- **N-04:** Render account and plan.
- **N-05:** Vercel account.
- **N-06:** Custom domain, or the default Vercel URL?
- **N-07:** Which error-tracking and uptime tool?

**Permissions and legal**
- **N-08:** Written permission from the college or dining provider.
- **N-09:** Can the page use the college name, logo, or colors?
- **N-10:** Privacy notice and terms: who writes them, and does the school need to approve them?

**Data from the dining manager**
- **N-23:** Does the menu really repeat every week?
- **N-25:** Hours for virtual classes, reading day, and exams (Nov 30 to Dec 12, 2026).
- **N-26:** A real holiday dinner menu, if one exists.
- **N-27:** A Lite Lunch menu, or confirm there isn't one.
- **N-28:** Summer dates and hours, or the pilot end date.
- **N-29:** Who supplies the 2027–2028 calendar, and when?
- **N-30:** Who reports menu and hours changes, and how?

**Engineering and pilot**
- **N-24:** Pay for an always-on Render instance?
- **N-35:** Does the database developer have Docker?
- **N-36:** One environment, or staging plus production?
- **N-38:** Pilot testers, how many, start date, and length.

---

## Docs that are out of date

These still describe an old decision. Fix them in a separate pull request.

- **PRD** section 8: lunch still asks for a station (N-42) and says provisional hours must be labeled (N-43). Section 10 item 1 still lists date phrases as open (N-13).
- **Architecture doc:** section 7 mentions waiting for a station choice (N-42). Sections 8–9 still use the Supabase secret key (N-33). Section 11 lists date phrases as open (N-13).
- **Schema doc** section 20: says virtual-period hours must be labeled provisional (N-43).
- **Spec** 7.3: 9 PM reply still says "No, the caf is closed." without "for the rest of today."
- **Roadmap:**
  - MS status says items are still pending (none are).
  - N-40's answer says N-11, N-18, N-20, N-22, and N-41 to N-44 "stay open" (all are answered now).
  - Section 2 item 9 still says `opt_out`.
  - M0 progress says N-31 was deferred.
  - M3 step 4 lists `search_food` (removed).
  - M4 status says labeling waits on N-43 and that normalization stays in M6 (it moved to M5).
- **PRD and schema doc:** still say holiday menus must be labeled as samples (changed Nov 29, 2026).
- **Frontend:** `package.json` allows Node 20.9+ while the decision is Node 24. The sample question "Do they have wings today?" in `sampleQuestions.ts` and the README leads to a not-found reply.

---

## Known issues to fix after PR #38

Found in the PR #38 code review (Nov 29, 2026). None blocks the pilot. Fix them in one follow-up pull request, with a test for each.

**Replies students see**
- [ ] **Food on another day doesn't name the day.** "Any chicken tomorrow?" on Sunday gets "Yes:" then a list, with no "tomorrow". When it's today, the meal being served isn't marked "right now". (`formatter.py`, multi-meal food list)
- [ ] **Some holiday replies skip the reason.** On override days, the closed-for-today, which-meal, Lite Lunch, no-menu, unknown-station, and skip-Lite-Lunch replies don't start with "It's the \<name\> schedule". Example: "Tomorrow: brunch or dinner?" the day before Thanksgiving. Templates A4 says every reply should.
- [ ] **Two "so"s in one sentence.** Thanksgiving 3 PM, "What time is brunch?" gets "It's the Thanksgiving Holiday schedule, so brunch was 10:00 to 11:00 AM, so it's over for today." Fix: give the reason as its own sentence.

**Only when something fails**
- [ ] **Database outage loses the pending question.** A student answers "dinner" to "Tomorrow: breakfast, lunch, or dinner?" while the database is down. Their retry then gets today's dinner, not tomorrow's. (`handler.py`: the context is taken before the answer succeeds.)
- [ ] **A new number can miss the intro.** The number is marked as seen before the reply is built. If building the reply raises an unexpected error, the intro is never sent. (`handler.py`: `first_time` runs too early.)
