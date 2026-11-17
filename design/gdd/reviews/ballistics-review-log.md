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

## Review — 2026-11-17 (re-review 2, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, performance-analyst, creative-director (senior) — fresh agents that did not see the revision; main review did only mechanical checks
Scope signal: M (local fixes; cascades to 8 GDDs + registry)
Blocking items: 8 | Recommended: 9
Summary: 9 of 11 review-1 blockers resolved; TickLimit wording left in core F2/Edge Cases/AC and item hooks under-specified. The revision added new gaps: PredictPath omits Rule 12, satellite beam vs batched crater reveal, Tuning Knobs ranges degenerate in combination. All golden values reproduce.
Prior verdict resolved: Partially (9/11)
Findings:
- [BLOCKING] Rule 16: PredictPath/trial use Rules 2–12 incl. the shot's item flags; endKind reports piercing; positions[k] = p at offset d+1+k; ACs for piercing + wind breaker; Aiming Rule 12
- [BLOCKING] Rule 12 piercing: record tick = tick L exceeds 12 m, point s_in, velocity = post-integration v that tick; continue the same segment after s_in (tanks + exit); H = −∞ inside counts as exit; L = path from entry to exit bisection points; Items "path 12 m"; fixtures with vertex heights
- [BLOCKING] Rule 12 teleport: one projectile (index 0, no pattern, delay 0, main slot muls, no weapon hooks)
- [BLOCKING] satellite beam craters with craterR (Archetypes, DT Rule 5); batch reveal at the Fire's lastEventTick incl. beam, together with tank settling (Rule 14, DT Rule 11, HitFeel Rule 9); Dual Shot same spot = one crater
- [BLOCKING] core F2 table / Edge Cases / AC: out-of-bounds → TickLimit; longest legit flight 1,134 ticks + validation formula (Ballistics F3, core Test fixtures)
- [BLOCKING] Tuning Knobs: narrow to P2S 0.55–0.65, G 18–22, radius ≤ 3.3 (joint degeneracy)
- [BLOCKING] Rule 6d/9: horizontal OOB only beyond margin AND v, a_field both outward on that axis; ACs (headwind return lands x 108 m; tailwind arrow OOB tick 174 at (168.574, 111.566, 0))
- [BLOCKING] Rule 11: in-process position sink during resolve (not hashed, not timeline, preallocated); ReplayPath entry defined, online use → Network/Replay GDD; blend K = 10; spawnDelayTicks max in registry
- [RECOMMENDED] amplify at contact point on the resolving tick; F5 n without sqrt, u = (float)i/(float)n; result-neutral broad phase (chunk Hmax, skip off-footprint) + F7 sub-benchmarks; event cap (amplified once); holeMask rule unified + |x| = 128 edge; barrel-blocked warning per entry in all guideModes + launch check sweeps other tanks; OOB presentation; AC fixtures (g=0 harness, ridge vertices, 6c p1.y −0.11, coverage); registry dual_shot_delay_ticks, pierce_max_m, arena_half_m
- [BACKLOG] Alpha hooks, capsule shape, meteor clamp, F1–F5 labels, cross-ref cleanup, 89° self-blast tutorial hint, power-error wording per weapon, F3 −25% → −17.1%
- [DECISION 2026-11-17] blocked teleport shell fails, item consumed; blocked piercing shell starts piercing at the pivot→tip crossing (explodes at the pivot if the pivot is underground); any terrain contact consumes the piercing
Reviewed-Content-Hash: design/gdd/ballistics.md 55492243255bd836002f7873fce8e9161d309af3
Reviewed-Content-Hash: design/registry/entities.yaml 1c302b4dae0564092fc4609783883dc9c4c2ccd1
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Review — 2026-11-17 (re-review 3, full) — Verdict: APPROVED with errata (E1–E16)
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, performance-analyst, creative-director (senior) — fresh agents that did not see the revision; main review did only mechanical checks
Scope signal: S (errata; cascades to aiming, camera, defense-timing-judgement, core, field-effects, cpu-ai)
Blocking items: 16 errata (13 mechanical, 3 rule texts fixed by the senior ruling) | Recommended: 8
Summary: All re-review-2 blockers resolved. Remaining items are wrong numbers in new golden ACs (headwind 108.38, piercing exit 28.96 / L 9.84), a false Tuning Knobs sentence, two AC clauses that cannot pass, and cascade wording. No design decision remains. After the errata a reduced-scope check (qa-lead, systems-designer) replaces a 4th full review.
Prior verdict resolved: Yes
Findings:
- [ERRATUM E1] Tuning: P2S 0.595–0.63, G 18–20.5
- [ERRATUM E2] AC 9 headwind x = 108.38 ± 0.05, tick 633
- [ERRATUM E3] AC 12 first case: exit (28.96, 0.33, 0) tick 26, L 9.84, Terrain (31.14, 0, 0) tick 28; base weapon; drop "fixture output becomes golden"
- [ERRATUM E4] AC 7: only segments where F5 reports an impact; grazing misses allowed (F5 Output Range)
- [ERRATUM E5] AC TickLimit: powerTenths 500, speedMul 1; core Test fixtures allow flight_tick_limit override
- [RULE E6] F6 pierce_length: seg = DetMath.Sqrt(d·d), L += seg·Δu, u_12 = u_start + (12 − L)/seg; resolves only if u_12 < u_exit (equal → exit)
- [ERRATUM E7] Rule 16 / core Rule 13: Rules 2–10 and 12; Rule 11 outputs not written
- [ERRATUM E8] Rule 16: blocked = atLaunch records (barrel pierce not counted, teleport fail counted); returns pierceEntry
- [RULE E9] barrel pierce emits spawned at offset d; Pending → Piercing state row; AC 5 "(piercing excepted)"
- [RULE E10] pierceIn/pierceOut events; reserve spawned, amplified, terminal (+2 pierce) within 9; tornado enter only if its leave fits; satellite events per Fire (Archetypes)
- [ERRATUM E11] contact point = the record's point (entry on L = 12, barrel contact on atLaunch); field hooks unchanged while Piercing
- [ERRATUM E12] sink[proj × (flight_tick_limit+1) + (offset − d)], k = 0 origin, count[proj], last = record point; 432,288 B; buffer[k] = sink[k+1]
- [ERRATUM E13] lastEventTick ≤ 120 + 30 + flight_tick_limit + 60 = 1,710 (Rule 14; Defense range 0–1,710)
- [ERRATUM E14] Camera follows OOB shells to the record tick, then "out" mark 0.4 s at the last edge crossing; Rule 17 "Camera's anchor"
- [ERRATUM E15] Aiming edge case: piercing preview draws to endPoint with a "pierce spent" mark at pierceEntry; blocked teleport warning "teleport fail"; Ballistics edge case "(Assist guide)"
- [ERRATUM E16] field-effects "6(b)" → "6(c)"; cpu-ai "≤ 12 m thick" → path; AC 6c "s ≈ 0.31"
- [RECOMMENDED] L boundary fixture 12.0 ± 0.25; wall ending inside the barrel + piercing; 0.4 m wall as vertex values; Rule 8 2.1 m/s target ≤ 52 m; event-cap AC; point-wise broad phase, CHUNK_CELLS in registry, Hmax incl. border vertices recomputed at Setup/crater/snapshot; core F7 sub-benchmarks
- [BACKLOG] tick-21 wording, 89° landing distance by power, arrow one-frame error by range, holeMask AC z = 0
- [DECISION 2026-11-17] piercing hidden interval: dirt burst at entry + dotted underground path (from the sink); before crater reveal: scorch decal + dust, terrain collapses on reveal
Reviewed-Content-Hash: design/gdd/ballistics.md 056548a6625a0c8445ca90137adbbfc34fa7c319
Reviewed-Content-Hash: design/registry/entities.yaml 9020067e03f81bf5a4d2a6fac32afde64030705d
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Errata check — 2026-11-17 (reduced scope, after re-review 3) — Verdict: APPROVED
Specialists: qa-lead, systems-designer — fresh agents; checked only that E1–E16 were applied correctly and are reproducible
Summary: 15 of 16 errata verified (all golden values reproduce in float32: headwind 108.38 / tick 633, piercing exit (28.96, 0.33) tick 26, L 9.84, Terrain (31.15, 0) tick 28, tuning ranges, sink 432,288 B, lastEventTick 1,710). E11 lacked one sentence ("a Piercing shell counts as still flying — field hooks unchanged"), both reviewers ruled it a one-line fix with no further review; applied with the recommended mechanical clean-ups.
Prior verdict resolved: Yes
Findings:
- [FIX, applied] E11: Rule 6c and Field Effects per-tick order — a Piercing shell counts as still flying; amplify at p1 and tornado rotation apply unchanged
- [CLEANUP, applied] tuning validation in double (float32 100 × 0.6 rounding would fail G 18); Game Feel "Camera anchors on the lead projectile"; core Rule 6 event list adds pierce in/out; Archetypes satellite events ≤ 2 per marker record, impactTick 0–1,650; registry max_spawn_delay_ticks notes; atLaunch sink count = 1; TickLimit AC tank at origin; Step exposes L; hit-feel piercing exit debris
- [BACKLOG] AC 7 second clause segment seed/count/range and float32 H tolerance; L boundary fixture 12.0 ± 0.25; tick-21 wording; 89° landing distance by power; arrow one-frame error by range; CHUNK_CELLS registry + Hmax recompute points; point-wise broad phase and F7 sub-benchmarks
Reviewed-Content-Hash: design/gdd/ballistics.md 2e881dc6bf33d61507957493108e65370d7449be
Reviewed-Content-Hash: design/registry/entities.yaml 63b2e410a1ef03d84a1e1a3f9cfa3f80c3851cf6
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
