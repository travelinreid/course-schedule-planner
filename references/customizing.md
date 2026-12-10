# Adapting to other schools and situations

## Calendar shapes

| Situation | How to model it |
|---|---|
| Semesters | `term` start and end, breaks and holidays from the academic calendar |
| Quarters or trimesters | Same, with that quarter's dates. Build one project per term. |
| Half-term (mini-mester) courses | Give each course its own `first`/`until`, and set `halves.split` to a date between the halves |
| Block plans (one course at a time) | Conflicts don't arise within a block. Use one project per block, or skip this tool. |
| Different calendars within one university (business, law, medicine) | Use each course's real `first`/`until`, and add a note telling the student to check that school's breaks |
| Weekend classes | Add `SA`/`SU` to `days` |
| Evening classes | Widen `day_window`, for example `["08:00", "22:00"]` |
| Biweekly labs, or classes that meet only some weeks | The engine assumes weekly meetings. Model them as weekly, which is the safe assumption for conflicts, and say so in `note`. |
| Async online courses | Leave them out of `courses.json` and mention them in a note. They can't conflict. |

## Students who aren't auditing

The original project was for a fellow auditing courses, where enrolment caps and prerequisites didn't matter. For credit-seeking students, add what matters to them:

- prerequisites, co-requisites and permission requirements go in each course's `note`, and into the rationale when they decide whether an option is realistic
- required vs. elective usually makes the best purpose labels
- credit totals matter more, so set `credits_note` to their full-load threshold
- seat availability changes daily; mention it in notes rather than baking it into options

## Several students at once

Build one project folder per student. A cohort (for example, a group of fellows) can share one `config.json` for term dates, commitments and travel. Copy it into each project, then each student brings their own `courses.json` and `options.json`.

## Changing the look

`assets/template.html` holds all styling at the top of each section. Its colours are CSS variables: `--blue` for the header band and buttons, `--maize` for highlights, `--kwf` for the hatch pattern on commitments. To restyle for another school, change those values. Keep text plainly dark on light, and check both light and dark themes. Purpose colours come from `lenses` in `config.json`, so no template edit is needed for those.

## What the page does

- **Contact sheet:** one card per option, each with a mini week, its courses, and hours, free days and schools. Filter by load, and switch halves of the term if `halves` is set.
- **Option detail:** a full-size week and a day-by-day list on phones. Also stats, the rationale, flags, open time, and courses that could be added without a clash.
- **Conflict checker:** a matrix of every pair, grouped by meeting days. Click a course to pin it. A live week view shows pinned courses, and hovering shows a dashed preview of where a course would land. Lists show what still fits, what is tight, and what is ruled out, each with its reason.
- **Notes and course table:** purpose labels can be changed in the table, and the change is saved in that browser.
