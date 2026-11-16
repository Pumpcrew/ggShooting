# Ballistics

> **Status**: In Review (revised 2026-11-16 after the first design review — re-review pending)
> **Author**: user + Claude
> **Last Updated**: 2026-11-16
> **Last Verified**: 2026-11-16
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
   `(Δazimuth, Δangle, Δpower, spawnDelayTicks)` in integer tenths and ticks (Character &
   Weapon Archetypes Rule 3). Ballistics creates one projectile per entry, in list order. For
   each entry it adds the offsets to the command **in integers** before Rule 2: angle is
   clamped to 0–890, power to 50–1000, and azimuth wraps `mod 3600`. No randomness is
   involved. **Dual Shot** (Items) appends a copy of every entry with
   `spawnDelayTicks + DUAL_SHOT_DELAY_TICKS` (30, Items). The **projectile index** is the
   entry's position in this final list (copies follow the originals) and is the index every
   consumer sorts by (core Rule 8, Destructible Terrain Rule 6).
4. **Ticks.** All ticks are integer offsets from the `Fire` (core F1). A projectile with delay
   `d` is launched at offset `d` (its launch check, Rule 5) and moves first at offset `d + 1`.
   Its `flight_tick_limit` (core F2) is counted from its own launch: if it is still flying at
   offset `d + flight_tick_limit` it resolves `TickLimit`. Records carry the Fire-relative
   offset.
5. **Launch check** (offset `d`, before any motion). The segment from the barrel pivot
   (`tankPos + PIVOT_OFFSET`) to the tip is tested against the terrain with the same test as
   Rule 7 (sub-steps, then bisection). If the pivot is at or below the terrain, or the segment
   crosses it, the projectile resolves at once as a `Terrain` impact at the crossing point (at
   the pivot if the pivot itself is under ground). The player sees the shot explode at the
   barrel; the self-hit rules of Damage apply. Aiming warns before this can happen (Aiming).
6. **Per-tick order** for each live projectile, in projectile-index order, each tick:
   (a) **motion** — integrate (F3) with gravity and `a_field` (wind × `windMul`, Field Effects
   Rule 2); this gives the segment `p0 → p1`;
   (b) **field hooks on `p1`** — Field Effects Rule 12 rotates the horizontal velocity if
   `p1` is inside an Active tornado (the rotated velocity is used from the next tick's motion;
   the projectile carries its total rotation `turned`), then Rule 14 sets the `amplified` flag
   if `p1` is inside an Active amplifier. The flag set on a tick counts even if the projectile
   resolves on that same tick;
   (c) **collision on the segment** — compute the earliest tank contact `t` (Rule 8, F4) and
   the earliest terrain contact `s` (Rule 7, F5) on `p0 → p1`; the smaller one wins. On a tie,
   the tank wins; between tanks, the lower participant index wins;
   (d) **bounds** — if nothing was hit: if `p1.y < KILL_Y`, or `|p1.x|` or `|p1.z|` exceeds
   `ARENA_HALF_M + OOB_MARGIN_M`, the projectile resolves `OutOfBounds` at `p1`;
   (e) **tick limit** — Rule 4.
