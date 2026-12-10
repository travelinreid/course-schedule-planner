# Getting the schedule data

The planner needs, for every section the student is considering:

| Needed | Why | Nice to have |
|---|---|---|
| Course code and section | identifies it; two sections of one course are separate entries | instructor |
| Title (and topic, for special-topics numbers) | every rationale and label uses it | credits |
| Meeting days, start and end times, for every meeting (lecture, lab, discussion) | conflicts | school or department |
| Building or room for each meeting | travel time between classes | notes (prerequisites, permission needed) |
| First and last class dates, if not the full term | half-term courses, time away | |

Schools publish this in different tools, so offer the student the routes below, easiest first. Mixing routes is fine: an .ics export for times plus a pasted list for titles is a common combination.

## Route 1: a calendar export (.ics)

Many schedule-building tools and student portals can export a draft or registered schedule as a calendar file. Look for buttons labelled **Export**, **Download**, **Add to calendar**, **iCal**, **.ics** or **Sync to Google/Outlook**.

Worked example, University of Michigan: the Atlas Schedule Builder (atlas.ai.umich.edu) lets a student add sections to a schedule and export it as `.ics`. That export carries the code, meeting type, days, times, room and dates, but not titles. The student then copied the course list from the same tool, which has titles, instructors and credits, and pasted it in as text. Combining the two gave complete data.

Things to know about .ics exports:

- They often repeat events. The importer removes exact duplicates.
- A course with two meeting patterns (lecture plus lab, or two blocks on one day) arrives as several events. The importer merges events with the same code into one course and tells you. Confirm with the student whether these are parts of one course or alternative sections. Alternatives should be split into separate courses and listed under `alternatives`.
- The `UNTIL` date is sometimes a day after the last class. That's harmless.
- Titles are often missing or reduced to a meeting type ("Laboratory"). Get titles another way.
- If times end in `Z` they're in UTC. Convert them to local time.

If the student has already put their classes into Google Calendar, Outlook or Apple Calendar, they can export that calendar as .ics too.

Run: `python3 scripts/import_courses.py schedule.ics --out PROJECT/courses.json --config PROJECT/config.json`

## Route 2: a spreadsheet

Give the student `assets/courses_template.csv` and ask them to fill it in from their school's class search, one row per meeting. A lecture with a separate discussion section is two rows with the same code. The importer accepts days as `MWF`, `TTh`, `TR`, `Mon/Wed` or `MO WE`, and times as `14:10` or `2:10 PM`.

This route works at any school and is the most reliable when the school's tools can't export. It's also the best route when the student wants to keep editing the shortlist themselves.

Run: `python3 scripts/import_courses.py shortlist.csv --out PROJECT/courses.json --config PROJECT/config.json`

## Route 3: copy and paste, or screenshots

Most class-search pages show a table of sections (status, days, times, room, instructor). The student can:

- select the results and paste the text into the chat, or
- take screenshots of each course's section table.

You transcribe these into the CSV layout (or straight into `courses.json`) and read it back for them to confirm. Check every time and day as you go. Screenshots of a "course sections" page often list several sections. Ask which ones are real options, and list them under `alternatives`.

## Route 4: public pages on the web

Many schools publish class schedules and course guides publicly. If you can browse, you can look up titles and descriptions to fill gaps. Some catalog sites block automated access. If a page won't load, ask the student to paste it rather than retrying.

## Also gather

- **The academic calendar:** term start and end, holidays with no classes, and breaks, from the registrar's official page. Professional schools often keep their own.
- **A campus map**, or the student's sense of distances, for the travel section of config.json.
- **The student's fixed commitments** and any dates away.

## Typical gaps and what to do

| Gap | Do this |
|---|---|
| No titles | Ask for the course list from the same tool, or the catalog page. Don't guess. |
| Room "TBA", "ARR", "N/A" | Set zone `unknown`. Transfers next to it get flagged as unknowable. |
| Online or remote | Set zone `remote`. Travel time is 0, from wherever they are. |
| Asynchronous online course with no meeting time | Leave it out of courses.json and mention it in a note. It can't conflict. |
| Credits missing | Leave `credits` as null. The page shows "+ 1 unlisted". |
| Dates missing | Leave `first`/`until` out, so the course runs the full term. Say in a note that dates were assumed. |
