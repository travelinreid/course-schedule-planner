# Course schedule planner

A skill for Claude that turns a shortlist of class sections into a set of schedules you can actually compare. It checks for overlaps, travel time between buildings, fixed weekly commitments and time away, then builds an interactive page with:

- **ten or so complete schedules** at different loads (minimum, in between, full), each drawn as a week grid with the reasoning behind it
- **a conflict checker**: pin a course and see what it rules out and why, with a live week view beside the matrix and a dashed preview of where a course would land before you add it
- **the constraints spelled out**: breaks, half-term courses, commute rules, and courses that can't fit at all

![Ten schedules shown as small week grids](docs/options.png)

![Conflict checker with the live week view](docs/checker.png)

It was built for a cohort of journalism fellows auditing classes at the University of Michigan, but nothing in it is specific to Michigan or to auditing. The school, term dates, campus layout and purpose categories all live in one config file.

## Using it with Claude

1. **Install the skill.**
   - **Claude apps:** download this repository as a ZIP. Make sure the ZIP has the `course-schedule-planner` folder at its root. Then upload it under *Customize › Skills*. See Anthropic's help article "Use skills in Claude" for the current steps. Skills need code execution turned on.
   - **Claude Code:** clone or copy this folder into `~/.claude/skills/course-schedule-planner`.
2. **Start a conversation**, for example: *"Help me plan my spring schedule. Here's my shortlist."* Attach whatever you have (see below). Claude will ask a few questions about your load, fixed commitments, time away, and how you get around campus.
3. **Get your page.** Claude builds the schedules and the interactive page, then keeps updating it as you add sections, drop courses, or change what you're optimizing for.

## Getting your course data

Claude needs each section's days, times, building, and dates (if it isn't full-term), plus titles. Pick whichever is easiest at your school:

| Route | Good when |
|---|---|
| **Calendar export (.ics)** from your school's schedule builder or student portal (look for *Export*, *Add to calendar* or *iCal*) | Your school's tools have an export button. At Michigan, Atlas Schedule Builder exports .ics. |
| **Spreadsheet** using [`assets/courses_template.csv`](assets/courses_template.csv), one row per meeting | Always works; best if you want to keep editing the list yourself |
| **Copy and paste** the class-search results, or **screenshots** of section tables | Quick; Claude transcribes them and reads them back for you to check |

Calendar exports usually lack course titles, so pair one with a pasted course list. You'll also want your school's academic calendar (breaks and holidays) and your weekly commitments. Details are in [`references/getting-schedule-data.md`](references/getting-schedule-data.md).

## Running it without Claude

The engine is plain Python (3.9+, no packages to install):

```bash
# 1. draft the course list from an export or spreadsheet, plus a starter config
python3 scripts/import_courses.py my-schedule.ics --out myterm/courses.json --config myterm/config.json

# 2. fill in titles, zones, term dates and commitments (see references/data-format.md), then
python3 scripts/planner.py check  myterm          # errors, blocked courses, each option's issues
python3 scripts/planner.py pairs  myterm          # every clash and tight transfer
python3 scripts/planner.py combos myterm --size 4 # conflict-free sets, most free days first

# 3. write myterm/options.json (see the examples), then
python3 scripts/planner.py build  myterm          # writes myterm/index.html
```

Open `index.html` in any browser. It's a single self-contained file.

## What's here

```
SKILL.md                      instructions Claude follows
scripts/planner.py            conflict engine and page builder
scripts/import_courses.py     .ics / .csv → draft courses.json and config.json
assets/template.html          the interactive page
assets/courses_template.csv   spreadsheet layout for manual entry
references/                   intake questions, data routes, file formats, travel times, customizing
examples/umich-kwf-winter-2027/   a real project: 26 sections, half-term courses, a trip, a fixed seminar
examples/sample-csv/              a small fictional campus: labs and discussions, two sections of one course, a part-time job
```

## How conflicts are judged

- **Clash:** the times overlap, or there isn't time to get from one building to the next, or the two are sections of the same course.
- **Tight:** you can make it only if class lets out on time (or the school has a grace convention, such as U-M's ten-minute "Michigan Time").
- **Same slot, different part of term:** the times overlap on paper, but one course ends before the other starts.
- Courses that collide with a fixed commitment are dropped automatically, with the reason shown on the page.

Travel times are estimates you set per campus area and per building pair. See [`references/travel-and-campus.md`](references/travel-and-campus.md).

## Limits

- Meetings are assumed to be weekly. For biweekly labs, model them as weekly, which is the safe assumption for conflicts.
- Asynchronous online courses have no meeting time, so they're left out of the grid. Mention them in a note.
- Seat counts and prerequisites aren't checked. Put them in course notes if they matter to you.

## License

MIT. See [LICENSE](LICENSE).
