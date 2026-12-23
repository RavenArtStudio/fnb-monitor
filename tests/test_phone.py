"""Tests for the phone monitor file: weeks, one entry per week, team apart from the rest, and Google failing."""
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "snapshot"))
import phone  # noqa: E402

TODAY = dt.date(2026, 12, 23)


def fake_sc(sess, a, b, dims, limit=1000):
    if dims == ["date"]:
        return [{"keys": [(phone.START + dt.timedelta(i)).isoformat()], "impressions": 10, "clicks": 1, "position": 9.04} for i in range(38)]
    late = b == dt.date(2026, 12, 22)
    key = {"query": "vat calculator", "page": "https://fnbperformance.com/ae/tools/vat-calculator", "country": "are"}[dims[0]]
    rows = [{"keys": [key], "impressions": 5, "clicks": 1, "position": 8.26}]
    return rows + ([{"keys": ["new " + key], "impressions": 1, "clicks": 0, "position": 3}] if late and dims[0] == "query" else [])


def fake_ga(sess, a, b, dims, metrics, limit=1000):
    return [(["20261222", "India"], [3.0]), (["20261222", "United Arab Emirates"], [2.0]), (["20261120", "(not set)"], [1.0]), (["20261120", "Germany"], [1.0])]


def test_weeks_end_on_the_last_day():
    w = phone.weeks(dt.date(2026, 12, 22))
    assert w[-1] == (dt.date(2026, 12, 16), dt.date(2026, 12, 22)) and w[0][0] >= phone.START and len(w) == 5


def test_google():
    g = phone.google(fake_sc, fake_ga, 1, TODAY)
    assert g["to"] == "2026-12-22" and len(g["views"]) == len(g["visits"]) == len(g["outside"]) == 38
    assert g["visits"][-1] == 5 and g["outside"][-1] == 2
    assert g["visitors"] == {"total": 7, "who": [["UAE", 2], ["Germany", 1], ["Other countries", 1], ["India", 3]]}
    assert g["pages"] == [{"p": "/ae/tools/vat-calculator", "w": [[5, 8.3, 1]] * 5}]
    assert g["queries"][1]["w"] == [None] * 4 + [[1, 3]] and g["countries"][0]["n"] == "UAE"


def test_google_failure_keeps_the_last_figures(tmp_path):
    for f in ("cards.json", "psi.json", "pages.json", "runs.json"):
        shutil.copy(ROOT / "data" / f, tmp_path / f)
    (tmp_path / "phone.json").write_text(json.dumps({"to": "2026-12-20", "views": [1], "now": {}}))

    def broken(*a, **k):
        raise RuntimeError("SC 500")
    phone.write(tmp_path, 1, broken, broken, TODAY)
    d = json.loads((tmp_path / "phone.json").read_text())
    assert d["to"] == "2026-12-20" and d["views"] == [1] and "now" not in d and d["health"]["total"] == 138 and d["health"]["runs"]
