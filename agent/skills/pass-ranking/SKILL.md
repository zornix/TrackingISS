# Skill: Pass Ranking

Heuristics for turning a list of satellite passes into ONE clear recommendation.

## Ranking order (apply in sequence, top wins)
1. `visible == true` beats `visible == false` (a pass you can't actually see is a last resort).
2. `brightness_score` ASCENDING — it is an astronomical magnitude, so LOWER = BRIGHTER (ISS ~ -1.8 beats a Starlink ~ 4.0).
3. Peak elevation DESCENDING — higher passes clear rooftops and trees.
4. Earliest `peak.time_iso` — sooner is easier to plan around.

## Kid-friendly filter
A pass is kid-friendly when peak elevation >= 30 degrees AND its local start time is before ~21:00. Prefer these when the user mentions kids; otherwise treat them as a tie-breaker.

## Widening on thin results (0-1 visible passes)
Widen the search and TELL the user you're doing it and why:
1. Broaden the group: `visual` -> `stations` -> `starlink`.
2. Then extend `hours_ahead`.
Re-rank after each widening; stop as soon as you have a solid visible pass.

## Output
Recommend exactly ONE headline pass. Mention 1-2 runners-up in a single sentence. Lead with the pick, not the method.
