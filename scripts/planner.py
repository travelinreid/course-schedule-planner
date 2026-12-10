#!/usr/bin/env python3
"""Course schedule planner: conflict checking, schedule stats and page building.

A project is a folder holding three JSON files:
  config.json   term dates, breaks, recurring commitments, travel times, purpose labels, page text
  courses.json  the shortlist: one record per course section, each with one or more meetings
  options.json  the candidate schedules (lists of course ids) with a short rationale each

Commands:
  planner.py check  PROJECT                 validate the data; list blocked courses and each option's issues
  planner.py pairs  PROJECT [ID ...]        print every clash and tight transfer (optionally only for some ids)
  planner.py combos PROJECT --size N [--must ID ...] [--avoid ID ...] [--limit 25]
                                            list conflict-free combinations, most open days first
  planner.py build  PROJECT [--out FILE]    write the interactive page (default PROJECT/index.html)

See references/data-format.md for every field.
"""
import argparse, datetime as dt, itertools, json, os, re, sys

DAY_CODES = ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU']
DAY_NAMES = dict(MO='Mon', TU='Tue', WE='Wed', TH='Thu', FR='Fri', SA='Sat', SU='Sun')
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, '..', 'assets', 'template.html')


def mins(h):
    a, b = h.split(':')
    return int(a) * 60 + int(b)


def f12(h):
    a, b = map(int, h.split(':'))
    a = a - 12 if a > 12 else a
    return f"{a}:{b:02d}"


def md(s):
    return f"{MONTHS[int(s[5:7]) - 1]} {int(s[8:])}"


def D(s):
    return dt.date.fromisoformat(s)


