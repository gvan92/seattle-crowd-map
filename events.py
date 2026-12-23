#!/usr/bin/env python3
"""Look up today's concerts, games and shows in Seattle and estimate each crowd.
Needs a Ticketmaster key in TICKETMASTER_KEY.  Writes [folder]/live/events.json.
Only current events are kept; nothing from Ticketmaster goes into the history."""
import datetime as dt, json, os, pathlib, re, sys, urllib.parse, urllib.request

API = "https://app.ticketmaster.com/discovery/v2/events.json"
CENTER = "c23nb"                       # geohash for central Seattle
# venue name pattern, published capacity (rounded), assumed share filled
VENUES = [
    (r"lumen field|centurylink field", 68740, .95), (r"t-mobile park", 47370, .65),
    (r"climate pledge", 17200, .85), (r"wamu theater", 6700, .85), (r"mccaw hall", 2900, .85),
    (r"paramount theat", 2807, .85), (r"recital hall", 536, .85), (r"benaroya", 2500, .85),
    (r"showbox sodo", 1800, .85), (r"showbox", 1100, .85), (r"neptune theat", 1000, .85),
    (r"el coraz", 807, .85), (r"neumos", 750, .85), (r"madame lou", 300, .85),
    (r"crocodile", 750, .85), (r"studio seven", 750, .85), (r"washington hall", 735, .85),
    (r"nectar", 450, .85), (r"columbia city theater", 325, .85), (r"barboza", 200, .85)]
UNKNOWN = 300                          # assumed crowd where we have no capacity
HOURS = {"Music": 3, "Sports": 3, "Arts & Theatre": 2.5}
EXTRAS = re.compile(r"\b(parking|suites?|vip|package|upgrade|add-?on|shuttle|club access|pre-?game|tours?:? of|"
                    r"season tickets?|deposit|voucher)\b", re.I)


def crowd(venue, genre):
    for pattern, seats, full in VENUES:
        if re.search(pattern, venue, re.I):
            if "lumen" in pattern and genre == "Soccer":
                seats, full = 37722, .85
            return round(seats * full, -2 if seats > 1000 else -1), True
    return UNKNOWN, False


def parse(reply):
    found = []
    for e in reply.get("_embedded", {}).get("events", []):
        dates, start = e.get("dates", {}), e.get("dates", {}).get("start", {})
        venue = (e.get("_embedded", {}).get("venues") or [{}])[0]
        kind = (e.get("classifications") or [{}])[0]
        segment = kind.get("segment", {}).get("name")
        if (segment not in HOURS or not start.get("dateTime") or start.get("timeTBA") or start.get("noSpecificTime")
                or dates.get("status", {}).get("code") in ("canceled", "cancelled", "postponed")
                or EXTRAS.search(e.get("name", "")) or not venue.get("location")):
            continue
        t = int(dt.datetime.fromisoformat(start["dateTime"].replace("Z", "+00:00")).timestamp())
        people, known = crowd(venue.get("name", ""), kind.get("genre", {}).get("name"))
        found.append({"name": e["name"], "venue": venue.get("name", ""), "url": e.get("url", ""), "t": t,
                      "end": t + int(HOURS[segment] * 3600), "people": int(people), "known": known,
                      "at": [float(venue["location"]["latitude"]), float(venue["location"]["longitude"])]})
    keep = []
    for e in sorted(found, key=lambda e: (e["t"], len(e["name"]))):     # one listing per venue and time
        if not any(k["venue"] == e["venue"] and abs(k["t"] - e["t"]) < 5400 for k in keep):
            keep.append(e)
    return keep


def fetch(key):
    now, z = dt.datetime.now(dt.timezone.utc), "%Y-%m-%dT%H:%M:%SZ"
    q = dict(apikey=key, geoPoint=CENTER, radius=9, unit="miles", size=200, sort="date,asc",
             startDateTime=(now - dt.timedelta(hours=24)).strftime(z), endDateTime=(now + dt.timedelta(hours=30)).strftime(z))
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "public-feed-reader/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


if __name__ == "__main__":
    out, key = pathlib.Path(sys.argv[1]), os.environ.get("TICKETMASTER_KEY", "").strip()
    if not key:
        sys.exit("events skipped: no Ticketmaster key yet")
    try:
        events = parse(fetch(key))
    except Exception as e:                       # never print the address: it holds the key
        sys.exit(f"events failed: {type(e).__name__} {getattr(e, 'code', '')}")
    (out / "live" / "events.json").write_text(json.dumps({"events": events}, separators=(",", ":")))
    print("events:", len(events), "with known capacity:", sum(e["known"] for e in events))
