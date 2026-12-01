"""Busiest hours card (Checkpoint 32): sessions and search impressions by hour of day, in the site's market time zone.

Sessions come from one Google Analytics report with the dateHour dimension (launch date to today), read in the
property's own time zone and converted. Search impressions and clicks by hour are kept in a small store next to
cards.json (hourly.json, keyed by UTC hour, newest value wins, 120 days) because Search Console only serves the
last days of hourly data.

Everything here is plain functions on plain data so it can be tested without Google. snapshot.py calls build_card()
inside a try block: any failure leaves the card in its "not available yet" state and the other cards untouched.
"""
import datetime as dt
import json
from pathlib import Path

UTC = dt.timezone.utc
KEEP_DAYS = 120
SMALL = 200                 # fewer sessions than this in a window: too few for a firm pattern
FIRM_SHARE = 40             # a daypart needs at least this share of visits (an even split is 25) to justify a step
DAYPARTS = [("Morning", "6 to 12", 6, 12), ("Afternoon", "12 to 18", 12, 18), ("Evening", "18 to 24", 18, 24), ("Night", "0 to 6", 0, 6)]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WINDOWS = ("7d", "30d", "all")
UNAVAILABLE = "Hourly figures are not available yet. The card fills in when a snapshot has read them."

f = lambda n: f"{n:,}" if isinstance(n, int) else (f"{n:,.1f}" if isinstance(n, float) else str(n))
short = lambda d: f"{d.strftime('%b')} {d.day}"
zkey = lambda t: t.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ")


def zparse(k):
    return dt.datetime.strptime(k, "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)


# ---------------------------------------------------------------- time zones
def load_tz(name):
    """(tzinfo, label) for an IANA name; UTC when the name is empty or unknown."""
    try:
        from zoneinfo import ZoneInfo
        if name and name != "UTC":
            return ZoneInfo(name), name.split("/")[-1].replace("_", " ")
    except Exception:
        pass
    return UTC, "UTC"


def ga_hour_key(s, ga_tz):
    """GA dateHour '2026112821' (hour 21 of Nov 28 in the property's time zone) -> UTC hour key."""
    t = dt.datetime.strptime(s, "%Y%m%d%H").replace(tzinfo=ga_tz)
    return zkey(t)


def sc_hour_key(s):
    """Search Console HOUR key ('2026-11-28T09:00:00-08:00') -> UTC hour key. A key without an offset is read as UTC."""
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=UTC)
    return zkey(t.replace(minute=0, second=0, microsecond=0))


# ---------------------------------------------------------------- Google Analytics: sessions by hour
def ga_hours(rows, ga_tz):
    """Rows of the dateHour report [([dateHour], [sessions, engaged])] -> {utc hour key: [sessions, engaged]}."""
    out = {}
    for d, m in rows:
        try:
            k = ga_hour_key(d[0], ga_tz)
        except Exception:
            continue
        cur = out.setdefault(k, [0, 0])
        cur[0] += int(m[0])
        cur[1] += int(m[1]) if len(m) > 1 else 0
    return out


# ---------------------------------------------------------------- Search Console: the hourly store
def load_store(path):
    try:
        j = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(j.get("hours"), dict):
            return j
    except Exception:
        pass
    return {"v": 1, "since": None, "hours": {}}


def merge_hourly(store, rows, since, now, keep_days=KEEP_DAYS):
    """Merge Search Console hourly rows ({utc hour key: [impressions, clicks]}) into the store; the newest value wins.

    since: the first UTC hour key the fetch asked for (hours with no row inside the fetched range had no searches).
    Hours older than keep_days are dropped and `since` moves up with them. Returns the store.
    """
    hours = dict(store.get("hours") or {})
    for k, v in rows.items():
        hours[k] = [int(v[0]), int(v[1])]
    cut = zkey(now - dt.timedelta(days=keep_days))
    hours = {k: v for k, v in hours.items() if k >= cut}
    old = store.get("since")
    s = min([x for x in (old, since) if x], default=None)
    if s and s < cut:
        s = cut
    return {"v": 1, "since": s, "hours": dict(sorted(hours.items()))}


def save_store(path, store):
    p = Path(path)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, separators=(",", ":")), encoding="utf-8")
    tmp.replace(p)


