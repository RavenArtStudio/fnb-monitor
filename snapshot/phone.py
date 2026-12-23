"""Site figures for the phone monitor, written next to cards.json as data/phone.json on every snapshot.

It holds only site figures: Google by day and by week, visits, site checks. The enquiry plan and the contact taps stay
in the workspace's private file; the page reads both. When Google cannot be read, its last figures stay in the file
and only the site checks move on.

  python snapshot/phone.py            # refresh the checks from the saved files, no Google access needed
"""
import datetime as dt
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
START = dt.date(2026, 11, 15)          # launch; the daily lists start here
MAX_WEEKS = 26
TEAM = 'India'                         # visits from here are mostly the team
SHORT = {'United Arab Emirates': 'UAE', 'United States': 'USA', 'United Kingdom': 'UK', '(not set)': 'Not recorded'}
ISO3 = {'are': 'UAE', 'ind': 'India', 'usa': 'USA', 'gbr': 'UK', 'sau': 'Saudi Arabia', 'qat': 'Qatar', 'kwt': 'Kuwait', 'omn': 'Oman',
        'bhr': 'Bahrain', 'egy': 'Egypt', 'pak': 'Pakistan', 'deu': 'Germany', 'bel': 'Belgium', 'jor': 'Jordan', 'lka': 'Sri Lanka',
        'phl': 'Philippines', 'bgd': 'Bangladesh', 'can': 'Canada', 'aus': 'Australia', 'fra': 'France', 'nld': 'Netherlands',
        'tur': 'Turkey', 'lbn': 'Lebanon', 'irq': 'Iraq', 'mar': 'Morocco', 'zaf': 'South Africa', 'nga': 'Nigeria', 'sgp': 'Singapore'}


def weeks(last, start=START):
    """Full weeks counted back from the last day with figures, oldest first."""
    out, end = [], last
    while (a := end - dt.timedelta(days=6)) >= start and len(out) < MAX_WEEKS:
        out.append((a, end))
        end = a - dt.timedelta(days=1)
    return out[::-1]


def by_week(tables):
    """[{key: value} per week] -> {key: [value or None per week]}"""
    return {k: [t.get(k) for t in tables] for k in dict.fromkeys(k for t in tables for k in t)}


def google(sc, ga, sess, today):
    rows = {r['keys'][0]: r for r in sc(sess, START, today - dt.timedelta(days=1), ['date'])}
    last = dt.date.fromisoformat(max(rows))
    days = [(START + dt.timedelta(days=i)).isoformat() for i in range((last - START).days + 1)]
    get = lambda k, n: [round(rows[d][k], n) if d in rows else (None if k == 'position' else 0) for d in days]
    wk = weeks(last)

    def tables(dim, clicks=False):
        out = []
        for a, b in wk:
            t = {}
            for r in sc(sess, a, b, [dim], 1000):
                if r['impressions'] > 0:
                    t[r['keys'][0]] = [int(r['impressions']), round(r['position'], 1)] + ([int(r['clicks'])] if clicks else [])
            out.append(t)
        return by_week(out)
    path = lambda u: '/' + u.split('//', 1)[-1].partition('/')[2].rstrip('/')
    visits, outside, who = dict.fromkeys(days, 0), dict.fromkeys(days, 0), {}
    for (d, land), (n,) in ga(sess, START, last, ['date', 'country'], ['sessions'], limit=10000):
        k, n, land = f'{d[:4]}-{d[4:6]}-{d[6:]}', int(n), SHORT.get(land, land)
        if k in visits:
            visits[k] += n
            outside[k] += 0 if land == TEAM else n
            who[land] = who.get(land, 0) + n
    away = sorted(((k, v) for k, v in who.items() if k not in (TEAM, 'Not recorded')), key=lambda x: (x[0] != 'UAE', -x[1]))
    rest = sum(who.values()) - who.get(TEAM, 0) - sum(v for _, v in away[:4])
    lands = {ISO3.get(k, k.upper()): [x[0] if x else 0 for x in v] for k, v in tables('country').items()}
    return {'start': days[0], 'to': days[-1],
            'views': [int(v) for v in get('impressions', 0)], 'clicks': [int(v) for v in get('clicks', 0)], 'pos': get('position', 1),
            'visits': list(visits.values()), 'outside': list(outside.values()),
            'weeks': [{'from': a.isoformat(), 'to': b.isoformat()} for a, b in wk],
            'queries': [{'q': q, 'w': w} for q, w in tables('query').items()],
            'pages': [{'p': path(u), 'w': w} for u, w in tables('page', True).items()],
            'countries': [{'n': n, 'w': w} for n, w in lands.items()],
            'visitors': {'total': sum(who.values()), 'who': [list(x) for x in away[:4]] + [['Other countries', rest], [TEAM, who.get(TEAM, 0)]]}}


def site(data):
    """Site checks, speed and indexing, from the files the snapshot has just saved."""
    read = lambda f: json.loads((data / f).read_text(encoding='utf-8'))
    d, psi, pages = read('cards.json'), read('psi.json'), read('pages.json')['pages']
    c, ix = {x['id']: x for x in d['cards']}, d['meta'].get('index') or {}
    slow = next((b['rows'] for b in c['speed'].get('breakdowns', []) if b['title'].startswith('Slowest')), [])
    issues = next((b['rows'] for b in c['issues'].get('breakdowns', []) if b['title'] == 'By issue'), [])
    hrs = c['hours']['w']['all']['hrs']
    home = next(iter(psi['pages'].values()))
    return {'generated': d['meta']['generated'],
            'hours': hrs['imp'], 'hoursFrom': hrs['impFrom'],
            'health': {'total': len(pages), 'speed': home['score'], 'paint': round(home['lcp'] / 1000, 1), 'tested': len(psi['pages']),
                       'indexed': [ix.get('indexed', 0), ix.get('of', len(pages))], 'missing': ix.get('not_indexed', []),
                       'slow': [[r['label'], r['value']] for r in slow],
                       'faults': [[r['label'], r['value']] for r in issues if r['value']],
                       'longDesc': [p['u'] for p in pages if len(p.get('desc') or '') > 160],
                       'runs': [{k: r.get(k) for k in ('t', 'pages_ok', 'ms_median', 'broken_n')} for r in read('runs.json')]}}


def write(data=DATA, sess=None, sc=None, ga=None, today=None):
    f = data / 'phone.json'
    old = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    out = {k: v for k, v in old.items() if k != 'now'}
    out.update(site(data))
    if sess:
        try:
            out.update(google(sc, ga, sess, today))
        except Exception as e:      # the last good Google figures stay, with their own date
            print('Phone, Google part:', e, file=sys.stderr)
    f.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


if __name__ == '__main__':
    write()
