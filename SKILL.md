---
name: course-schedule-planner
description: Turn a shortlist of course sections into conflict-checked schedule options and an interactive page with week grids and a conflict checker. Use when choosing classes to take or audit.
---

# Course schedule planner

This skill helps a student go from "here are the classes I'm considering" to a page they can explore:

- several complete schedules at different loads, each drawn as a week grid with its reasoning
- a conflict checker where pinning a course shows what it rules out, and a week view that updates live
- notes on the constraints (breaks, time away, commute rules) and a table of every course

The engine (`scripts/planner.py`) does all the time arithmetic, so conflicts are computed and never eyeballed. Your job is the conversation: getting good data, understanding what the student wants, and writing schedule options worth comparing.

`examples/umich-kwf-winter-2027/` is a complete real project (a Knight-Wallace fellow auditing at the University of Michigan). `examples/sample-csv/` is a small fictional one that shows lectures with separate lab or discussion meetings, two sections of one course, and a part-time job. Open either project's `index.html` to see the finished product.

## Workflow

### 1. Understand the student (references/intake.md)

Before touching data, learn what a good semester looks like for this person. Ask only what you can't infer, in one or two short rounds:

- What load range are they weighing (a minimum, a maximum, and what counts as "full")?
- What is fixed every week: a job, practice, a seminar, childcare, commuting days?
- Any dates away (trips, conferences, games, fieldwork)?
- How do they get around campus, and how is it laid out?
- What are they choosing between? Use their categories as the purpose labels, such as required versus elective, major versus curiosity, or thesis versus skill versus making.
- What should the week protect (free mornings for training, a day off, evenings)?
- Are they taking courses for credit or auditing? For auditors, prerequisites and seat counts often don't matter, so ask before flagging them.

### 2. Get the schedule data (references/getting-schedule-data.md)

Help them pick the easiest route for their school:

1. a calendar export (.ics) from a schedule builder or calendar app
2. a spreadsheet filled in from `assets/courses_template.csv`
3. text copied from the class-search pages, or screenshots of section tables, which you transcribe

Then:

```
python3 scripts/import_courses.py SOURCE... --out PROJECT/courses.json --config PROJECT/config.json
```

The importer's warnings say what's missing. Titles, credits, purpose labels and a zone for every meeting all matter. Ask the student for anything you can't confirm. Don't guess at course titles or topics: special-topics numbers change every term, and a wrong title quietly corrupts every rationale downstream. If titles really are unavailable, say so plainly and carry on with codes.

When several patterns are merged into one course, decide with the student: a lecture plus a lab is one course with two meetings, while two alternative sections are two courses listed under `alternatives`.

### 3. Fill in the calendar and campus (config.json, references/data-format.md)

- **Term dates, holidays and breaks** come from the school's official academic calendar. Look them up and cite the source. Some professional schools (business, law, social work, medicine) keep their own calendars, so check those for any course they teach.
- **Half-terms:** if any courses run only part of the term, set `halves.split` to a date between the two halves (or around time away), so the page can show both halves.
- **Commitments:** every fixed weekly block. A course that overlaps one, or can't be reached from it in time, is removed automatically and explained on the page.
- **Travel:** zones for campus areas, minutes within and between zones, and specific building pairs. Any grace convention goes in `grace_min`, for example classes that start 10 minutes late (references/travel-and-campus.md). These are estimates, so say so on the page.
- **Purpose labels (`lenses`):** the student's own categories, 3 to 5 of them, each with a colour.

### 4. Check, then explore

```
python3 scripts/planner.py check  PROJECT     # errors, blocked courses, each option's issues
python3 scripts/planner.py pairs  PROJECT     # every clash and tight transfer, with reasons
python3 scripts/planner.py combos PROJECT --size 4 [--must ID ...] [--avoid ID ...]
```

Fix every ERROR. Read `pairs` to learn the shape of the shortlist: which courses are mutually exclusive, which transfers are tight, which half-term pairs share a slot. Use `combos` to find feasible sets rather than hand-checking.

### 5. Write the options (options.json)

Write 6 to 10 options spread across the load range, each with a distinct idea behind it. Useful axes:

- **Load:** minimum, in between, full.
- **Breadth vs. depth:** one course per department or school, or several in one domain.
- **Purpose:** everything serving the main goal, a mix of one per purpose, or branching into skills or courses taken for fun.
- **Shape of the week:** two-day weeks, nothing before noon, Fridays off, front-loading half-term courses before a busy stretch.

Each option needs a `key`, `load`, `name`, `ids` and `why`. Write the `why` in plain prose of 3 to 6 sentences. Name the courses by title, say what the week feels like (long days, free days, trips across campus), and name the trade-off or catch: tight transfers, a final session lost to time away, a prerequisite worth asking about. Keep every claim checkable against the data, and run `check` after editing.

### 6. Build and deliver

```
python3 scripts/planner.py build PROJECT          # writes PROJECT/index.html
```

The page is a single self-contained HTML file. It uses Google Fonts when online and falls back to system fonts otherwise. If you can, render it and look at it before handing it over.

How to hand it over:

- If you can publish artifacts, publish the HTML as an artifact.
- Otherwise, give the student the file to open in a browser.
- Mention that the purpose labels can be changed in the table and the change persists in their browser.

### 7. Iterate

Students come back with "add this section" (often as a screenshot), "I dropped that one", or "what if I kept Fridays free?" Update `courses.json`, `config.json` or `options.json`, run `check`, and rebuild. Don't edit the generated HTML by hand. If a new course is added mid-conversation, also say which existing options it fits into (the `could add` lines from `check`).

## Things to get right

- **Only computed conflicts.** Never assert that two courses fit, or don't, without the engine's say-so.
- **Unknowns stay visible.** Missing rooms (`zone: "unknown"`), remote meetings (`zone: "remote"`), missing credits and assumed dates should show up as flags or notes, never be silently filled in.
- **The student's world, not yours.** Use their purpose labels, their idea of a full load, and their priorities. Don't add warnings they've told you don't matter.
- **Privacy.** The page describes someone's week. Artifacts are private until shared. If they plan to share it, ask whether to strip notes about time away or personal commitments.

## Files

- `scripts/planner.py`: the engine (check, pairs, combos, build). Python 3.9+, standard library only.
- `scripts/import_courses.py`: converts .ics or .csv to a draft `courses.json` and a starter `config.json`.
- `assets/template.html`: the page. All text and settings come from the project data.
- `assets/courses_template.csv`: a spreadsheet layout for manual entry, with one row per meeting.
- `references/intake.md`: questions to ask, with why each matters.
- `references/getting-schedule-data.md`: routes to the data at different schools.
- `references/data-format.md`: every field in the three project files.
- `references/travel-and-campus.md`: estimating travel times and grace periods.
- `references/customizing.md`: quarters, block plans, weekend classes, async courses, and changing the look.
