# Ballistics

> **Status**: In Review
> **Author**: user + Claude
> **Last Updated**: 2026-11-12
> **Last Verified**: 2026-11-12
> **Implements Pillar**: Pillar 1 (Skill Decides), Pillar 3 (Every Hit Lands Hard), Pillar 4 (Readable Chaos)

## Summary

Ballistics turns a shot — angle, azimuth, power and weapon — into projectiles that fly under
gravity and wind and end on a tank, on the terrain or outside the arena. It runs inside the
Deterministic Simulation Core at 60 Hz, so the same shot always lands in the same place, and
it is the system the player is really learning when they "read" a shot.

> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Destructible Terrain (height query)`

## Overview

When a `Fire` command arrives, Ballistics spawns each projectile of the weapon at the barrel
tip with a launch velocity derived from power, steps it every tick (gravity, then forces from
Field Effects such as wind, or the tornado's capture motion), and tests it each tick against
tanks, the destructible terrain and the arena bounds. The first contact ends that projectile
and produces an **impact** (where, when, what was hit). What an impact *does* — damage,
crater, satellite strike — belongs to Damage, Destructible Terrain and Character & Weapon
Archetypes. Ballistics also offers the same stepping as a pure query for the aim preview and
the CPU solver. The prototype's feel is the reference (power × 0.6 m/s, gravity 20 m/s²);
values are re-validated at 60 Hz.

## Detailed Design

### Core Rules

1. **Coordinates.** Right-handed, y up, metres. Azimuth 0° points along +x, positive toward
   +z; angle 0° is horizontal, 89° near vertical.
2. **Launch.** Each projectile spawns at the barrel tip:
   `origin = tankPos + PIVOT_OFFSET + dir × BARREL_LENGTH` with `dir` from angle/azimuth (F1),
   and velocity `v0 = dir × power × POWER_TO_SPEED × speedMul` (F2). `speedMul` and `gMul`
   come from the weapon (Character & Weapon Archetypes; prototype arrow 1.35 / 0.7).
3. **Patterns.** A weapon with several projectiles supplies a fixed list of per-projectile
   offsets `(Δazimuth, Δangle, Δpower)` (Character & Weapon Archetypes). Ballistics spawns one
   projectile per entry with the offsets added before Rule 2, clamping angle to 0–89 and power
   to the allowed range. No randomness is involved.
4. **Per-tick order** for each live projectile, in spawn order, each tick:
   (a) motion — integrate (F3) with gravity and the current field acceleration (wind, from
   Field Effects), then, if inside a tornado, Field Effects rotates the horizontal velocity
   (field-effects.md Rule 12; the projectile carries its total rotation `turned`);
   (b) field checks — Field Effects tests amplify on the new position;
   (c) collision — tanks (Rule 5), then terrain (Rule 6), then arena bounds (Rule 7);
   (d) if the projectile has flown `flight_tick_limit` ticks (core F2), it resolves
   out-of-bounds with no impact effect.
5. **Tank collision.** Each alive tank (an `Inactive` practice target is not a tank — Practice Mode Rule 10) is a sphere of radius `TANK_HIT_RADIUS` centred at
   `tankPos + TANK_HIT_CENTER_OFFSET`. The test is **swept**: the segment from the previous
   to the current position against each sphere (F4); the earliest hit along the segment wins,
   ties broken by lower participant index. The firing tank is not collidable for its own
   projectiles during the first `ARM_TICKS` ticks, so a projectile cannot hit its own barrel.
   After that, self-hits are allowed (falling back onto yourself is a real outcome).
6. **Terrain collision.** The projectile hits the terrain on the first tick where its
   position is at or below the terrain height at its (x, z) (`p.y ≤ H(x, z)`, height query
   owned by Destructible Terrain). The impact point is refined by `TERRAIN_BISECT_STEPS`
   fixed bisection steps on the tick's segment (F5). Outside the heightmap's footprint there
   is no terrain.
7. **Arena bounds.** The arena is a horizontal box open above. A projectile whose x or z
   leaves the box resolves out-of-bounds (no damage, no crater). There is no ceiling.
8. **Impact record.** Every resolved projectile produces exactly one terminal record:
   `{projectile, tick, point, kind: Tank(index) | Terrain | OutOfBounds | TickLimit,
   amplified flag}`. Consumers: Damage (explosion), Destructible Terrain (crater),
   Character & Weapon Archetypes (satellite strike for marker shells), timeline events.
9. **No projectile–projectile interaction.** Projectiles do not collide with or affect each
   other.
10. **Terrain is fixed during a flight.** The terrain does not change while the projectiles
    of one `Fire` are in flight; all craters of that `Fire` are applied in `Finalize`.
    A later projectile of a spread therefore flies over terrain that an earlier one will
    crater only after the turn.
11. **Query API.** `PredictPath(shot, ticks, includeFields)` returns positions for the first
    `ticks` ticks using exactly Rules 2–7 on a state copy, with field forces on or off. Aiming
    decides how much preview the player sees; CPU AI uses the trial mode of the core.

### States and Transitions

| Projectile state | Entered | Leaves to |
|---|---|---|
| `Flying` | spawned (Rule 2) | `Resolved` (Rules 5–7, tick limit) — tornadoes only bend the heading, there is no capture state (Field Effects, 2026-11-12) |
| `Resolved` | terminal record written (Rule 8) | — |

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | runs inside `Resolving`; DT, flight tick limit, trial mode |
| Field Effects | supplies acceleration (wind) and capture motion (tornado), amplify flag |
| Destructible Terrain | height query `H(x, z)`; receives terrain impacts for craters |
| Character & Weapon Archetypes | speedMul, gMul, pattern offsets, projectile count |
| Damage, Health & Elimination | receives impact records to compute explosions |
| Aiming | `PredictPath` for the trajectory preview |
| CPU AI | trial-mode stepping |
| Hit Feel & VFX, Camera | timeline events (spawn, positions, impact) |

## Formulas

The launch_direction formula is defined as:

`dir = (cos θ · cos φ, sin θ, cos θ · sin φ)` with θ = angle, φ = azimuth (radians)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| θ | float32 (deg→rad) | 0–89° | calculated (command) | Elevation |
| φ | float32 (deg→rad) | −180–180° | calculated (command) | Azimuth |
| dir | float32 ×3 | unit vector | calculated | Launch direction (`DetMath` sin/cos) |

**Output Range:** unit length; y ∈ [0, 0.9998].
**Example:** θ = 45°, φ = 0° → (0.7071, 0.7071, 0).

The launch_velocity formula is defined as:

`v0 = dir × power × POWER_TO_SPEED × speedMul`; `origin = tankPos + PIVOT_OFFSET + dir × BARREL_LENGTH`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| power | float32 | 5–100 | calculated (command) | Shot power |
| POWER_TO_SPEED | float32 | 0.6 | data file | m/s per power unit (prototype) |
| speedMul | float32 | 0.5–2.0 (arrow 1.35) | data file (weapon) | Weapon speed factor |
| PIVOT_OFFSET | float32 ×3 | (0, 2.2, 0) | data file (chassis) | Barrel pivot above tank origin |
| BARREL_LENGTH | float32 | 3.5 | data file (chassis) | Pivot to tip |
| v0 | float32 ×3 | |v0| 3–81 m/s (base 3–60) | calculated | Launch velocity |

**Output Range:** speed 3 m/s (power 5, ×1) to 60 m/s (power 100, ×1); 81 m/s for ×1.35.
**Example:** power 60, ×1 → 36 m/s.

The integrate_step formula is defined as (semi-implicit Euler, per tick):

`a = (0, −G × gMul, 0) + a_field`; `v ← v + a × DT`; `p ← p + v × DT`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| G | float32 | 20 m/s² | data file | Base gravity (prototype) |
| gMul | float32 | 0.5–1.5 (arrow 0.7) | data file (weapon) | Gravity factor |
| a_field | float32 ×3 | wind 0–6 m/s² horizontal | calculated (Field Effects) | Field acceleration this tick |
| DT | double | 1/60 s | constant (core) | Tick |
| p, v | float32 ×3 | — | calculated | Position, velocity |

**Output Range:** no wind, flat ground from y = 0: range ≈ v²·sin2θ / g. Base max (60 m/s, 45°, g 20) ≈ 180 m; arrow (81 m/s, g 14) ≈ 469 m (leaves a ±230 m arena). Euler at 60 Hz differs from the analytic range by under 1% at these speeds.
**Example:** v = 36 m/s at 45°, g = 20 → analytic range 64.8 m; flight ≈ 2.55 s ≈ 153 ticks.

The swept_sphere_hit formula is defined as:

`d = p1 − p0; f = p0 − c; a = d·d; b = 2 f·d; k = f·f − r²; disc = b² − 4ak`; hit if `disc ≥ 0` and `t = (−b − √disc) / (2a) ∈ [0, 1]` (or `k ≤ 0` at t = 0)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| p0, p1 | float32 ×3 | — | calculated | Positions at previous / current tick |
| c | float32 ×3 | — | calculated | `tankPos + TANK_HIT_CENTER_OFFSET` |
| TANK_HIT_CENTER_OFFSET | float32 ×3 | (0, 1.5, 0) | data file (chassis) | Hit-sphere centre |
| r | float32 | 3.0 m | data file (`TANK_HIT_RADIUS`) | Hit-sphere radius (prototype) |
| t | float32 | 0–1 | calculated | Fraction along the segment of first contact |

**Output Range:** hit point `p0 + t·d`. With a = 0 (no motion) only the `k ≤ 0` test applies. At 81 m/s a tick moves 1.35 m < 2r, but the sweep makes tunnelling impossible at any speed.
**Example:** p0 = (−5, 1.5, 0), p1 = (−1, 1.5, 0), c = (0, 1.5, 0), r = 3 → t = 0.5, hit at (−3, 1.5, 0).

The terrain_bisect formula is defined as:

`lo = 0, hi = 1; repeat TERRAIN_BISECT_STEPS: mid = (lo+hi)/2; if p(mid).y ≤ H(p(mid).x, p(mid).z) then hi = mid else lo = mid`; impact = `p(hi)` with `p(s) = p0 + s·(p1 − p0)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| TERRAIN_BISECT_STEPS | int32 | 6 | constant | Fixed iteration count (determinism) |
| H(x, z) | float32 | bedrock–max height | calculated (Destructible Terrain) | Terrain height query |
| p0, p1 | float32 ×3 | — | calculated | Segment where the crossing occurred |

