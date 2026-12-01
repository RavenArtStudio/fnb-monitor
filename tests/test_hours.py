"""Tests for the Busiest hours card: hour conversion, the hourly store, the daypart table, the small-sample wording."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "snapshot"))
import hours as H  # noqa: E402

UTC = dt.timezone.utc
DUBAI, _ = H.load_tz("Asia/Dubai")
NY, _ = H.load_tz("America/New_York")


def D(*a):
    return dt.datetime(*a, tzinfo=UTC)


# ---- hour conversion -------------------------------------------------------
def test_ga_property_time_to_utc():
    ga_tz, _ = H.load_tz("America/Los_Angeles")           # Nov: UTC-8
    assert H.ga_hour_key("2026112821", ga_tz) == "2026-11-29T05:00Z"
    ga_tz, _ = H.load_tz("Asia/Kolkata")                   # UTC+5:30 gives a half hour; GA hours are whole hours of its own clock
    assert H.ga_hour_key("2026112800", ga_tz) == "2026-11-27T18:30Z"


def test_sc_keys_to_utc():
    assert H.sc_hour_key("2026-11-28T09:00:00-08:00") == "2026-11-28T17:00Z"
    assert H.sc_hour_key("2026-11-28T09:00:00Z") == "2026-11-28T09:00Z"
    assert H.sc_hour_key("2026-11-28T09:00:00") == "2026-11-28T09:00Z"


def test_day_boundary_ga_to_market():
    # GA property in Los Angeles; market Dubai (UTC+4). 22:00 on Nov 28 in LA is 06:00 UTC Nov 29, which is 10:00 Nov 29 in Dubai.
    la, _ = H.load_tz("America/Los_Angeles")
    rows = [(["2026112822"], [3.0, 2.0]), (["2026112823"], [1.0, 0.0])]
    sess = H.ga_hours(rows, la)
    assert sess == {"2026-11-29T06:00Z": [3, 2], "2026-11-29T07:00Z": [1, 0]}
    P = H.profile(sess, None, DUBAI, dt.date(2026, 11, 29), dt.date(2026, 11, 29))
    assert P["s"][10] == 3 and P["s"][11] == 1 and P["n"] == 4
    # the same sessions belong to Nov 28 for a New York market's late evening? 06:00 UTC = 01:00 Nov 29 in New York
    P = H.profile(sess, None, NY, dt.date(2026, 11, 28), dt.date(2026, 11, 28))
    assert P["n"] == 0


def test_utc_late_evening_lands_on_next_market_day():
    sess = {"2026-11-28T21:00Z": [5, 4], "2026-11-28T19:00Z": [2, 1]}   # 01:00 and 23:00 Dubai
    P = H.profile(sess, None, DUBAI, dt.date(2026, 11, 28), dt.date(2026, 11, 28))
    assert P["n"] == 2 and P["s"][23] == 2
    P = H.profile(sess, None, DUBAI, dt.date(2026, 11, 29), dt.date(2026, 11, 29))
    assert P["n"] == 5 and P["s"][1] == 5
    assert P["grid"][6][3] == 5                                          # Sunday, night


def test_dst_follows_the_zone():
    sess = {"2026-07-01T13:00Z": [1, 1], "2026-12-01T13:00Z": [1, 1]}    # New York: 09:00 in July, 08:00 in December
    P = H.profile(sess, None, NY, dt.date(2026, 7, 1), dt.date(2026, 12, 1))
    assert P["s"][9] == 1 and P["s"][8] == 1


def test_unknown_zone_falls_back_to_utc():
    tz, label = H.load_tz("Mars/Olympus")
    assert tz is UTC and label == "UTC"
    assert H.load_tz("America/New_York")[1] == "New York"


# ---- the hourly store ------------------------------------------------------
def test_merge_newest_wins_and_adds():
    now = D(2026, 11, 30, 12)
    s = H.merge_hourly({"hours": {}}, {"2026-11-29T10:00Z": [4, 1], "2026-11-29T11:00Z": [2, 0]}, "2026-11-20T00:00Z", now)
    s = H.merge_hourly(s, {"2026-11-29T11:00Z": [5, 1], "2026-11-30T09:00Z": [1, 0]}, "2026-11-27T00:00Z", now)
    assert s["hours"]["2026-11-29T10:00Z"] == [4, 1]
    assert s["hours"]["2026-11-29T11:00Z"] == [5, 1]            # newest value wins
    assert list(s["hours"]) == sorted(s["hours"])
    assert s["since"] == "2026-11-20T00:00Z"                    # the earliest fetch start is kept


def test_merge_prunes_to_120_days():
    now = D(2026, 11, 30, 12)
    old = (now - dt.timedelta(days=121)).replace(minute=0, second=0, microsecond=0)
    keep = (now - dt.timedelta(days=119)).replace(minute=0, second=0, microsecond=0)
    store = {"since": H.zkey(old), "hours": {H.zkey(old): [9, 9], H.zkey(keep): [1, 0]}}
    s = H.merge_hourly(store, {"2026-11-30T10:00Z": [2, 0]}, "2026-11-27T00:00Z", now)
    assert H.zkey(old) not in s["hours"] and H.zkey(keep) in s["hours"] and "2026-11-30T10:00Z" in s["hours"]
    assert s["since"] >= H.zkey(now - dt.timedelta(days=120))


def test_store_survives_missing_and_broken_files(tmp_path):
    p = tmp_path / "hourly.json"
    assert H.load_store(p)["hours"] == {}
    p.write_text("{not json")
    assert H.load_store(p)["hours"] == {}
    H.save_store(p, {"v": 1, "since": None, "hours": {"2026-11-29T10:00Z": [1, 0]}})
    assert H.load_store(p)["hours"] == {"2026-11-29T10:00Z": [1, 0]}


def test_impressions_only_count_where_stored():
    sess = {}
    impr = {"2026-11-27T10:00Z": [9, 1], "2026-11-29T10:00Z": [4, 1]}
    P = H.profile(sess, impr, DUBAI, dt.date(2026, 11, 25), dt.date(2026, 11, 30), since="2026-11-28T00:00Z")
    assert P["imp"] == 4 and P["i"][14] == 4                      # Nov 27 is before the store started
    assert P["imp_first"] == dt.date(2026, 11, 28)


# ---- dayparts and headline -------------------------------------------------
def make_sessions():
    # Dubai = UTC+4. Mon Nov 23: 07:00 (morning) x2, 20:00 (evening) x3. Tue Nov 24: 02:00 night x1, 13:00 afternoon x4
    return {"2026-11-23T03:00Z": [2, 1], "2026-11-23T16:00Z": [3, 2], "2026-11-23T22:00Z": [1, 0], "2026-11-24T09:00Z": [4, 3]}


def test_daypart_table():
    P = H.profile(make_sessions(), None, DUBAI, dt.date(2026, 11, 23), dt.date(2026, 11, 29))
    assert P["grid"][0] == [2, 0, 3, 0]                           # Mon: morning 2, evening 3
    assert P["grid"][1] == [0, 4, 0, 1]                           # Tue: afternoon 4, night 1 (02:00 local)
    t = H.table(P)
    assert t["cols"][:5] == ["Day", "Morning", "Afternoon", "Evening", "Night"]
    assert t["rows"][0] == ["Mon", 2, 0, 3, 0, 5] and t["rows"][6] == ["Sun", 0, 0, 0, 0, 0]
    assert t["foot"][1:5] == ["20%", "40%", "30%", "10%"]
    assert sum(sum(r[1:5]) for r in t["rows"]) == P["n"] == 10


def test_headline_is_a_daypart_with_its_share():
    P = H.profile(make_sessions(), None, DUBAI, dt.date(2026, 11, 23), dt.date(2026, 11, 29))
    assert H.headline(P) == ("Afternoon", 40)
    empty = H.profile({}, None, DUBAI, dt.date(2026, 11, 23), dt.date(2026, 11, 29))
    assert H.headline(empty) is None


def test_windows_follow_the_toggle():
    end = dt.date(2026, 11, 30)
    launch = dt.date(2026, 11, 15)
    assert H.window_days("7d", end, launch) == (dt.date(2026, 11, 24), end)
    assert H.window_days("30d", end, launch) == (dt.date(2026, 11, 1), end)
    assert H.window_days("all", end, launch) == (launch, end)


# ---- small-sample wording and the card ------------------------------------
def card_from(n_per_hour, store=None):
    now = D(2026, 12, 1, 6)
    sess = {}
    for d in range(15, 31):                                         # Nov 15 to Nov 30, evening hours busiest
        for h in range(24):
            k = H.zkey(D(2026, 11, d, h) - dt.timedelta(hours=4))   # Dubai hour h
            sess[k] = [n_per_hour(h), 0]
    return H.build_card("FNB Performance", "Dubai", DUBAI, "Asia/Dubai", sess, store or {"since": None, "hours": {}},
                        dt.date(2026, 11, 15), now, "Consent text.")


def test_small_sample_says_too_few():
    c = card_from(lambda h: 1 if h in (19, 20, 21) else 0)          # 3 a day x 16 days = 48 sessions
    assert c["w"]["all"]["stats"]["total"] == 48 and c["stats"]["total"] == 21 < H.SMALL
    assert c["hrs"]["small"] is True
    assert "Too few sessions for a firm pattern" in c["hrs"]["sample"]
    assert any(p["type"] == "caution" and "firm pattern" in p["title"] for p in c["patterns"])
    assert c["next"] == []                                          # no steps on a small sample
    assert c["hrs"]["headline"]["name"] == "Evening"


def test_enough_sessions_gets_a_step_and_no_warning():
    c = card_from(lambda h: 10 if 18 <= h < 24 else 1 if h < 18 and h % 3 == 0 else 0)   # 66 a day, 462 in 7 days
    assert c["stats"]["total"] >= H.SMALL
    assert not c["hrs"]["small"]
    assert not any(p["type"] == "caution" for p in c["patterns"])
    assert c["hrs"]["headline"]["name"] == "Evening" and c["hrs"]["headline"]["text"].startswith("Evening, ")
    assert len(c["next"]) == 1 and "18:00 to 00:00 Dubai time" in c["next"][0]["t"] and "91% of visits" in c["next"][0]["t"]


def test_card_carries_all_three_windows_and_checks_out():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import check_board
    c = card_from(lambda h: 3 if 18 <= h < 24 else 0)
    assert c["wins"] == ["7d", "30d", "all"] and set(c["w"]) == {"30d", "all"}
    assert c["w"]["all"]["periodLabel"] == "Nov 15 to Nov 30" and c["periodLabel"] == "Nov 24 to Nov 30"
    assert c["stats"]["total"] == 3 * 6 * 7
    assert check_board.check({"cards": [c]}) == []


def test_impressions_series_when_stored():
    store = {"since": "2026-11-27T00:00Z", "hours": {"2026-11-28T16:00Z": [7, 1], "2026-11-29T16:00Z": [3, 0]}}   # 20:00 Dubai
    c = card_from(lambda h: 1, store)
    assert c["hrs"]["imp"][20] == 10 and c["hrs"]["impTotal"] == 10 and c["hrs"]["impFrom"] == "2026-11-27"
    none = card_from(lambda h: 1)
    assert none["hrs"]["imp"] is None


def test_unavailable_card_is_plain():
    c = H.unavailable_card("FNB Performance", "Dubai")
    assert c["kind"] == "hours" and c["hrs"]["empty"] and "not available yet" in c["hrs"]["empty"]
    assert c["wins"] == ["7d"] and c["stats"]["total"] == 0 and c["next"] == []


# ---- the engine never lets this card break the rest ------------------------
def test_engine_failure_gives_unavailable_card(monkeypatch):
    import snapshot as S

    class Boom:
        def post(self, *a, **k):
            raise RuntimeError("network down")
    assert S.hours_card(None)["hrs"]["empty"]
    assert S.hours_card(Boom())["hrs"]["empty"]
    cards = [{"id": "views", "group": "Website"}, {"id": "impressions", "group": "Google Search"}]
    S.add_hours_card(cards, None)
    assert [c["id"] for c in cards] == ["views", "hours", "impressions"]


def test_engine_converts_with_mocked_ga_and_sc_store(monkeypatch, tmp_path):
    import snapshot as S
    monkeypatch.setattr(S, "HOURLY", tmp_path / "hourly.json")

    def fake_ga(sess, start, end, dims, metrics, flt=None, limit=1000, order=None, meta=None):
        assert dims == ["dateHour"] and "sessions" in metrics
        meta["timeZone"] = "America/Los_Angeles"
        return [(["2026112822"], [3.0, 2.0])]
    monkeypatch.setattr(S, "ga", fake_ga)
    c = S.hours_card(object())
    assert c["hrs"]["empty"] is None
    assert c["w"]["all"]["main"]["series"]["fnb-performance"][10]["value"] == 3      # 22:00 LA = 10:00 next day in Dubai
    hj = {"rows": [{"keys": ["2026-11-29T09:00:00-08:00"], "impressions": 6, "clicks": 1}]}
    S.store_hourly(hj, dt.date(2026, 11, 20), D(2026, 11, 30))
    assert H.load_store(tmp_path / "hourly.json")["hours"] == {"2026-11-29T17:00Z": [6, 1]}
