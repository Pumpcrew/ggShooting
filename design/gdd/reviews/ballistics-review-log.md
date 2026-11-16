# Review Log — ballistics.md

## Review — 2026-11-16 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, performance-analyst, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: L (≈60% of body rewritten; 1–3 line cascades in 9 GDDs + registry)
Blocking items: 11 | Recommended: 9
Summary: Integrator, swept-sphere test, fixed bisection and frozen-terrain-in-flight are sound and every worked example reproduces in float32, but the cross-document contracts are not: the arena box, hit ordering, ARM_TICKS, the weapon data contract, MVP item hooks and the impact record would force implementers to guess or contradict approved Foundation docs. Mechanics stay; contracts and numbers change. Full re-review after revision.
Prior verdict resolved: First review
Findings:
- [BLOCKING] Rule 7/F3/AC 7: ±230 m → Arena Rule 1 footprint [−128,128]; KILL_Y floor + holeMask → OutOfBounds; drop impossible "inside box, outside heightmap" edge case
- [BLOCKING] Rule 4(c): tank-before-terrain records underground tank hits — take min(t,s), tie → tank then lower participant index; counterexample p0 (3.4,0.05,0)→p1 (2.4,−0.10,0) as AC
- [BLOCKING] Rule 5: ARM_TICKS undefined — delete (0) and add chassis invariant |tip−c| > TANK_HIT_RADIUS; qualify "89° comes back" to low power
- [BLOCKING] Rule 4: tick-0 muzzle-in-terrain and pivot→tip blocked check into the rule order
- [BLOCKING] Rules 2–3/F2/F3: Archetypes contract — speedMul 0.7–1.5, a_wind × windMul (max 9 m/s²), spawnDelayTicks (dual shot 30), record tick = offset from Fire, limit per shell spawn, F2 ranges, real pattern data in AC 3
- [BLOCKING] Open Questions → Rule 12: piercing (≤12 m path inside terrain, tanks still hittable) and teleport shell consumers
- [BLOCKING] Rule 8: impact record fields (Fire-wide index, attacker, weaponSlot, patternIndex, itemSlot, impact velocity, explodes), OutOfBounds/TickLimit naming, tornado/amplified event emitters, integrate→rotate→amplify note
- [BLOCKING] Trial mode: define lead projectile (offset-0 entry, else index 0; = Aiming centre shell); early-out optional and result-neutral
- [BLOCKING] FlightTimeline carries no positions (core Rule 6); client replays locally into a preallocated buffer and snaps to server impact; Aiming Rule 12 exact-overlap limited to local/offline
- [BLOCKING] Numeric spec: powerTenths / 10f, float32 DT, multiplication order, deg→rad, DetMath units/Sqrt, φ in 0–3599 tenths + pattern wrap
- [BLOCKING] Registry/Dependencies: register g_base, power_to_speed, tank_hit_radius, tank_hit_center_y, pivot_offset, barrel_length, mul ranges, KILL_Y; range_max_flat_m source → ballistics; flight_tick_limit referenced_by; stale "Not yet designed"
- [RECOMMENDED] terrain substeps n = ceil(|d|/0.5 m), H = −∞ outside footprint (shared with Arena Rule 7 and piercing); PredictPath 0-alloc caller buffer + return value + windMul display; golden-value AC (64.375 m @ tick 152; wind 5 Δx 9.656 m); AC coverage (Inactive targets, marker, laser 1,499→1,559, amplified, NaN); AC 5/6 wording (|d|/64); RANGE_MAX from simulation (~187 m @44°, headwind margin); core F2 flight_tick_limit ≥ longest legit flight; meteor rain clamp at power 100; barrel-blocked warning; Player Fantasy + Tuning Knobs sections
- [RULING] ARM_TICKS deleted; craters shown in batch after the Fire's last shell (presentation, Hit Feel/Terrain); flight_tick_limit stays 1,500 (600 rejected); satellite laser on marker tank hit → ground below that tank centre (Archetypes)
- [DECISION 2026-11-16] piercing shell can hit tanks while inside terrain; falling shells shown down to KILL_Y (~20 m below ground) then OutOfBounds; first-contact recording kept for near-tank ground hits; power→speed curve unchanged (v ∝ power)
Reviewed-Content-Hash: design/gdd/ballistics.md 26a105e8c01cc0fa060b744504daba1aad159061
Reviewed-Content-Hash: design/registry/entities.yaml 13d3c0ff572cf8e6d58c76f8d40e55b7ec9c0d02
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
