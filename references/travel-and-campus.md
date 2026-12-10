# Travel time between classes

Two classes don't overlap but still can't both be taken if there isn't time to get from one to the other. The engine judges every back-to-back pair on the same day:

- `gap >= travel`: fine
- `gap + grace_min >= travel`: **tight**, possible only if the earlier class lets out on time or the later one starts late
- otherwise: **clash**, not enough time to get there

## Setting it up

1. **Zones.** Split campus into areas a student would think of separately, for example "North Campus" vs. "Central Campus", or "East" vs. "West", or "Main campus" vs. "Medical campus". Give each a `within` time, the typical walk between two buildings in that area.
2. **Between zones.** Add `"A|B": minutes` for each pair of zones, door to door, including waiting for a bus or shuttle.
3. **Building pairs.** Add `["BLDG1", "BLDG2", minutes]` for pairs that differ much from the zone default, such as buildings across the street or at opposite corners.
4. **Commitments far from everything** (an off-campus job, a fellowship house) can carry `travel_from_zone`, for example `{"C": 25, "N": 35}`.
5. **Grace.** Some schools start classes a fixed number of minutes after the listed time. U-M's "Michigan Time" is 10 minutes. Set `grace_min` and `grace_label` if that applies, and note any exceptions (U-M's business school lists real start times). If there is no convention, use 0.

## Estimating

- Walking: about 80 m (260 ft) per minute, plus a minute or two to leave a building and find the room.
- Campus bus: average wait plus ride plus walking at both ends. If buses run every 10 minutes, budget about 5 for the wait.
- Bikes cut walking time roughly in half but add locking and unlocking.
- Ask the student. They usually know which walks are long. When in doubt, err slightly long, and say on the page that times are estimates.

## Rooms you don't know

`zone: "unknown"` (TBA, arranged, not listed) means the engine can't judge travel. It flags transfers closer than `unknown_gap` minutes as tight, with the reason "one room isn't known". `zone: "remote"` means zero travel. A student joining remotely from home right after an in-person class may need time anyway, so add a note if that applies.