**Output Range:** impact within |p1 − p0| / 2⁶ of the true crossing: ≤ 2.1 cm at 81 m/s.
**Example:** segment length 0.6 m → error ≤ 0.94 cm.

## Edge Cases

- **If the barrel tip spawns inside terrain** (tank against a slope or in a crater, barrel pointing into the wall): the projectile resolves on tick 0 as a terrain impact at the tip. The player sees the shot explode at the barrel; the self-hit rules of Damage apply.
- **If power is at its minimum (5) and angle is high**: the projectile lands near the shooter; after `ARM_TICKS` it may hit the shooter (self-damage is intended).
- **If a projectile is fired straight up (89°) with no wind**: it comes back down onto the shooter's sphere and hits it — intended (Fortress-style risk).
- **If a projectile's segment touches two tanks in the same tick**: the one with the smaller `t` wins; equal `t` → lower participant index.
- **If a projectile passes over the edge of the heightmap but inside the arena box**: no terrain there; it falls until it leaves the box or hits a tank. Arena & Level must make the heightmap cover the whole box.
- **If wind pushes a projectile backwards past the shooter**: no special handling; it is an ordinary trajectory.
- **If a weapon pattern offset pushes angle above 89° or power out of range**: clamped (Rule 3) before launch.
- **If any computed value becomes NaN or infinite**: the core's guard resolves that projectile out-of-bounds (core Edge Cases).

