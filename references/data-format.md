# Project files

A project is a folder with `config.json`, `courses.json` and `options.json`. `planner.py build` adds `index.html`. Times are 24-hour `HH:MM`, dates are `YYYY-MM-DD`, and days are two-letter codes `MO TU WE TH FR SA SU`. Days can be given as a space-separated string or as a list.

## courses.json

A list with one record per section:

```json
{
  "id": "STAT220",
  "code": "STAT 220",
  "title": "Introduction to Statistics",
  "short": "Intro Statistics",
  "credits": 4,
  "instructor": "Rivera, Ana",
  "school": "Arts & Sciences",
  "lens": "core",
  "first": "2027-01-13",
  "until": "2027-05-01",
  "note": "Lab section to be chosen at registration",
  "meetings": [
    {"days": "MO WE FR", "start": "09:00", "end": "09:50", "place": "Lecture Hall 1", "bldg": "LH", "zone": "east"},
    {"days": "TU", "start": "14:00", "end": "14:50", "place": "Math 104", "bldg": "MATH", "zone": "east"}
  ]
}
```

| Field | Required | Notes |
|---|---|---|
| `id` | yes | Unique, no spaces. Two sections of one course need different ids (`ART150A`, `ART150B`). |
| `code` | no | Shown everywhere; defaults to `id`. Include the section when it distinguishes alternatives. |
| `title` | strongly advised | Full title, including the topic for special-topics courses. |
| `short` | no | Fits inside calendar blocks and chips; defaults to `title`. Aim for 30 characters or fewer. |
| `credits` | no | A number, or `null` if unknown. |
| `instructor`, `school`, `note` | no | Shown in the table. `school` drives the "schools" count. |
| `lens` | no | One of the `lenses` ids in config; defaults to the first lens. |
| `first`, `until` | no | First and last class dates; default to the term dates. Courses ending before `halves.split` count as the first half, and courses starting after it count as the second. |
| `meetings` | yes | One per distinct weekly pattern. |

Meeting fields:

| Field | Notes |
|---|---|
| `days`, `start`, `end` | required |
| `place` | What students would recognise, such as "2440 A&AB". |
| `bldg` | A short key used for travel lookups. Defaults to the last word of `place`. Same `bldg` means 0 minutes of travel. |
| `zone` | An area id from `travel.zones`, or `remote` (no travel), or `unknown` (room not known; transfers next to it get flagged). |

## config.json

```json
{
  "page_title": "Winter 2027 audit options",
  "title": "Winter 2027: ten schedules that fit",
  "intro": "One or two sentences on what was checked.",
  "term": {"start": "2027-01-13", "end": "2027-04-27",
           "holidays": ["2027-01-18"],
           "breaks": [{"name": "Spring break", "start": "2027-03-06", "end": "2027-03-14"}]},
  "away": [{"name": "Trip", "start": "2027-03-04", "end": "2027-03-14"}],
  "days": ["MO", "TU", "WE", "TH", "FR"],
  "day_window": ["08:00", "21:00"],
  "halves": {"split": "2027-03-10",
             "labels": ["Before the trip · Jan 13–Mar 3", "After the break · Mar 15–Apr 27"],
             "short": ["Before the trip", "After the break"]},
  "commitments": [{"id": "SEM", "label": "Seminar", "days": "TU TH", "start": "16:30", "end": "19:00",
                   "place": "Wallace House", "bldg": "WALLACE", "zone": "C",
                   "travel_from_zone": {"C": 25, "N": 35}}],
  "alternatives": [["ART150A", "ART150B"]],
  "lenses": [{"id": "core", "label": "Required", "color": "#1f5aa6", "dark": "#5d95db"}],
  "load_labels": {"Middle": "In between"},
  "open_time": {"label": "Open time for training", "morning_if_first_after": "10:30", "afternoon_if_last_before": "14:00"},
  "credits_note": "15 is a typical full load",
  "travel": {"grace_min": 10, "grace_label": "Michigan Time", "unknown_gap": 30,
             "zones": {"C": {"name": "Central Campus", "within": 12},
                       "N": {"name": "North Campus", "within": 8, "say": "North Campus"}},
             "between": {"C|N": 30},
             "pairs": [["NQ", "USB", 10]]},
  "notes": [{"h": "Heading that states the point", "p": "Two or three sentences."}],
  "sources": "Sources: ..."
}
```

| Key | Notes |
|---|---|
| `term` | Required. Holidays and breaks remove class dates from session counts. |
| `away` | Optional. Sessions inside these windows count as lost, and losing a course's final session gets flagged. |
| `days` | Weekdays drawn on the page. Add `SA`/`SU` for weekend classes. |
| `day_window` | Hours drawn on the calendars. Widen it for evening classes. |
| `halves` | Optional. Omit it for single-length terms and the part-of-term toggle disappears. |
| `commitments` | Fixed weekly blocks. Same meeting fields as courses, plus `label`, optional `first`/`until`, and `travel_from_zone` (minutes to reach it from each zone, which overrides the zone defaults). |
| `alternatives` | Groups of course ids that are sections of one course. Pinning one rules out the others. |
| `lenses` | Purpose categories with a light-mode and a dark-mode colour. Three to five work best. |
| `load_labels` | Display names for option `load` values. |
| `open_time` | Label and thresholds for the "open time" chips under each option. |
| `travel` | See travel-and-campus.md. |
| `notes` | Shown under "What shapes every option". Courses blocked by commitments get a note added automatically. |

## options.json

```json
[
  {"key": "balanced", "load": "Middle", "name": "One for the head, one for the hands",
   "ids": ["COMM458", "PSYCH711", "ARTDES430"],
   "why": "Three to six sentences: what's in it, what the week feels like, and the catch."}
]
```

`key` must be unique and contain no spaces. The page opens on the fourth option, or the last one if there are fewer than four.