# ---------------------------------------------------------------- the profile
def daypart_of(h):
    for i, (_, _, a, b) in enumerate(DAYPARTS):
        if a <= h < b:
            return i
    return 0


def window_days(wkey, end, launch):
    """(first, last) local dates of a window ending on the latest complete day."""
    n = {"7d": 7, "30d": 30}.get(wkey)
    first = launch if n is None else end - dt.timedelta(days=n - 1)
    return first, end


def profile(sessions, impr, tz, first, last, since=None):
    """Sum sessions (and, where stored, impressions and clicks) by local hour of day and by weekday x daypart.

    sessions: {utc key: [sessions, engaged]}; impr: {utc key: [impressions, clicks]} or None;
    first/last: local dates of the window, inclusive; since: first UTC hour key the impressions store covers.
    """
    P = {"s": [0] * 24, "e": [0] * 24, "i": [0] * 24, "c": [0] * 24, "grid": [[0] * 4 for _ in range(7)],
         "n": 0, "imp": 0, "clk": 0, "imp_first": None, "has_imp": bool(impr) or bool(since), "first": first, "last": last}
    for k, v in sessions.items():
        t = zparse(k).astimezone(tz)
        if not first <= t.date() <= last:
            continue
        P["s"][t.hour] += v[0]
        P["e"][t.hour] += v[1] if len(v) > 1 else 0
        P["grid"][t.weekday()][daypart_of(t.hour)] += v[0]
        P["n"] += v[0]
    if P["has_imp"]:
        lo = since or min(impr)
        for k, v in (impr or {}).items():
            if k < lo:
                continue
            t = zparse(k).astimezone(tz)
            if not first <= t.date() <= last:
                continue
            P["i"][t.hour] += v[0]
            P["c"][t.hour] += v[1]
            P["imp"] += v[0]
            P["clk"] += v[1]
        if since:
            d0 = zparse(since).astimezone(tz).date()
            P["imp_first"] = max(first, d0) if d0 <= last else None
        else:
            P["imp_first"] = first
    return P


def dayparts(P):
    """Sessions per daypart, in DAYPARTS order."""
    return [sum(P["grid"][d][j] for d in range(7)) for j in range(4)]


def headline(P):
    """(daypart name, share in percent) of the busiest daypart, or None without sessions."""
    parts = dayparts(P)
    if not P["n"] or not max(parts):
        return None
    j = parts.index(max(parts))
    return DAYPARTS[j][0], round(100 * parts[j] / P["n"])


def table(P):
    sub = [s for _, s, _, _ in DAYPARTS]
    rows = [[WEEKDAYS[d]] + P["grid"][d] + [sum(P["grid"][d])] for d in range(7)]
    parts = dayparts(P)
    share = [f"{round(100 * v / P['n'])}%" if P["n"] else "--" for v in parts]
    return {"cols": ["Day"] + [d[0] for d in DAYPARTS] + ["All"], "subs": [""] + sub + [""], "rows": rows,
            "foot": ["Share"] + share + ["100%" if P["n"] else "--"], "max": max([max(r[1:5]) for r in rows] + [0])}


def clock(name):
    """'18:00 to 00:00' for a daypart name."""
    _, _, a, b = next(d for d in DAYPARTS if d[0] == name)
    return f"{a:02d}:00 to {b % 24:02d}:00"


def sample_text(P, label):
    """The plain statement of what the profile rests on, and whether it is enough."""
    span = f"{short(P['first'])} to {short(P['last'])}"
    n = P["n"]
    if n < SMALL:
        return (f"Too few sessions for a firm pattern: this rests on {f(n)} sessions from {span}, under {SMALL}. "
                f"Read the hours as a first look; a few visits can move them.", True)
    return f"{f(n)} sessions from {span}, {label} time.", False


