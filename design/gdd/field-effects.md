# Field Effects

> **Status**: In Review
> **Author**: user + Claude (systems-designer review)
> **Last Updated**: 2026-11-12
> **Last Verified**: 2026-11-12
> **Implements Pillar**: Pillar 4 (Readable Chaos), Pillar 1 (Skill Decides), Pillar 5 (Comeback Window)

## Summary

Field Effects are the forces in the arena that bend shots: **wind** over the whole arena,
**tornadoes** that curve a shell's heading, and **amplifiers** that make a shell hit 1.5×
harder. Wind can change at every turn end; tornadoes and amplifiers appear, move and vanish
after random numbers of turns, always announced one turn ahead. Every change comes from the
match RNG, so all machines see the same field.

> **Quick reference** — Layer: `Gameplay` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Ballistics`

## Overview

The concept treats wind, tornado and amplifier as weapons, not obstacles: the skilled shot
curves through a tornado or threads an amplifier. Two prototype findings shape this GDD.
First, the prototype tornado captured shells, lifted them and threw them out at speed, which
sent them far off the map — unreadable and unfair. The user chose (2026-11-12) to make the
tornado **only rotate the shell's horizontal heading, keeping its speed**, so a tornado can
redirect a shot but never launch it farther. Second, fields that never change make every
match feel the same after a few turns; the user chose (2026-11-12) that tornadoes and
amplifiers **appear, vanish or move after a random number of turns**. To keep this readable,
every change is telegraphed one turn before it happens. This GDD owns field state, the
per-tick field rules that Ballistics calls, and the RNG draws for fields and wind.

## Detailed Design

### Core Rules

**Wind**

1. **Wind state.** `windLevel` integer 0–`WIND_MAX` (10) and `windDirDeg` integer 0–359
   (compass on the X–Z plane, 0 = +X, counter-clockwise from above). Integer state keeps the
   canonical bytes exact.
2. **Wind force.** Every flying projectile gets a horizontal acceleration of
   `windLevel × WIND_ACC` (0.6 m/s² per level) in `windDirDeg` (F1), multiplied by the weapon's
   `windMul` (0 with the wind breaker item) and added to Ballistics' `a_field` every tick (Ballistics F3). Wind does not act on tanks.
3. **Initial wind.** At setup, two draws: level `rand_range(WIND_MAX + 1)`, direction
   `rand_range(360)`.
4. **Wind change.** At each turn end, one draw `rand_bp(WIND_CHANGE_BP)` (4,500 = 45%); if
   true, level and direction are redrawn as in Rule 3 (2 more draws). Wind changes are
   **not** telegraphed (Fortress feel); the new wind shows before the next actor's turn
   starts.

**Field slots**

5. **Slots.** The arena defines field slots (MVP arena: 1 tornado slot, 1 amplifier slot).
   Each slot has a kind, a fixed size (radius `r`, height `h`) from the kind's data, and a
   lifecycle state: `Active` (has a position) or `Dormant` (no position). Field cylinders
   stand on the arena's `fieldBaseY` (Arena & Level, revised 2026-11-12) up to `fieldBaseY + h`;
   they ignore terrain shape.
6. **Initial placement.** At setup, slots are placed in slot index order (F4); each starts `Active` with a countdown `turnsLeft = rand_range(LIFE_MAX − LIFE_MIN + 1) + LIFE_MIN`. If F4 finds no valid position at setup, the slot starts `Dormant` with a dormant countdown `rand_range(DORMANT_MAX − DORMANT_MIN + 1) + DORMANT_MIN` instead (added 2026-11-16, design review — Match Setup Rule 10).
7. **Countdown.** At each turn end (after the wind roll), every slot's `turnsLeft` decreases by
   1, in slot order.
8. **Telegraph.** When a slot's `turnsLeft` reaches 1, its next state is decided now and
   shown to everyone:
   - `Active` slot: one draw `rand_bp(VANISH_BP)` (5,000 = 50%). True → **vanish** next turn
     end. False → **move**: a new position is drawn now (F4) and shown as a ghost.
   - `Dormant` slot → **appear**: a position is drawn now (F4) and shown as a ghost.
   If no valid position is found, the planned change becomes "stay as is" (Active) or "stay
   dormant" (Dormant), and the countdown is redrawn at Rule 9.
9. **Apply.** When `turnsLeft` reaches 0, the telegraphed change is applied (move/appear: take
   the ghost position; vanish: become `Dormant`), then a new countdown is drawn — Active:
   `LIFE_MIN..LIFE_MAX`, Dormant: `DORMANT_MIN..DORMANT_MAX`.
10. **Valid position.** Inside the arena's field zone; the cylinder overlaps no other
    Active slot or telegraphed ghost (centre distance ≥ `r₁ + r₂ + FIELD_GAP`); the cylinder
    contains no alive tank (horizontal distance from tank > `r + TANK_CLEARANCE`; an `Inactive` practice target does not count — Practice Mode Rule 10). At setup, tanks are not placed yet — spawns instead avoid field footprints (Match Setup Rule 8); a practice match places its tanks first, so this tank check applies there (Practice Mode Rule 6).
    A tank that later drives into a field is allowed (Tank Movement).

**Per-tick rules (called by Ballistics Rule 6)**

Order each tick (Ballistics Rule 6): integrate → collision on the tick's segment → Rule 14 amplify test at the contact point if the projectile resolved this tick, otherwise at the new position → Rule 12 rotation on the new position if still flying (the rotated velocity is used from the next tick). A `Piercing` shell counts as still flying: both hooks apply unchanged underground (Ballistics Rule 6c). Ballistics emits the `enteredTornado` / `leftTornado` and `amplified` timeline events (Ballistics Rule 11).

11. **Inside test.** A point is inside a field when its horizontal distance to the centre is
    `< r` and `fieldBaseY ≤ y ≤ fieldBaseY + h`.
12. **Tornado: rotate heading.** Each tick a projectile is inside an Active tornado, its
    horizontal velocity `(vx, vz)` is rotated by `TORNADO_TURN_DEG_PER_TICK` around the
    vertical axis in the tornado's spin direction (F3). `vy` is untouched, and the horizontal
    speed is kept. A projectile's total rotation from all tornadoes is capped at
    `TORNADO_MAX_TURN_DEG`; once at the cap, tornadoes no longer affect it. There is no
    capture state: the shell always keeps flying under gravity and wind.
13. **Spin direction.** Each tornado's spin (clockwise / counter-clockwise) is drawn with one
    `rand_range(2)` whenever it is placed (setup, appear, move) and is shown by its visual.
14. **Amplifier.** The first tick a projectile is inside an Active amplifier, it gets the
    `amplified` flag (once per projectile). Damage, Health & Elimination multiplies its
    explosion damage by `AMP_DAMAGE_MUL` (1.5). Crater size is not changed. A satellite
    laser strike inherits the flag of the beacon shot that called it.
15. **Field changes never happen mid-flight.** All field state changes happen at turn end;
    during `Resolving` fields are fixed, so the flight timeline precomputed at `Fire` is
    exact.

**RNG and information**

16. **Draw order.** Setup (between first team and spawns, Match Setup Rule 10): for each slot
    in order — position candidates (F4), spin if tornado, countdown; then initial wind
    (2 draws). Turn end: wind change roll (+2 if changed); then for each slot in order —
    countdown step, and any telegraph or apply draws. All on the match stream.
16a. **Practice matches.** Pinned wind and pinned slots skip their turn-end draws, and some `PracticeSet` settings draw at the moment they are accepted (Practice Mode Rule 14; core Rule 9).
17. **Visibility.** Wind, Active field geometry, spin and telegraphed ghosts (with the planned
    change: move / vanish / appear) are **Public**. `turnsLeft` beyond the telegraph is
    **Authority-only** — it would reveal future changes.

### States and Transitions

| Slot state | Entered by | Exits to |
|---|---|---|
| `Active` | setup, appear | `Active` (move, at a new position), `Dormant` (vanish) |
| `Dormant` | vanish | `Active` (appear) |

Telegraph is a flag on the slot for the one turn before the change.

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | field and wind state in `MatchState`; turn-end draws on the match stream |
| Ballistics | `a_field` (wind × `windMul`) in Rule 6(a); amplify test and heading rotation (tornado) in Rule 6(c) |
| Match Setup & Roster | placement draws between first team and spawns; footprints for spawn exclusion |
| Information Visibility | Public geometry/telegraph/wind, Authority-only countdown |
| Damage, Health & Elimination | applies `AMP_DAMAGE_MUL` to amplified explosions |
| Destructible Terrain | none: field cylinders use absolute heights and ignore terrain |
| Arena & Level | slot list, field zone per arena |
| CPU AI | uses Public field state in trial shots |
| Contextual HUD | wind dial, field ghost markers, "다음 턴 이동/소멸/출현" labels |
| Hit Feel & VFX | tornado swirl, amplifier glow, amplified shell colour |

## Formulas

The wind_accel formula is defined as:

`a_wind = (cos(windDirDeg) × windLevel × WIND_ACC, 0, sin(windDirDeg) × windLevel × WIND_ACC)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| windLevel | int32 | 0–10 | calculated (state) | Wind strength step |
| windDirDeg | int32 | 0–359 | calculated (state) | Wind direction |
| WIND_ACC | float32 (m/s²) | 0.6 | data file | Acceleration per level |
| a_wind | float32 ×3 | 0–6 m/s² horizontal | calculated | Added to Ballistics `a_field` |

