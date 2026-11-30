# Arena & Level — Review Log

## Review — 2026-11-26 — Verdict: NEEDS REVISION
Scope signal: L
Specialists: level-designer, systems-designer, lead-programmer, qa-lead, creative-director
Blocking items: 9 | Recommended: 7
Summary: Fairness skeleton sound; ranges, margins, field capacity, 4:4 spawn verified. Blocking: MVP cross-section inconsistent (steps, slopes, ridge profile, rocks); line-of-fire check undefined; ridge AC unpassable (15° fails on range, 20–30° already clears, no side angles from zones); data contract (axis mapping, 16-bit import, schema, bounds); arena content not hashed (replays); training variants fail validation; "경사 갑판" contradicts point symmetry; flaky statistical ACs; validator definitions and boundary ACs.
Prior verdict resolved: First review
- [DECISION 2026-11-26] Central ridge taller and shorter: crest 46 m (flat 8 m), base 24 m, |z| ≤ 25 — blocks < 30°, opens side lanes
- [DECISION 2026-11-26] Ramps (35°) at both ridge ends; flanks remain a fall
- [DECISION 2026-11-26] 20 launch arenas hand-made before Alpha using the Craft apps (/Applications/Craft); GDD first, production afterwards

## Reduced-scope check round 1 — 2026-11-30 — FAIL (qa-lead, systems-designer; lead-programmer hit usage limit)
Blocking: N1 ridge numbers used a simple model, not F2 (F2 reference harness: centre solutions from 31°, side lane from 23°); N2 mirror-match AC impossible (draw order follows team order); N3 `practiceForwardDeg` unit 0.1° vs Practice F1 int deg; N4 slope limits not defined in integer cm.
Other: rocks 6 m from zone, behind it, dome slope > 60°; Training V12 vs Tutorial lesson A; ridge `min` not stated; practice targets on the ridge flank; practice-range AC false; no UnknownArena AC; yMax not a shell ceiling; fixedFields decimetre grid; F2 build cost.
Fixes 2026-11-30: F2 rewritten (integer powerTenths bisection, TANK_HIT_CENTER_Y, reference table, cost/one-direction note) with margin ACs (centre 0–28° none, 32° hit; side 24–29° hit); mirrored one-shot TestState AC (≤ 1 mm) + match statistics stay ADVISORY; deg int 0–359 + cm→m loader rule; V07/V08 in cm (36 / 1,143, 4-neighbour, ring and outward neighbour defined); rocks moved to (−53, 0/±30), r 5, +4 m (max 164 cm/m < 173, V04 still passes 1,865/1,865); Training skips V12 only when all slots fixed; ridge = min(rx, rz), half-up baking; Practice Mode Rule 5 (e) slope check + F1 example fixed; concrete practice ACs; UnknownArena and format ACs; registry entries added (and a pre-existing YAML quoting error in `gauge_credit_cap_bp` fixed).

## Reduced-scope check round 2 — 2026-11-30 — qa-lead PASS; systems-designer FAIL (1); lead-programmer FAIL (2)
- Mirror AC fired from the wrong tank → B mirrors tank i to (−x, −z), tank 0 fires at (φ + 1800) mod 3600, same record kind, hit index and tick; grazing shots (≤ 1 mm from terrain) compare kind/index only. Wind given as state values (level 5, 30° ↔ 210°) injected via `TestState` (core test fixtures updated).
- z ±60 AC could not fail V04 (F2 targets are centre + alternates) → new F5 `max_cross_distance` + V04b; Archetypes Rule 3a and Ballistics tuning constraint point to F5.
- Recommended adopted: `name`/`theme` excluded from `arenaContentHash`; validation cache key = content hash + ballistics tuning hash; (−50, 100) practice point pinned as golden.

## Reduced-scope check round 3 — 2026-11-30 — PASS (systems-designer, lead-programmer; qa-lead passed round 2)
Status → Approved 2026-11-30. Related changes: practice-mode.md (Rule 5 (e), F1 example, AC), deterministic-simulation-core.md (TestState wind), character-weapon-archetypes.md Rule 3a and ballistics.md tuning constraint → F5, registry arena_* constants. Commit hash: pending.
