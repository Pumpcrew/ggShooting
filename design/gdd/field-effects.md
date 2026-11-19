# Field Effects

> **Status**: Approved (re-review 2: APPROVED with errata E1–E11, applied and verified 2026-11-18)
> **Author**: user + Claude (systems-designer review)
> **Last Updated**: 2026-11-18
> **Last Verified**: 2026-11-18
> **Implements Pillar**: Pillar 4 (Readable Chaos), Pillar 1 (Skill Decides)

## Summary

Field Effects are the forces in the arena that bend shots: **wind** over the whole arena,
**tornadoes** that curve a shell's heading, and **amplifiers** that make a shell hit 1.5×
harder. Wind can change at every turn end; tornadoes and amplifiers appear, move and vanish
after random numbers of turn ends (scaled by the number of participants), always announced
ahead. Every change comes from the match RNG, so all machines see the same field.

> **Quick reference** — Layer: `Gameplay` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Ballistics`

## Overview

The concept treats wind, tornado and amplifier as weapons, not obstacles: the skilled shot
curves through a tornado or threads an amplifier. Two prototype findings shape this GDD.
First, the prototype tornado captured shells, lifted them and threw them out at speed, which
sent them far off the map — unreadable and unfair. The user chose (2026-11-12) to make the
tornado **only rotate the shell's horizontal heading, keeping its speed**, so a tornado can
redirect a shot but never launch it farther; the rotation is proportional to the horizontal
distance travelled inside (user decision 2026-11-17), so the bend depends on the path the
player can see, not on how slowly the shell falls. Second, fields that never change make every
match feel the same after a few turns; the user chose (2026-11-12) that tornadoes and
amplifiers **appear, vanish or move after a random number of turn ends**. To keep this readable,
every change is telegraphed before it happens, and lifetimes grow with the number of
participants so each player gets about the same number of shots per placement in 1:1 and 4:4
(user decision 2026-11-17). This GDD owns field state, the per-tick field rules that Ballistics
calls, and the RNG draws for fields and wind.

## Player Fantasy

"I saw the tornado, I bent my shell through it, and it landed where nobody could have hit
straight." Wind is the constant puzzle; tornadoes and amplifiers are occasional tools that
reward reading the arena: a curving shot around a ridge, a ×1.5 shot threaded through the
green column to turn a losing exchange. Every field change is announced, so a surprise is always the
player's own misreading; wind is the one force that changes unannounced.

## Detailed Design

### Core Rules

**Wind**

1. **Wind state.** `windLevel` integer 0–`WIND_MAX` (10) and `windDirDeg` integer 0–359
   (compass on the X–Z plane, 0 = +X, counter-clockwise from above). Integer state keeps the
   canonical bytes exact.
2. **Wind force.** Every flying projectile gets a horizontal acceleration `a_wind` (F1),
   multiplied by the weapon's `windMul` (0 with the wind breaker item) and added to Ballistics'
   `a_field` every tick (Ballistics F3). Wind does not act on tanks. `a_wind` is recomputed
   whenever the wind state is written — at setup, at a turn-end change, on a practice wind pin
   (Practice Mode Rule 14), and when a state is loaded (snapshot, resync, replay start) — and is
   kept in a non-hashed field.
3. **Initial wind.** At setup, two draws: level `rand_range(WIND_MAX + 1)`, direction
   `rand_range(360)`.
4. **Wind change.** At each turn end, one draw `rand_chance(WIND_CHANGE_BP[LIFE_SCALE])` (F2: 4,500 / 2,584 / 1,807 / 1,388 bp at `LIFE_SCALE` 1–4, so the wind stays the same between two of my turns ≈ 30% of the time in every format — user decision 2026-11-18); if
   true, level and direction are redrawn as in Rule 3 (2 more draws). Wind changes are
   **not** telegraphed (Fortress feel); the new wind shows before the next actor's turn
   starts, with a "wind changed" cue showing old → new (Contextual HUD, Audio).

**Field slots**

5. **Slots and sizes.** The arena defines field slots by kind only (Arena & Level Rule 1; MVP
   arena: 1 tornado slot, 1 amplifier slot); sizes come from this table and are not overridden
   per arena:

   | Kind | Radius `r` | Height `h` |
   |---|---|---|
   | Tornado | `TORNADO_R` 7 m (registry `tornado_radius_m`) | `TORNADO_H` 55 m (`tornado_height_m`) |
   | Amplifier | `AMP_R` 9 m (`amp_radius_m`) | `AMP_H` 35 m (`amp_height_m`) |

   Each slot has a lifecycle state: `Active` (has a position) or `Dormant` (no position). A
   field is a vertical column of radius `r` whose **top** is `fieldBaseY + h` (`fieldBaseY` from
   Arena & Level); it has **no lower bound** — it reaches down through the terrain (Rule 11), so
   craters and slopes never put a point outside a field that is horizontally inside it.
5a. **Lifetime scale.** `LIFE_SCALE = scalingN / 2` (1 at 1:1, 2 at 2:2, 3 at 3:3, 4 at 4:4; 1 in
   a practice match, where `scalingN` = 2 — Match Setup Rule 14), fixed for the match.
   Countdowns are drawn on the base ranges and multiplied by `LIFE_SCALE` (F5); the telegraph
   window is `LIFE_SCALE` turn ends.
6. **Initial placement.** At setup, slots are placed in slot index order (F4). A slot whose
   placement succeeds starts `Active` (a tornado also draws its spin, Rule 13) with an Active
   countdown (F5). If F4 finds no valid position at setup, the slot starts `Dormant` with a
   Dormant countdown and no spin (Match Setup Rule 10).
7. **Countdown.** At each turn end (after the wind roll), slots are processed one at a time in
   slot order: decrement `turnsLeft` by 1, then apply (Rule 9) if it reached 0 or telegraph (Rule 8)
   if it reached `LIFE_SCALE`, then the next slot. A new countdown is at least 2 × `LIFE_SCALE`, so
   apply and telegraph never happen to one slot at the same turn end. Pinned practice slots are
   skipped (Practice Mode Rule 14).
8. **Telegraph.** When a slot's `turnsLeft` reaches `LIFE_SCALE`, its next state is decided now
   and shown to everyone:
   - `Active` slot: one draw `rand_chance(VANISH_BP)` (5,000 = 50%). True → **vanish**. False →
     **move**: a new position is drawn now (F4); a tornado then draws the ghost's spin (Rule 13).
   - `Dormant` slot → **appear**: a position is drawn now (F4); a tornado then draws the ghost's
     spin.
   If no valid position is found, the telegraph is `stays` ("stay as is" / "stay dormant"): no
   ghost, no spin draw, and the slot is labelled "그대로" (Contextual HUD). While a slot is
   telegraphed (telegraph ≠ none), `changeIn = turnsLeft` is Public — it follows from the public
   telegraph and the turn ends since — and the HUD shows "이번 턴 끝나면 …" when `changeIn` = 1
   and "N턴 끝 후 …" otherwise; a `stays` slot shows only "그대로", without a count.
9. **Apply.** When `turnsLeft` reaches 0, the telegraph is applied — move/appear: the slot takes
    the ghost's position **and the ghost's spin** (no draw); vanish: the slot becomes `Dormant`;
    stays: nothing changes — then the ghost is cleared and a new countdown is drawn for the
    slot's state after the change (F5).
10. **Valid position.** A candidate centre is valid when, on its quantised value (F4): the
    centre lies inside the arena's field zone (closed rectangle; the column may extend `r` beyond
    it); its centre distance to every other Active slot and every telegraphed ghost is
    `≥ r₁ + r₂ + FIELD_GAP`; for a move, also to the slot's own current column (so a move is always
    visible) — practice settings that place a slot (on for a Dormant slot, re-draw, `FieldPlace`) are not moves: they exclude the slot's own column
    and own ghost from the obstacles (Practice Mode Rule 14); and its horizontal distance to every alive tank is `> r + TANK_CLEARANCE` (an
    `Inactive` practice target does not count — Practice Mode Rule 10). All comparisons use
    squared distances in double. At setup, tanks are not placed yet — spawns instead avoid
    field footprints (Match Setup Rule 8); a practice match places its tanks first, so this tank
    check applies there (Practice Mode Rule 6). A tank may later drive into a field (Rule 14).

**Per-tick rules (called by Ballistics Rule 6)**

Order each tick (Ballistics Rule 6): integrate → collision on the tick's segment → Rule 14 amplify test at the contact point if the projectile resolved this tick, otherwise at the new position `p1` → Rule 12 rotation on `p1` if still flying (the rotated velocity is used from the next tick's motion). A `Piercing` shell counts as still flying: both hooks apply unchanged underground (Ballistics Rule 6c). Ballistics emits the `enteredTornado` / `leftTornado` and `amplified` timeline events (Ballistics Rule 11).

11. **Inside test.** A point is inside a field when its horizontal squared distance to the
    centre, in float32, is `< r²` and `y ≤ fieldBaseY + h`. A projectile is **armed** for a slot
    once it has been outside that slot's column — at its launch point or at any tick's `p1`; a
    field affects only projectiles armed for it (user decision 2026-11-17: a shot fired from
    inside a field is affected only after it has left and re-entered). Armed bits live on the
    in-flight projectile (one per slot, not in the canonical bytes). Ballistics emits
    `enteredTornado` / `leftTornado` only for armed slots; an unarmed projectile leaving a column
    is armed silently (Ballistics Rule 11).
12. **Tornado: rotate heading.** Each tick a projectile is inside an Active tornado it is armed
    for, its horizontal velocity `(vx, vz)` is rotated about the vertical axis in the tornado's
    spin direction by an angle proportional to the horizontal distance it moved this tick (F3):
    `TORNADO_TURN_DEG_PER_M` (3°/m), so a pass through the centre turns ≈ 39° at any speed. `vy`
    is untouched and the horizontal speed is kept. A projectile's total rotation from all
    tornadoes is capped at `TORNADO_MAX_TURN_DEG` (90°); once at the cap, tornadoes no longer
    affect it. There is no capture state: the shell always keeps flying under gravity and wind.
    A near-vertical shell moves little horizontally and is barely bent; a low shell crossing ≥ 12 m
    of the column can miss a tank standing in it by ≈ 3–4.5 m (partial cover — float32 simulation
    of the closest approach: L 10 m → 2.3 m (still a hit), L 13 m → ≈ 3.9 m, the full 14 m diameter
    → ≈ 4.5 m; a miss needs L ≳ 11.4 m).
13. **Spin direction.** A tornado's spin (`+1` counter-clockwise from above, `−1` clockwise) is
    drawn with one `rand_range(2)` (0 → +1, 1 → −1) right after a successful placement: at setup,
    and at the telegraph of a move or appear (for the ghost). Apply copies the ghost's spin. It is
    shown by the visual (Visual/Audio Requirements).
14. **Amplifier.** The first tick a projectile is inside an Active amplifier it is armed for, it
    gets the `amplified` flag (once per projectile). Damage, Health & Elimination multiplies its
    explosion damage by `AMP_DAMAGE_BP` (15,000 bp) inside its integer formula (Damage F2).
    Crater size is not changed. A satellite laser strike inherits the flag of the beacon shot
    that called it. Fields never act on tanks: a tank may stand in a field; its own shots are
    affected only after leaving and re-entering (Rule 11), and shots fired at it are affected
    normally (a symmetric risk).
15. **Field state changes.** In a normal match, field and wind state changes only at turn end;
    during `Resolving` fields are fixed, so the flight timeline precomputed at `Fire` is exact.
    In a practice match, `PracticeSet` field and wind settings change state at the moment they
    are accepted in `AwaitingCommand` (Practice Mode Rule 14), never during `Resolving`.

**RNG and information**

16. **Draw order.** All draws are on the match stream, in this order:

    | When | Draws, in order |
    |---|---|
    | Setup (between first team and spawns, Match Setup Rule 10; in a practice match after the tanks — Practice Mode Rule 6), per slot in order | F4 candidates (2 per attempt, 1–64 attempts); if placed: tornado spin (1); countdown (1, Active range) — if not placed: countdown (1, Dormant range), no spin |
    | Setup, then | initial wind (2) |
    | Turn end: wind | `rand_chance(WIND_CHANGE_BP[LIFE_SCALE])` (1); if changed, level and direction (2); practice "random every turn end": level and direction (2), no change roll; practice pinned: none |
    | Turn end, per slot in order (Rule 7): countdown step | none |
    | … if `turnsLeft` reaches `LIFE_SCALE` (telegraph), Active | `rand_chance(VANISH_BP)` (1); if move: F4 candidates (2 per attempt); if placed and tornado: ghost spin (1) |
    | … telegraph, Dormant | F4 candidates; if placed and tornado: ghost spin (1) |
    | … if `turnsLeft` reaches 0 (apply) | countdown for the new state (1); no spin draw |
    | Practice settings | as listed by Practice Mode Rule 14, at acceptance |

    Pinned practice slots and a pinned wind skip their turn-end draws (Practice Mode Rule 14;
    core Rule 9).
17. **Visibility.** Wind, Active field geometry and spin, and telegraphed ghosts with their
    planned change (move / vanish / appear / stays), ghost spin and `changeIn` (while telegraphed)
    are **Public**. `turnsLeft` of a slot that is not telegraphed is **Authority-only** — it would
    reveal future changes (Information Visibility Rule 3).

### Canonical encoding (core F6 section 3)

| Field | Values |
|---|---|
| kind u8 | 1 = tornado, 2 = amplifier |
| state u8 | 0 = Dormant, 1 = Active |
| centre x/z i32 | quantised decimetres (F4); 0 when Dormant |
| spin u8 | 0 = none (amplifier, Dormant), 1 = +1 (CCW), 2 = −1 (CW) |
| turns_left u8 | 0–40 (base range × `LIFE_SCALE`); a pinned practice slot keeps its value frozen |
| telegraph u8 | 0 = none, 1 = move, 2 = vanish, 3 = appear, 4 = stays |
| ghost x/z i32, ghost spin u8 | the ghost for move/appear; 0 for none, vanish and stays |

### States and Transitions

| Slot state | Entered by | Exits to |
|---|---|---|
| `Active` | setup, appear | `Active` (move, at the ghost position), `Dormant` (vanish) |
| `Dormant` | setup (no valid position), vanish | `Active` (appear) |

The telegraph is a value on the slot for the `LIFE_SCALE` turn ends before the change.

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | field and wind state in `MatchState` (F6 section 3, encoding above); turn-end draws on the match stream |
| Ballistics | `a_field` (wind × `windMul`) in Rule 6(a); amplify test and heading rotation (tornado) in Rule 6(c); armed bits per in-flight projectile |
| Match Setup & Roster | placement draws between first team and spawns; footprints for spawn exclusion; `scalingN` for `LIFE_SCALE` |
| Practice Mode | wind pin, slot on/off/re-draw/unpin, `FieldPlace` (Rule 14 there) |
| Tutorial | lesson B uses `FieldPlace` |
| Information Visibility | Public geometry/spin/ghost/planned change/wind, Authority-only countdown |
| Damage, Health & Elimination | applies `AMP_DAMAGE_BP` to amplified explosions (F2 there) |
| Destructible Terrain | none: field columns use absolute heights and have no lower bound |
| Arena & Level | slot kinds, field zone, `fieldBaseY` (top reference) |
| Aiming | the Assist guide shows field effects; Competitive and Off do not (Aiming Rules 10, 12) |
| CPU AI | uses Public field state in trial shots |
| Contextual HUD | wind dial and change cue, ghost markers, "이번 턴 끝나면 / N턴 끝 후 이동·소멸·출현" (`changeIn`), "그대로" labels, previous-shot trail ghost |
| Hit Feel & VFX, Audio | tornado swirl, amplifier glow, boundary rings, amplified shell colour, apply animation and cue |

## Formulas

### F1 — wind_accel

The wind_accel formula is defined as:

`a_wind = ((COS_DEG[windDirDeg] × windLevel) × WIND_ACC, 0, (SIN_DEG[windDirDeg] × windLevel) × WIND_ACC)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| windLevel | int32 | 0–10 | calculated (state) | Wind strength step |
| windDirDeg | int32 | 0–359 | calculated (state) | Wind direction |
| COS_DEG, SIN_DEG | float32 × 360 | −1–1 | `DetMath` integer-degree table | Exact at 0/90/180/270 (no 1e-16 residue) |
| WIND_ACC | float32 (m/s²) | 0.6 | registry `wind_acc_per_level` | Acceleration per level |
| a_wind | float32 ×3 | 0–6 m/s² horizontal | calculated | Added to Ballistics `a_field` (× `windMul`) |