# ---------------------------------------------------------------- card fields
def view_fields(wkey, P, label, source_names, ga_tz_name, consent):
    """The fields one window of the card carries (the 7-day ones sit on the card itself)."""
    hl = headline(P)
    n, span = P["n"], f"{short(P['first'])} to {short(P['last'])}"
    note, small = sample_text(P, label)
    tb = table(P)
    sess = P["s"]
    imp_line = None
    if P["has_imp"] and P["imp_first"]:
        imp_line = (f"{f(P['imp'])} search impressions from {short(P['imp_first'])}"
                    + ("" if P["imp_first"] <= P["first"] else f", where the window starts {short(P['first'])}"))
    pats = []
    if small:
        pats.append({"type": "caution", "title": "Too few sessions for a firm pattern",
                     "evidence": f"{f(n)} sessions from {span} is under the {SMALL} needed. Read the hours as a first look; a few visits can move them."})
    if hl:
        pats.append({"type": "peak", "title": f"{hl[0]} has the most visits, {hl[1]}%",
                     "evidence": f"{f(max(dayparts(P)))} of {f(n)} sessions started between {clock(hl[0]).replace(' to ', ' and ')} {label} time."})
    else:
        pats.append({"type": "caution", "title": "No sessions in this window", "evidence": f"Analytics recorded none from {span}."})
    if imp_line:
        pats.append({"type": "gap", "title": "Search impressions cover part of the window" if P["imp_first"] > P["first"] else "Search impressions by hour",
                     "evidence": imp_line + ". Google keeps hourly search data for about ten days, so the store grows from the first snapshot that read it."})
    elif not P["has_imp"]:
        pats.append({"type": "gap", "title": "No hourly search data stored yet",
                     "evidence": "The comparison line appears once a snapshot has stored Search Console's hourly figures."})
    nxt = []
    if not small and hl and hl[1] >= FIRM_SHARE:
        nxt.append({"t": f"Post and send at {clock(hl[0])} {label} time, when {hl[1]}% of visits start.",
                    "why": f"{f(n)} sessions from {span}.", "impact": "med", "owner": "owner"})
    caveats = [
        f"Hours are shown in {label} time. Google Analytics reports this property in {ga_tz_name}; each session is placed by the hour it started.",
        "Search impressions by hour come from Search Console's hourly data, which Google keeps for about ten days. "
        "The snapshot stores each run's hours, so the line covers only the hours stored so far.",
        "Google's hourly search figures are partial for the latest hours; the store keeps the newest value.",
        consent,
    ]
    unit = "sessions"
    raw_rows = [[f"{h:02d}:00", sess[h], P["e"][h], P["i"][h] if P["has_imp"] else None, P["c"][h] if P["has_imp"] else None] for h in range(24)]
    kp = [{"label": "Sessions in the profile", "value": f(n), "note": span},
          {"label": "Search impressions", "value": f(P["imp"]) if imp_line else "--",
           "note": f"from {short(P['imp_first'])}" if imp_line else "not stored yet"},
          {"label": "Time zone", "value": f"{label} time", "note": ""}]
    out = {"win": wkey, "sub": f"{source_names}, {span}, {label} time", "period": (P["last"] - P["first"]).days + 1,
           "periodLabel": span, "through": P["last"].isoformat(),
           "stats": {"total": n, "previousTotal": None, "change": None, "avgPerDay": round(n / max(1, (P["last"] - P["first"]).days + 1), 1),
                     "deltaText": f"{f(n)} sessions, {span}", "deltaTone": "",
                     "railText": f"{hl[1]}%" if hl else "", "railTone": ""},
           "kpis": kp,
           "main": {"dates": [f"{h:02d}" for h in range(24)], "series": {"fnb-performance": [{"date": f"{h:02d}", "value": sess[h]} for h in range(24)]},
                    "bucket": "hourofday", "heading": f"Sessions by hour of day, {label} time"},
           "hrs": {"label": label, "empty": None, "sample": note, "small": small,
                   "headline": {"name": hl[0], "share": hl[1], "text": f"{hl[0]}, {hl[1]}% of visits"} if hl else None,
                   "imp": P["i"] if (P["has_imp"] and imp_line) else None, "impTotal": P["imp"] if imp_line else None,
                   "impFrom": P["imp_first"].isoformat() if imp_line else None, "table": tb},
           "health": [{"site": "", "statusLabel": "Live", "through": P["last"].isoformat(), "via": source_names}],
           "breakdowns": [], "patterns": pats, "next": nxt,
           "questions": [
               {"intent": "status", "id": "total", "text": "What is the reading?",
                "answer": {"type": "stat", "value": hl[0] if hl else "--", "label": "Busiest daypart", "sub": f"{hl[1]}% of {f(n)} sessions" if hl else note}},
               {"intent": "change", "id": "dayparts", "text": "Which part of the day is busiest?",
                "answer": {"type": "table", "columns": ["Daypart", "Sessions"],
                           "rows": [[f"{DAYPARTS[j][0]} {DAYPARTS[j][1]}", f(v)] for j, v in enumerate(dayparts(P))], "note": ""}},
               {"intent": "trust", "id": "source", "text": "Where does this number come from?",
                "answer": {"type": "table", "columns": ["Feed", "Fields", "Status"],
                           "rows": [[source_names, "dateHour, sessions, engagedSessions (Analytics); HOUR, impressions, clicks (Search Console, stored)", "Live figures"]], "note": ""}},
               {"intent": "trust", "id": "caveats", "text": "What is excluded or uncertain?", "answer": {"type": "list", "items": caveats}}],
           "raw": {"columns": [f"Hour ({label} time)", "Sessions", "Engaged sessions", "Search impressions", "Search clicks"], "rows": raw_rows},
           "howCalculated": f"Sessions are summed by the hour they started, in {label} time, over the days shown. "
                            "Search impressions are summed the same way from the hours stored so far. "
                            "The table counts sessions by weekday and part of the day: morning 6 to 12, afternoon 12 to 18, evening 18 to 24, night 0 to 6."}
    return out


