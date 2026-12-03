# Builds gsc_quality.csv: per site per ISO week, ranking-quality sums from query-level Search Console data.
# usage: python3 build_rq.py out.csv --through=YYYY-MM-DD in1.txt [in2.txt ...]
# --through is the last day of data pulled; weeks that end after it (unfinished) are left out.   (Windsor get_data results: account_id, year_week_iso, query, clicks, impressions, position)
import json, sys, csv, datetime as dt, collections as C
CTR = [.276, .158, .11, .08, .072, .051, .04, .032, .028, .025]
def ctr(p):
    r = max(1, round(p))
    return CTR[r-1] if r <= 10 else .01 if r <= 20 else .004 if r <= 30 else .001
def load(f):
    s = open(f).read(); s = s[s.index('{'):s.rindex('}')+1]
    d = json.loads(s); return d['data'] if isinstance(d, dict) else d
W1 = dt.date(2025, 12, 29)  # Monday of ISO week 1, 2026
def monday(yw):
    y, w = yw.split('|'); y, w = int(y), int(w)
    # Windsor labels by calendar year + ISO week; Dec 29-31 2025 come as 2025|01
    iso_year = y + 1 if (w == 1 and y == 2025) else y
    if iso_year == 2026: return W1 + dt.timedelta(weeks=w-1)
    return dt.date.fromisocalendar(iso_year, w, 1)
args = sys.argv[2:]
through = None
if args and args[0].startswith('--through='): through = dt.date.fromisoformat(args.pop(0).split('=')[1])
q = C.defaultdict(lambda: [0, 0.0, 0])  # (site, monday, query) -> impr, pos*impr, clicks
for f in args:
    for r in load(f):
        if not r.get('impressions'): continue
        m = monday(r['year_week_iso'])
        if through and m + dt.timedelta(days=6) > through: continue
        k = (r['account_id'], m, r['query'])
        q[k][0] += r['impressions']; q[k][1] += r['impressions'] * r['position']; q[k][2] += r['clicks'] or 0
out = C.defaultdict(lambda: dict(impr=0, p1_impr=0, t20_impr=0, t20_pos=0.0, cw=0.0, cw_pos=0.0, terms=0))
for (site, mon, _), (i, pi, c) in q.items():
    p = pi / i; o = out[(site, mon)]
    o['impr'] += i; o['terms'] += 1
    if p <= 10.5: o['p1_impr'] += i
    if p <= 20.5: o['t20_impr'] += i; o['t20_pos'] += pi
    w = i * ctr(p); o['cw'] += w; o['cw_pos'] += w * p
with open(sys.argv[1], 'w', newline='') as fh:
    wr = csv.writer(fh); wr.writerow(['domain', 'week', 'impressions', 'p1_impressions', 't20_impressions', 't20_pos_sum', 'cw_weight', 'cw_pos_sum', 'terms'])
    for (site, mon), o in sorted(out.items(), key=lambda x: (x[0][1], x[0][0])):
        wr.writerow([site, mon.isoformat(), o['impr'], o['p1_impr'], o['t20_impr'], round(o['t20_pos'], 2), round(o['cw'], 4), round(o['cw_pos'], 4), o['terms']])
print('rows', len(out), 'weeks', len({k[1] for k in out}), 'sites', len({k[0] for k in out}))
