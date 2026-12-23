#!/usr/bin/env python3
"""Fetch the live King County Metro bus feed and Lime scooter/bike feed once, keep the last hour for the map,
and append one line per reading to a daily history file.  Standard library only."""
import json, math, os, sys, time, gzip, pathlib, urllib.request, urllib.parse
import wsdot

FEED = "https://s3.amazonaws.com/kcm-alerts-realtime-prod/vehiclepositions_enhanced.json"
LIME = "https://data.lime.bike/api/partners/v2/gbfs/seattle/free_bike_status"
AREA = (47.47, 47.76, -122.46, -122.20)          # south, north, west, east
LEVELS = ["EMPTY", "MANY_SEATS_AVAILABLE", "FEW_SEATS_AVAILABLE",
          "STANDING_ROOM_ONLY", "CRUSHED_STANDING_ROOM_ONLY", "FULL"]
KEEP_SECONDS = 3600
MAX_AGE = 600                                    # skip buses silent for 10 minutes


def frame(feed):
    now, buses = int(feed["header"]["timestamp"]), []
    for e in feed["entity"]:
        v = e.get("vehicle") or {}
        p = v.get("position")
        if not p or now - int(v.get("timestamp", now)) > MAX_AGE:
            continue
        lat, lon = p["latitude"], p["longitude"]
        if not (AREA[0] < lat < AREA[1] and AREA[2] < lon < AREA[3]):
            continue
        status = v.get("occupancy_status")
        buses.append([round(lat, 5), round(lon, 5),
                      LEVELS.index(status) if status in LEVELS else -1,
                      v.get("trip", {}).get("route_id", "")])
    return {"t": now, "b": buses}


def lime_trips(feed, state):
    """Lime hides a vehicle while it is rented and gives it a new id afterwards, so
    ids that vanish are trips starting and new ids are trips ending.  Returns None
    when there is no recent earlier reading to compare with."""
    now = int(feed["last_updated"])
    seen = {b["bike_id"]: [b["lat"], b["lon"]] for b in feed["data"]["bikes"]}
    old = json.loads(state.read_text()) if state.exists() else None
    state.write_text(json.dumps({"t": now, "seen": seen}, separators=(",", ":")))
    if not old or not 0 < now - old["t"] <= 1200:
        return None
    gone = [p for i, p in old["seen"].items() if i not in seen]
    new = [p for i, p in seen.items() if i not in old["seen"]]
    # an id that changed while the vehicle stayed put is not a trip
    def near(p, q):
        return math.hypot(p[0] - q[0], (p[1] - q[1]) * 0.674) < 0.00015
    kept = [p for p in gone if not any(near(p, q) for q in new)]
    ended = [q for q in new if not any(near(p, q) for p in gone)]
    r = lambda pts: [[round(a, 5), round(b, 5)] for a, b in pts]
    return {"sec": now - old["t"], "start": r(kept), "end": r(ended)}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "public-feed-reader/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def save(new, out):
    """Add a reading to live/latest.json and give it its own small history file."""
    latest = out / "live" / "latest.json"
    latest.parent.mkdir(parents=True, exist_ok=True)
    frames = json.loads(latest.read_text())["frames"] if latest.exists() else []
    if frames and frames[-1]["t"] >= new["t"]:
        return False
    frames = [f for f in frames if new["t"] - f["t"] <= KEEP_SECONDS] + [new]
    latest.write_text(json.dumps({"frames": frames}, separators=(",", ":")))
    path = out / "history" / time.strftime("%Y/%m/%d/%H%M%S.json.gz", time.gmtime(new["t"]))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(new, separators=(",", ":")).encode()))
    return True


def read_once(out):
    f = frame(get(FEED))
    try:
        trips = lime_trips(get(LIME), out / "lime_state.json")
        if trips:
            f["s"] = trips
    except Exception as e:                       # buses alone still make a map
        print("scooter feed failed:", e)
    code = os.environ.get("WSDOT_ACCESS_CODE", "").strip()
    if code:
        f.update(wsdot.read(get, urllib.parse.quote(code), f["t"], AREA))
    print("saved" if save(f, out) else "no change", f["t"], len(f["b"]), "buses",
          {k: v if k == "sec" else len(v) for k, v in f.get("s", {}).items()},
          "roads", len(f.get("r", [])), "docks", [d[2] for d in f.get("f", [])], flush=True)


if __name__ == "__main__":
    # collect.py [output folder] [number of readings] [seconds between readings]
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "out")
    count, gap = [int(x) for x in (sys.argv[2:4] + ["1", "75"][len(sys.argv[2:4]):])]
    out.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        if i:
            time.sleep(gap)
        read_once(out)
