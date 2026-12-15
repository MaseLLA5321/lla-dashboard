"""Build the core / broad search-term dataset for the gutter dashboard.

Usage: python3 build_core.py OUT_DIR windsor_result.json [more.json ...]
       python3 build_core.py --update EXISTING_gsc_core_weekly.csv OUT_DIR windsor_result.json [...]
With --update the term list is taken from the existing file (so it never changes), weeks in the new
pulls replace the same weeks in the existing file, and all other weeks are kept.
Each input is a Windsor get_data result (JSON with a "data" list of rows:
account_id, year_week_iso, query, impressions, position), or a text file containing one.

Writes:
  core_terms.csv       the fixed term list: domain, group, term, impressions
  gsc_core_weekly.csv  domain, week (ISO Monday), group, term, impressions, position
"""
import csv, json, re, sys, datetime, collections, os

SITES = {
    'quincygutterservices.com': {'places': ['quincy', 'milton', 'braintree', 'randolph']},
    'gutterswaltham.com': {'places': ['waltham', 'newton', 'lexington'], 'extra': ['gutter company near me']},
    'newgutterslawrence.com': {'places': ['lawrence', 'north andover', 'andover'], 'extra': ['gutter company', 'gutter repair near me'], 'not': [' ks', 'kansas']},
    'hamptonvirginiagutters.com': {'places': ['hampton'], 'extra': ['gutters and gutter guards'], 'not': [' nh', 'new hampshire']},
    'beecavegutters.com': {'places': ['bee cave', 'lakeway'], 'extra': ['gutter companies near me']},
    'galvestoncleangutters.com': {'places': ['galveston']},
    'kentprogutters.com': {'places': ['kent', 'renton'], 'extra': ['gutter repair near me']},
    'yonkersgutter.com': {'places': ['yonkers']},
    'knoxvilleprogutters.com': {'places': ['knoxville'], 'extra': ['commercial gutter services', 'commercial gutter installation', 'residential gutter repair']},
    'charlottencgutters.com': {'places': ['charlotte']},
    'guttersjerseycity.com': {'places': ['jersey city']},
    'hartfordgutters.com': {'places': ['hartford']},
    'guttersmurfreesboro.com': {'places': ['murfreesboro']},
    'guttersmarietta.com': {'places': ['marietta'], 'extra': ['seamless gutter installation']},
    'guttersedmonds.com': {'places': ['edmonds']},
    'lakelandprogutters.com': {'places': ['lakeland']},
    'carmelprogutters.com': {'places': ['carmel'], 'not': [' ca', 'california']},
    'lewisvillegutters.com': {'places': ['lewisville']},
    'overlandparkgutterpros.com': {'places': ['overland park']},
}
NEAR_ME = {'gutters near me', 'gutter cleaning near me', 'gutter installation near me'}
BROAD = {'gutters', 'gutter', 'gutter installation', 'gutter cleaning', 'gutter repair', 'gutter replacement', 'gutter company', 'gutter guards', 'seamless gutter installation'}
STATE = {'quincygutterservices.com': 'ma', 'gutterswaltham.com': 'ma', 'newgutterslawrence.com': 'ma', 'hamptonvirginiagutters.com': 'va',
         'beecavegutters.com': 'tx', 'galvestoncleangutters.com': 'tx', 'kentprogutters.com': 'wa', 'yonkersgutter.com': 'ny',
         'knoxvilleprogutters.com': 'tn', 'charlottencgutters.com': 'nc', 'guttersjerseycity.com': 'nj', 'hartfordgutters.com': 'ct',
         'guttersmurfreesboro.com': 'tn', 'guttersmarietta.com': 'ga', 'guttersedmonds.com': 'wa', 'lakelandprogutters.com': 'fl',
         'carmelprogutters.com': 'in', 'lewisvillegutters.com': 'tx', 'overlandparkgutterpros.com': 'ks'}
# other states named in a query mean a different place with the same name (Quincy FL, Lawrence KS).
# Two-letter codes that are also common words (in, me, or, ok, hi, id, oh, de, la) are left out.
STATE_ABBR = 'al ak az ar ca co ct fl ga ia il ks ky ma md mi mn mo ms mt nc nd ne nh nj nm nv ny pa ri sc sd tn tx ut va vt wa wi wv wy'.split()
STATE_NAME = {'alabama': 'al', 'alaska': 'ak', 'arizona': 'az', 'arkansas': 'ar', 'california': 'ca', 'colorado': 'co', 'connecticut': 'ct', 'delaware': 'de', 'florida': 'fl', 'georgia': 'ga', 'hawaii': 'hi', 'idaho': 'id', 'illinois': 'il', 'indiana': 'in', 'iowa': 'ia', 'kansas': 'ks', 'kentucky': 'ky', 'louisiana': 'la', 'maine': 'me', 'maryland': 'md', 'massachusetts': 'ma', 'michigan': 'mi', 'minnesota': 'mn', 'mississippi': 'ms', 'missouri': 'mo', 'montana': 'mt', 'nebraska': 'ne', 'nevada': 'nv', 'new hampshire': 'nh', 'new jersey': 'nj', 'new mexico': 'nm', 'new york': 'ny', 'north carolina': 'nc', 'north dakota': 'nd', 'ohio': 'oh', 'oklahoma': 'ok', 'oregon': 'or', 'pennsylvania': 'pa', 'rhode island': 'ri', 'south carolina': 'sc', 'south dakota': 'sd', 'tennessee': 'tn', 'texas': 'tx', 'utah': 'ut', 'vermont': 'vt', 'virginia': 'va', 'washington': 'wa', 'west virginia': 'wv', 'wisconsin': 'wi', 'wyoming': 'wy'}
# same-name places elsewhere, by site
OTHER_PLACES = {'gutterswaltham.com': ['waltham abbey', 'waltham cross', 'waltham forest'],
                'hamptonvirginiagutters.com': ['east hampton', 'south hampton', 'wade hampton', 'hampton bays', 'hamptons', 'westhampton', 'bridgehampton', 'southampton', 'hampton falls'],
                'newgutterslawrence.com': ['lawrence township', 'lawrenceville', 'lawrence county'],
                'guttersjerseycity.com': [], 'carmelprogutters.com': ['carmel valley', 'carmel by the sea', 'carmel-by-the-sea']}