## Dependencies

**Upstream:**
- Deterministic Simulation Core — tick, flight tick limit, trial mode, `DetMath`.
- Destructible Terrain — `H(x, z)` height query (contract defined here, values there). *Not yet designed — provisional.*

**Downstream:**
- Field Effects — plugs into Rule 4 (a)/(b).
- Damage, Health & Elimination — consumes impact records.
- Destructible Terrain — consumes terrain impacts (crater after `Finalize`, Rule 10).
- Character & Weapon Archetypes — supplies speedMul, gMul, patterns; marker-shell behaviour after impact.
- Aiming (preview), CPU AI (trial), Hit Feel & VFX, Camera (timeline).

## Visual/Audio Requirements

- Projectile meshes per weapon (Character & Weapon Archetypes); arrows orient along velocity.
- A trail per projectile so the arc can be read after the fact (prototype: 90-point line).

## Game Feel

- The flight must be watchable: Camera follows the lead projectile on the shooter's screen; Hit Feel & VFX adds impact feedback. Ballistics only guarantees positions per tick.

## UI Requirements

None directly; the preview line is drawn by Aiming from `PredictPath`.

## Cross-References

- `design/gdd/deterministic-simulation-core.md` — Rules 6, 13; F1, F2, F7
- `design/gdd/information-visibility.md` — after `Fire` the full flight is Public
- `prototypes/vector-duel-concept/prototype.html` — `makeShell`, `stepShell` (120 Hz reference)