def unavailable_card(site_name, label, why=None):
    """The card while there is no hourly data: it says so and carries nothing that could mislead."""
    text = UNAVAILABLE
    return {"id": "hours", "group": "Website", "kind": "hours", "status": "waiting", "source": "Google Analytics", "short": "Busiest hours",
            "level": False, "sub": f"Google Analytics, {label} time", "available": True, "brand": "fnb-performance", "period": 0,
            "periodLabel": "", "label": "Busiest hours", "unit": "sessions", "through": None,
            "stats": {"total": 0, "previousTotal": None, "change": None, "avgPerDay": 0, "deltaText": "", "deltaTone": "", "railText": "", "railTone": ""},
            "kpis": [{"label": "Sessions in the profile", "value": "--", "note": "not read yet"},
                     {"label": "Search impressions", "value": "--", "note": "not stored yet"},
                     {"label": "Time zone", "value": f"{label} time", "note": ""}],
            "health": [{"site": site_name, "statusLabel": "Waiting", "through": None, "via": "Google Analytics"}],
            "main": {"dates": [f"{h:02d}" for h in range(24)], "series": {"fnb-performance": [{"date": f"{h:02d}", "value": 0} for h in range(24)]},
                     "bucket": "hourofday", "heading": f"Sessions by hour of day, {label} time"},
            "hrs": {"label": label, "empty": text + (f" ({why})" if why else ""), "sample": text, "small": True, "headline": None, "imp": None,
                    "impTotal": None, "impFrom": None, "table": None},
            "breakdowns": [], "wins": ["7d"], "next": [],
            "patterns": [{"type": "caution", "title": "Hourly data not available yet", "evidence": text}],
            "questions": [{"intent": "trust", "id": "caveats", "text": "What is excluded or uncertain?", "answer": {"type": "list", "items": [text]}}],
            "howCalculated": "Sessions by hour of day from Google Analytics, with search impressions by hour from Search Console when stored."}


def build_card(site_name, label, tz, ga_tz_name, sessions, store, launch, now, consent):
    """The finished card from sessions {utc key: [sessions, engaged]} and the hourly store."""
    end = now.astimezone(tz).date() - dt.timedelta(days=1)
    impr = {k: v for k, v in (store.get("hours") or {}).items()}
    since = store.get("since")
    src = "Google Analytics and Search Console" if (impr or since) else "Google Analytics"
    views = {}
    for w in WINDOWS:
        first, last = window_days(w, end, launch)
        if last < first:
            first = last
        views[w] = view_fields(w, profile(sessions, impr or None, tz, first, last, since), label, src, ga_tz_name, consent)
        views[w]["health"][0]["site"] = site_name
    c = {"id": "hours", "group": "Website", "kind": "hours", "status": "live", "source": "Google Analytics", "short": "Busiest hours",
         "level": False, "available": True, "brand": "fnb-performance", "label": "Busiest hours", "unit": "sessions",
         "wins": list(WINDOWS), "w": {k: v for k, v in views.items() if k != "7d"}}
    c.update(views["7d"])
    return c