class Project:
    def __init__(self, path):
        self.path = path
        load = lambda n: json.load(open(os.path.join(path, n), encoding='utf-8'))
        self.cfg = load('config.json')
        raw = load('courses.json')
        self.options = load('options.json') if os.path.exists(os.path.join(path, 'options.json')) else []
        self.errors, self.warnings = [], []
        self.term = self.cfg['term']
        self.days = self.cfg.get('days', ['MO', 'TU', 'WE', 'TH', 'FR'])
        self.travel_cfg = self.cfg.get('travel', {})
        self.grace = self.travel_cfg.get('grace_min', 0)
        self.C = {}
        for c in raw:
            self._add_course(c)
        self.commitments = [self._norm_meeting(dict(m), owner=m.get('label', 'commitment')) | {
            'id': m.get('id', m.get('label')), 'label': m.get('label', 'Commitment'),
            'first': m.get('first', self.term['start']), 'until': m.get('until', self.term['end']),
            'travel_from_zone': m.get('travel_from_zone')} for m in self.cfg.get('commitments', [])]
        self.alts = [set(g) for g in self.cfg.get('alternatives', [])]
        if getattr(self, 'nolens', None):
            self.warnings.append(f"no purpose (lens) set for {len(self.nolens)} course(s), so they use {self.cfg['lenses'][0]['id']!r}: {', '.join(self.nolens)}")
        self._derive()

    # ---------- loading ----------
    def _norm_meeting(self, m, owner):
        m['days'] = m['days'].split() if isinstance(m['days'], str) else list(m['days'])
        for d in m['days']:
            if d not in DAY_CODES:
                self.errors.append(f"{owner}: unknown day code {d!r} (use MO TU WE TH FR SA SU)")
        for k in ('start', 'end'):
            if not re.fullmatch(r'\d{1,2}:\d{2}', m.get(k, '')):
                self.errors.append(f"{owner}: {k} must be 24-hour HH:MM, got {m.get(k)!r}")
        if not self.errors and mins(m['end']) <= mins(m['start']):
            self.errors.append(f"{owner}: meeting ends before it starts")
        m.setdefault('place', '')
        m.setdefault('bldg', (m['place'].split() or [''])[-1])
        m.setdefault('zone', '')
        return m

    def _add_course(self, c):
        cid = c.get('id')
        if not cid or cid in self.C:
            self.errors.append(f"course id missing or duplicated: {cid!r}")
            return
        c = dict(c)
        c.setdefault('code', cid)
        c.setdefault('title', c['code'])
        c.setdefault('short', c['title'])
        c.setdefault('first', self.term['start'])
        c.setdefault('until', self.term['end'])
        for k in ('credits', 'instructor', 'school', 'note', 'lens'):
            c.setdefault(k, None if k == 'credits' else '')
        lenses = [l['id'] for l in self.cfg.get('lenses', [])]
        if lenses and c['lens'] not in lenses:
            self.nolens = getattr(self, 'nolens', []) + [cid]
            c['lens'] = lenses[0]
        if not c.get('meetings'):
            self.errors.append(f"{cid}: needs at least one meeting")
            c['meetings'] = []
        c['meetings'] = [self._norm_meeting(dict(m), cid) for m in c['meetings']]
        for m in c['meetings']:
            if not m['zone']:
                self.warnings.append(f"{cid}: meeting at {m['place'] or '?'} has no zone; travel time can't be judged")
        self.C[cid] = c

    # ---------- dates ----------
    def _off(self, d):
        if d.isoformat() in self.term.get('holidays', []):
            return True
        return any(D(b['start']) <= d <= D(b['end']) for b in self.term.get('breaks', []))

    def dates(self, c, m):
        out, d, end = [], D(c['first']), D(c['until'])
        while d <= end:
            if DAY_CODES[d.weekday()] in m['days'] and not self._off(d):
                out.append(d)
            d += dt.timedelta(1)
        return out

    def _derive(self):
        split = (self.cfg.get('halves') or {}).get('split')
        away = self.cfg.get('away', [])
        lost_days = set()
        for c in self.C.values():
            ds = sorted({d for m in c['meetings'] for d in self.dates(c, m)})
            c['sessions'] = len(ds)
            c['missed'] = [d.isoformat() for d in ds if any(D(a['start']) <= d <= D(a['end']) for a in away)]
            lost_days.update(c['missed'])
            c['last_missed'] = bool(ds) and ds[-1].isoformat() in c['missed']
            c['hrs_wk'] = round(sum((mins(m['end']) - mins(m['start'])) * len(m['days']) for m in c['meetings']) / 60, 2)
            if split and D(c['until']) < D(split):
                c['half'] = 'A'
            elif split and D(c['first']) > D(split):
                c['half'] = 'B'
            else:
                c['half'] = 'full'
        # class days lost: every weekday inside an away window that isn't a break or holiday
        n, d = 0, None
        for a in away:
            d = max(D(a['start']), D(self.term['start']))
            while d <= min(D(a['end']), D(self.term['end'])):
                if DAY_CODES[d.weekday()] in self.days and not self._off(d):
                    n += 1
                d += dt.timedelta(1)
        self.days_lost = n
        # courses that collide with a fixed commitment are blocked
        self.blocked = {}
        for c in self.C.values():
            for k in self.commitments:
                r = self._rel_meetings(c, k, c['meetings'], [k], kind='commit')
                if r and r[0] == 'bad':
                    self.blocked[c['id']] = r[1]
                    break

    # ---------- travel and conflicts ----------
    def travel(self, a, b):
        """Minutes from meeting a's place to meeting b's place; None if unknown."""
        if a.get('bldg') and a.get('bldg') == b.get('bldg'):
            return 0
        za, zb = a.get('zone', ''), b.get('zone', '')
        if 'remote' in (za, zb):
            return 0
        for x, y in ((a, b), (b, a)):
            tf = x.get('travel_from_zone')
            if tf and y.get('zone') in tf:
                return tf[y['zone']]
        if not za or not zb or 'unknown' in (za, zb):
            return None
        for p in self.travel_cfg.get('pairs', []):
            if {p[0], p[1]} == {a.get('bldg'), b.get('bldg')}:
                return p[2]
        zones = self.travel_cfg.get('zones', {})
        if za == zb:
            return zones.get(za, {}).get('within', self.travel_cfg.get('default_within', 10))
        between = self.travel_cfg.get('between', {})
        return between.get(f"{za}|{zb}", between.get(f"{zb}|{za}", self.travel_cfg.get('default_between', 30)))

    def place_name(self, m):
        if m.get('zone') == 'remote':
            return 'a remote session'
        if m.get('zone') == 'unknown' or not m.get('place'):
            return 'an unlisted room'
        z = self.travel_cfg.get('zones', {}).get(m.get('zone'), {})
        return z.get('say', m['place'])

    @staticmethod
    def _ranges_overlap(a, b):
        return not (D(a['until']) < D(b['first']) or D(b['until']) < D(a['first']))

    def _rel_meetings(self, A, B, MA, MB, kind='course'):
        """Worst relation between two sets of meetings. Returns [level, reason] or None.
        Levels: bad (can't take both), tight (only with the grace minutes), seq (same slot, different part of term)."""
        worst, order = None, {'bad': 3, 'tight': 2, 'seq': 1}
        same_span = self._ranges_overlap(A, B)
        label = lambda X: X.get('code') or X.get('label')
        for ma in MA:
            for mb in MB:
                common = [d for d in self.days + ['SA', 'SU'] if d in ma['days'] and d in mb['days']]
                if not common:
                    continue
                days = '/'.join(DAY_NAMES[d] for d in dict.fromkeys(common))
                (X, mx), (Y, my) = sorted([(A, ma), (B, mb)], key=lambda p: mins(p[1]['start']))
                overlap = mins(my['start']) < mins(mx['end'])
                r = None
                if not same_span:
                    if overlap:
                        x, y = sorted([A, B], key=lambda c: c['first'])
                        r = ['seq', f"These times would overlap, but {label(x)} ends {md(x['until'])} and {label(y)} starts {md(y['first'])}, so you can take both"]
                elif overlap:
                    r = ['bad', f"Overlap {days}: {label(X)} {f12(mx['start'])}–{f12(mx['end'])}, {label(Y)} {f12(my['start'])}–{f12(my['end'])}"]
                else:
                    gap, t = mins(my['start']) - mins(mx['end']), self.travel(mx, my)
                    if t is None:
                        if gap < self.travel_cfg.get('unknown_gap', 30):
                            r = ['tight', f"{days}: {label(X)} ends {f12(mx['end'])}, {label(Y)} starts {f12(my['start'])}; one room isn't known, so the trip can't be judged"]
                    elif gap < t:
                        lvl = 'tight' if gap + self.grace >= t else 'bad'
                        r = [lvl, f"{days}: {label(X)} ends {f12(mx['end'])} at {self.place_name(mx)}, {label(Y)} starts {f12(my['start'])} at {self.place_name(my)}, about {t} min away"
                             + (f"; works only with the {self.grace}-minute grace ({self.travel_cfg.get('grace_label', 'late start')})" if lvl == 'tight' else "; not enough time to get there")]
                if r and (worst is None or order[r[0]] > order[worst[0]]):
                    worst = r
        return worst

    def pair(self, a, b):
        for g in self.alts:
            if a in g and b in g:
                return ['bad', f"{self.C[a]['code']} and {self.C[b]['code']} are alternatives (sections of the same course); pick one"]
        A, B = self.C[a], self.C[b]
        return self._rel_meetings(A, B, A['meetings'], B['meetings'])

    def solo_flags(self, cid):
        c, out = self.C[cid], []
        for k in self.commitments:
            r = self._rel_meetings(c, k, c['meetings'], [k], kind='commit')
            if r and r[0] == 'tight':
                out.append(['tight', r[1]])
        return out

    # ---------- per-schedule figures ----------
    def stats(self, ids):
        cs = [self.C[i] for i in ids]
        used = {d for c in cs for m in c['meetings'] for d in m['days']}
        cr = [c['credits'] for c in cs]
        schools = sorted({c['school'] for c in cs if c['school']})
        return dict(
            hrsA=round(sum(c['hrs_wk'] for c in cs if c['half'] in ('full', 'A')), 1),
            hrsB=round(sum(c['hrs_wk'] for c in cs if c['half'] in ('full', 'B')), 1),
            credits=round(sum(x for x in cr if x is not None), 2), credits_unknown=sum(1 for x in cr if x is None),
            free=[d for d in self.days if d not in used], schools=schools,
            missed=sum(len(c['missed']) for c in cs))

    def windows(self, ids):
        ot = self.cfg.get('open_time', {})
        morning, afternoon = mins(ot.get('morning_if_first_after', '10:30')), mins(ot.get('afternoon_if_last_before', '14:00'))
        out = []
        for d in self.days:
            ms = [m for i in ids for m in self.C[i]['meetings'] if d in m['days']]
            ks = [k for k in self.commitments if d in k['days']]
            if not ms:
                out.append(f"{DAY_NAMES[d]} all day" if not ks else f"{DAY_NAMES[d]} until {f12(min(k['start'] for k in ks))}")
                continue
            if min(mins(m['start']) for m in ms) >= morning:
                out.append(f"{DAY_NAMES[d]} morning")
            elif max(mins(m['end']) for m in ms) <= afternoon and all(mins(k['start']) - afternoon >= 120 for k in ks):
                out.append(f"{DAY_NAMES[d]} afternoon")
        return out

    def issues(self, ids):
        out = []
        for i, a in enumerate(ids):
            if a in self.blocked:
                out.append(['bad', f"{self.C[a]['code']} is blocked: {self.blocked[a]}"])
            out += self.solo_flags(a)
            if self.C[a]['last_missed']:
                out.append(['tight', f"Time away takes {self.C[a]['code']}'s final session"])
            for b in ids[i + 1:]:
                r = self.pair(a, b)
                if r and r[0] != 'seq':
                    out.append(r)
        return out

    def addable(self, ids):
        return [c for c in self.order() if c not in ids and not any((self.pair(c, i) or [''])[0] == 'bad' for i in ids)]

    def order(self):
        ids = [i for i in self.C if i not in self.blocked]
        key = lambda i: (min((self.days.index(d) for d in self.C[i]['meetings'][0]['days'] if d in self.days), default=9),
                         ' '.join(self.C[i]['meetings'][0]['days']), mins(self.C[i]['meetings'][0]['start']), i)
        return sorted(ids, key=key)

    def matrix(self):
        ids, P = self.order(), {}
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                r = self.pair(a, b)
                if r:
                    P[a + '|' + b] = r
                    P[b + '|' + a] = r
        return dict(order=ids, pairs=P)

    # ---------- validation ----------
    def validate(self):
        known = set(self.C)
        for o in self.options:
            for i in o.get('ids', []):
                if i not in known:
                    self.errors.append(f"option {o.get('key')}: unknown course id {i!r}")
        for g in self.alts:
            for i in g - known:
                self.errors.append(f"alternatives: unknown course id {i!r}")
        for k in ('start', 'end'):
            if k not in self.term:
                self.errors.append(f"config.term.{k} is required")
        return not self.errors

    def data(self):
        P = self.matrix()
        used = {i: [o['name'] for o in self.options if i in o['ids']] for i in self.C}
        conf = {i: sorted({self.C[k.split('|')[1]]['code'] for k, v in P['pairs'].items() if k.startswith(i + '|') and v[0] == 'bad'}) for i in self.C}
        courses = {}
        for i, c in self.C.items():
            courses[i] = dict(c, used=used[i], conflicts=conf[i], blocked=self.blocked.get(i))
        opts = []
        for o in self.options:
            ids = o['ids']
            opts.append(dict(o, stats=self.stats(ids), flags=self.issues(ids), windows=self.windows(ids), swaps=self.addable(ids)))
        cfg = {k: v for k, v in self.cfg.items() if k not in ('travel',)}
        cfg['grace_min'] = self.grace
        return dict(config=cfg, courses=courses, options=opts, matrix=P, days_lost=self.days_lost,
                    commitments=[{k: m[k] for k in ('id', 'label', 'days', 'start', 'end', 'place')} for m in self.commitments])