cos/sin via `DetMath`, computed once per turn and cached in a non-hashed field.
**Output Range:** 0 to 6 m/s². At level 10 a 3 s flight drifts ≈ ½ × 6 × 3² = 27 m.
**Example:** level 4, direction 90° → (0, 0, 2.4) m/s².

The wind_change formula is defined as:

`changed = rand_bp(WIND_CHANGE_BP)`; if changed: `windLevel = rand_range(11)`, `windDirDeg = rand_range(360)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| WIND_CHANGE_BP | int32 | 4,500 | data file | Chance in basis points |

**Output Range:** 1 or 3 draws per turn end. A redraw can produce the same wind.
**Example:** draw 1,783 < 4,500 → changed; level 7, direction 212°.

The tornado_turn formula is defined as:

`θ = s × min(TURN_PER_TICK, MAX_TURN − turned)`; `vx' = vx cos θ − vz sin θ`; `vz' = vx sin θ + vz cos θ`; `turned += |θ|`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| s | int32 | ±1 | calculated (state) | Spin direction (+1 counter-clockwise from above) |
| TURN_PER_TICK | float32 (°) | 3 | data file | Rotation per tick inside (180°/s at 60 Hz) |
| MAX_TURN | float32 (°) | 120 | data file | Total rotation cap per projectile |
| turned | float32 (°) | 0–120 | calculated (projectile) | Rotation so far |
| vx, vz | float32 (m/s) | — | calculated | Horizontal velocity |

cos θ / sin θ via `DetMath`; for the common θ = ±3° they are constants computed once.
**Output Range:** horizontal speed unchanged up to float rounding (< 10⁻⁶ relative per tick); heading change 0–120°. A shell crossing a 7 m-radius tornado at 30 m/s horizontal spends ≈ 0.47 s inside → ≈ 84°.
**Example:** (vx, vz) = (30, 0), s = +1, one tick → (29.959, 1.570); speed still 30.000.

The field_placement formula is defined as:

`for attempt in 1..64: x = zone.minX + rand_unit × (zone.maxX − zone.minX); z = zone.minZ + rand_unit × (zone.maxZ − zone.minZ); accept if valid (Rule 10)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| zone | rect (m) | arena-defined | data file (Arena) | Field zone |
| FIELD_GAP | float32 (m) | 6 | data file | Extra gap between field cylinders |
| TANK_CLEARANCE | float32 (m) | 3 | registry `tank_hit_radius` | Tank sphere radius (Ballistics F4) |

