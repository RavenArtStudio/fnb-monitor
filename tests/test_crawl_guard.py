"""An empty crawl must not overwrite scores: it is flagged as failed and the last good values stay."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "snapshot"))
import snapshot as S  # noqa: E402

GOOD_DAY = {"date": "2026-12-12", "crawl": {"pages_ok": 127, "ms_median": 225}, "cube": {"overall": 7.37, "blocks": {"tech": 9.88}},
            "sessions": 8, "impressions": 419}
EMPTY = {"pages_ok": 0, "broken_n": 0, "issue_pages": 0, "ms_median": None, "weight_total": 0}


def test_empty_crawl_is_failed():
    assert "no pages read" in S.crawl_failed(EMPTY, 127)
    assert "no pages read" in S.crawl_failed(EMPTY, None)


def test_partial_crawl_boundaries():
    assert S.crawl_failed({"pages_ok": 26}, 127) is None
    assert S.crawl_failed({"pages_ok": 25}, 127) is not None
    assert S.crawl_failed({"pages_ok": 138}, 127) is None


def test_last_good_pages_skips_failed_runs():
    runs = [{"t": "a", "pages_ok": 127}, {"t": "b", "pages_ok": 0, "failed": True}]
    assert S.last_good_pages(runs) == 127
    assert S.last_good_pages([]) is None


def test_failed_day_keeps_scores_and_updates_analytics():
    day = S.failed_day("2026-12-13", GOOD_DAY, {"sessions": 6, "impressions": 426}, "no pages read")
    assert day["cube"] == GOOD_DAY["cube"] and day["crawl"] == GOOD_DAY["crawl"]
    assert (day["sessions"], day["impressions"]) == (6, 426)
    assert day["date"] == "2026-12-13" and day["carried"]["from"] == "2026-12-12"


def test_failed_run_after_good_run_same_day_adds_no_flag():
    today = {**GOOD_DAY, "date": "2026-12-13"}
    assert "carried" not in S.failed_day("2026-12-13", today, {"sessions": 7}, "x")