def fmt_ids(p, ids):
    return ', '.join(p.C[i]['code'] for i in ids)


def cmd_check(p):
    ok = p.validate()
    for e in p.errors:
        print('ERROR  ', e)
    for w in p.warnings:
        print('warning', w)
    if not ok:
        sys.exit(1)
    print(f"{len(p.C)} courses, {len(p.blocked)} blocked by commitments, {len(p.options)} options, {p.days_lost} class days inside time away")
    for i, why in p.blocked.items():
        print(f"  blocked {p.C[i]['code']}: {why}")
    for o in p.options:
        s = p.stats(o['ids'])
        print(f"\n[{o.get('load', '')}] {o['name']}  ({fmt_ids(p, o['ids'])})")
        print(f"  {s['credits']} credits, {s['hrsA']}/{s['hrsB']} h/wk, free days {s['free']}, sessions missed {s['missed']}")
        for lvl, t in p.issues(o['ids']):
            print(f"  {lvl.upper():5} {t}")
        print(f"  could add: {fmt_ids(p, p.addable(o['ids'])) or 'nothing'}")


def cmd_pairs(p, only):
    M = p.matrix()
    seen = set()
    for k, (lvl, why) in sorted(M['pairs'].items()):
        a, b = k.split('|')
        if (b, a) in seen or (only and a not in only and b not in only):
            continue
        seen.add((a, b))
        print(f"{lvl:5}  {p.C[a]['code']} × {p.C[b]['code']}: {why}")