**Output Range:** 0 to 6 m/s² (× `windMul` up to 9). At level 10 a 3 s flight drifts ≈ ½ × 6 × 3² = 27 m.
**Example:** level 4, direction 90° → (0, 0, 2.4) m/s².

### F2 — wind_change

The wind_change formula is defined as:

`changed = rand_chance(WIND_CHANGE_BP[LIFE_SCALE])`, `WIND_CHANGE_BP[LS] = round(10⁴ × (1 − 0.55^(1/LS)))` = 4,500 / 2,584 / 1,807 / 1,388; if changed: `windLevel = rand_range(WIND_MAX + 1)`, `windDirDeg = rand_range(360)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| WIND_CHANGE_BP[LS] | int32 | 4,500 / 2,584 / 1,807 / 1,388 | registry `wind_change_bp` | Chance in basis points per `LIFE_SCALE` 1–4 (a data table; the formula is how it was derived) |
| WIND_MAX | int32 | 10 | registry `wind_max` | Highest level |

**Output Range:** 1 or 3 draws per turn end. A redraw can produce the same wind. P(no change over `LIFE_SCALE` turn ends) ≈ 0.55 in every format.
**Example:** draw 1,783 < 4,500 → changed; level 7, direction 212°.

### F3 — tornado_turn

The tornado_turn formula is defined as:

`d_h = DetMath.Sqrt(vx² + vz²) × DT_F` (the post-integration horizontal speed × DT); `θ = s × min(TURN_PER_M × d_h, MAX_TURN − turned)`; `vx' = vx cos θ − vz sin θ`; `vz' = vx sin θ + vz cos θ`; `turned += |θ|` (θ in degrees, `DetMath.Sin/Cos` on radians)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| s | int32 | ±1 | calculated (state) | Spin direction (+1 counter-clockwise from above) |
| d_h | float32 (m) | 0–3 | calculated | Horizontal distance moved this tick |
| TURN_PER_M | float32 (°/m) | 3 | registry `tornado_turn_deg_per_m` | Rotation per horizontal metre inside |
| MAX_TURN | float32 (°) | 90 | registry `tornado_max_turn_deg` | Total rotation cap per projectile |
| turned | float32 (°) | 0–90 | calculated (projectile) | Rotation so far |
| vx, vz | float32 (m/s) | — | calculated | Horizontal velocity |

**Output Range:** horizontal speed unchanged up to float rounding (< 10⁻⁶ relative per tick); heading change 0–90°, set by the path length inside, not by speed. Float32 simulation through a 7 m-radius CCW tornado moving +X at 15–30 m/s (faster shells shift by one tick's quantum, e.g. 40 m/s: 6 m → 16.0°, −3 m → up to 44.0°): centre pass ≈ 39–40.5° (tick phase; 30 m/s from x = −30: 39.0°, 15 m/s: 39.75°), 3 m off-centre 31.5–33° (+z, bent outward) / 42–43.5° (−z, bent inward), 6 m off-centre 16.5° / 30–31.5°.
**Example:** (vx, vz) = (30, 0), s = +1, one tick → d_h = 0.5 m, θ = 1.5° → (29.990, 0.785); speed still 30.000.

### F4 — field_placement

The field_placement formula is defined as:

`for attempt in 1..64: x = zone.minX + rand_unit × (zone.maxX − zone.minX); z = zone.minZ + rand_unit × (zone.maxZ − zone.minZ)` (double); `qx = roundHalfToEven(x × 10)`, `qz = roundHalfToEven(z × 10)` (int32 decimetres, as core F5); accept if Rule 10 holds for `(qx / 10.0, qz / 10.0)`. The simulation uses `(float)qx / 10f`.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| zone | rect (m) | arena-defined | data file (Arena) | Field zone (closed) |
| FIELD_GAP | float32 (m) | 6 | registry `field_gap_m` | Extra gap between field columns |
| TANK_CLEARANCE | float32 (m) | 3 | registry `tank_hit_radius` | Tank sphere radius (Ballistics F4) |

**Output Range:** 2–128 draws per placement. No valid spot in 64 attempts → setup `Dormant`, telegraph `stays` (4), or a rejected practice setting. On the MVP arena (zone 90 × 120 m) the worst case is an amplifier move (8 tanks at 12 m, the tornado column and ghost at 22 m, its own column at 24 m): ≈ 21.6% (21.58%) of candidates valid, 64 failures ≈ 1.8 × 10⁻⁷ (a tornado move: ≈ 36.9%). Arena & Level Rule 9 requires this bound ≥ 19.4% for every arena.
**Example:** tornado r 7 and amplifier r 9 → centres ≥ 22 m apart; a tornado move ≥ 20 m from its own column, an amplifier move ≥ 24 m.

### F5 — field_lifecycle

The field_lifecycle formula is defined as:

`turnsLeft = (LO + rand_range(HI − LO + 1)) × LIFE_SCALE` with (LO, HI) = (`LIFE_MIN`, `LIFE_MAX`) = (4, 10) when Active, (`DORMANT_MIN`, `DORMANT_MAX`) = (2, 5) when Dormant; `LIFE_SCALE = scalingN / 2`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| turnsLeft | int32 | 0–40 | calculated (state) | Turn ends until the next change |
| LIFE_SCALE | int32 | 1–4 | calculated (`scalingN`) | Lifetime and telegraph scale |
| VANISH_BP | int32 | 5,000 | registry `vanish_bp` | Chance an Active slot vanishes instead of moving |

**Output Range:** an Active field lasts 4–10 turn ends at 1:1 and 16–40 at 4:4 — about 2–5 shots per player per placement in every format. In a 1:1 match (≈ 50 turns) a slot changes ≈ 8 times counting appear (≈ 5.4 moves/vanishes); at 4:4 ≈ 4 changes per slot per match.
**Example:** 2:2, base draw 6 → `turnsLeft` 12 → telegraph when it reaches 2 (after the 10th turn end) → change at the 12th.

## Tuning Knobs

| Knob | Default | Safe range | Effect |
|---|---|---|---|
| `WIND_ACC` | 0.6 | 0.4–0.8 | Wind strength per level |
| `WIND_CHANGE_BP[1]` | 4,500 | 2,500–6,000 | How often wind changes at 1:1; the other entries follow `1 − (1 − bp)^(1/LS)` |
| `TORNADO_TURN_DEG_PER_M` | 3 | 2–4.5 | Bend per metre inside (centre pass ≈ 26–58°) |
| `TORNADO_MAX_TURN_DEG` | 90 | 60–120 | Cap on total bend |
| `TORNADO_R`, `AMP_R` | 7, 9 | 5–9, and `TORNADO_R + AMP_R` ≤ 16 on the MVP zone | Target size; any change must pass the Arena capacity bound (Arena & Level Rule 9) |
| `LIFE_MIN..LIFE_MAX` | 4–10 | 3–12 | Base lifetime (× `LIFE_SCALE`) |
| `VANISH_BP` | 5,000 | 3,000–7,000 | Vanish vs move |
| `AMP_DAMAGE_BP` | 15,000 | 12,500–17,500 (multiple of 100) | Amplifier reward |

Playtest option (not default): limit a wind change to ±3 levels and ±90° (Open Questions).

## Edge Cases

- **If a projectile is inside a tornado and an amplifier at once**: both apply (rotation and flag), each only if armed for that slot.
- **If two tornadoes overlap**: impossible — Rule 10 keeps columns apart.
- **If a tank stands inside a tornado or amplifier and fires**: its shell is not affected by that field until it has left the column and re-entered (Rule 11); a high shell that leaves through the top and falls back into the same column is affected (an amplifier camper's lob is ×1.5 — consistent, shown by the boundary rings).
- **If a shell is fired at a tank standing inside a tornado**: it is bent only by the horizontal distance it travels inside; a steep shell is barely bent, a low shell crossing ≥ 12 m can miss by ≈ 3–4.5 m (Rule 12; lower CPU tiers ignore fields and may miss — intended, CPU AI).
- **If a shell crosses several tornadoes** (an arena with 2+ tornado slots): the 90° cap bounds its total bend. A single tornado cannot trap a shell: the turn radius 1/k ≈ 19.1 m is larger than the column's 14 m diameter. The tick limit still exists as a backstop.
- **If a shell lands in a crater or on a slope inside a field's footprint**: it is inside (no lower bound, Rule 5) and an amplifier still flags it.
- **If a tank is inside a ghost position when the change applies** (it moved there during the telegraph): the change still applies; Rule 10 is checked only when the ghost is drawn. Fields do not act on tanks.
- **If a field is telegraphed and the match ends at that turn end**: no further turn-end steps run.
- **If the arena has no slots of a kind**: that kind never appears; wind still exists.
- **If the wind redraw gives the same values**: the change cue is not shown.
- **If a telegraph finds no valid position**: telegraph = 4 (stays); the slot shows "그대로" for the telegraph window and keeps its state; a new countdown is drawn at 0.

## Dependencies

**Upstream:**
- Deterministic Simulation Core — `MatchState`, match stream, `DetMath`, turn-end step, F6.
- Ballistics — the per-tick hook (Rule 6), the projectile's `turned`, `amplified` and armed bits.
- Match Setup & Roster — `scalingN`.

**Downstream:**
- Match Setup & Roster — placement draws and spawn exclusion footprints.
- Damage, Health & Elimination — `AMP_DAMAGE_BP`.
- Arena & Level — slots, field zone, `fieldBaseY`, capacity validation.
- Practice Mode, Tutorial — field settings and `FieldPlace`.
- CPU AI, Contextual HUD, Hit Feel & VFX, Audio, Information Visibility, Aiming.

## Visual/Audio Requirements

- Tornado: a swirling column with visible spin direction; amplifier: a glowing green column.
- Boundary rings at the top of each column and where it meets the terrain surface, and faint
  vertical edge lines (or a translucent wall) at radius `r`, so a side entry is readable — they are
  the judgement boundary. The `enteredTornado` cue plays at the actual entry point.
- A short cue (flash on the ring, sound) on `enteredTornado` and `amplified`; an underground
  amplify is shown at the impact.
- Ghosts: a translucent outline at the next position labelled "이번 턴 끝나면 / N턴 끝 후 이동·출현" (`changeIn`, with
  the ghost's spin), the current field flickering with "… 소멸", or a "그대로"
  tag; at apply, the field slides/fades to its new state with a toast and an audio cue.
- Amplified shell turns green and grows (prototype behaviour).
- A fading ghost of the player's own previous shot's trail, in every mode (Self information,
  local only, no simulation change — user decision 2026-11-18).

## UI Requirements

- Wind dial: arrow + level number (prototype), updated before each turn, with the change cue.
- Field labels visible in every camera view, including X/Y/Z orthographic.

## Game Feel

- In the **Assist** guide the aim guide shows the tornado bend and the amplifier for the guide's
  length (Aiming Rules 10, 12). The Assist guide is 90 ticks long, so a field 40–100 m away is
  often beyond it. In every mode — Assist, Competitive and Off — fields are also read from the rules,
  the boundary rings and a fading ghost of the player's own previous shot's trail, so the Fortress
  loop — fire, see the bend, correct — works without a field-aware guide (user decisions
  2026-11-17, 2026-11-18: the trail ghost is MVP in all modes).
- Because the bend depends only on the path inside, a player who sees where the shell crosses
  the ring can predict the turn.

## Cross-References

- `design/gdd/ballistics.md` — Rules 6, 11; F3
- `design/gdd/deterministic-simulation-core.md` — Rule 9, F3 (rand_chance), F5, F6 section 3
- `design/gdd/match-setup-roster.md` — Rules 8, 10, 14
- `design/gdd/practice-mode.md` — Rules 6, 14
- `design/gdd/tutorial.md` — lesson B
- `design/gdd/damage-health-elimination.md` — F1
- `design/gdd/information-visibility.md` — Rule 3
- `design/gdd/aiming.md` — Rules 10, 12

## Acceptance Criteria

Unless stated, tests use a **flat test arena** (heightmap 0, no holes), wind 0 and a test weapon with `windMul` 1 and `gMul` 1, through the core test entry (core Test fixtures). Tests that run many turn ends use the **long-run harness**: the test loader sets `round_limit` 0 and disables the victory check (core Test fixtures), and every actor sends `SkipTurn` unless stated.

**Rules 1–4 / wind**
- **GIVEN** wind level 4 at 90° and a test weapon with `windMul` 1, **WHEN** a shell flies 60 ticks with no collision, **THEN** its z-velocity changed by 2.4 m/s ± 0.01; with `windMul` 0, 0.5 and 1.5, by 0, 1.2 and 3.6.
- **GIVEN** a 1:1 slot-less test arena, the long-run harness and seed S, **WHEN** 1,000 turn ends pass, **THEN** the match stream advanced by exactly 1,000 + 2 × k draws for wind, where k is the number of changes, and k equals the golden value for S; **GIVEN** 100,000 turn ends at 1:1, **THEN** k / 100,000 = 45% ± 1%; at 4:4 (`LIFE_SCALE` 4), 13.88% ± 1%.
- **GIVEN** a wind redraw that produces the same level and direction, **WHEN** the next turn starts, **THEN** no wind-change cue is shown.
- **GIVEN** a state loaded from a snapshot, **WHEN** the first shell is fired, **THEN** its flight and the resulting state hash equal those of the original run (a_wind recomputed on load).
- **GIVEN** a practice match that pins wind level 10 at 0° in `AwaitingCommand`, **WHEN** a shell is fired in the same turn, **THEN** it uses a_wind = (6, 0, 0).

**Rules 11–12 / tornado_turn**
- **GIVEN** a shell with horizontal velocity (30, 0) m/s whose `p1` is inside a CCW tornado for the first time on tick k, **WHEN** tick k's rotation step has run, **THEN** its horizontal velocity is (29.990, 0.785) ± 0.001, speed 30.000 ± 0.001, and `vy` is the same as before the rotation step; tick k + 1's motion uses this velocity.
- **GIVEN** a CCW 7 m tornado centred at (0, 0), horizontal shells (gMul 0, wind 0) starting at (−30.000, 10, z) moving +X (`fieldBaseY` 0), using the strict `< r²` inside test (with `≤`, 30 m/s gives 27 ticks / 40.5° — the path touches the boundary exactly at x = −7), **WHEN** resolved, **THEN** the total turn and the ticks inside are (± 0.01°): z 0 — 30 m/s 39.0° in 26 ticks, 15 m/s 39.75° in 53 ticks; z +3 (bent outward) — 31.5° / 32.25°; z −3 (bent inward) — 42.0° / 42.75°; z +6 — 16.5° / 16.5°; z −6 — 31.5° / 30.75° (30 / 15 m/s).
- **GIVEN** 10,000 shots from fixed seed `0xF1E1D` through tornadoes with wind 0 (horizontal speed U(10, 40) m/s, lateral offset U(−r, r), azimuth U(0, 360°), gMul U(0.5, 1.5)), **WHEN** resolved, **THEN** each shot's horizontal speed right after each rotation step equals its speed right before within 10⁻⁵ relative, and no total rotation exceeds 90°.
- **GIVEN** the same flat, windless shot with and without a tornado on its path, **WHEN** both are resolved, **THEN** they land on the same tick and the tornado shot's horizontal displacement is ≤ the straight shot's range (the tornado cannot launch a shell farther).
- **GIVEN** a shell with `turned` 89° (set through the test entry `Step`, which takes and exposes `turned`), **WHEN** a tick inside would rotate it 1.5°, **THEN** it rotates 1° to exactly 90.000° and θ is 0 on every later tick, while `enteredTornado`/`leftTornado` events are still emitted.
- **GIVEN** a tank standing inside a tornado that fires a shell staying inside the column, **WHEN** resolved, **THEN** the shell is not rotated and no `enteredTornado` event is emitted; **GIVEN** the shell leaves the column (no `leftTornado`) and re-enters, **THEN** it is rotated from re-entry and `enteredTornado` is emitted then.
- **GIVEN** a shell whose `p1` is inside a tornado and an amplifier on the same tick, **WHEN** resolved, **THEN** it is rotated and amplified.
- **GIVEN** a `Piercing` shell whose underground `p1` is inside a tornado and an amplifier, **WHEN** resolved, **THEN** both hooks apply.

**Rule 14 / amplifier**
- **GIVEN** 1:1, Titan Heavy Shell B 28, splash 7,500, GREAT (Damage F2 example 158 without amplifier), **WHEN** the same shell is amplified, **THEN** the damage is 236 (roundHalfUp(236.25)), on a target with HP above 236, and the crater radius is the same.
- **GIVEN** a satellite beacon shot that was amplified, **WHEN** the laser strikes, **THEN** its record has `amplified = true` and its damage uses `ampBp` 15,000.
- **GIVEN** a shell that passes through an amplifier twice, **WHEN** resolved, **THEN** `amplified` is set once and one `amplified` event is emitted.
- **GIVEN** a tank inside an amplifier that fires out of the column without re-entering, **WHEN** resolved, **THEN** the shell is not amplified; **GIVEN** a lob that leaves through the top (`y > fieldBaseY + h`) and falls back into the same column, **THEN** it is amplified.

**Rules 5, 10, 11 / boundaries**
- **GIVEN** a point at horizontal distance exactly `r` from a field's centre, **THEN** it is outside; at `r − 0.01`, inside; at `y = fieldBaseY + h`, inside; at `y = fieldBaseY + h + 0.01`, outside; at `y` = −30 m (underground) and horizontally inside, inside.
- **GIVEN** two candidate centres at exactly `r₁ + r₂ + FIELD_GAP`, **THEN** valid; **GIVEN** a tank at exactly `r + TANK_CLEARANCE`, **THEN** invalid.
- **GIVEN** the quantise function (unit test), **WHEN** given 12.34, 12.25 and −12.25 m, **THEN** `qx` = 123, 122 and −122 (half to even), and Rule 10 is checked at 12.3, 12.2 and −12.2 m.
- **GIVEN** a practice match (tanks placed first), **WHEN** a field placement draws a candidate within `r + TANK_CLEARANCE` of a tank, **THEN** the candidate is rejected.

**Rules 5a–9, 16 / lifecycle and draws**
- **GIVEN** seeds stored in a fixture file that force each outcome on a 1:1 test arena (with the attempt count a of each placement), **WHEN** the telegraph turn end passes, **THEN** the canonical bytes show telegraph 1 (move) with ghost x/z and ghost spin, 2 (vanish) with ghost 0, or 3 (appear) with a ghost, and the debug draw log shows exactly: vanish 1 draw; move 1 + 2a (+1 spin for a tornado); appear 2a (+1 for a tornado); never a spin draw for an amplifier; spin draw 0 → byte 1 (+1), 1 → byte 2 (−1); **WHEN** `turnsLeft` reaches 0, **THEN** the slot takes exactly the ghost position and spin, and the stream advanced by exactly one countdown draw at apply.
- **GIVEN** a tiny-zone test arena where no candidate is valid for the slot under test (another Active slot covers the zone and stays in place until that slot's telegraph; the fixture file records this condition and the seed), **WHEN** setup runs, **THEN** the slot is `Dormant` with centre 0, spin 0, and the stream advanced by 128 + 1 draws for it; **WHEN** its telegraph comes, **THEN** telegraph is 4 (stays) with ghost 0 after 128 draws and no spin draw; **WHEN** it applies, **THEN** nothing changes and one Dormant countdown is drawn.
- **GIVEN** a 4:4 match, **WHEN** countdowns are drawn, **THEN** every `turnsLeft` is a multiple of 4 in 16–40 (Active) or 8–20 (Dormant), and the telegraph appears when it reaches 4.
- **GIVEN** 10,000 seeds on the MVP arena at 4:4 with the long-run harness feeding random `MoveInput`, **WHEN** 112 turns pass, **THEN** no Active field or ghost ever overlaps another, no move ghost is within `2r + FIELD_GAP` of its own column, and no ghost is drawn containing an alive tank.
- **GIVEN** seed S on the MVP arena, **WHEN** setup completes, **THEN** the match stream state equals the golden value for S (Match Setup AC style).

**Rules 7, 10, 15**
- **GIVEN** two slots where slot 0 applies a move and slot 1 telegraphs at the same turn end, **WHEN** the turn end runs, **THEN** slot 1's ghost is validated against slot 0's new position (per-slot order, Rule 7).
- **GIVEN** a telegraphed slot in a practice match, **WHEN** `FieldPlace` or re-draw is accepted for it, **THEN** its telegraph and ghost are 0, it is pinned, and the candidate ignored its own column and ghost.
- **GIVEN** a turn with a telegraphed move, **WHEN** the shot fired in that turn is resolved, **THEN** it uses the field's current position, never the ghost.

**Rule 17**
- **GIVEN** every participant p (CPU included), **WHEN** `ViewFor(p)` and its canonical view form are built, **THEN** no `turnsLeft` of an untelegraphed slot is present, while geometry, spin, ghosts, ghost spin, the planned change (including stays) and `changeIn` of telegraphed slots are; **GIVEN** a 2:2 slot telegraphed with `changeIn` 2, **THEN** the HUD shows "2턴 끝 후 …", and "이번 턴 끝나면 …" one turn end later. (Network message checks belong to Network Turn Sync.)

## Open Questions

- **Tornado numbers** — 3°/m (≈ 39° centre pass) and the 90° cap are the 2026-11-17 decision; confirm in the Vertical Slice playtest.
- **Wind change limit** — playtest option ±3 levels / ±90° per change.
- **Amplifier on crater size** — currently no; could make amplified shots dig deeper.
- **High-tier CPU amplifier seeking** — prefer amplified solutions on equal impact (CPU AI).
- **Extra field kinds** (concept "+α") — e.g. a gravity well or a slow field; post-MVP.
