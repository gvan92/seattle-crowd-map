# Seattle crowd map

- `site/index.html`: the map. Reads `site/data/*.json`, refreshes every minute.
- `collect.py [folder] [readings] [seconds between]`: takes live readings (Metro buses + Lime scooters/bikes). Needs only Python 3.
- `.github/workflows/collect.yml`: runs the collector about every 10 minutes. The last hour goes to the `live` branch (overwritten each time); every reading is kept on the `history` branch.
- `.github/workflows/pages.yml`: puts `site/` online whenever it changes.
- `events.py`: today's concerts, games and shows from Ticketmaster, with crowds guessed from venue size. Switched off: Ticketmaster does not approve personal email addresses. To use it, add the `TICKETMASTER_KEY` repository secret and set `TICKETMASTER=true` in `site/index.html`. Capacities are published figures; the share filled and the 300 used for unknown venues are assumptions.
- `wsdot.py`: highway flow and ferry dock readings, used by `collect.py` when the `WSDOT_ACCESS_CODE` repository secret is set.
- `site/data/events.json`: hand-kept list of big games and concerts, in Seattle time. Add a line to add an event. Dates came from team, venue, CBS Sports and JamBase listings, checked December 22, 2026. Torrent crowds use their reported average (about 13,000); the rest are assumptions from venue size. Mariners, Sounders, Storm and Reign 2027 games still need adding once times are announced.
- `prep/`: one-off scripts that built `geo.json` (map shapes) and `model.json` (usual number of people out). They use scratch paths and need editing to rerun.

## How "Everyone out" works
Usual people away from home = people at work + shopping, eating, leisure and classes, for each 250 m square and hour.
Inputs: LEHD jobs 2024, Census 2020 population, Overture places, BLS time use table A-3 (2025), 816,600 residents (state estimate, April 2025).
Weekday attendance downtown is scaled so workers total 147,000 a day (Downtown Seattle Association, June 2026). That makes it a fitted number, not a test.
Judgement calls to check later, marked "(assumed)" in `prep/model.py`: attendance outside downtown (55%), share of eating and leisure done away from home, 15% extra for visitors, weekday and weekend factors, hourly work curves, holiday effects, and the range of -33% to +35%.
The estimate does not use the live feeds yet. That needs a few weeks of saved readings to know what normal looks like.

## Live view assumptions
Riders per bus level 2/14/30/45/60/65; 12-minute scooter rides. Per highway sensor, 40/70/100/170 people from wide open to stop and go, with wide open scaled down at quiet hours (assumes about half a mile of road per sensor). At ferry docks, 1.5 people per car space taken; walk-on passengers are not counted.

## Source notes
- Paid parking is 1 to 3 days late (last-48-hours set jzyn-cn4n, last-30-days set xkas-9n43), so it is a pattern, not live.
- City parking data is offered for research and entrepreneurial use.
- Ticketmaster's terms bar earning revenue from its API without an exception. Metro and Lime reuse terms not yet confirmed.