def cmd_combos(p, size, must, avoid, limit):
    pool = [i for i in p.order() if i not in avoid and i not in must]
    found = []
    for rest in itertools.combinations(pool, max(0, size - len(must))):
        ids = list(must) + list(rest)
        if any((p.pair(a, b) or [''])[0] == 'bad' for a, b in itertools.combinations(ids, 2)):
            continue
        s = p.stats(ids)
        found.append((-len(s['free']), max(s['hrsA'], s['hrsB']), ids, s))
    found.sort(key=lambda x: (x[0], x[1]))
    print(f"{len(found)} conflict-free combinations of {size}")
    for _, _, ids, s in found[:limit]:
        tight = sum(1 for r in p.issues(ids) if r[0] == 'tight')
        print(f"  {fmt_ids(p, ids)}  | free {'/'.join(DAY_NAMES[d] for d in s['free']) or '-'} | {max(s['hrsA'], s['hrsB'])} h/wk | {s['credits']} cr{' | tight x' + str(tight) if tight else ''}")


def cmd_build(p, out):
    if not p.validate():
        for e in p.errors:
            print('ERROR  ', e)
        sys.exit(1)
    tpl = open(TEMPLATE, encoding='utf-8').read()
    js = json.dumps(p.data(), ensure_ascii=False).replace('</', '<\\/')
    html = tpl.replace('/*DATA*/', js).replace('<title>Course schedule options</title>',
                                               f"<title>{p.cfg.get('page_title', 'Course schedule options')}</title>")
    out = out or os.path.join(p.path, 'index.html')
    open(out, 'w', encoding='utf-8').write(html)
    print(f"wrote {out} ({len(html) // 1024} KB)")


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['check', 'pairs', 'combos', 'build'])
    ap.add_argument('project')
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--size', type=int, default=3)
    ap.add_argument('--must', nargs='*', default=[])
    ap.add_argument('--avoid', nargs='*', default=[])
    ap.add_argument('--limit', type=int, default=25)
    ap.add_argument('--out')
    a = ap.parse_args()
    proj = Project(a.project)
    if a.cmd == 'check':
        cmd_check(proj)
    elif a.cmd == 'pairs':
        cmd_pairs(proj, set(a.ids))
    elif a.cmd == 'combos':
        cmd_combos(proj, a.size, a.must, set(a.avoid), a.limit)
    else:
        cmd_build(proj, a.out)
