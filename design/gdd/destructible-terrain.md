# Destructible Terrain

> **Status**: In Review
> **Author**: user + Claude (systems-designer review)
> **Last Updated**: 2026-11-12
> **Last Verified**: 2026-11-12
> **Implements Pillar**: Pillar 4 (Readable Chaos), Pillar 5 (Comeback Window), Pillar 3 (Every Hit Lands Hard)

## Summary

The arena floor is a heightmap that explosions dig into. Each weapon carves a crater of its
own size; a tank whose ground is dug away drops to the new surface and takes fall damage.
Craters are computed deterministically from the turn's impacts, so the server only has to
send impacts, never the terrain itself.

> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Match Setup & Roster`

## Overview

Fortress's terrain is half the game: digging under an enemy to drop them, blasting the hill
they hide behind, getting stuck in your own pit. VECTOR DUEL keeps this in 3D with a
**heightmap** — one height per grid point, lowered by explosions (user decision
2026-11-12). It cannot form caves or overhangs, which keeps collision, determinism, Web
performance and network sync simple. The terrain is part of `MatchState`; it starts from the
arena's authored heights, only ever goes down, and never below bedrock. Ballistics asks it
for heights; Damage, Health & Elimination's explosions feed it impacts; Tank Movement walks on
it; CPU AI aims over it; Arena & Level authors it.

## Detailed Design

### Core Rules

1. **Heightmap.** A square grid of `GRID_SIZE × GRID_SIZE` vertices spaced `CELL_SIZE` apart,
   covering the arena box exactly (the arena box *is* the heightmap footprint). Each vertex
   stores an **integer height in centimetres** (uint16). Integers keep the terrain
   bit-identical on every platform, independent of float behaviour.
2. **Initial heights.** Loaded from the arena's height data (Arena & Level) at `Setup`.
   Bedrock is height 0 everywhere; the arena's authored surface is ≥ `MIN_SOIL_DEPTH` above
   bedrock in every place a tank can spawn.
3. **Height query.** `H(x, z)` returns the bilinear interpolation of the four surrounding
   vertices, in metres (F1). Outside the footprint (`|x| ≥ 128` or `|z| ≥ 128`), `H` reports "no terrain"; so does a point whose nearest vertex `(floor(x + 128.5), floor(z + 128.5))` has its `holeMask` bit set (Ballistics
   Rule 7). Each chunk keeps its maximum vertex height `Hmax`, updated in `Finalize`, for Ballistics' broad phase.
4. **Terrain mostly goes down.** Explosions lower vertices. The one exception is the
   terrain-shaping archetype (Character & Weapon Archetypes #12, Full Vision), which raises
   ground like Fortress's dirt weapons (user decision 2026-11-12): vertices in its mound are
   raised to at most the mound top, capped at `ARENA_MAX_HEIGHT_CM` (the 흙벽 item uses the same rule — Items GDD, 2026-11-12); a tank inside the mound
   is lifted onto the new surface (no damage). Mounds are applied in the same crater step,
   in impact order. No vertex ever goes below 0 (bedrock).
4a. **Ring-out.** `OffStage(p)` holds when the point's horizontal position is outside the
   heightmap footprint (`|x| ≥ 128` or `|z| ≥ 128`) or over a hole (`holeMask` bit of the nearest
   vertex `(floor(x + 128.5), floor(z + 128.5))`, Arena & Level Rule 4) — the same "no terrain" test
   as Rule 3. A tank whose centre becomes `OffStage` (pushed by a shockwave, or driven off the edge —
   Tank Movement Rule 5(c), where the move ends at once) **falls off the stage and is eliminated**,
   whatever its HP (user decision 2026-11-12); the HP loss and elimination happen only in Damage,
   Health & Elimination step 8(d) (kind `RingOut`).
5. **Crater per impact.** Each impact with `explodes = true` (kind `Terrain` or `Tank`, Ballistics Rule 10 — an explosion) and each satellite beam strike (Character & Weapon Archetypes F3, at its ground point) with weapon
   crater radius `R > 0` lowers every vertex within horizontal distance `R` of the impact
   point to at most the bottom of a sphere of radius `R` centred at the impact point (F2).
   `R` is per weapon (Character & Weapon Archetypes; `R = 0` means the weapon does not dig).
   Out-of-bounds and tick-limit resolutions make no crater.
6. **When craters apply.** Terrain is fixed during a flight (Ballistics Rule 14). In
   `Finalize`, after explosion damage is applied, all craters of the turn are applied in
   impact order (tick, then projectile index).
7. **Settling and fall damage.** In Damage, Health & Elimination step 8(e), each tank with HP > 0 that is not an `Inactive` practice target (ascending index)
   is checked: if its position is above `H(x, z)` at its (x, z), it drops vertically to the
   surface; x and z do not change. If the drop exceeds `SAFE_FALL_M`, it takes fall damage
   (F3), scaled by the match's damage scale (Match Setup).
8. **Fall damage credit.** Fall damage counts as damage from the participant whose shot dug
   the crater, for gauge and hit-discount, under the same team rules as explosion damage
   (enemy credit, ally/self = friendly). It is **not** reduced by defense judgement (the
   judgement is about the incoming shot, not the ground giving way). If several attackers'
   craters overlap under one tank in one turn (only possible with pending hits from one
   `Fire`, so one attacker), the shooter of that `Fire` is credited.
9. **Elimination order.** Fall damage is part of the damage step, in Damage, Health & Elimination
   Rule 8's order: explosion damage → craters and mounds → shockwave pushes → ring-out → settling and
   fall damage → eliminations (all inside the core's "damage and elimination" step, core Rule 8). A
   tank killed by an explosion is not settled.
10. **State and sync.** The heightmap is in `MatchState` and in its canonical bytes (hashed).
    The network never sends terrain per turn: clients apply the same craters from the same
    impact records. A full terrain snapshot is sent only on join or resync, compressed.
11. **Presentation.** The explosion plays at its impact, but the visible craters of one `Fire`
    appear together, with the tanks settling into them, once both the `Fire`'s `lastEventTick`
    (a satellite beam included) has played and the `Finalize` result is known — so the ground on
    screen matches the ground the shells flew over and no tank floats over a crater (Ballistics
    Rule 14, 2026-11-17). Meshes are rebuilt
    per chunk of `CHUNK_CELLS × CHUNK_CELLS` cells, only for chunks a crater touched.
12. **Information.** Terrain is Public (everyone sees the same ground).

### States and Transitions

The terrain has no states of its own; it changes only in `Finalize` (Rules 6–7) and resets at
the next match `Setup`.

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | heightmap in `MatchState`, hashed; applied in `Finalize` damage step |
| Match Setup & Roster | arena selection → initial heights; damage scale for fall damage |
| Ballistics | `H(x, z)` height query; terrain impact records |
| Damage, Health & Elimination | explosion first; fall damage enters the same damage step; credit rules |
| Character & Weapon Archetypes | crater radius `R` per weapon |
| Tank Movement | movement over the surface, slope limits (owned there) |
| Field Effects | none — field cylinders use absolute heights and ignore terrain |
| Arena & Level | authored heights, soil depth, arena box |
| CPU AI | must account for terrain in trial shots and for falls |
| Hit Feel & VFX | crater visuals, debris, tank drop feedback |
| Network Turn Sync | snapshot on join/resync only |

## Formulas

The height_query formula is defined as:

`H(x, z) = lerp(lerp(h00, h10, fx), lerp(h01, h11, fx), fz) / 100`, with `gx = (x − x0) / CELL_SIZE`, `i = floor(gx)`, `fx = gx − i` (same for z)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| x, z | float32 (m) | inside footprint | calculated | Query point |
| x0, z0 | float32 (m) | −128 (global constant) | Arena Rule 1 | Footprint minimum corner (same for every arena; the validator rejects others) |
| CELL_SIZE | float32 (m) | 1.0 | data file | Grid spacing |
| h00..h11 | uint16 (cm) | 0–65,535 | calculated (state) | Four surrounding vertex heights |
| fx, fz | float32 | [0, 1) | calculated | Fractions inside the cell |
| H | float32 (m) | 0–655.35 | calculated | Surface height |

**Output Range:** 0 (bedrock) to the highest authored vertex. Exactly the vertex height on a vertex.
**Example:** heights 100, 200, 100, 200 cm, fx = 0.5, fz = 0.25 → 1.5 m.

The crater formula is defined as:

`for each vertex v with d = horizontal distance(v, impact) < R: floor_cm = round((impact.y − sqrt(R² − d²)) × 100); h_v ← clamp(min(h_v, floor_cm), 0, h_v)`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| impact | float32 ×3 (m) | — | calculated (Ballistics) | Impact point |
| R | float32 (m) | 0–12 | data file (weapon) | Crater radius; 0 = no crater |
| d | float32 (m) | 0–R | calculated | Horizontal distance to vertex |
| floor_cm | int32 (cm) | may be < 0 | calculated | Sphere bottom under the vertex (DetMath sqrt) |
| h_v | uint16 (cm) | 0–65,535 | calculated (state) | Vertex height, never raised, never < 0 |

**Output Range:** no vertex ends below `impact.y − R` or below 0; touched vertices ≤ π(R/CELL_SIZE)² ≈ 452 for R = 12 m at 1 m cells.
**Example:** flat ground at 20 m, impact at y = 20, R = 7 → centre vertex 13.00 m; vertex at d = 3.5 → 20 − √(49 − 12.25) = 13.94 m; vertex at d = 7 unchanged. With ground at only 5 m, the centre would be 5 − 7 = −2 → clamped to 0 (bedrock, flat-bottomed pit).

The fall_damage formula is defined as:

`dropMm = roundHalfUp(drop × 1000)` (once, `DetMath`); `fallDamage = (2 × max(0, dropMm − SAFE_FALL_MM) × FALL_DMG_PER_M × NUM + 1000 × N) / (2 × 1000 × N)` (integer, half-up; `damageScale = NUM / N`) — revised 2026-11-18 (Damage review): no float after `dropMm`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| drop | float32 (m) → dropMm int32 | 0–(soil depth) | calculated | Old tank height − new surface height, quantised to mm |
| SAFE_FALL_MM | int32 (mm) | 2,000 | registry `safe_fall_m` | Drop with no damage |
| FALL_DMG_PER_M | int32 | 5 | registry `fall_dmg_per_m` | Base damage per metre beyond the safe drop (before damage scale) |
| damageScale | rational | 2.5–10 | calculated (Match Setup) | Same scale as weapon damage |
| fallDamage | int32 | 0– | calculated | HP lost |

**Output Range:** 1:1 (×10): 50 HP per metre beyond 2 m — a 10 m drop costs 400 of 2,500 HP (16%), comparable to 2 hits of a Titan main shell (B 20 → 200). 4:4 (×2.5): 12.5/m → same 16% of 625.
**Example:** 1:1, drop 7.4 m → (7.4 − 2) × 5 × 10 = 270.

The terrain_memory formula is defined as:

`bytes = GRID_SIZE² × 2`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| GRID_SIZE | int32 | 257 (global constant) | Arena Rule 1 | Vertices per side (256 cells at 1 m → 256 m arena) |

**Output Range:** 257² × 2 = 132,098 bytes (≈ 129 KB) per state copy. Canonical hashing over it costs ≈ 0.3 ms (FNV, core F6). The CPU trial mode must **not** copy the terrain per trial (terrain is read-only during a flight).
**Example:** 129 KB; compressed snapshot for resync typically far smaller on mostly smooth terrain (to be measured).

## Edge Cases

- **If a crater reaches bedrock**: vertices stop at 0; the pit has a flat bottom. A tank there cannot fall further.
- **If a tank sits in a pit whose walls are above its barrel tip**: shots into the wall explode at the barrel (Ballistics Rule 5). Getting out is a Tank Movement question (slope limits).
- **If a crater is centred near the footprint edge**: vertices outside the grid are simply not touched.
- **If two craters overlap**: applied in impact order; `min` makes the result order-independent anyway, which the order rule makes explicit.
- **If a tank is killed by explosion damage on the same turn its ground is dug**: it is eliminated and not settled (Rule 9).
- **If a tank's own shot digs under itself**: it falls and takes fall damage credited to itself (friendly), giving no gauge.
- **If an impact is on a tank** (`Tank` kind): the crater is centred at the impact point on the sphere surface, so it digs under that tank.
- **If the fall damage would reduce HP below 0**: HP clamps at 0 and the tank is eliminated in the same step.
- **If arena data has soil thinner than `MIN_SOIL_DEPTH` at a spawn zone**: arena validation rejects it.

## Dependencies

**Upstream:**
- Deterministic Simulation Core — state, hashing, `Finalize` step, `DetMath` sqrt.
- Match Setup & Roster — arena selection, damage scale.

**Downstream:**
- Ballistics — height query and impacts.
- Damage, Health & Elimination — must place craters/settling inside its damage step (Rule 9) and apply fall damage credit (Rule 8).
- Character & Weapon Archetypes — crater radius per weapon.
- Tank Movement — surface, slopes, pits.
- Field Effects, Arena & Level, CPU AI, Hit Feel & VFX, Network Turn Sync.

**Change this GDD requires elsewhere:** the core's canonical bytes gain the heightmap (≈ 129 KB, core F6 size check), and core Rule 10's "≈ 0.5 KB state" becomes "≈ 130 KB; terrain is not re-sent per turn" — to be updated in the core GDD.

## Visual/Audio Requirements

- Crater visuals at impact time: soil spray, darkened scorch decal, chunk mesh rebuild within the same frame on Web.
- Tank drop: short fall with dust and a heavy landing thud; fall damage number shown like any hit.

## Game Feel

- Digging must feel like a strategy, not an accident: the crater should be visible before the next shot, and pit depth readable from the axis camera views (X/Z).

## UI Requirements

- Fall damage shown as a separate number ("낙하 −270").

## Cross-References

- `design/gdd/ballistics.md` — Rules 6, 10; terrain_bisect
- `design/gdd/deterministic-simulation-core.md` — Rules 8, 10; F6
- `design/gdd/match-setup-roster.md` — damage_scale

## Acceptance Criteria

**Rules 1–3 / height_query**
- **GIVEN** vertex heights 100, 200, 100, 200 cm around a cell, **WHEN** `H` is queried at fx = 0.5, fz = 0.25, **THEN** it returns 1.5 m; on a vertex it returns that vertex's height exactly.
- **GIVEN** the same arena and crater sequence on Editor, Web and server, **WHEN** craters are applied, **THEN** every vertex height is byte-identical across all three.

**Rules 4–6 / crater**
- **GIVEN** flat ground at 20 m and an impact at (0, 20, 0) with R = 7, **WHEN** finalized, **THEN** the centre vertex is 13.00 m, the vertex at d = 3.5 is 13.94 m (± 1 cm), vertices at d ≥ 7 are unchanged, and no vertex rose.
- **GIVEN** flat ground at 5 m and the same impact at y = 5, **WHEN** finalized, **THEN** the centre vertex is exactly 0 (bedrock), never negative.
- **GIVEN** a weapon with R = 0, **WHEN** it hits terrain, **THEN** no vertex changes.
- **GIVEN** a 2-projectile `Fire` hitting the same spot, **WHEN** finalized, **THEN** the result equals applying both craters in impact order, and equals applying them in reverse order.

**Rules 7–9 / fall_damage**
- **GIVEN** a 1:1 match and a tank whose ground drops 7.4 m, **WHEN** finalized, **THEN** the tank's y equals the new surface ± 1 cm, its x/z are unchanged, and it loses 270 HP.
- **GIVEN** a drop of 1.9 m, **THEN** 0 fall damage.
- **GIVEN** enemy fall damage caused by player P's crater, **WHEN** finalized, **THEN** P gains gauge for it and P's hit-discount counts it as an enemy hit; a PERFECT defense judgement by the faller does not reduce it.
- **GIVEN** an explosion that eliminates tank T and also digs under it, **WHEN** finalized, **THEN** T is eliminated by the explosion and no fall damage event exists for T.

**Rule 10 — Sync**
- **GIVEN** an online match, **WHEN** 20 turns with craters are played, **THEN** no per-turn message contains terrain heights, and every client's terrain bytes equal the server's after each turn.

**Rule 11 — Presentation**
- **GIVEN** a crater with R = 12 on the Web build on the reference laptop, **WHEN** it plays, **THEN** the affected chunks are rebuilt within one frame (≤ 4 ms) and the frame time stays ≤ 16.67 ms. For a whole `Fire` (e.g. 12 craters, Big Boom R 18), the presentation prebuilds the changed chunk meshes over several frames (≤ 4 ms each) after the `Finalize` result and only swaps them at the reveal frame (Hit Feel & VFX Rule 9).

**terrain_memory**
- **GIVEN** a 257 × 257 arena, **WHEN** canonical bytes are produced, **THEN** the terrain section is 132,098 bytes and CPU trial mode allocates no terrain copy per trial.

## Open Questions

- **Grid resolution** — 1 m cells (257²) proposed; finer looks better but multiplies memory/hash/mesh cost → spike on Web.
- **Fall damage values** — `SAFE_FALL_M` 2, `FALL_DMG_PER_M` 5 are first guesses; tune at Vertical Slice.
- **Tank sliding on slopes** — vertical drop only in MVP; sliding is a Tank Movement question.
- **Raising terrain** (dirt-adding weapons) — out of MVP.