## Acceptance Criteria

**Rules 1–2 / launch formulas**
- **GIVEN** angle 45°, azimuth 0°, power 60, speedMul 1 from a tank at the origin, **WHEN** launched, **THEN** origin = (2.475, 4.675, 0) ± 0.001 and v0 = (25.456, 25.456, 0) ± 0.001.
- **GIVEN** azimuth 90°, **WHEN** launched, **THEN** the horizontal velocity points along +z.

**Rule 3 — Patterns**
- **GIVEN** a 5-projectile weapon with offsets (−3°, 0, −1.5), (−1.5°, 0, 0.75), (0°, 0, 0), (1.5°, 0, −0.75), (3°, 0, 1.5), **WHEN** fired twice with the same command, **THEN** both timelines are identical and each projectile's launch matches its offset.

**Rule 4 / integrate_step**
- **GIVEN** v0 = 36 m/s at 45° on flat ground at height 0 (origin at ground), no wind, **WHEN** stepped, **THEN** it lands 64.8 m ± 1% away after 153 ± 2 ticks.
- **GIVEN** wind acceleration (3, 0, 0) m/s², **WHEN** the same shot is stepped, **THEN** it lands farther along +x than without wind and the difference equals ½·3·t² ± 2% (t = flight time).

**Rule 5 / swept_sphere_hit**
- **GIVEN** a projectile moving 1.35 m per tick on a line passing within 2.9 m of a tank's hit-sphere centre, **WHEN** stepped, **THEN** it registers a tank hit (no tunnelling) — tested at speeds 3, 36, 60 and 81 m/s.
- **GIVEN** a shot fired straight up (89°, power 40, no wind), **WHEN** it falls back, **THEN** it hits the shooter, and **GIVEN** any shot, **THEN** it never hits the shooter within the first `ARM_TICKS` ticks.
- **GIVEN** a segment touching tanks 2 and 5 at equal t, **WHEN** resolved, **THEN** tank 2 is hit.

**Rule 6 / terrain_bisect**
- **GIVEN** a hill of height 10 m at x = 30 on flat ground, **WHEN** a low shot crosses it, **THEN** a terrain impact is recorded on the hill face and the impact point is within 2.1 cm of the analytic crossing.
- **GIVEN** a tank whose barrel tip is inside terrain, **WHEN** it fires, **THEN** the projectile resolves on tick 0 as a terrain impact at the tip.

**Rule 7 — Bounds**
- **GIVEN** an arrow (speedMul 1.35, gMul 0.7) at power 100, 45°, **WHEN** stepped in a ±230 m arena, **THEN** it resolves OutOfBounds with no damage and no crater.

**Rules 8–10**
- **GIVEN** any `Fire`, **WHEN** resolved, **THEN** every projectile has exactly one terminal record.
- **GIVEN** a 2-projectile `Fire` whose first projectile hits terrain at tick 100 and second passes over the same spot at tick 120, **WHEN** resolved, **THEN** the second projectile is not affected by the first one's crater (terrain unchanged during flight), and both craters exist after `Finalize`.

**Rule 11 — PredictPath**
- **GIVEN** a shot, **WHEN** `PredictPath(shot, 36, includeFields)` is called, **THEN** its 36 positions equal the first 36 positions of the real flight with the same field setting, and the live state is unchanged.

## Open Questions

- **Re-validate at 60 Hz** — prototype tuned at 120 Hz; confirm POWER_TO_SPEED and G still feel right (Vertical Slice playtest).
- **Preview includes wind?** — Aiming decides; showing wind in the preview may reduce wind-reading skill (Pillar 1 vs Pillar 4).
- **Tank hit shape** — sphere (prototype) vs capsule/box per chassis; revisit when the chassis model exists (Art Bible).
- **Item hook (2026-11-12, Items GDD):** 관통탄 — after the first terrain contact, keep flying while the path inside terrain is ≤ 12 m; terrain collisions are ignored until the projectile exits terrain. 윈드 브레이커 — `a_field` wind term = 0 for that shot. 듀얼 샷 — second projectile spawned 30 ticks after the first with the same launch vector.
