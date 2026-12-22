"""Fresh site figures for the phone monitor, written next to cards.json as data/phone.json on every snapshot.

It holds only what this public repo already shows (Google views, site checks, visits). The plan, the outreach
figures and the contact taps stay in the workspace's private file, and the page lays this file over that one.

  python snapshot/phone.py            # rebuild from the saved cards.json and runs.json
"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
CHECKS_FROM = '2026-12-13'   # the site update the check strip starts from
CHECKS_MAX = 40


def series(card):
    return [(p['date'], p['value']) for p in next(iter(card['w']['all']['main']['series'].values()))]


def rows(card, title):
    b = next((b for b in card['w']['all'].get('breakdowns', []) if b['title'] == title), {'rows': []})
    return {r['label']: r['value'] for r in b['rows']}


def build(data=DATA):
    d = json.loads((data / 'cards.json').read_text(encoding='utf-8'))
    c, meta = {x['id']: x for x in d['cards']}, d['meta']
    views, clicks = series(c['impressions']), dict(series(c['searchclicks']))
    checks = [[r['t'], 1 if r.get('pages_ok') else 0] for r in json.loads((data / 'runs.json').read_text(encoding='utf-8'))
              if r['t'] >= CHECKS_FROM][-CHECKS_MAX:]
    land = rows(c['sessions'], 'Country')
    total, india, uae = c['sessions']['w']['all']['stats']['total'], land.get('India', 0), land.get('United Arab Emirates', 0)
    out = {'generated': meta['generated'], 'now': {
        'google': {'start': views[0][0], 'daily': [v for _, v in views], 'clicks': [clicks.get(k, 0) for k, _ in views]},
        'health': {'checks': checks},
        'visits': {'total': total, 'period': c['sessions']['w']['all'].get('periodLabel'),
                   'parts': [['India, mostly the team', india, 'team'], ['Other countries', total - india - uae, 'other'], ['UAE', uae, 'uae']]}}}
    other = data / 'sites' / 'turkelite' / 'cards.json'
    if other.exists():
        o = {x['id']: x for x in json.loads(other.read_text(encoding='utf-8'))['cards']}
        out['now']['other'] = {'clicks': o['searchclicks']['stats']['total'], 'taps': o['leads']['stats']['total'] + o['whatsapp']['stats']['total']}
    return out


def write(data=DATA):
    (data / 'phone.json').write_text(json.dumps(build(data), ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    write()