MIN_IMPRESSIONS = 50  # a term needs this many impressions in the data to be tracked
TOP_CORE = 10         # core list per site: its 10 biggest core terms by impressions...
MUST_PLACES = {'gutterswaltham.com': ['newton'], 'newgutterslawrence.com': ['north andover']}  # ...plus the top 2 terms for these suburbs
MUST_EACH = 2


def classify(domain, q):
    s = SITES.get(domain)
    if not s or 'gutter' not in q:
        return None
    if q in s.get('extra', []) or q in NEAR_ME:
        return 'core'
    if any(re.search(r'\b' + re.escape(p) + r'\b', q) for p in s['places']) and not any(n in q for n in s.get('not', [])):
        if any(o in q for o in OTHER_PLACES.get(domain, [])):
            return None
        own = STATE[domain]
        named = {a for a in STATE_ABBR if re.search(r'\b' + a + r'\b', q)} | {v for k, v in STATE_NAME.items() if k in q}
        if named - {own}:
            return None
        return 'core'
    if q in BROAD:
        return 'broad'
    return None


def monday(label):
    y, w = (int(x) for x in str(label).split('|'))
    return datetime.date.fromisocalendar(y, w, 1)


def load(path):
    s = open(path).read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])['data']


def update(existing, out, paths):
    old = list(csv.DictReader(open(existing)))
    listed = {(r['domain'], r['group'], r['term']) for r in old}
    agg = collections.defaultdict(lambda: [0.0, 0.0])
    for p in paths:
        for r in load(p):
            dom = r['account_id'].replace('sc-domain:', '')
            q = ' '.join(str(r['query']).lower().split())
            g = classify(dom, q)
            if not g or (dom, g, q) not in listed or not r['impressions']:
                continue
            a = agg[(dom, monday(r['year_week_iso']).isoformat(), g, q)]
            a[0] += r['impressions']; a[1] += r['impressions'] * r['position']
    new_weeks = {k[1] for k in agg}
    pulled = {k[0] for k in agg}  # only replace weeks for sites that are in the new pulls
    rows = [[r['domain'], r['week'], r['group'], r['term'], int(float(r['impressions'])), float(r['position'])] for r in old if not (r['week'] in new_weeks and r['domain'] in pulled)]
    rows += [[d, w, g, q, int(i), round(ps / i, 2)] for (d, w, g, q), (i, ps) in agg.items()]
    rows.sort()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'gsc_core_weekly.csv'), 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['domain', 'week', 'group', 'term', 'impressions', 'position']); w.writerows(rows)
    print(len(listed), 'terms kept;', len(pulled), 'sites;', len(new_weeks), 'weeks replaced:', min(new_weeks), 'to', max(new_weeks))


def main(out, paths):
    agg = collections.defaultdict(lambda: [0.0, 0.0])
    for p in paths:
        for r in load(p):
            dom = r['account_id'].replace('sc-domain:', '')
            q = ' '.join(str(r['query']).lower().split())
            g = classify(dom, q)
            if not g or not r['impressions']:
                continue
            wk = monday(r['year_week_iso'])
            if wk < datetime.date(2026, 1, 5):
                continue
            a = agg[(dom, wk.isoformat(), g, q)]
            a[0] += r['impressions']; a[1] += r['impressions'] * r['position']
    tot = collections.Counter()
    for (dom, wk, g, q), (i, _) in agg.items():
        tot[(dom, g, q)] += i
    keep = {k for k, v in tot.items() if v >= MIN_IMPRESSIONS and k[1] == 'broad'}
    by = collections.defaultdict(list)
    for k, v in tot.items():
        if v >= MIN_IMPRESSIONS and k[1] == 'core':
            by[k[0]].append(k)
    for dom, ks in by.items():
        ks.sort(key=lambda k: -tot[k])
        keep.update(ks[:TOP_CORE])
        for place in MUST_PLACES.get(dom, []):
            keep.update([k for k in ks if re.search(r'\b' + re.escape(place) + r'\b', k[2])][:MUST_EACH])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'core_terms.csv'), 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['domain', 'group', 'term', 'impressions'])
        for k in sorted(keep, key=lambda k: (k[0], k[1], -tot[k])):
            w.writerow([*k, int(tot[k])])
    with open(os.path.join(out, 'gsc_core_weekly.csv'), 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['domain', 'week', 'group', 'term', 'impressions', 'position'])
        for (dom, wk, g, q), (i, ps) in sorted(agg.items()):
            if (dom, g, q) in keep:
                w.writerow([dom, wk, g, q, int(i), round(ps / i, 2)])
    print(len(keep), 'terms;', sum(1 for k in agg if (k[0], k[2], k[3]) in keep), 'term-weeks')


if __name__ == '__main__':
    if sys.argv[1] == '--update':
        update(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        main(sys.argv[1], sys.argv[2:])