Positions are quantized to 0.1 m after drawing (stored as int32 decimetres).
**Output Range:** 2–128 draws per placement. No valid spot in 64 attempts → "stay" (Rule 8).
**Example:** prototype sizes: tornado r 7 h 55, amplifier r 9 h 35 → centres ≥ 22 m apart.

The field_lifecycle formula is defined as:

`turnsLeft = LO + rand_range(HI − LO + 1)` with (LO, HI) = (`LIFE_MIN`, `LIFE_MAX`) = (4, 10) when Active, (`DORMANT_MIN`, `DORMANT_MAX`) = (2, 5) when Dormant

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| turnsLeft | int32 | 0–10 | calculated (state) | Turn ends until the next change |
| VANISH_BP | int32 | 5,000 | data file | Chance an Active slot vanishes instead of moving |

**Output Range:** an Active field lasts 4–10 turn ends (avg 7). In a 1:1 match (50 turns) that is ≈ 6 changes per slot; in 4:4 (110 turns, 8 actors) a field survives about one round.
**Example:** countdown 6 → telegraph at the 5th turn end → change at the 6th.

## Edge Cases

- **If a projectile is inside a tornado and an amplifier at once**: both apply (rotation and flag).
- **If two tornadoes overlap**: impossible — Rule 10 keeps cylinders apart.
- **If a shell spawns inside a tornado** (tank drove into one): it is rotated from its first tick; the shooter can see it in the aim guide.
- **If a slow shell circles inside a tornado**: the 120° cap ends rotation, so it leaves; no trapped shells. The tick limit still exists as a backstop.
- **If a tank is inside a ghost position when the change applies** (it moved there during the telegraph turn): the change still applies; Rule 10 is checked only when the ghost is drawn. The tank is not harmed; fields do not act on tanks.
- **If a field is telegraphed to move and a turn ends with the match finished**: no further turn-end steps run.
- **If the arena has no slots of a kind**: that kind never appears; wind still exists.
- **If the wind redraw gives the same values**: "바람 변경" is not shown (no visible change).

## Dependencies

**Upstream:**
- Deterministic Simulation Core — `MatchState`, match stream, `DetMath`, turn-end step.
- Ballistics — the per-tick hook (Rule 6) and the projectile's `turned` and `amplified` fields.

