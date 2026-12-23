# How the 12-hour trial went

12:31 AM to 12:31 PM Pacific, Wednesday, Dec 23, 2026, scored against EXPECTED.md.

| Hour | People per camera picture | Model, downtown core | Bus riders (estimate) | Lime trips per hour |
|---|---|---|---|---|
| 1 AM | 0.6 | 2,700 | 64 | 234 |
| 2 AM | 0.4 | 2,400 | 63 | 292 |
| 3 AM | 0.4 | 2,200 | 30 | 206 |
| 4 AM | 0.6 | 2,900 | 79 | 290 |
| 5 AM | 0.5 | 4,900 | 343 | 391 |
| 6 AM | 0.9 | 12,400 | 850 | 680 |
| 7 AM | 1.4 | 26,500 | 1,148 | 812 |
| 8 AM | 2.9 | 41,600 | 1,137 | 911 |
| 9 AM | 3.5 | 48,500 | 1,042 | 938 |
| 10 AM | 3.9 | 51,600 | 1,079 | 1,001 |
| 11 AM | 4.4 | 53,900 | 1,185 | 1,076 |

People per picture is averaged camera by camera, so a camera with more fresh pictures does not count for more.

1. Quiet night: **pass.** 2 to 5 AM was 10% of 11 AM (limit 25%).
2. Morning climb: **pass.** Each of 6, 7, 8 and 9 AM beat the hour before.
3. Same shape: **pass.** Rank correlation 0.95 (needed 0.8). Streets filled later than the model: at 7 AM cameras were at 33% of their 11 AM level, the model at 49%.
4. Few gaps: **fail.** The map saved nothing from 12:41 to 1:57 AM (a bug, fixed). The camera counter ran all 144 rounds, but only 1,320 of 1,728 pictures (76%) were new; 405 had not changed since the round before and 3 failed to load.
5. Right by eye: **pass.** The counter found 103 people in 12 midday pictures, a check by eye about 98.
6. Buses and scooters: **pass.** Lowest at 3 AM, climbing from 5 AM.

This checks the daily shape on one day. It does not show that the size of the citywide estimate is right.
GitHub's own timer started the collector once (9:12 AM) in over 12 hours, instead of every 10 minutes.