7. **Terrain contact.** The terrain is the height query `H(x, z)` owned by Destructible
   Terrain (bilinear, Rule 3 there). Ballistics treats a point as having **no terrain**
   (`H = −∞`) when it is outside the heightmap footprint (`|x| > 128` or `|z| > 128`, Arena
   Rule 1) or over a hole (the arena's `holeMask` bit of the nearest vertex is 1, Arena Rule 4).
   The segment is split into `n = max(1, ceil(|p1 − p0| / TERRAIN_SUBSTEP_M))` equal
   sub-segments; the first sample `p(i/n)` (i = 1…n) with `p.y ≤ H` marks the crossing, and
   `TERRAIN_BISECT_STEPS` fixed bisection steps on that sub-segment give the impact point (F5).
   Arena Rule 7 (line-of-fire validator) and the piercing hook (Rule 12) use this same test.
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
   crosses `KILL_Y` (20 m below bedrock) or drifts beyond `OOB_MARGIN_M` past the edge, then
   resolves `OutOfBounds` (user decision 2026-11-16: falling shells are shown, not cut). Wind
   may bring a shell back over the arena before that; it then flies on normally.
10. **Impact record.** Every projectile ends with exactly one terminal record:
    `{projectile, attacker, weaponSlot, patternIndex, itemSlot, tick, point, velocity,
    kind: Tank(index) | Terrain | OutOfBounds | TickLimit, amplified, explodes}`.
    `velocity` is the velocity at contact (used by archetype hooks, Items and VFX).
    `explodes` is false for `OutOfBounds` and `TickLimit`, and false for kinds the weapon or
    item says do not explode (satellite marker shell, teleport shell); otherwise true. Damage
    makes an explosion only for records with `explodes = true` (Damage Rule 1). Consumers:
    Damage (explosion), Destructible Terrain (crater, `explodes` records), Character & Weapon
    Archetypes (satellite strike for marker shells), Items (teleport landing, F4 there), and
    the timeline.
11. **Timeline events.** Ballistics emits, with their Fire-relative tick: `spawned` (launch
    check passed), `enteredTornado` / `leftTornado` (the first tick `p1` is inside / outside a
    tornado after being outside / inside), `amplified` (Rule 6b), and the terminal record.
    Satellite events follow from Archetypes. Events carry **no per-tick positions**
    (core Rule 6): the timeline stays small and is not a position stream. Presentation replays
    the flight locally with the same Ballistics code into a preallocated, reused position
    buffer, and the authoritative impact record decides the end — if a client's replay differs
    (a different runtime, core Rule 10), the client blends its last ticks onto the record's
    point and tick.
12. **Item hooks (Items, MVP).**
    - **Piercing shell (관통탄):** at the first terrain contact `s_in`, the projectile does not
      resolve; terrain contacts are switched off and the path length `L` is accumulated
      (sum of sub-segment lengths while the sample is at or below `H`). Tank contacts stay on
      while inside the terrain (user decision 2026-11-16). When the projectile comes out
      (sample above `H`) with `L ≤ PIERCE_MAX_M` (12, Items), it flies on and terrain contacts
      are on again (only the first terrain body is pierced). The moment `L` exceeds
      `PIERCE_MAX_M`, it resolves as a `Terrain` impact at the entry point `s_in`. The terrain
      is fixed in flight (Rule 14), so this is deterministic and needs no look-ahead.
    - **Wind breaker:** `windMul = 0` for every projectile of that `Fire` (tornado and
      amplifier still apply).
    - **Dual Shot:** Rule 3.
    - **Teleport shell:** flies with the main weapon's ballistics; its record has
      `explodes = false` and Items F4 uses its `Terrain` point (other kinds fail there).
13. **Archetype hooks.** Behaviours of the Alpha archetypes (split, bounce, dig, roll, airburst
    — Character & Weapon Archetypes Rule 6) attach to Rule 6 and the impact record; each child
    projectile gets its own projectile index and its own terminal record. Their exact hook
    contract is fixed when those archetypes are designed (Open Questions). MVP weapons use
    none of them.
14. **Terrain is fixed during a flight.** The terrain does not change while the projectiles of
    one `Fire` are in flight; all craters of that `Fire` are applied in `Finalize`. A later
    projectile of a spread flies over terrain that an earlier one will crater only after the
    turn. Presentation shows each explosion when it plays but reveals the craters of a `Fire`
    together after its last projectile ends, so the visible ground matches the ground the
    shells actually flew over (Destructible Terrain Rule 11, Hit Feel & VFX Rule 9).
15. **No projectile–projectile interaction.** Projectiles do not collide with or affect each
    other.
16. **Query API.** `PredictPath(shot, ticks, includeFields, buffer)` writes up to `ticks`
    positions of the shot's **lead projectile** into a caller-owned buffer and returns
    `{count, endKind, endPoint}` (`endKind` = `None` if it was still flying). It uses Rules 2–9
    on a small projectile state against the live, read-only heightmap and field state — it
    never copies `MatchState` and allocates nothing. With `includeFields = false`, wind,
    tornado and amplifier are off. It reports the effective `windMul` of the shot so Aiming can
    show it.
17. **Lead projectile.** The lead projectile of a weapon is the pattern entry with the lowest
    `spawnDelayTicks`, then the smallest |Δazimuth|, then the smallest |Δangle|, then the
    smallest |Δpower|, then the lowest index. It is the shell Aiming draws (Aiming Rule 11),
    the one Camera follows, and the one the core's trial mode may step alone (core Rule 13).
    Trial mode's early-out (stop a trial once its outcome can no longer improve) is an optional
    optimisation that must not change the outcome it reports.

### States and Transitions

| Projectile state | Entered | Leaves to |
|---|---|---|
| `Pending` | `Fire` accepted, entry has `spawnDelayTicks > 0` | `Flying` or `Resolved` at its launch check (Rule 5) |
| `Flying` | launch check passed (Rule 5) | `Resolved` (Rules 6–9, 12, tick limit) — tornadoes only bend the heading, there is no capture state (Field Effects, 2026-11-12) |
| `Piercing` | piercing shell's first terrain contact (Rule 12) | `Flying` when it comes out with `L ≤ PIERCE_MAX_M`; `Resolved` on a tank contact or when `L > PIERCE_MAX_M` |
| `Resolved` | terminal record written (Rule 10) | — |

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | runs inside `Resolving`; tick offsets, flight tick limit, trial mode (lead projectile, Rule 17), `DetMath` |
| Field Effects | `a_wind` (× `windMul`), tornado heading rotation and amplify flag on `p1` (Rule 6b) |
| Destructible Terrain | height query `H(x, z)`; receives `explodes` terrain records for craters |
| Arena & Level | footprint ±128 m, `holeMask`; Rule 7 test reused by the line-of-fire validator |
| Character & Weapon Archetypes | `speedMul`, `gMul`, `windMul`, pattern with spawn delays; satellite strike from marker records |
| Items | Dual Shot copies, piercing, wind breaker, teleport shell (Rule 12) |
| Damage, Health & Elimination | receives records with `explodes = true` |
| Aiming | `PredictPath` for the preview; barrel-blocked warning (Rule 5) |
| CPU AI | trial-mode stepping of the lead projectile |
| Hit Feel & VFX, Camera | timeline events; local replay of positions (Rule 11) |

## Formulas

All arithmetic is float32 through `DetMath` (core Rule 10), one operation at a time in the
order written (no fused multiply-add, no reordering). `DT_F` is the float32 nearest to 1/60.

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

**Output Range:** field acceleration 0–9 m/s² horizontal. At launch one tick moves ≤ 1.5 m; gravity and wind add speed during the flight. No wind, flat ground from launch height 0: range ≈ v²·sin2θ / g. Base max (60 m/s, 45°, g 20) ≈ 180 m analytic; with the real muzzle height the simulated maximum is about 187 m at 44°, so `RANGE_MAX` 180 (Arena Rule 6) is a conservative bound. Arrow (81 m/s, g 14) ≈ 469 m, beyond the ±128 m arena. Euler at 60 Hz is within 1% of analytic at mid and high speeds, but up to −8% at power 5 (−25% with speedMul 0.7·gMul 1.5); the golden values below are the reference, not the analytic formula. The longest legitimate flight is about 1,083 ticks (speedMul 1.5, gMul 0.5, 89°, power 100), under `flight_tick_limit` 1,500.
**Example:** v = 36 m/s at 45°, g = 20, launched from y = 0 on flat ground at y = 0 → lands at x = 64.375 m on tick 152 (analytic 64.8 m, ≈ 153 ticks).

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

The terrain_contact formula is defined as:

`n = max(1, ceil(|d| / TERRAIN_SUBSTEP_M))`; first `i ∈ 1…n` with `p(i/n).y ≤ H(p(i/n))`; then on `[lo, hi] = [(i−1)/n, i/n]` repeat `TERRAIN_BISECT_STEPS`: `mid = (lo+hi)/2; if p(mid).y ≤ H(p(mid)) then hi = mid else lo = mid`; impact = `p(hi)`, `s = hi`, with `p(u) = p0 + u·d`, `d = p1 − p0`, `H = −∞` off the footprint or over a hole

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| TERRAIN_SUBSTEP_M | float32 | 0.5 m (half a cell) | registry `terrain_substep_m` | Maximum sub-segment length |
| TERRAIN_BISECT_STEPS | int32 | 6 | registry `terrain_bisect_steps` | Fixed iteration count (determinism) |
| H(x, z) | float32 | 0–60 m, or −∞ | Destructible Terrain F1 / Rule 7 | Terrain height |
| n | int32 | ≥ 1 (2–4 for typical speeds) | calculated | Sub-segments this tick |

**Output Range:** impact within `|d| / (n × 64)` of the true crossing (≤ 0.8 cm). A ridge top is missed only if it rises above the chord between two samples ≤ 0.5 m apart.
**Example:** segment length 0.6 m → n = 2, error ≤ 0.47 cm.

## Tuning Knobs

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `POWER_TO_SPEED` | 0.6 | 0.5–0.8 | Overall range per power; changing it moves `RANGE_MAX` and every arena check |
| `G` | 20 | 15–25 | Arc height and flight time; lower = floatier, longer flights |
| `TANK_HIT_RADIUS` | 3.0 | 2.5–3.5 | Direct-hit forgiveness; also Field Effects clearance; must keep the chassis invariant |
| `TERRAIN_SUBSTEP_M` | 0.5 | 0.25–1.0 | Ridge accuracy vs per-tick cost |
| `KILL_Y` | −20 | −40 to −10 | How long a falling shell stays visible |
| `OOB_MARGIN_M` | 40 | 20–60 | How far past the edge a shell may fly before ending |

The power→speed curve stays linear (v ∝ power, user decision 2026-11-16); a one-frame power
error (≈ 0.67) moves the maximum range by ≈ 2.4 m, under the smallest explosion radius.

## Edge Cases

- **If the barrel is blocked** (tank against a slope or in a crater, barrel pointing into the wall, or the tip beyond a thin wall): the launch check (Rule 5) resolves it as a `Terrain` impact at the crossing point; Aiming shows a warning before firing.
- **If power is low and the angle is high**: the shell can land on the shooter — self-hits are intended (no arming delay, Rule 8). The earliest possible self-hit is tick 22 after launch (power 5, 89°, speedMul 0.7, gMul 1.5).
- **If a shell is fired at 89° with no wind**: it comes back onto the shooter only at low power — with the base weapon below about power 68 (arrow below 42; speedMul 1.5·gMul 0.5 below 32); above that it lands more than 3 m away.
- **If a shell lands on the ground right beside a tank**: whichever of tank sphere and ground it reaches first along the segment counts (Rule 6c); the sphere extends 1.5 m below ground, so a very low shell beside a tank can be a direct hit.
- **If a segment touches two tanks in the same tick**: the smaller `t` wins; equal `t` → lower participant index.
- **If a tank contact and a terrain contact have equal `t` and `s`**: the tank wins.
- **If a shell flies over a hole or past the edge**: there is no ground; it falls visibly until `KILL_Y` or the margin, then `OutOfBounds` (Rule 9). A teleport shell there fails (Items).
- **If wind pushes a shell back over the arena after it left the footprint**: it flies on normally and may still hit the terrain or a tank.
- **If wind pushes a projectile backwards past the shooter**: no special handling; it is an ordinary trajectory.
- **If a pattern offset pushes angle above 89° or power out of range**: clamped (Rule 3) before launch; at power 100 the upward spread of a pattern (e.g. Meteor Rain +3) collapses onto 100 — accepted (Archetypes owns the pattern).
- **If a Dual Shot is used with a multi-shell weapon**: the whole pattern is repeated 30 ticks later (Rule 3).
- **If a piercing shell meets a tank while inside a hill**: it hits the tank (Rule 12).
- **If a piercing shell exits one hill and meets another**: the second hill stops it normally.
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
- Aiming (preview), CPU AI (trial), Hit Feel & VFX, Camera (timeline + local replay).
- Arena & Level — line-of-fire validator reuses Rule 7.

## Visual/Audio Requirements

- Projectile meshes per weapon (Character & Weapon Archetypes); arrows orient along velocity.
- A trail per projectile so the arc can be read after the fact (prototype: 90-point line).
- A falling-out shell keeps its trail until it ends at `KILL_Y`.

## Game Feel

- The flight must be watchable: Camera follows the lead projectile on the shooter's screen;
  Hit Feel & VFX adds impact feedback. Ballistics guarantees the impact record and events;
  positions come from local replay (Rule 11).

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
- **GIVEN** a Dual Shot with Nova's Scatter Missile (5 entries), **WHEN** fired, **THEN** there are 10 projectiles, indices 5–9 launch at offset 30 with the same launch vectors as 0–4, and each ends by offset `30 + flight_tick_limit` at the latest.

**Rule 5 — launch check**
- **GIVEN** a tank whose barrel tip is inside a slope, **WHEN** it fires, **THEN** the shell resolves at its launch offset as a `Terrain` impact on the pivot→tip segment and no `spawned` event is emitted.
- **GIVEN** a 0.4 m-thick wall between pivot and tip, **WHEN** it fires, **THEN** the shell resolves at the wall, not beyond it.

**Rule 6 / integrate_step (golden values)**
- **GIVEN** v0 = 36 m/s at 45° from (0, 0, 0) on flat ground at y = 0, no wind, **WHEN** stepped, **THEN** it lands on tick 152 at x = 64.375 ± 0.01 m.
- **GIVEN** wind level 5, direction 0 (a_wind = (3, 0, 0)), windMul 1, **WHEN** the same shot is stepped, **THEN** it lands on tick 152 and 9.656 ± 0.01 m farther along +x.
- **GIVEN** the same windy shot with windMul 0 (wind breaker), **THEN** it lands exactly where the windless shot lands.
- **GIVEN** a shell that enters an amplifier on the same tick it hits the ground, **WHEN** resolved, **THEN** its record has `amplified = true`.

**Rule 6c — collision order**
- **GIVEN** flat ground at y = 0, a tank at the origin, and a segment p0 = (3.4, 0.05, 0) → p1 = (2.4, −0.10, 0), **WHEN** tested, **THEN** the record is `Terrain` at (3.067, 0, 0) ± 0.01 (s = 0.333 < t = 0.848).
- **GIVEN** a segment touching tanks 2 and 5 at equal t, **WHEN** resolved, **THEN** tank 2 is hit.

**Rule 7 / terrain_contact**
- **GIVEN** a 3:1 ridge whose crest sits 1.5 m above the chord of a 90 m/s shell's tick segment, **WHEN** stepped, **THEN** a `Terrain` impact is recorded on the ridge (no tunnelling).
- **GIVEN** a hill of height 10 m at x = 30 on flat ground, **WHEN** a low shot crosses it, **THEN** the impact point is within `|d| / (n × 64)` of the analytic crossing.

**Rule 8 / swept_sphere_hit**
- **GIVEN** shells at 2.1, 36, 60 and 90 m/s on a line passing 2.9 m from a tank's sphere centre, **WHEN** stepped, **THEN** each registers that tank (no tunnelling).
- **GIVEN** a shot fired at 89°, power 40, no wind, **WHEN** it falls back, **THEN** it hits the shooter; **GIVEN** 89° at power 80, **THEN** it does not.
- **GIVEN** every chassis in the data, **WHEN** chassis validation runs, **THEN** the tip is farther than `TANK_HIT_RADIUS` from the sphere centre at every angle 0–890.
- **GIVEN** an `Inactive` practice target on the line of flight, **WHEN** stepped, **THEN** the shell passes through it.

**Rule 9 — bounds**
- **GIVEN** an arrow (speedMul 1.35, gMul 0.7) at power 100, 45°, from the arena centre, **WHEN** stepped, **THEN** it resolves `OutOfBounds` once it is more than 168 m from the centre on an axis or below `KILL_Y`, with no damage and no crater.
- **GIVEN** a test arena with a hole on the line of flight, **WHEN** a shell crosses the hole, **THEN** it does not hit the ground there, falls until `KILL_Y` and resolves `OutOfBounds`.

**Rules 10–11 — records and events**
- **GIVEN** 10,000 fuzzed `Fire` commands, **WHEN** resolved, **THEN** every projectile has exactly one terminal record and no record has NaN fields.
- **GIVEN** a satellite marker shell that hits a tank, **WHEN** resolved, **THEN** the record is `Tank(index)` with `explodes = false` and Damage makes no explosion for it.
- **GIVEN** a shell that passes through a tornado, **WHEN** resolved, **THEN** the timeline has one `enteredTornado` and one `leftTornado` event at the ticks where `p1` crossed the boundary.
- **GIVEN** any `Fire`, **WHEN** the `FlightTimeline` is serialized, **THEN** it contains no per-tick positions.

**Rule 12 — item hooks**
- **GIVEN** a piercing shell aimed at a 10 m-thick ridge, **WHEN** stepped, **THEN** it passes and lands beyond; at 15 m it resolves `Terrain` at the entry point.
- **GIVEN** a piercing shell whose path inside a hill meets a tank's sphere, **WHEN** stepped, **THEN** it hits the tank.
- **GIVEN** a teleport shell that lands on terrain, **WHEN** resolved, **THEN** the record is `Terrain` with `explodes = false` and no crater is made.

**Rule 14 — terrain fixed in flight**
- **GIVEN** a 2-projectile `Fire` whose first projectile hits terrain at tick 100 and second passes over the same spot at tick 120, **WHEN** resolved, **THEN** the second projectile is not affected by the first one's crater, and both craters exist after `Finalize`.

**Rules 16–17 — PredictPath and lead projectile**
- **GIVEN** a shot, **WHEN** `PredictPath(shot, 90, true, buffer)` is called, **THEN** its positions equal the lead projectile's first 90 positions of the real flight in the same build, `endKind`/`endPoint` match the record if it ended within 90 ticks, the live state is byte-identical, and the call allocates 0 bytes.
- **GIVEN** test weapon data with 4 entries (Δazimuth −30/−10/+10/+30 tenths, Δangle and Δpower 0, no delay), **WHEN** the lead is chosen, **THEN** it is index 1 (indices 1 and 2 tie on |Δazimuth|, the lower index wins), and Aiming draws that shell; **GIVEN** the same data with index 0 delayed 0 and the rest delayed 10 ticks, **THEN** the lead is index 0.
- **GIVEN** a fixed set of trials, **WHEN** run with and without early-out, **THEN** the reported outcomes are identical.

## Open Questions

- **Re-validate at 60 Hz** — prototype tuned at 120 Hz; confirm POWER_TO_SPEED and G still feel right (Vertical Slice playtest). If high power proves hard to learn, revisit a slower gauge at high power (Aiming), not the curve.
- **Preview includes wind?** — Aiming decides; showing wind in the preview may reduce wind-reading skill (Pillar 1 vs Pillar 4).
- **Tank hit shape** — sphere (prototype) vs capsule/box per chassis; revisit when the chassis model exists (Art Bible). The registry constants keep Damage and Field Effects in step.
- **Alpha archetype hooks** — split, bounce, dig, roll, airburst (Rule 13) — define when those archetypes are designed.
