# Ballistics

> **Status**: Approved (re-review 3: APPROVED with errata E1–E16, applied and verified 2026-11-17)
> **Author**: user + Claude
> **Last Updated**: 2026-11-17
> **Last Verified**: 2026-11-17
> **Implements Pillar**: Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard), Pillar 4 (Readable Chaos)

## Summary

Ballistics turns a shot — angle, azimuth, power and weapon — into projectiles that fly under
gravity and wind and end on a tank, on the terrain or outside the arena. It runs inside the
Deterministic Simulation Core at 60 Hz, so the same shot always lands in the same place, and
it is the system the player is really learning when they "read" a shot.

> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Destructible Terrain (height query), Character & Weapon Archetypes (weapon data), Field Effects (per-tick hooks)`

## Overview

When a `Fire` command arrives, Ballistics checks the barrel, spawns each projectile of the
weapon at the barrel tip (some after a fixed delay) with a launch velocity derived from power,
steps it every tick (gravity, then forces and heading changes from Field Effects), and tests
the segment it travelled that tick against tanks and the destructible terrain. The **first
contact along the segment** ends that projectile and produces one **impact record** (where,
when, what was hit, by whom). A projectile that leaves the arena or falls below the kill plane
ends out of bounds. What an impact *does* — damage, crater, satellite strike, teleport —
belongs to Damage, Destructible Terrain, Character & Weapon Archetypes and Items. Ballistics
also offers the same stepping as a pure query for the aim preview and the CPU solver. The
prototype's feel is the reference (power × 0.6 m/s, gravity 20 m/s²); values are re-validated
at 60 Hz.

## Player Fantasy

"I read the wind, I know my power, and the shell goes exactly where I meant." Every arc is
fair and repeatable: the same command always produces the same flight, so a miss is the
player's reading, not the game's dice (Pillar 1). Shots fall visibly, end visibly and never
pass through ground the player can see (Pillar 4).

## Detailed Design

### Core Rules

1. **Coordinates.** Right-handed, y up, metres. Azimuth 0° points along +x, positive toward
   +z; angle 0° is horizontal, 89° near vertical. Command values are integers in tenths:
   `angleTenths` 0–890, `azimuthTenths` 0–3599, `powerTenths` 50–1000 (core Rule 5).
2. **Launch.** Each projectile spawns at the barrel tip:
   `origin = tankPos + PIVOT_OFFSET + dir × BARREL_LENGTH` with `dir` from angle/azimuth (F1),
   and velocity `v0 = dir × speed`, `speed = (power × POWER_TO_SPEED) × speedMul` (F2).
   `speedMul`, `gMul` and `windMul` come from the weapon data (Character & Weapon Archetypes
   Rule 3; ranges 0.7–1.5 / 0.5–1.5 / 0.5–1.5; prototype arrow 1.35 / 0.7 / 1).
3. **Patterns.** A weapon supplies a fixed list of 1–12 entries
   `(Δazimuth, Δangle, Δpower, spawnDelayTicks)` in integer tenths and ticks, with
   `spawnDelayTicks` 0–`MAX_SPAWN_DELAY_TICKS` (120) (Character & Weapon Archetypes Rule 3). Ballistics creates one projectile per entry, in list order. For
   each entry it adds the offsets to the command **in integers** before Rule 2: angle is
   clamped to 0–890, power to 50–1000, and azimuth wraps `mod 3600`. No randomness is
   involved. **Dual Shot** (Items) appends a copy of every entry with
   `spawnDelayTicks + DUAL_SHOT_DELAY_TICKS` (30, Items). The **projectile index** is the
   entry's position in this final list (copies follow the originals) and is the index every
   consumer sorts by (core Rule 8, Destructible Terrain Rule 6). A `Fire` has at most
   `MAX_PROJECTILES` = 24 projectiles (12 entries × Dual Shot).
4. **Ticks.** All ticks are integer offsets from the `Fire` (core F1). A projectile with delay
   `d` is launched at offset `d` (its launch check, Rule 5) and moves first at offset `d + 1`.
   Its `flight_tick_limit` (core F2) is counted from its own launch: if it is still flying at
   offset `d + flight_tick_limit` it resolves `TickLimit`. Records carry the Fire-relative
   offset.
5. **Launch check** (offset `d`, before any motion). The segment from the barrel pivot
   (`tankPos + PIVOT_OFFSET`) to the tip is tested against the terrain with the same test as
   Rule 7 and against the spheres of the **other** alive tanks with F4 (a tank pushed next to
   the shooter can overlap the barrel); the earlier contact along the segment wins, ties as in
   Rule 6c. On a contact the projectile resolves at once at the contact point (at the pivot if
   the pivot itself is at or below the terrain), with `atLaunch = true` and `velocity = v0`.
   The player sees the shot explode at the barrel; the self-hit rules of Damage apply. Two
   item exceptions (Rule 12, user decisions 2026-11-17): a **piercing shell** whose pivot is
   above ground enters `Piercing` at the terrain crossing on the barrel, counts the barrel
   part toward `L` and emits `spawned` and `pierceIn` at offset `d` like any launched shell; a **teleport shell** that is blocked fails (its record has
   `atLaunch = true`, the item is consumed — Items F4). Aiming warns before firing when any
   pattern entry would be blocked (Aiming Rule 13).
6. **Per-tick order** for each live projectile, in projectile-index order, each tick:
   (a) **motion** — integrate (F3) with gravity and `a_field` (wind × `windMul`, Field Effects
   Rule 2); this gives the segment `p0 → p1`;
   (b) **collision on the segment** — compute the earliest tank contact `t` (Rule 8, F4) and
   the earliest terrain contact `s` (Rule 7, F5) on `p0 → p1`; the smaller one wins. On a tie,
   the tank wins; between tanks, the lower participant index wins. A piercing shell follows
   Rule 12 instead of the plain terrain test;
   (c) **field hooks** — only for fields the projectile is armed for (it has been outside that field's column — Field Effects Rule 11; armed bits are in-flight state) — tested at the **contact point** (the record's `point`: the entry point when a piercing shell resolves at 12 m, the barrel contact for an `atLaunch` record) if the projectile resolved in (b),
   otherwise at `p1`: Field Effects Rule 14 sets the `amplified` flag if that point is inside
   an Active amplifier; if the projectile is still flying (a `Piercing` shell counts as still
   flying here: the amplify test at `p1` and the tornado rotation on `p1` apply unchanged), Field Effects Rule 12 rotates its
   horizontal velocity when `p1` is inside an Active tornado (the rotated velocity is used
   from the next tick's motion; the projectile carries its total rotation `turned`);
   (d) **bounds** — if still flying: it resolves `OutOfBounds` at `p1` if `p1.y < KILL_Y`, or
   if on the x or the z axis `|p1.a| > ARENA_HALF_M + OOB_MARGIN_M` **and** it cannot come
   back on that axis (`sign(p1.a) × v.a ≥ 0` and `sign(p1.a) × a_field.a ≥ 0`; there are no
   tornadoes outside the footprint);
   (e) **tick limit** — Rule 4.
7. **Terrain contact.** The terrain is the height query `H(x, z)` owned by Destructible
   Terrain (bilinear, Rule 3 there). Ballistics treats a point as having **no terrain**
   (`H = −∞`) when it is outside the heightmap footprint (`|x| ≥ ARENA_HALF_M` or
   `|z| ≥ ARENA_HALF_M`, Arena Rule 1) or over a hole: the `holeMask` bit of the nearest
   vertex `(floor(x + 128.5), floor(z + 128.5))` is 1 (Arena Rule 4; Destructible Terrain
   Rule 3 uses the same rule). The segment is split into `n` equal sub-segments (F5); the
   first sample `p(i/n)` (i = 1…n) with `p.y ≤ H` marks the crossing, and
   `TERRAIN_BISECT_STEPS` fixed bisection steps on that sub-segment give the impact point (F5).
   Arena Rule 7 (line-of-fire validator) and the piercing hook (Rule 12) use this same test.
   A result-neutral broad phase is allowed and expected: a sub-segment whose two ends are both
   above `Hmax` of every terrain chunk it spans (Destructible Terrain chunk maxima, updated in
   `Finalize`) plus 1 cm, or both off the footprint, needs no samples.
8. **Tank contact.** Each alive tank (an `Inactive` practice target is not a tank — Practice
   Mode Rule 10) is a sphere of radius `TANK_HIT_RADIUS` centred at
   `tankPos + (0, TANK_HIT_CENTER_Y, 0)`. The test is **swept**: the segment against each
   sphere (F4), so no speed can tunnel. The firing tank is a target like any other — there is
   no arming delay. The barrel tip is always outside the firing tank's own sphere and moving
   away from it (chassis invariant, F2), so a projectile cannot hit its own barrel; falling
   back onto yourself is a real outcome. The sphere reaches 1.5 m below the tank's ground
   position; a shell that reaches that part first is a direct hit (user decision 2026-11-16:
   first contact is recorded as it is).
9. **Bounds and the kill plane.** The arena has no ceiling. Beyond the heightmap edge and over
   holes there is no ground, so a projectile there keeps flying and falls visibly until it
   crosses `KILL_Y` (20 m below bedrock), or until it is beyond `OOB_MARGIN_M` past the edge
   and moving away on that axis (Rule 6d), then resolves `OutOfBounds` (user decision
   2026-11-16: falling shells are shown, not cut). A shell that wind is pushing back over the
   arena is never cut: it flies on and may still hit the terrain or a tank.
10. **Impact record.** Every projectile ends with exactly one terminal record:
    `{projectile, attacker, weaponSlot, patternIndex, itemSlot, tick, point, velocity,
    kind: Tank(index) | Terrain | OutOfBounds | TickLimit, amplified, explodes, atLaunch}`.
    `velocity` is the velocity after that tick's integration (`v0` for a launch-check record;
    used by archetype hooks, Items and VFX). `explodes` is false for `OutOfBounds` and
    `TickLimit`, and false for kinds the weapon or item says do not explode (satellite marker
    shell, teleport shell); otherwise true. Damage makes an explosion only for records with
    `explodes = true` (Damage Rule 1). Consumers: Damage (explosion), Destructible Terrain
    (crater, `explodes` records), Character & Weapon Archetypes (satellite strike for marker
    shells), Items (teleport landing, F4 there), and the timeline.
11. **Timeline events and positions.** Ballistics emits, with their Fire-relative tick:
    `spawned` (launch check passed, offset `d` — also for a piercing shell that starts piercing
    on the barrel), `pierceIn` / `pierceOut` (tick, point — piercing shells),
    `enteredTornado(slot)` / `leftTornado(slot)`
    (the first tick `p1` is inside / outside a
    tornado, only for slots the projectile is armed for — Field Effects Rule 11; whether the
    launch point is inside is tested at spawn, and an unarmed projectile leaving a column is armed
    silently), `amplified` (once, the tick the flag is
    first set), and the terminal record. At most `MAX_EVENTS_PER_PROJECTILE` (9) events per
    projectile: `spawned`, `amplified` and the terminal record always have a reserved slot
    (plus `pierceIn` / `pierceOut` for a piercing shell); a tornado `entered` event is written
    only if its matching `left` event still fits, so pairs never break — 3 tornado pairs for a
    normal shell, 2 for a piercing shell; further pairs are dropped from the timeline only (the
    simulation, the record and the hash are unaffected). Satellite events are per `Fire` and
    capped by Character & Weapon Archetypes. Events carry **no per-tick positions** (core
    Rule 6). Positions for presentation come from a **position sink**: while the core resolves
    a `Fire`, Ballistics writes each projectile's positions into a preallocated buffer owned by
    presentation, indexed from the projectile's own launch:
    `sink[proj × (flight_tick_limit + 1) + (offset − d)]`, where `k = offset − d = 0` is the
    origin, with `count[proj]` entries (an `atLaunch` record has `count = 1` and `sink[0]` = the
    record's `point`), and the last entry is the record's `point` (the entry
    point for a piercing shell that resolves at 12 m), never an underground `p1`. Size:
    `MAX_PROJECTILES × (flight_tick_limit + 1)` float3 = 24 × 1,501 × 12 B = 432,288 B
    (≈ 1.04 MB if `flight_tick_limit` is raised to 3,600). The sink is outside `MatchState`,
    is not hashed and is not part of the timeline, so Local and Practice compute each flight
    once. `ReplayPath(fire, projectileIndex, buffer)` is the same stepping and layout exposed
    for a client that did not resolve the `Fire` itself; it stops at the record's tick and
    ignores any earlier contact of its own. Its online use (and the blend of the last
    `REPLAY_BLEND_TICKS` = 10 ticks onto the authoritative point when a different runtime
    drifts, core Rule 10) belongs to Network Turn Sync and Replay.
12. **Item hooks (Items, MVP).**
    - **Piercing shell (관통탄):** the segment is processed in order along `u`. At the first
      terrain contact (`u_in`, bisected) the shell enters `Piercing` instead of resolving;
      `L` is the path length from that entry point. While `Piercing`, the terrain test looks
      for the exit (the first sample above `H`, or with `H = −∞`, bisected), tank contacts stay
      on (user decision 2026-11-16), and the shell resolves at the first of: a tank contact; the point where `L` reaches `PIERCE_MAX_M` (12 m of path, Items; `pierce_length`, F6) — then the record is a
      `Terrain` impact with `point` = the entry point, `tick` = this tick, `velocity` = this
      tick's `v`. If it exits with `L ≤ PIERCE_MAX_M` it continues the rest of the same
      segment as a normal shell (the pierce is used: only one terrain body is pierced, and any
      contact, even a graze, uses it — user decision 2026-11-17). From a blocked barrel the
      crossing on the barrel is the entry (Rule 5). Presentation hides the shell at the entry
      and plays the explosion there at the record's tick. The terrain is fixed in flight
      (Rule 14), so this is deterministic and needs no look-ahead.
    - **Wind breaker:** `windMul = 0` for every projectile of that `Fire` (tornado and
      amplifier still apply).
    - **Dual Shot:** Rule 3.
    - **Teleport shell:** exactly one projectile (index 0, no pattern offsets, delay 0) with
      the main weapon slot's `speedMul`, `gMul` and `windMul` and none of the weapon's hooks
      (no satellite strike). Its record has `explodes = false`; Items F4 uses its `Terrain`
      point and fails on any other kind or on `atLaunch = true` (item consumed, user decision
      2026-11-17).
13. **Archetype hooks.** Behaviours of the Alpha archetypes (split, bounce, dig, roll, airburst
    — Character & Weapon Archetypes Rule 6) attach to Rule 6 and the impact record; each child
    projectile gets its own projectile index and its own terminal record. Their exact hook
    contract is fixed when those archetypes are designed (Open Questions). MVP weapons use
    none of them.
14. **Terrain is fixed during a flight.** The terrain does not change while the projectiles of
    one `Fire` are in flight; all craters of that `Fire` are applied in `Finalize`. A later
    projectile of a spread flies over terrain that an earlier one will crater only after the
    turn. `lastEventTick` is the tick of the last terminal event of the `Fire`, including a
    satellite beam (Character & Weapon Archetypes); `lastEventTick ≤ MAX_SPAWN_DELAY_TICKS +
    DUAL_SHOT_DELAY_TICKS + flight_tick_limit + SAT_BEAM_DELAY_TICKS` = 120 + 30 + 1,500 + 60 = 1,710
    (Defense Timing Judgement uses this bound). Presentation shows each explosion when it
    plays and reveals all craters of the `Fire` together with the tanks settling, once both
    `lastEventTick` has played and the `Finalize` result is known (Destructible Terrain
    Rule 11, Hit Feel & VFX Rule 9), so the ground on screen always matches the ground the
    shells flew over and no tank floats over a revealed crater.
15. **No projectile–projectile interaction.** Projectiles do not collide with or affect each
    other.
16. **Query API.** `PredictPath(shot, ticks, includeFields, buffer)` writes up to `ticks`
    positions of the shot's **lead projectile** into a caller-owned buffer — `buffer[k]` is the
    position at offset `d + 1 + k`, i.e. `sink[k + 1]` of the real flight — and returns
    `{count, endKind, endPoint, pierceEntry, blocked, windMul}`: `endKind` = `None` if it was
    still flying; `pierceEntry` = the piercing entry point or `None`; `blocked` = how many
    projectiles of the final, item-applied list end at their launch check (`atLaunch = true`
    — a barrel pierce is not counted, a failed teleport is); `windMul` = the effective factor.
    It uses Rules 2–10 and 12 including the shot's item (`itemSlot`: piercing, wind breaker,
    teleport) on a small projectile state against the live, read-only heightmap, chunk `Hmax`
    and field state; Rule 11 outputs (events, position sink) are not written. It never copies
    `MatchState` and allocates nothing. With `includeFields = false`, wind, tornado and
    amplifier are off. The core's trial mode uses the same Rules 2–10 and 12 without Rule 11
    outputs.
17. **Lead projectile.** The lead projectile of a weapon is the pattern entry with the lowest
    `spawnDelayTicks`, then the smallest |Δazimuth|, then the smallest |Δangle|, then the
    smallest |Δpower|, then the lowest index. It is the shell Aiming draws (Aiming Rule 12),
    Camera's anchor (multi-shell framing: Camera), and the one the core's trial mode may step alone (core Rule 13).
    Trial mode's early-out (stop a trial once its outcome can no longer improve) is an optional
    optimisation that must not change the outcome it reports.

### States and Transitions

| Projectile state | Entered | Leaves to |
|---|---|---|
| `Pending` | `Fire` accepted, entry has `spawnDelayTicks > 0` | `Flying`, `Piercing` (piercing shell blocked on the barrel) or `Resolved` at its launch check (Rule 5) |
| `Flying` | launch check passed (Rule 5; a delay-0 entry goes there at offset 0) | `Resolved` (Rules 6–9, 12, tick limit) — tornadoes only bend the heading, there is no capture state (Field Effects, 2026-11-12) |
| `Piercing` | piercing shell's first terrain contact, also on the barrel (Rules 5, 12) | `Flying` (pierce used) when it comes out with `L ≤ PIERCE_MAX_M`; `Resolved` on a tank contact or when `L` reaches `PIERCE_MAX_M` |
| `Resolved` | terminal record written (Rule 10) | — |

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | runs inside `Resolving`; tick offsets, flight tick limit, trial mode (lead projectile, Rule 17), `DetMath` |
| Field Effects | `a_wind` (× `windMul`); amplify flag at the contact point or `p1`, tornado heading rotation on `p1` (Rule 6c) |
| Destructible Terrain | height query `H(x, z)`, chunk `Hmax` for the broad phase; receives `explodes` records for craters; crater reveal at `lastEventTick` (Rule 14) |
| Arena & Level | footprint ±128 m, `holeMask`; Rule 7 test reused by the line-of-fire validator |
| Character & Weapon Archetypes | `speedMul`, `gMul`, `windMul`, pattern with spawn delays; satellite strike from marker records |
| Items | Dual Shot copies, piercing, wind breaker, teleport shell (Rule 12) |
| Damage, Health & Elimination | receives records with `explodes = true` |
| Aiming | `PredictPath` for the preview (with the shot's item); barrel-blocked count (Rule 5) |
| CPU AI | trial-mode stepping of the lead projectile (Rules 2–10 and 12) |
| Hit Feel & VFX, Camera | timeline events; position sink (Rule 11); piercing and out-of-bounds presentation |

## Formulas

All arithmetic is float32 through `DetMath` (core Rule 10), one operation at a time in the
order written (no fused multiply-add, no reordering). `DT_F` is the float32 nearest to 1/60.

### F1 — launch_direction

The launch_direction formula is defined as:

`θ = angleTenths × DEG10_TO_RAD`, `φ = azimuthTenths × DEG10_TO_RAD`;
`dir = (cos θ × cos φ, sin θ, cos θ × sin φ)` with `DetMath.Sin/Cos` (radians)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| angleTenths | int32 | 0–890 | command (after pattern, Rule 3) | Elevation in 0.1° |
| azimuthTenths | int32 | 0–3599 | command (after pattern, Rule 3) | Azimuth in 0.1° |
| DEG10_TO_RAD | float32 | float32(π / 1800) | constant | 0.1° to radians |
| dir | float32 ×3 | unit vector | calculated | Launch direction |

**Output Range:** unit length; y ∈ [0, 0.99985].
**Example:** θ = 450, φ = 0 → (0.7071, 0.7071, 0).

### F2 — launch_velocity

The launch_velocity formula is defined as:

`power = (float)powerTenths / 10f`; `speed = (power × POWER_TO_SPEED) × speedMul`;
`v0 = dir × speed`; `origin = tankPos + PIVOT_OFFSET + dir × BARREL_LENGTH`;
chassis invariant: `|origin − (tankPos + (0, TANK_HIT_CENTER_Y, 0))| > TANK_HIT_RADIUS` for every angle 0–89° (checked by chassis data validation)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| powerTenths | int32 | 50–1000 | command (after pattern) | Shot power in 0.1 |
| POWER_TO_SPEED | float32 | 0.6 | registry `power_to_speed` | m/s per power unit (prototype) |
| speedMul | float32 | 0.7–1.5 (arrow 1.35) | weapon data | Weapon speed factor |
| PIVOT_OFFSET | float32 ×3 | (0, 2.2, 0) | registry `pivot_offset_y` (chassis) | Barrel pivot above tank origin |
| BARREL_LENGTH | float32 | 3.5 | registry `barrel_length` (chassis) | Pivot to tip |
| v0 | float32 ×3 | |v0| 2.1–90 m/s | calculated | Launch velocity |

**Output Range:** speed 3 m/s (power 5, ×1) to 60 m/s (power 100, ×1); extremes 2.1 m/s (×0.7) and 90 m/s (×1.5). With the MVP chassis the tip is at least 3.569 m from the hit-sphere centre (> 3 m).
**Example:** power 60, ×1 → 36 m/s; at 45° from the origin, origin = (2.4749, 4.6749, 0), v0 = (25.456, 25.456, 0).

### F3 — integrate_step

The integrate_step formula is defined as (semi-implicit Euler, per tick):

`a_field = a_wind × windMul`; `a = (a_field.x, −(G × gMul), a_field.z)`; `v ← v + a × DT_F`; `p ← p + v × DT_F`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| G | float32 | 20 m/s² | registry `g_base` | Base gravity (prototype) |
| gMul | float32 | 0.5–1.5 (arrow 0.7) | weapon data | Gravity factor |
| a_wind | float32 ×3 | 0–6 m/s² horizontal | Field Effects F1 | Wind acceleration this turn |
| windMul | float32 | 0.5–1.5 (0 with wind breaker) | weapon data / Items | Wind factor |
| DT_F | float32 | float32(1/60) | constant | Tick |
| p, v | float32 ×3 | — | calculated | Position, velocity |

**Output Range:** field acceleration 0–9 m/s² horizontal. At launch one tick moves ≤ 1.5 m; gravity and wind add speed during the flight. No wind, flat ground from launch height 0: range ≈ v²·sin2θ / g. Base max (60 m/s, 45°, g 20) ≈ 180 m analytic; with the real muzzle height the simulated maximum is about 187 m at 44°, so `RANGE_MAX` 180 (Arena Rule 6) is a conservative bound. Arrow (81 m/s, g 14) ≈ 469 m, beyond the ±128 m arena. Euler at 60 Hz is within 1% of analytic at mid and high speeds, but up to −8% at power 5 with the base weapon (−17% with speedMul 0.7·gMul 1.5); the golden values below are the reference, not the analytic formula. The longest legitimate flight is `t_max` = the flight of speedMul_max, gMul_min at 89° and power 100 falling `Δh = ARENA_MAX_HEIGHT + 5.7 − KILL_Y` (muzzle 5.7 m above the tank) — 1,134 ticks with the MVP values (1.5, 0.5, 60 m, −20 m), under `flight_tick_limit` 1,500. Weapon, arena and tuning validation checks `t_max < flight_tick_limit` (core F2).
**Example:** v = 36 m/s at 45°, g = 20, launched from y = 0 on flat ground at y = 0 → lands at x = 64.375 m on tick 152 (analytic 64.8 m, ≈ 153 ticks).

### F4 — swept_sphere_hit

The swept_sphere_hit formula is defined as:

`d = p1 − p0; f = p0 − c; a = d·d; b = 2 f·d; k = f·f − r²; disc = b² − 4ak`; hit if `k ≤ 0` (t = 0), else if `a > 0`, `disc ≥ 0` and `t = (−b − DetMath.Sqrt(disc)) / (2a) ∈ [0, 1]`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| p0, p1 | float32 ×3 | — | calculated | Positions at previous / current tick |
| c | float32 ×3 | — | calculated | `tankPos + (0, TANK_HIT_CENTER_Y, 0)` |
| TANK_HIT_CENTER_Y | float32 | 1.5 m | registry `tank_hit_center_y` | Hit-sphere centre height (also Damage's tank centre) |
| r | float32 | 3.0 m | registry `tank_hit_radius` | Hit-sphere radius (prototype; also Field Effects `TANK_CLEARANCE`) |
| t | float32 | 0–1 | calculated | Fraction along the segment of first contact |

**Output Range:** hit point `p0 + t·d`. The sweep makes tunnelling impossible at any speed.
**Example:** p0 = (−5, 1.5, 0), p1 = (−1, 1.5, 0), c = (0, 1.5, 0), r = 3 → t = 0.5, hit at (−3, 1.5, 0).

### F5 — terrain_contact

The terrain_contact formula is defined as:

`n` = the smallest `k` in 1…`MAX_SUBSTEPS` with `d·d ≤ (float)(k × k) × S2` (`S2` = `TERRAIN_SUBSTEP_M²`, no square root), else `MAX_SUBSTEPS`; `u_i = (float)i / (float)n`, and `p(u_n)` is `p1` exactly; first `i ∈ 1…n` with `p(u_i).y ≤ H(p(u_i))`; then on `[lo, hi] = [(i−1)/n, i/n]` repeat `TERRAIN_BISECT_STEPS`: `mid = (lo+hi)/2; if p(mid).y ≤ H(p(mid)) then hi = mid else lo = mid`; impact = `p(hi)`, `s = hi`, with `p(u) = p0 + u·d`, `d = p1 − p0`, `H = −∞` off the footprint or over a hole

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| TERRAIN_SUBSTEP_M | float32 | 0.5 m (half a cell) | registry `terrain_substep_m` | Maximum sub-segment length |
| TERRAIN_BISECT_STEPS | int32 | 6 | registry `terrain_bisect_steps` | Fixed iteration count (determinism) |
| H(x, z) | float32 | 0–60 m, or −∞ | Destructible Terrain F1 / Rule 7 | Terrain height |
| n | int32 | 1–16 (2–4 for typical speeds) | calculated | Sub-segments this tick |
| MAX_SUBSTEPS | int32 | 16 (8 m per tick) | registry `terrain_max_substeps` | Cap; no legitimate flight reaches it |

**Output Range:** impact within `|d| / (n × 64)` of the true crossing (≤ 0.8 cm). A ridge top is missed only if it rises above the chord between two samples ≤ 0.5 m apart.
**Example:** segment length 0.6 m → n = 2, error ≤ 0.47 cm.

### F6 — pierce_length

The pierce_length formula is defined as (per tick, while `Piercing`, in order along `u`):

`seg = DetMath.Sqrt(d·d)`; for the part `[u_start, u_end]` of this tick's segment that is inside the terrain (`u_start` = the bisected entry `u_in` on the entry tick, else 0; `u_end` = the bisected exit `u_exit` if the shell comes out this tick, else 1): `u_12 = u_start + (PIERCE_MAX_M − L) / seg`; if `u_12 < u_end` the shell resolves at `u_12` (a tank contact with `t < u_12` wins first); otherwise `L ← L + seg × (u_end − u_start)`. `u_12 = u_exit` counts as an exit (Items: it resolves only when the path *exceeds* 12 m). On a barrel pierce (Rule 5) the barrel part from the crossing to the tip is the first term, with `seg` = `BARREL_LENGTH`.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| L | float32 | 0–12 m | calculated | Path length inside the terrain so far |
| PIERCE_MAX_M | float32 | 12 m | registry `pierce_max_m` (Items) | Pierce limit |
| seg | float32 | 0–8 m | calculated | This tick's segment length |
| u_12 | float32 | — | calculated | Where `L` would reach 12 m on this tick's segment |

**Output Range:** `L` grows by at most `seg` per tick; a 60 m/s shell spends 12 ticks to reach 12 m.
**Example:** entry tick 16 at `u_in` and a horizontal 60 m/s shell (seg ≈ 1.0 m) — `L` reaches 12 m on tick 28 (AC Rule 12).

## Tuning Knobs

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `POWER_TO_SPEED` | 0.6 | 0.595–0.63 | Overall range per power; changing it moves `RANGE_MAX` and every arena check |
| `G` | 20 | 18–20.5 | Arc height and flight time; lower = floatier, longer flights |
| `TANK_HIT_RADIUS` | 3.0 | 2.5–3.3 | Direct-hit forgiveness; also Field Effects clearance; keeps ≥ 0.25 m to the 3.569 m chassis tip distance |
| `TERRAIN_SUBSTEP_M` | 0.5 | 0.25–1.0 | Ridge accuracy vs per-tick cost |
| `KILL_Y` | −20 | −40 to −10 | How long a falling shell stays visible |
| `OOB_MARGIN_M` | 40 | 20–60 | How far past the edge a shell may fly before ending |

**Joint constraints** (checked by tuning validation, any knob change): `(100 × POWER_TO_SPEED)² / G`
≥ `RANGE_MAX` needed by every arena (Arena Rule 6, V04b — F5 `max_cross_distance` ≤ `RANGE_MAX`) and ≤ 200 m; `t_max` (F3) < `flight_tick_limit`;
chassis tip distance − `TANK_HIT_RADIUS` ≥ 0.25 m. Each range above is safe with the other
knobs at their defaults (P2S 0.595 → 177 m and G 20.5 → 175.6 m still pass the MVP arena's
175.3 m check; P2S 0.63 → 198.5 m and G 18 → 200 m stay within the cap); combinations are not
all legal (P2S 0.595 + G 20.5 → 172.7 m fails the arena check; P2S 0.63 + G 18 → 220.5 m exceeds
the cap), so validation decides. Tuning validation computes these checks in double precision (in float32,
`100 × 0.6` is 60.000004 and G 18 would fail the 200 m cap by rounding).

The power→speed curve stays linear (v ∝ power, user decision 2026-11-16); a one-frame power
error (≈ 0.67) moves the maximum range by ≈ 2.4 m with the base weapon, under its explosion
radius; with the arrow it is ≈ 3.9 m, slightly above its R 3.5 — accepted (the arrow is the
skill weapon; Practice Range trains it).

## Edge Cases

- **If the barrel is blocked** (tank against a slope or in a crater, barrel pointing into the wall, the tip beyond a thin wall, or another tank pushed against the barrel): the launch check (Rule 5) resolves it at the contact point; Aiming shows a warning before firing if any pattern entry is blocked. A piercing shell starts piercing at the barrel crossing instead; a teleport shell fails and the item is used up.
- **If power is low and the angle is high**: the shell can land on the shooter — self-hits are intended (no arming delay, Rule 8). The earliest possible self-hit is tick 22 after launch without wind (power 5, 89°, speedMul 0.7, gMul 1.5), tick 21 with a strong headwind.
- **If a shell is fired at 89° with no wind**: it comes back onto the shooter only at low power — with the base weapon below about power 68 (arrow below 42; speedMul 1.5·gMul 0.5 below 32); above that it lands more than 3 m away (about 4.4 m) — no direct hit, but still inside the shooter's own explosion radius for most weapons (Damage self-hit rules; Tutorial hint candidate).
- **If a shell lands on the ground right beside a tank**: whichever of tank sphere and ground it reaches first along the segment counts (Rule 6c); the sphere extends 1.5 m below ground, so a very low shell beside a tank can be a direct hit.
- **If a segment touches two tanks in the same tick**: the smaller `t` wins; equal `t` → lower participant index.
- **If a tank contact and a terrain contact have equal `t` and `s`**: the tank wins.
- **If a shell flies over a hole or past the edge**: there is no ground; it falls visibly until `KILL_Y`, or ends once it is beyond the margin and moving away (Rule 6d), as `OutOfBounds` (Rule 9). Hit Feel & VFX fades its trail and marks the edge. A teleport shell there fails (Items); a satellite marker shell there calls no laser.
- **If wind pushes a shell back over the arena after it left the footprint**: it is never cut while it can come back (Rule 6d); it flies on normally and may still hit the terrain or a tank.
- **If wind pushes a projectile backwards past the shooter**: no special handling; it is an ordinary trajectory.
- **If a pattern offset pushes angle above 89° or power out of range**: clamped (Rule 3) before launch; at power 100 the upward spread of a pattern (e.g. Meteor Rain +2) collapses onto 100 — accepted (Archetypes owns the pattern).
- **If a Dual Shot is used with a multi-shell weapon**: the whole pattern is repeated 30 ticks later (Rule 3).
- **If a piercing shell meets a tank while inside a hill**: it hits the tank (Rule 12).
- **If a piercing shell exits one hill and meets another**: the second hill stops it normally.
- **If a piercing shell only grazes a small bump**: the pierce is used up on that bump (user decision 2026-11-17); the Assist guide marks where the pierce is spent (`pierceEntry`, Aiming).
- **If a shell resolves just short of an amplifier ring on the tick its `p1` is inside**: not amplified — the test uses the contact point on the resolving tick (Rule 6c).
- **If both Dual Shot shells land on the same spot**: the two craters are one crater (the deeper sphere bottom wins, Destructible Terrain F2).
- **If a satellite marker shell hits a tank directly**: the record is `Tank(index)` with `explodes = false`; Archetypes places the laser below that tank's centre.
- **If any computed value becomes NaN or infinite**: the core's guard resolves that projectile `OutOfBounds` (core Edge Cases).

## Dependencies

**Upstream:**
- Deterministic Simulation Core — tick offsets, flight tick limit, trial mode, `DetMath`.
- Destructible Terrain — `H(x, z)` height query (Rule 3 there; Approved contract in that GDD).
- Arena & Level — footprint and `holeMask` (Rules 1, 4).
- Character & Weapon Archetypes — weapon data (`speedMul`, `gMul`, `windMul`, pattern with spawn delays).
- Field Effects — wind, tornado and amplifier hooks (Rules 2, 12, 14).
- Items — Dual Shot, piercing, wind breaker, teleport shell.

**Downstream:**
- Damage, Health & Elimination — consumes records with `explodes = true`.
- Destructible Terrain — consumes terrain records (crater after `Finalize`, Rule 14).
- Character & Weapon Archetypes — satellite strike from marker records.
- Items — teleport landing from the teleport shell's record.
- Aiming (preview), CPU AI (trial), Hit Feel & VFX, Camera (timeline + position sink).
- Network Turn Sync, Replay (Alpha, not yet designed) — online use of `ReplayPath` and the last-ticks blend (Rule 11).
- Arena & Level — line-of-fire validator reuses Rule 7.

## Visual/Audio Requirements

- Projectile meshes per weapon (Character & Weapon Archetypes); arrows orient along velocity.
- A trail per projectile so the arc can be read after the fact (prototype: 90-point line).
- A falling-out shell keeps its trail until it ends at `KILL_Y`; a shell that ends beyond the
  edge mid-air fades its trail and shows an "out" marker at the arena edge (Hit Feel & VFX),
  and Camera stops following it.
- A piercing shell throws up dirt and is hidden at its entry point; while hidden, its underground
  path is shown as a dotted line from the position sink; it explodes at the entry point at its
  record tick; its exit (if it passes) shows a small burst of debris (user decision 2026-11-17).
- Before the craters of a `Fire` are revealed (Rule 14), each impact point shows a scorch decal
  and dust; on reveal the terrain collapses into the crater (user decision 2026-11-17).

## Game Feel

- The flight must be watchable: Camera anchors on the lead projectile on the shooter's screen (multi-shell framing: Camera);
  Hit Feel & VFX adds impact feedback. Ballistics guarantees the impact record and events;
  positions come from the position sink (Rule 11).

## UI Requirements

None directly; the preview line is drawn by Aiming from `PredictPath`, which also reports the
barrel-blocked state and the effective `windMul`.

## Cross-References

- `design/gdd/deterministic-simulation-core.md` — Rules 6, 10, 13; F1, F2, F7
- `design/gdd/character-weapon-archetypes.md` — Rule 3 (weapon data), Rule 6, F3
- `design/gdd/field-effects.md` — Rules 2, 12, 14
- `design/gdd/items.md` — Rule 1, F4
- `design/gdd/arena-level.md` — Rules 1, 4, 6, 7
- `design/gdd/information-visibility.md` — after `Fire` the full flight is Public
- `prototypes/vector-duel-concept/prototype.html` — `makeShell`, `stepShell` (120 Hz reference)

## Acceptance Criteria

**Rules 1–3 / launch formulas**
- **GIVEN** angle 450, azimuth 0, power 600, speedMul 1 from a tank at the origin, **WHEN** launched, **THEN** origin = (2.4749, 4.6749, 0) ± 0.001 and v0 = (25.456, 25.456, 0) ± 0.001.
- **GIVEN** azimuth 900, **WHEN** launched, **THEN** the horizontal velocity points along +z.
- **GIVEN** Sylva's Triple Arrow (Δpower −20/0/+20 tenths) at power 600, **WHEN** fired twice with the same command, **THEN** both timelines are identical, the three shells launch at power 58/60/62, and the lead projectile is index 1.
- **GIVEN** an azimuth of 3590 and a pattern Δazimuth of +20, **WHEN** launched, **THEN** the azimuth is 10.
- **GIVEN** every `powerTenths` 50–1000, **WHEN** converted, **THEN** `power` equals `(float)powerTenths / 10f` bit for bit (test vector file).
- **GIVEN** a Dual Shot with Nova's Scatter Missile (5 entries), **WHEN** fired, **THEN** there are 10 projectiles, indices 5–9 launch at offset 30 with the same launch vectors as 0–4, each emits `spawned` at its launch offset, and each ends by offset `30 + flight_tick_limit` at the latest.
- **GIVEN** a pattern offset that takes the angle to 900, the power to 1,010 or to 40 tenths, **WHEN** launched, **THEN** they are clamped to 890, 1,000 and 50.
- **GIVEN** a test weapon (speedMul 1, gMul 0, windMul 0) fired at angle 0 with `powerTenths` 500 (30 m/s) over a test arena with no terrain under the path, and `flight_tick_limit` 300 set by the test data (core Test fixtures allow overriding it), **WHEN** stepped, from a tank at the origin, **THEN** the record is `TickLimit` at offset `d + 300` (x ≈ 153.5 m, inside the 168 m limit), with `explodes = false`.

**Rule 5 — launch check**
- **GIVEN** a tank whose barrel tip is inside a slope, **WHEN** it fires, **THEN** the shell resolves at its launch offset as a `Terrain` impact on the pivot→tip segment and no `spawned` event is emitted (piercing excepted — it emits `spawned` and `pierceIn`).
- **GIVEN** a 0.4 m-thick wall between pivot and tip, **WHEN** it fires, **THEN** the shell resolves at the wall, not beyond it.
- **GIVEN** a tank in a pit whose pivot is below the terrain, **WHEN** it fires, **THEN** the record is at the pivot with `atLaunch = true` and `velocity = v0`.
- **GIVEN** another tank's sphere overlapping the shooter's barrel, **WHEN** it fires, **THEN** the record is `Tank(that tank)` with `atLaunch = true`.
- **GIVEN** a blocked barrel and a teleport shell, **WHEN** fired, **THEN** the record has `atLaunch = true`, Items F4 reports a failed teleport and the item is consumed.
- **GIVEN** a blocked barrel whose pivot is above ground and a piercing shell, **WHEN** fired, **THEN** the shell enters `Piercing` at the barrel crossing and the barrel part counts toward `L`.

**Rule 6 / F3 integrate_step (golden values)**
- **GIVEN** v0 = 36 m/s at 45° from (0, 0, 0) on flat ground at y = 0, no wind, **WHEN** stepped, **THEN** it lands on tick 152 at x = 64.375 ± 0.01 m.
- **GIVEN** wind level 5, direction 0 (a_wind = (3, 0, 0)), windMul 1, **WHEN** the same shot is stepped, **THEN** it lands on tick 152 and 9.656 ± 0.01 m farther along +x.
- **GIVEN** the same windy shot with windMul 0 (wind breaker), **THEN** it lands exactly where the windless shot lands.
- **GIVEN** a shell whose ground contact point on its last tick is inside an amplifier, **WHEN** resolved, **THEN** its record has `amplified = true`; **GIVEN** a contact point 1 m outside the ring while `p1` is inside, **THEN** `amplified = false`.
- **GIVEN** a shell whose `p1` enters a tornado on tick k, **WHEN** stepped, **THEN** its velocity is unchanged in tick k's motion and first rotated in tick k + 1's motion.
- **GIVEN** the golden tests above, **WHEN** run, **THEN** they use the core test entry `Step(p, v, weapon)` with no tank in the arena (core Test fixtures).

**Rule 6c — collision order**
- **GIVEN** flat ground at y = 0, a tank at the origin, and a segment p0 = (3.4, 0.05, 0) → p1 = (2.4, −0.11, 0) (segment harness), **WHEN** tested, **THEN** the record is `Terrain` at (3.088, 0, 0) ± 0.01 (s ≈ 0.31 < t ≈ 0.85; in float32 the bisection may return 60/192 or 61/192).
- **GIVEN** a segment harness where the tank contact `t` equals the terrain contact `s`, **WHEN** tested, **THEN** the tank wins.
- **GIVEN** a segment touching tanks 2 and 5 at equal t, **WHEN** resolved, **THEN** tank 2 is hit.

**Rule 7 / terrain_contact**
- **GIVEN** a test heightmap with vertex heights 0 except a ridge at x = 30 (vertex heights 0, 3, 6, 3, 0 at x = 28…32, all z) and a segment harness p0 = (29.0, 6.2, 0) → p1 = (31.0, 6.2, 0) (a 2 m tick, faster than any launch speed), **WHEN** tested, **THEN** no impact (the chord passes 0.2 m above the 6 m crest); with p0.y = p1.y = 5.5, **THEN** a `Terrain` impact on the ridge — both endpoints are above the ground and the crest is caught by the sub-steps.
- **GIVEN** the same heightmap and segments crossing the ridge on which F5 reports an impact, **WHEN** tested, **THEN** the impact point is within `|d| / (n × 64)` of the first double-precision intersection of the chord with the bilinear `H` inside the bracketing sub-segment. A chord that grazes the crest between two samples may report no impact (allowed, F5 Output Range).
- **GIVEN** `holeMask` bit 1 at vertex (128, 128) (world x = z = 0) and a segment crossing x = 0.49 and x = 0.51, **WHEN** tested, **THEN** a sample at x = 0.49 is over the hole and one at x = 0.51 is not; a sample at x = 128.0 is off the footprint.

**Rule 8 / swept_sphere_hit**
- **GIVEN** a test weapon with gMul 0 and windMul 0 and shells at 2.1, 36, 60 and 90 m/s on a straight line passing 2.9 m from a tank's sphere centre, **WHEN** stepped, **THEN** each registers that tank (no tunnelling).
- **GIVEN** a shot fired at 89°, power 40, no wind, **WHEN** it falls back, **THEN** it hits the shooter; **GIVEN** 89° at power 80, **THEN** it does not.
- **GIVEN** every chassis in the data, **WHEN** chassis validation runs, **THEN** the tip is farther than `TANK_HIT_RADIUS` from the sphere centre at every angle 0–890.
- **GIVEN** an `Inactive` practice target on the line of flight, **WHEN** stepped, **THEN** the shell passes through it.

**Rule 9 — bounds**
- **GIVEN** an arrow (speedMul 1.35, gMul 0.7) at power 100, 45°, azimuth 0, no wind, from a tank at the centre of a flat arena, **WHEN** stepped, **THEN** it resolves `OutOfBounds` on tick 174 at (168.574, 111.566, 0) ± 0.01, with no damage and no crater.
- **GIVEN** the same arrow from a tank at x = 80 on flat ground, 65°, power 100, headwind a_wind = (−6, 0, 0), **WHEN** stepped, **THEN** it passes x = 178 m without being cut and lands on the ground at x = 108.38 ± 0.05 m on tick 633.
- **GIVEN** a test arena with a hole on the line of flight, **WHEN** a shell crosses the hole, **THEN** it does not hit the ground there, falls until `KILL_Y` and resolves `OutOfBounds`.

**Rules 10–11 — records and events**
- **GIVEN** 10,000 `Fire` commands fuzzed from fixed seed `0xBA11` on the MVP arenas, **WHEN** resolved, **THEN** every projectile has exactly one terminal record, no record has NaN fields, and no projectile has more than `MAX_EVENTS_PER_PROJECTILE` events.
- **GIVEN** a satellite marker shell that resolves `OutOfBounds`, **WHEN** resolved, **THEN** no laser is called.
- **GIVEN** a satellite marker shell that hits a tank, **WHEN** resolved, **THEN** the record is `Tank(index)` with `explodes = false` and Damage makes no explosion for it.
- **GIVEN** a shell that passes through a tornado, **WHEN** resolved, **THEN** the timeline has one `enteredTornado` and one `leftTornado` event at the ticks where `p1` crossed the boundary.
- **GIVEN** any `Fire`, **WHEN** the `FlightTimeline` is serialized, **THEN** it contains no per-tick positions; **AND** the position sink holds, per projectile, exactly the positions of its flight up to its record tick, and `ReplayPath` reproduces them in the same build.

**Rule 12 — item hooks**
- **GIVEN** a flat test arena (y = 0) with a wall of vertex height 8 m at x = 20…28 (all z) and a piercing shell with the base weapon (speedMul 1, gMul 1, windMul 1) fired from a tank at the origin at angle 0, power 100, no wind, **WHEN** stepped, **THEN** it enters at (19.19, 1.47, 0) ± 0.05 on tick 16, exits at (28.96, 0.33, 0) ± 0.05 on tick 26 with `L` = 9.84 ± 0.05 m (the test entry `Step` exposes `L`), and then resolves as a normal `Terrain` impact at (31.14, 0, 0) ± 0.05 on tick 28.
- **GIVEN** the same shot and weapon with the wall at x = 20…34, **WHEN** stepped, **THEN** it resolves `Terrain` at the entry point (19.19, 1.47, 0) ± 0.05 on the tick `L` reaches 12 m (tick 28), with that tick's velocity.
- **GIVEN** a piercing shell whose path inside a hill meets a tank's sphere, **WHEN** stepped, **THEN** it hits the tank.
- **GIVEN** a teleport shell that lands on terrain, **WHEN** resolved, **THEN** the record is `Terrain` with `explodes = false` and no crater is made.
- **GIVEN** a teleport shell with Nova's Scatter Missile as the main weapon, **WHEN** fired, **THEN** there is exactly one projectile (index 0) with Nova's `speedMul`/`gMul`/`windMul` and no pattern offsets; with Lumen's marker as the main weapon, no laser follows.
- **GIVEN** a piercing shell and a wind breaker shot, **WHEN** `PredictPath` is called with `includeFields = true`, **THEN** its `endKind`/`endPoint` match the real record (the piercing preview passes the wall; the wind breaker preview ignores the wind).

**Rule 14 — terrain fixed in flight**
- **GIVEN** a 2-projectile `Fire` whose first projectile hits terrain at tick 100 and second passes over the same spot at tick 120, **WHEN** resolved, **THEN** the second projectile is not affected by the first one's crater, and both craters exist after `Finalize`.
- **GIVEN** a satellite marker `Fire` whose beam lands 60 ticks after the marker, **WHEN** presented, **THEN** `lastEventTick` is the beam's tick and no crater is shown before it.

**Rules 16–17 — PredictPath and lead projectile**
- **GIVEN** a shot, **WHEN** `PredictPath(shot, 90, true, buffer)` is called, **THEN** `buffer[k]` equals the position sink's position of the lead projectile at offset `d + 1 + k` in the same build, `endKind`/`endPoint` match the record if it ended within 90 ticks, the live state is byte-identical, and the call allocates 0 bytes (`GC.GetAllocatedBytesForCurrentThread` difference after one warm-up call).
- **GIVEN** test weapon data with 4 entries (Δazimuth −30/−10/+10/+30 tenths, Δangle and Δpower 0, no delay), **WHEN** the lead is chosen, **THEN** it is index 1 (indices 1 and 2 tie on |Δazimuth|, the lower index wins), and Aiming draws that shell; **GIVEN** the same data with index 0 delayed 0 and the rest delayed 10 ticks, **THEN** the lead is index 0.
- **GIVEN** a fixed set of trials, **WHEN** run with and without early-out, **THEN** the reported outcomes are identical.

## Open Questions

- **Re-validate at 60 Hz** — prototype tuned at 120 Hz; confirm POWER_TO_SPEED and G still feel right (Vertical Slice playtest). If high power proves hard to learn, revisit a slower gauge at high power (Aiming), not the curve.
- **Preview includes wind?** — Aiming decides; showing wind in the preview may reduce wind-reading skill (Pillar 1 vs Pillar 4).
- **Tank hit shape** — sphere (prototype) vs capsule/box per chassis; revisit when the chassis model exists (Art Bible). The registry constants keep Damage and Field Effects in step.
- **Alpha archetype hooks** — split, bounce, dig, roll, airburst (Rule 13) — define when those archetypes are designed.
