#!/usr/bin/env python3
"""Turn a calendar export (.ics) or a spreadsheet (.csv) into a draft courses.json.

Usage:
  import_courses.py SOURCE [SOURCE ...] --out PROJECT/courses.json [--config PROJECT/config.json]

  SOURCE  an .ics file (from a schedule builder or calendar app) or a .csv file
          laid out like assets/courses_template.csv (one row per meeting).
  --config  also write a starter config.json (term dates guessed from the courses) if none exists.

The output is a draft. Fill in what the source didn't carry (titles, credits, zones, purpose),
then run planner.py check.
"""
import argparse, csv, datetime as dt, json, os, re, sys

DAY_RE = re.compile(r'\b(MO|TU|WE|TH|FR|SA|SU)\b')
WORD_DAYS = {'m': 'MO', 'mo': 'MO', 'mon': 'MO', 'monday': 'MO', 't': 'TU', 'tu': 'TU', 'tue': 'TU', 'tues': 'TU', 'tuesday': 'TU',
             'w': 'WE', 'we': 'WE', 'wed': 'WE', 'wednesday': 'WE', 'th': 'TH', 'r': 'TH', 'thu': 'TH', 'thur': 'TH', 'thurs': 'TH',
             'thursday': 'TH', 'f': 'FR', 'fr': 'FR', 'fri': 'FR', 'friday': 'FR', 'sa': 'SA', 'sat': 'SA', 'saturday': 'SA',
             'su': 'SU', 'sun': 'SU', 'sunday': 'SU'}


def slug(code):
    return re.sub(r'[^A-Za-z0-9]', '', code).upper() or 'COURSE'


def parse_days(s):
    """Accepts 'MO WE', 'MWF', 'TTh', 'Tue/Thu', 'Mon, Wed'."""
    s = s.strip()
    if DAY_RE.search(s.upper()) and ' ' in s or s.upper() in ('MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'):
        return ' '.join(DAY_RE.findall(s.upper()))
    parts = [p for p in re.split(r'[\s,/&+-]+', s.lower()) if p]
    if len(parts) > 1 or parts and parts[0] in WORD_DAYS:
        return ' '.join(WORD_DAYS[p] for p in parts if p in WORD_DAYS)
    out, i, x = [], 0, s.lower()            # compact forms: MWF, TTh, TR, MTWRF
    while i < len(x):
        if x.startswith('th', i):
            out.append('TH'); i += 2
        elif x.startswith('su', i):
            out.append('SU'); i += 2
        elif x.startswith('sa', i):
            out.append('SA'); i += 2
        else:
            out.append({'m': 'MO', 't': 'TU', 'w': 'WE', 'r': 'TH', 'f': 'FR'}.get(x[i], '?')); i += 1
    return ' '.join(out)


def parse_time(s):
    """'14:10', '2:10 PM', '2:10pm', '1410' -> '14:10'."""
    s = s.strip().lower().replace('.', '')
    m = re.fullmatch(r'(\d{1,2}):?(\d{2})?\s*(am|pm|a|p)?', s)
    if not m:
        raise ValueError(f"can't read time {s!r}")
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap and ap[0] == 'p' and h < 12:
        h += 12
    if ap and ap[0] == 'a' and h == 12:
        h = 0
    return f"{h:02d}:{mi:02d}"


# ---------------- ICS ----------------
def unfold(text):
    return re.sub(r'\r?\n[ \t]', '', text)


def ics_events(path):
    text = unfold(open(path, encoding='utf-8', errors='replace').read())
    for block in text.split('BEGIN:VEVENT')[1:]:
        block = block.split('END:VEVENT')[0]
        ev = {}
        for line in block.splitlines():
            if ':' not in line:
                continue
            k, v = line.split(':', 1)
            name, _, params = k.partition(';')
            ev[name.upper()] = (v.strip(), params)
        yield ev


def ics_dt(val):
    v, params = val
    if 'Z' in v:
        print(f"  note: {v} is in UTC; times may need shifting to local time", file=sys.stderr)
    v = v.rstrip('Z')
    d = dt.datetime.strptime(v[:15], '%Y%m%dT%H%M%S') if 'T' in v else dt.datetime.strptime(v[:8], '%Y%m%d')
    return d


def from_ics(path, warn):
    seen, courses = set(), {}
    for ev in ics_events(path):
        summ = ev.get('SUMMARY', ('', ''))[0]
        if 'DTSTART' not in ev or 'DTEND' not in ev:
            continue
        s, e = ics_dt(ev['DTSTART']), ics_dt(ev['DTEND'])
        rr = dict(p.split('=', 1) for p in ev.get('RRULE', ('', ''))[0].split(';') if '=' in p)
        days = ' '.join(rr.get('BYDAY', '').split(',')) if rr.get('BYDAY') else ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'][s.weekday()]
        if not rr:
            warn.append(f"{summ}: single event with no weekly repeat; treated as weekly on {days}")
        until = rr.get('UNTIL', '')[:8]
        until = f"{until[:4]}-{until[4:6]}-{until[6:8]}" if until else s.date().isoformat()
        loc = ev.get('LOCATION', ('', ''))[0].replace('\\,', ',')
        desc = ev.get('DESCRIPTION', ('', ''))[0].strip()
        key = (summ, s.time(), e.time(), days, loc, until)
        if key in seen:
            continue
        seen.add(key)
        code = summ.split(' - ')[0].strip()
        code = re.sub(r'^([A-Za-z&]+)\s*(\d)', r'\1 \2', code)
        cid = slug(code)
        c = courses.setdefault(cid, dict(id=cid, code=code, title=desc or code, short=desc or code, credits=None,
                                         instructor='', school='', lens='', first=s.date().isoformat(), until=until,
                                         meetings=[], note='', kind=summ[len(code):].strip(' -')))
        c['first'] = min(c['first'], s.date().isoformat())
        c['until'] = max(c['until'], until)
        loc_kind = loc.upper()
        zone = 'remote' if 'REMOTE' in loc_kind or 'ONLINE' in loc_kind else ('unknown' if loc_kind in ('', 'ARR', 'TBA', 'N/A') else '')
        c['meetings'].append(dict(days=days, start=s.strftime('%H:%M'), end=e.strftime('%H:%M'), place=loc,
                                  bldg='' if zone else (loc.split()[-1] if loc else ''), zone=zone))
    for c in courses.values():
        if len(c['meetings']) > 1:
            warn.append(f"{c['code']}: {len(c['meetings'])} meeting patterns merged into one course; if these are "
                        "alternative sections, split them and list them under config 'alternatives'")
        c.pop('kind', None)
    return list(courses.values())