**Downstream:**
- Match Setup & Roster — placement draws and spawn exclusion footprints.
- Damage, Health & Elimination — `AMP_DAMAGE_MUL`.
- Arena & Level — slots, field zone.
- CPU AI, Contextual HUD, Hit Feel & VFX, Information Visibility.

**Changes this GDD requires elsewhere (applied 2026-11-12):**
- Ballistics: no `Captured` state; Rule 4(a) is "integrate with gravity and `a_field`, then
  apply tornado rotation"; projectile gains `turned`.
- Deterministic Simulation Core: Rule 9 "one wind roll per turn end" → "the turn-end draws
  listed by Field Effects"; the trapped-tornado acceptance test becomes a tick-limit fuzz test.
- Information Visibility: `turnsLeft` is Authority-only; ghosts are Public.
- Destructible Terrain: the Field Effects row becomes "none (absolute heights)".

## Visual/Audio Requirements

- Tornado: a swirling column with visible spin direction; amplifier: a glowing green column.
- Ghosts: a translucent outline at the next position with "다음 턴 이동/출현", or the current field flickering with "다음 턴 소멸".
- Amplified shell turns green and grows (prototype behaviour).

## UI Requirements

- Wind dial: arrow + level number (prototype), updated before each turn.
- Field labels visible in every camera view, including X/Y/Z orthographic.

## Game Feel

- The aim guide must show the tornado bend for the guide's length (Aiming), so curving a
  shot through a tornado is a planned skill, not a surprise.

## Cross-References

- `design/gdd/ballistics.md` — Rule 6, F3
- `design/gdd/deterministic-simulation-core.md` — Rule 9, F4 (rand_bp)
- `design/gdd/match-setup-roster.md` — Rules 8, 10
- `design/gdd/information-visibility.md` — Rule 3

## Acceptance Criteria

**Rules 1–4 / wind**
- **GIVEN** wind level 4 at 90°, **WHEN** a shell flies 1 s with no other field, **THEN** its z-velocity changed by 2.4 m/s ± 0.01.
- **GIVEN** seed S, **WHEN** 1,000 turn ends pass, **THEN** the wind changed on 45% ± 3% of them, and the match stream advanced by exactly 1 + 2 × (number of changes) for wind.

**Rule 12 / tornado_turn**
- **GIVEN** a shell at (30, 0, 0) m/s horizontal entering a CCW tornado, **WHEN** one tick inside passes, **THEN** its horizontal velocity is (29.959, 1.570) ± 0.001, speed 30.000 ± 0.001, and `vy` is unchanged.
- **GIVEN** 10,000 fuzzed shots through tornadoes, **WHEN** resolved, **THEN** no shot's horizontal speed after leaving exceeds its speed on entering by more than 0.01 m/s, and no shot's total rotation exceeds 120°.
- **GIVEN** the prototype "far-off-map" case (shell into a tornado near the centre at power 60), **WHEN** resolved, **THEN** it lands no farther from the shooter than the same shot with no tornado.

**Rule 14 / amplifier**
- **GIVEN** a shell that passes through an amplifier and then hits a tank, **THEN** its explosion damage is 1.5× the same shot without the amplifier, and its crater radius is the same.
- **GIVEN** a satellite beacon shot that was amplified, **THEN** the laser strike is amplified.

**Rules 6–9 / field_lifecycle**
- **GIVEN** an Active slot with `turnsLeft` 2, **WHEN** the next turn end passes, **THEN** it is telegraphed (ghost or vanish label visible to all clients); **WHEN** the next passes, **THEN** the change is applied exactly as telegraphed.
- **GIVEN** 10,000 seeds on the MVP arena, **WHEN** 110 turns pass, **THEN** no Active field or ghost ever overlaps another, and no ghost is drawn containing an alive tank.

**Rule 15**
- **GIVEN** a turn with a telegraphed move, **WHEN** the shot fired in that turn is resolved, **THEN** it uses the field's current position, never the ghost.

**Rules 16–17**
- **GIVEN** seed S, **WHEN** setup completes, **THEN** the match stream equals a reference PCG32 advanced by first team + the logged field placement draws + 2 wind draws + the spawn draws.
- **GIVEN** an enemy client, **WHEN** receiving any message, **THEN** no `turnsLeft` value is ever present, while ghosts and their planned change are.

## Open Questions

- **Lifecycle in turns vs rounds** — 4–10 turn ends makes fields change much more often per player in 4:4 than in 1:1. Option: scale by participant count. Decide in playtest.
- **Tornado numbers** — 3°/tick and 120° cap are first values from the prototype's geometry; re-tune at 60 Hz.
- **Amplifier on crater size** — currently no; could make amplified shots dig deeper.
- **Extra field kinds** (concept "+α") — e.g. a gravity well or a slow field; post-MVP.
