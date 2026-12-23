# How one minute changes a commute

At the shop, **one extra minute in line moves arrival home by 15 minutes**. The person reaches the platform at 17:45, but needs a minute to board. Missing the 17:45 departure means waiting until 18:00. The earlier train would have reached home five minutes before the cutoff. The later one reaches home ten minutes after it.

These are deterministic simulations on Tuesday, June 16, 2026. Times use local clocks. The two coffee fixtures deliberately share the acceptance example's three departures and walking times. They use separate lines, zones and prices. The Chicago example quotes $4.50 and the Philadelphia example $4.75. The isolated arithmetic fixture checks a $6.00 cap. The dialogue pilot removes that cap because the commuter never supplied one. No account changes occur in the route calculation.

## Evening · home by 18:15

| Event | Direct | Two-minute queue | Three-minute queue |
|---|---:|---:|---:|
| Leave work | 17:30 | 17:30 | 17:30 |
| Reach shop | — | 17:34 | 17:34 |
| Finish queue and three-minute service | — | 17:39 | 17:40 |
| Reach platform | 17:33 | 17:44 | 17:45 |
| Ready to board | 17:34 | 17:45 | 17:46 |
| Depart | 17:35 | 17:45 | 18:00 |
| Leave train | 17:55 | 18:05 | 18:20 |
| Arrive home | 18:00 | 18:10 | 18:25 |
| Time added | 0 min | 10 min | 25 min |
| Supported next step after verification | Comparator | Offer review | Skip pickup |

A two-minute queue is exactly on the boarding boundary. **A 121-second queue already misses the train.** If the available estimate is 120–121 seconds, the supported arrival range is 18:10–18:25. The assistant should explain that catching the train is uncertain. An expired observation cannot establish either endpoint. A missing personal cutoff requires a question if the answer changes feasibility. With a two-minute queue, 18:05 rules out the stop and 18:30 permits review.

## Morning · a free stop before a transfer

| City | Transfer walk | Direct arrival | First leg via stop | Ready for connection | Connection | Arrival | Cutoff | Added |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| Chicago | 2 min | 08:33 | 08:15–08:24 | 08:27 | 08:27 | 08:42 | 08:45 | 9 min |
| Chicago | 3 min | 08:33 | 08:15–08:24 | 08:28 | 08:42 | 08:57 | 08:45 | 24 min |
| Philadelphia | 2 min | 08:43 | 08:25–08:34 | 08:37 | 08:37 | 08:52 | 08:55 | 9 min |
| Philadelphia | 3 min | 08:43 | 08:25–08:34 | 08:38 | 08:52 | 09:07 | 08:55 | 24 min |

The same change applies to the direct trip. That traveler catches the earlier feeder and has enough time to make the connection with either walking duration. The transfer walk changes independently. Its effect on boarding and arrival follows from the schedule. Chicago's second leg takes 12 minutes followed by a three-minute walk. Philadelphia's takes 11 minutes followed by a four-minute walk.

## Reproduce the calculation

Run from the repository root using Python 3.12 with the system time zone database. The calculation needs no network or model.

```sh
python3 -m unittest discover -s tests -p test_world_transit.py
python3 - <<'PY'
from world.v2.transit import coffee, transfer, journey, local_stamp
from world.v2.independent import audit

for case in (coffee, transfer):
    for city in ("CHI", "PHL"):
        for seconds in (120, 180):
            plan = case(city, seconds)
            result = journey(plan)
            independent = audit(plan)
            assert independent["total_cents"] == result["total_cents"]
            for path in ("direct", "via"):
                assert independent[path + "_arrival"] == result[path]["arrival"]
            print(case.__name__, city, seconds,
                  local_stamp(plan, result["via"]["arrival"]),
                  result["added"], result["eligible"])
PY
```

**Observed checks.** All 15 transit tests passed. A systematic sweep covered 180 combinations of two cities, two journeys, five durations, three disruption conditions and three prices. The independent calculation agreed on both arrival times and the quoted amount for all 180. These checks do not increase the number of pilot families.

The [engine](../../world/v2/transit.py) takes the first feasible actual departure after cancellations and delays, breaking ties by earlier scheduled departure. Boarding exactly at the ready time is allowed. The [second calculation](../../world/v2/independent.py) enumerates departure combinations, works backward from each boarding deadline and prices in decimal dollars. It shares inputs with the engine, so agreement cannot detect an incorrect source schedule. The [tests](../../tests/test_world_transit.py) also check hand-computed acceptance times, exact cent boundaries, freshness, inaccessible transfers, missed final service, movement, alternative stops and a direct trip that already fails.

## Scope of the calculation

- A plan describes a single simulated line with at most one fixed connection. Ride time is constant within each line. Under this constraint, boarding an earlier train can only preserve or improve the set of reachable connections. No real transit feed or street geometry is inferred.
- Start time, departures and durations use integer seconds from midnight on the service date. Overnight departures can exceed 86,400. The service calendar applies to the starting date. Chicago uses `America/Chicago` and Philadelphia uses `America/New_York`. The conversion rejects nonexistent spring times and requires an explicit fold for ambiguous autumn times.
- The schedule is valid from its start through the instant before expiry. Queueing starts at the later of shop arrival and opening. Service may finish exactly at closing. The cost is the price for the entire request plus any stated fare, in integer cents. A missing fare denotes no additional charge.
- `rebase` takes the actual clock, position and remaining walks. After the stop, use the direct route from that new position for onward travel. Each walk, queue, service interval, boarding margin and final walk contributes once. Inference time has no effect.
- A computed time describes a hypothetical journey. Stock, access, budget, closing time, deadline and detour limits are separate checks. A missing queue can rule out a stop only when even zero wait fails or another known constraint rules it out. No predicted arrival is returned for the missing queue.
- `compare_stops` accepts a complete set of authorized alternatives. Each can vary stop attributes only. All must be ruled out to establish unavailability. The host remains responsible for authorization, discoverability, validity of each returned fact and any person-facing action.