# ---------------- CSV ----------------
def from_csv(path, warn):
    courses = {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            row = {k.strip().lower(): (v or '').strip() for k, v in row.items() if k}
            if not row.get('code') and not row.get('id'):
                continue
            code = row.get('code') or row['id']
            cid = row.get('id') or slug(code + (('-' + row['section']) if row.get('section') else ''))
            try:
                meeting = dict(days=parse_days(row['days']), start=parse_time(row['start']), end=parse_time(row['end']),
                               place=row.get('place', ''), bldg=row.get('bldg') or (row.get('place', '').split() or [''])[-1],
                               zone=row.get('zone', ''))
            except (KeyError, ValueError) as ex:
                warn.append(f"row {n} ({code}): {ex}; skipped")
                continue
            if '?' in meeting['days']:
                warn.append(f"row {n} ({code}): couldn't read days {row['days']!r}")
            c = courses.setdefault(cid, dict(
                id=cid, code=code + (f"-{row['section']}" if row.get('section') else ''),
                title=row.get('title') or code, short=row.get('short') or row.get('title') or code,
                credits=float(row['credits']) if row.get('credits') else None,
                instructor=row.get('instructor', ''), school=row.get('school', ''), lens=row.get('lens', ''),
                first=row.get('first', ''), until=row.get('until', ''), meetings=[], note=row.get('note', '')))
            c['meetings'].append(meeting)
    out = []
    for c in courses.values():
        if c['credits'] is not None and c['credits'] == int(c['credits']):
            c['credits'] = int(c['credits'])
        for k in ('first', 'until'):
            if not c[k]:
                del c[k]                   # falls back to the term dates in config.json
        out.append(c)
    return out


def starter_config(courses):
    firsts = [c['first'] for c in courses if c.get('first')]
    untils = [c['until'] for c in courses if c.get('until')]
    return {
        "page_title": "Course schedule options",
        "title": "Schedules that fit",
        "intro": "Every option below is checked for overlaps, travel time between buildings and fixed commitments.",
        "term": {"start": min(firsts) if firsts else "YYYY-MM-DD", "end": max(untils) if untils else "YYYY-MM-DD",
                 "holidays": [], "breaks": []},
        "away": [],
        "days": ["MO", "TU", "WE", "TH", "FR"],
        "day_window": ["08:00", "21:00"],
        "commitments": [],
        "alternatives": [],
        "lenses": [
            {"id": "core", "label": "Required or core", "color": "#1f5aa6", "dark": "#5d95db"},
            {"id": "skill", "label": "Skill", "color": "#0f7c74", "dark": "#3fb3a8"},
            {"id": "interest", "label": "Interest", "color": "#c2410c", "dark": "#f0763f"}
        ],
        "open_time": {"label": "Open time", "morning_if_first_after": "10:30", "afternoon_if_last_before": "14:00"},
        "travel": {"grace_min": 0, "grace_label": "", "unknown_gap": 30, "zones": {"main": {"name": "Main campus", "within": 10}},
                   "between": {}, "pairs": []},
        "notes": [],
        "sources": "Sources: "
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sources', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--config')
    a = ap.parse_args()
    warn, courses = [], []
    for src in a.sources:
        ext = os.path.splitext(src)[1].lower()
        got = from_ics(src, warn) if ext in ('.ics', '.ical') else from_csv(src, warn)
        print(f"{src}: {len(got)} courses")
        courses += got
    ids = [c['id'] for c in courses]
    for i in {x for x in ids if ids.count(x) > 1}:
        warn.append(f"id {i} appears in more than one source; rename one")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(courses, open(a.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f"wrote {a.out}")
    if a.config and not os.path.exists(a.config):
        json.dump(starter_config(courses), open(a.config, 'w', encoding='utf-8'), indent=2)
        print(f"wrote starter {a.config}")
    missing = [c['code'] for c in courses if c['title'] == c['code']]
    if missing:
        warn.append(f"no titles for: {', '.join(missing)}")
    nozone = sorted({c['code'] for c in courses for m in c['meetings'] if not m['zone']})
    if nozone:
        warn.append(f"set a zone for each meeting (campus area, 'remote' or 'unknown'): {', '.join(nozone)}")
    for w in warn:
        print('  check:', w)
