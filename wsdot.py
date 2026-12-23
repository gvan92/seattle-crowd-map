"""Highway flow and ferry dock readings from Washington State DOT.
Needs a free access code in WSDOT_ACCESS_CODE.  Never print addresses here: they hold the code."""
import re

FLOW = "https://wsdot.wa.gov/Traffic/api/TrafficFlow/TrafficFlowREST.svc/GetTrafficFlowsAsJson?AccessCode="
FERRY = "https://www.wsdot.wa.gov/Ferries/API/Terminals/rest/terminalsailingspace?apiaccesscode="
DOCKS = {"seattle": (47.6026, -122.3393), "fauntleroy": (47.5232, -122.3960)}
LOOK_AHEAD = 5400                                # sailings leaving in the next 90 minutes


def when(text):
    """/Date(1798010000000-0800)/ -> seconds; the offset is only for display."""
    m = re.search(r"\((-?\d+)", text or "")
    return int(m.group(1)) / 1000 if m else 0


def roads(reply, now, area):
    """[lat, lon, level] per sensor, level 1 (wide open) to 4 (stop and go)."""
    words = {"WideOpen": 1, "Moderate": 2, "Heavy": 3, "StopAndGo": 4}
    out = []
    for s in reply:
        p, v = s.get("FlowStationLocation") or {}, s.get("FlowReadingValue")
        v = words.get(v, v)
        lat, lon = p.get("Latitude") or 0, p.get("Longitude") or 0
        if v in (1, 2, 3, 4) and area[0] < lat < area[1] and area[2] < lon < area[3] and abs(now - when(s.get("Time"))) < 1800:
            out.append([round(lat, 5), round(lon, 5), v])
    return out


def docks(reply, now):
    """[lat, lon, cars] per Seattle dock: spaces already taken on sailings leaving soon."""
    out = []
    for t in reply:
        at = DOCKS.get((t.get("TerminalName") or "").lower())
        if not at:
            continue
        cars = 0
        for d in t.get("DepartingSpaces") or []:
            if d.get("IsCancelled") or not -300 < when(d.get("Departure")) - now < LOOK_AHEAD:
                continue
            seats = d.get("MaxSpaceCount") or 0
            left = [max(0, s.get("DriveUpSpaceCount") or 0) + max(0, s.get("ReservableSpaceCount") or 0)
                    for s in d.get("SpaceForArrivalTerminals") or [] if s.get("DisplayDriveUpSpace")]
            if left:
                cars += max(0, seats - min(left))
        out.append([*at, cars])
    return out


def read(get, code, now, area):
    out = {}
    for key, url, parse in (("r", FLOW, lambda x: roads(x, now, area)), ("f", FERRY, lambda x: docks(x, now))):
        try:
            out[key] = parse(get(url + code))
        except Exception as e:
            print("state feed", key, "failed:", type(e).__name__, getattr(e, "code", ""))
    return out
