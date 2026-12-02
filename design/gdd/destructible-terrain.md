# Destructible Terrain

> **Status**: Approved (2026-12-02 — first review NEEDS REVISION; reduced-scope rounds 1 FAIL ×4, 2 PASS ×4)
> **Author**: user + Claude (systems-designer, gameplay-programmer, technical-artist, qa-lead review)
> **Last Updated**: 2026-12-02
> **Last Verified**: 2026-12-02
> **Implements Pillar**: Pillar 4 (Readable Chaos), Pillar 5 (Comeback Window), Pillar 3 (Every Hit Lands Hard)

## Summary

The arena floor is a heightmap that explosions dig into. Each weapon carves a crater of its
own size; a tank whose ground is dug away drops to the new surface and takes fall damage. The
Earth Wall item raises a wall of soil. All terrain changes are **integer** functions of the
impact records and commands, so every machine running the same build gets the same ground and
the network never sends terrain per turn.

> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `Deterministic Simulation Core, Match Setup & Roster`

## Overview

Fortress's terrain is half the game: digging under an enemy to drop them, blasting the hill
they hide behind, getting stuck in your own pit. VECTOR DUEL keeps this in 3D with a
**heightmap** — one integer height per grid point (user decision 2026-11-12). It cannot form
caves or overhangs, which keeps collision, determinism, Web performance and network sync
simple. The terrain is part of `MatchState`; it starts from the arena's authored heights, is
lowered by craters, raised only by the Earth Wall item (MVP) and the terrain-shaping archetype
(Full Vision), and never goes below bedrock. Ballistics asks it for heights; Damage, Health &
Elimination feeds it impacts in its step 8; Tank Movement walks on it; CPU AI aims over it;
Arena & Level authors it.

## Player Fantasy

"I can't hit him behind that hill — so I'll remove the hill. Or the ground under him." Every
shot changes the map a little, and the player who reads the ground best wins the long game.

## Detailed Design

### Core Rules

1. **Heightmap.** A square grid of `GRID_SIZE × GRID_SIZE` vertices (257², registry
   `arena_grid_size`) spaced `CELL_SIZE` = 1 m apart, covering the arena box exactly
   (x, z ∈ [−128, 128] m — Arena & Level Rule 1). Vertex (i, j) is at
   `(i − 128, j − 128)` m. Each vertex stores an **integer height in centimetres** (uint16).
   All terrain-changing math is integer (F2, F4); only the height *query* (F1) returns float,
   and it reads the integers in a fixed operation order.
2. **Initial heights.** Loaded from the arena's height data (Arena & Level) at `Setup`.
   Bedrock is height 0 everywhere; the arena's authored surface is ≥ `MIN_SOIL_DEPTH` above
   bedrock in every place a tank can spawn (arena validation).
3. **Height query.** `H(x, z)` returns the bilinear interpolation of the four surrounding
   vertices, in metres (F1). Outside the footprint (`|x| ≥ 128` or `|z| ≥ 128`), `H` reports
   "no terrain"; so does a point whose nearest vertex `(floor(x + 128.5), floor(z + 128.5))`
   has its `holeMask` bit set (Ballistics Rule 7, Arena Rule 4). A crater that reaches bedrock
   (height 0) is **not** a hole — `H` returns 0 there.
3a. **Chunks and `Hmax`.** The grid is split into chunks of `CHUNK_CELLS` × `CHUNK_CELLS` = 32 × 32
    cells (8 × 8 = 64 chunks). Each chunk keeps `Hmax` (uint16 cm) = the maximum over **all
    (CHUNK_CELLS + 1)² vertices** of its cells (border vertices belong to both neighbours), for
    Ballistics' broad phase. `Hmax` is **derived** state: it is not in the canonical bytes and is
    recomputed for every touched chunk after any height change (Rules 4, 6, 13) and for all chunks
    after `Setup` or a snapshot load.
4. **Raising terrain.** Terrain only rises through:
   - **Earth Wall item (MVP, user decision 2026-12-02):** applied **immediately when the core
     accepts the `UseItem`** (Items Rule 4 — before the turn's `Fire`, so that `Fire` and every
     later shot fly over the new ground), using F4: a 12 m × 2 m rectangle centred 8 m in front of
     the tank along the barrel's horizontal azimuth — the azimuth is carried in the `UseItem`
     command (`azimuthTenths`, core Rule 4; the client sends the current barrel azimuth) — long side perpendicular to it, every vertex
     inside raised by 8 m from **its own height** (follows the ground — same cover height on a
     slope), capped at `ARENA_MAX_HEIGHT_CM`. **The four vertices of any cell that contains another
     tank's centre are not raised** (user decision 2026-12-02 — the wall cannot be used to lift enemies
     for fall damage). `Hmax` is updated at once. Holes stay holes.
     A shooter's own wall can block the shooter's own shot.
   - **Terrain-shaping archetype #12 (Full Vision):** mounds applied in Damage step 8(b) in the
     impact total order (Rule 6), with the same raise-and-cap rule; its mound shape is owned by
     that archetype's data.
   - After any raise, every tank with `y < H(centre)` is **lifted onto the new surface** (`y = H` at its
     centre, no damage, x/z unchanged) at once — this covers tanks on the wall's border cells too.
   - No vertex ever goes below 0 (bedrock) or above `ARENA_MAX_HEIGHT_CM` (6,000).
4a. **Ring-out.** `OffStage(p)` holds when the point's horizontal position is outside the
   heightmap footprint (`|x| ≥ 128` or `|z| ≥ 128` — so x = 127.999 is on stage and 128.0 is off)
   or over a hole (Rule 3's nearest-vertex test). A tank whose centre becomes `OffStage` (pushed
   by a shockwave, driven off the edge — Tank Movement Rule 5(c), or landing there — Items
   position swap checks `OffStage` at its new points; a teleport landing that would be `OffStage` **fails instead** — Items F4) **falls off the stage
   and is eliminated**, whatever its HP (user decision 2026-11-12); the HP loss and elimination
   happen only in Damage, Health & Elimination step 8(d) (kind `RingOut`).
5. **Crater per explosion.** Each impact record with `explodes = true` (kind `Terrain` or `Tank` —
   Ballistics Rule 10) and each satellite beam strike (Character & Weapon Archetypes F3, at its
   ground point) whose weapon has crater radius `craterR > 0` lowers every vertex strictly within
   horizontal distance `craterR` of the **crater centre** to at most the bottom of a sphere of
   radius `craterR` around that centre (F2).
   - `craterR` is the weapon's **crater** radius (Character & Weapon Archetypes Rule 3: separate
     from the explosion radius `R`; default = `R`; the satellite beam uses `beamHitRadius`), loaded
     as `craterRMm`, with the Big Boom ×1.5 already applied as `(craterRMm × 3 + 1) / 2` (integer, half-up — Items; ≤ 18 m — Archetypes validation).
     `craterR = 0` means the weapon does not dig.
   - **Crater centre:** for a `Terrain` impact and a beam strike, the impact point; for a `Tank`
     impact (direct hit), the point **on the ground under the impact** — `(x, H(x, z), z)` of the
     impact point, with `H` read on the heightmap as it is **before step 8(b)** (the ground the shells
     flew over — Ballistics Rule 14) and quantised with the centre (user decision 2026-12-02: a direct hit
     digs out the ground under the tank). If `H` reports "no terrain" there (outside or over a hole), that
     impact makes no crater.
   - `OutOfBounds` and `TickLimit` records make no crater; nor do `explodes = false` records.
6. **When craters apply.** Terrain is fixed during a flight (Ballistics Rule 14). Craters and
   archetype mounds of the `Fire` are applied in Damage step 8(b), after explosion damage (8(a)),
   in the **total order** `(tick, attacker, projectile, kind)` — Damage 8(a)'s leading key `(tick, attacker, projectile)` plus `kind`, with
   a satellite beam strike ordered as `projectile` = its marker shell, and a crater before a mound
   at the same key. Craters commute with each other (`min`), but craters and mounds do not, so the
   order is binding.
7. **Settling and fall damage.** In Damage, Health & Elimination step 8(e) (which also excludes
   `Inactive` practice targets and practice tanks that left the stage, and applies cliff falls
   first), each tank with HP > 0 in ascending index:
   - above the surface (`y > H(x, z)`): drops vertically to the surface (x, z unchanged); if the
     drop exceeds `SAFE_FALL_M` it takes fall damage (F3), scaled by the match's damage scale;
   - below the surface (`y < H` — only possible after a push or a raise): placed on the surface,
     no damage;
   - exemptions owned by Items: Anchor → fall damage 0; Shield's ×0.7 does not apply to fall
     damage; Jump Pack → cliff-fall damage 0 (Tank Movement Rule 7).
8. **Fall damage credit.** Settle-fall damage is credited to the attacker of the `Fire` being
   finalized (all craters and pushes of one finalize come from it — Damage 8(e)); Self if the
   faller is that actor. Enemy credit gives gauge and hit discount; ally/self is friendly (no
   gauge). It is **not** reduced by defense judgement (the judgement is about the incoming shot,
   not the ground giving way).
9. **Elimination order.** Damage, Health & Elimination Rule 8 owns the order: explosion damage
   (a) → craters and mounds (b) → shockwave pushes (c) → ring-out (d) → settling and fall damage
   (e) → eliminations. A tank killed in (a) is not settled. The Earth Wall raise happens earlier,
   at `UseItem` (Rule 4).
10. **State and sync.** The heightmap is in `MatchState` and in its canonical bytes (hashed —
    core F6; `Hmax` is not). Within one runtime and build (core Rule 10 determinism unit) every
    machine derives the same heights from the same impact records and commands, because F2 and F4
    take only quantised integers. The network never sends terrain per turn; a full terrain
    snapshot is sent only on join or resync, compressed.
11. **Presentation (owned with Hit Feel Rule 9).**
    - The simulation's heights change in `Finalize`; the screen keeps a **display heightmap**
      (`displayHeights`, a presentation copy, not hashed) that changes only at the **reveal** of
      one `Fire` — after its `lastEventTick` (satellite beam included) has played and the
      `Finalize` result is known (Ballistics Rule 14). Camera clearance (`TERRAIN_CLEARANCE`),
      displayed tank heights before settling, decals and the axis-view markers read
      `displayHeights`. The Earth Wall updates `displayHeights` when its `ItemUsed` result is
      presented (≤ 4 chunks — rebuilt in that frame, rising animation). Practice restore prebuilds all chunks through the same path (≤ 4 ms per frame) and then swaps them and
      `displayHeights` at once (no collapse animation; the restore is shown when the swap is ready).
      Tanks settling during a collapse follow the same interpolation curve as the ground under them.
    - At impact time only a scorch decal and dust appear. As soon as the `Finalize` result is
      known, the presentation **prebuilds** the changed chunk meshes over several frames
      (≤ 4 ms per frame; Low quality ≤ 2 ms) and only swaps them at the reveal frame, with a
      collapse animation (old height kept per vertex; duration owned by Hit Feel). If prebuilding
      is not done by the reveal time, the reveal waits, but **at most `REVEAL_WAIT_MAX_MS` (250)**;
      after that the rest is built in the reveal frame (one hitch accepted).
    - Rebuilt chunks = every chunk containing a changed vertex or a vertex adjacent to one (so
      normals match across chunk seams). Normals use neighbour heights across chunk borders.
      No physics collider is built from the mesh (the simulation uses `H`).
    - Scorch decals are baked into the terrain's vertex colour at reveal (pit depth = initial −
      current height, bedrock flag), so the live decal count stays within the quality cap.
12. **Information.** Terrain is Public (everyone sees the same ground).
13. **Practice terrain restore.** `PracticeSet` "지형 복구" (Practice Mode Rule 14) resets every
    vertex to the arena's initial heights, recomputes all `Hmax`, re-seats every tank at `H`
    (no fall damage — Practice Mode Edge Cases) and rebuilds all chunks through the same prebuild
    path.

### States and Transitions

The terrain has no states of its own. Heights change only at: `UseItem` Earth Wall (Rule 4),
Damage step 8(b) (Rule 6), practice terrain restore (Rule 13); they reset at the next match
`Setup`. `displayHeights` follows at the matching presentation moments (Rule 11).

### Interactions with Other Systems

| System | Interaction |
|---|---|
| Deterministic Simulation Core | heightmap in `MatchState`, hashed; `UseItem` result; Finalize damage step; determinism unit |
| Match Setup & Roster | arena selection → initial heights; damage scale for fall damage |
| Ballistics | `H(x, z)` query, `Hmax` broad phase; impact records (crater input) |
| Damage, Health & Elimination | step 8(b) craters/mounds, 8(d) ring-out, 8(e) settle + F3; credit rules |
| Character & Weapon Archetypes | `craterR` per weapon, satellite beam strike, terrain-shaping #12 |
| Items | Earth Wall (F4), Big Boom ×1.5 crater, teleport / position swap `OffStage`, Anchor / Shield / Jump Pack exemptions |
| Tank Movement | movement over the surface, slope limits, cliff falls (owned there) |
| Practice Mode | terrain restore (Rule 13), target return |
| Field Effects | none — field cylinders use absolute heights and ignore terrain |
| Arena & Level | authored heights, holes, soil depth, `ARENA_MAX_HEIGHT_CM`, arena box |
| CPU AI | trial shots read terrain without copying it |
| Hit Feel & VFX / Camera | reveal, prebuild, collapse, `displayHeights`, clearance |
| Network Turn Sync | snapshot on join/resync only |

## Formulas

### F1 — height_query

Fixed float32 operation order, one operation at a time, no fused multiply-add (Ballistics F
convention):

```
gx = x + 128f;  gz = z + 128f            // CELL_SIZE = 1 m
i = clamp(floor(gx), 0, 255);  j = clamp(floor(gz), 0, 255)
fx = gx − i;  fz = gz − j
a = float32(h[i][j]);   b = float32(h[i+1][j]);   c = float32(h[i][j+1]);   d = float32(h[i+1][j+1])
top = a + (b − a) × fx;   bottom = c + (d − c) × fx
H = (top + (bottom − top) × fz) / 100f
```

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| x, z | float32 (m) | (−128, 128) | caller | Query point (outside → "no terrain", Rule 3) |
| h[i][j] | uint16 (cm) | 0–6,000 | state | Vertex heights |
| fx, fz | float32 | [0, 1) | calculated | Fractions inside the cell |
| H | float32 (m) | 0–60 | calculated | Surface height |

**Output Range:** 0 (bedrock) to 60 m (`ARENA_MAX_HEIGHT_CM`). On a vertex, `H = float32(h) / 100f`.
**Example:** heights a 100, b 200, c 100, d 200 cm, fx = 0.5, fz = 0.25 → top 150, bottom 150 → 1.5 m.

### F2 — crater (integer)

```
qx, qy, qz = roundHalfUp(centre × 1000)          // once, DetMath, float32 → int32 mm (Rule 5 centre)
R = craterRMm                                    // int32 mm, Big Boom applied, ≤ 18,000
for each vertex (i, j) with |vx − qx| < R and |vz − qz| < R, where vx = (i − 128) × 1000, vz = (j − 128) × 1000:
    d2 = (vx − qx)² + (vz − qz)²                 // int64 mm²
    if d2 < R²:
        floorMm = qy − ISqrt(R² − d2)            // DetMath.ISqrt = floor of the exact square root
        floorCm = floorDiv(floorMm, 10)          // toward −∞
        h ← max(0, min(h, floorCm))
```

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| qx, qy, qz | int32 (mm) | arena box | Ballistics impact point / beam ground point, quantised once | Crater centre |
| R | int32 (mm) | 0–18,000 | `craterRMm` (Archetypes, Items Big Boom) | Crater radius; 0 = no crater |
| d2 | int64 (mm²) | 0–R² | calculated | Squared horizontal distance |
| floorCm | int32 (cm) | may be < 0 | calculated | Sphere bottom under the vertex |
| h | uint16 (cm) | 0–6,000 | state | Vertex height, never raised here, never < 0 |

**Output Range:** no vertex ends below the sphere bottom or below 0; a vertex at exactly d = R is
unchanged. Vertices passing `d2 < R²` with the centre on a vertex: 145 at 7 m, 437 at 12 m, 1,005 at 18 m (loop only over the bounding square).
**Example:** flat ground 2,000 cm, centre (0, 20,000, 0) mm, R = 7,000 → centre vertex
20,000 − 7,000 = 13,000 mm → 1,300 cm; vertex (3, 0) at d = 3 m → R² − d2 = 40,000,000, ISqrt 6,324 →
13,676 mm → 1,367 cm; vertex at d = 7 m unchanged. Ground 500 cm with the centre at y 5,000 mm →
centre −2,000 mm → clamped to 0 (bedrock, flat-bottomed pit).

### F3 — fall_damage

`dropMm = roundHalfUp(drop × 1000)` (once, `DetMath`); `fallDamage = (2 × max(0, dropMm − SAFE_FALL_MM) × FALL_DMG_PER_M × NUM + 1000 × N) / (2 × 1000 × N)` (integer, half-up; `damageScale = NUM / N` = 20 / `scalingN` — Match Setup; practice uses `scalingN` 2) — revised 2026-11-18: no float after `dropMm`.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| drop | float32 (m) → dropMm int32 | 0–60 m | calculated | Old tank height − new surface height |
| SAFE_FALL_MM | int32 (mm) | 2,000 | registry `safe_fall_m` × 1000 | Drop with no damage |
| FALL_DMG_PER_M | int32 | 5 | registry `fall_dmg_per_m` | Base damage per metre beyond the safe drop (before damage scale) |
| NUM / N | int32 | 20 / `scalingN` 2–8 | Match Setup | Damage scale |
| fallDamage | int32 | 0–~2,900 | calculated | HP lost (before Items exemptions) |

**Output Range:** 1:1 (×10): 50 HP per metre beyond 2 m — a 10 m drop costs 400 HP = 16% of a standard 2,500 (≈ 14% of a heavy 2,875). 4:4 (×2.5): 12.5/m → a 10 m drop costs 100 of 625 (16%).
**Example:** 1:1, drop 7.4 m → (2 × 5,400 × 5 × 20 + 2,000) / 4,000 = 270.

### F4 — earth_wall (integer)

```
cx, cz = tank centre (mm, quantised once);  az = UseItem.azimuthTenths (0–3599)
ux = roundHalfUp(cos(az × π / 1800) × 10000);  uz = roundHalfUp(sin(az × π / 1800) × 10000)   // DetMath, once; Ballistics Rule 1: azimuth 0 = +x, 900 = +z
wx = cx + EW_DIST_MM × ux / 10000;  wz = cz + EW_DIST_MM × uz / 10000   // floorDiv
for each vertex v (vx, vz mm) with |vx − wx| ≤ 7,000 and |vz − wz| ≤ 7,000:   // bounding square; all products below in int64
    along  = floorDiv((vx − wx) × ux + (vz − wz) × uz, 10000)
    across = floorDiv((vx − wx) × uz − (vz − wz) × ux, 10000)
    if |along| ≤ EW_HALF_THICK_MM and |across| ≤ EW_HALF_LEN_MM and not hole(v) and v is not a corner of the cell (floor(x + 128), floor(z + 128)) containing another tank's centre:
        h ← min(h + EW_RAISE_CM, ARENA_MAX_HEIGHT_CM)
```

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| EW_DIST_MM | int32 | 8,000 | registry `earth_wall_distance_m` | Wall centre distance in front of the tank |
| EW_HALF_LEN_MM | int32 | 6,000 | registry `earth_wall_length_m` / 2 | Half of the 12 m long side |
| EW_HALF_THICK_MM | int32 | 1,000 | registry `earth_wall_thickness_m` / 2 | Half of the 2 m thickness |
| EW_RAISE_CM | int32 | 800 | registry `earth_wall_raise_m` | Raise per vertex (follows the ground) |
| ARENA_MAX_HEIGHT_CM | int32 | 6,000 | registry `arena_max_height_m` | Cap |

**Output Range:** 39 vertices for an axis-aligned wall, 22–39 over all azimuths (45° → 26); each +800 cm up to 6,000.
**Example:** tank at (0, 0), azimuth 900 (+z), flat ground 1,000 cm → vertices x ∈ [−6, 6], z ∈ [7, 9] become 1,800 cm; azimuth 0 (+x) → x ∈ [7, 9], z ∈ [−6, 6].

### F5 — terrain_memory

`bytes = GRID_SIZE² × 2` = 132,098 bytes (≈ 129 KB) per state copy; canonical hashing ≈ 0.3 ms (FNV, core F6). The CPU trial mode must **not** copy the terrain per trial (terrain is read-only during a flight). `displayHeights` is one more presentation copy (129 KB).

## Edge Cases

- **A crater reaches bedrock**: vertices stop at 0; the pit has a flat bottom and is **not** a hole (`H` = 0, not `OffStage`).
- **A tank sits in a pit whose walls are above its barrel tip**: shots into the wall explode at the barrel (Ballistics Rule 5). Getting out is a Tank Movement question (slope limits; Jump Pack).
- **A crater or wall is near the footprint edge**: vertices outside the grid are not touched.
- **Two craters overlap**: applied in the total order; the result is the same either way (`min`).
- **A crater and an archetype mound in the same finalize**: order binding (Rule 6).
- **Earth Wall on a hole**: hole vertices are not raised (still `OffStage`).
- **Earth Wall built where another tank stands**: the four corners of that tank's cell stay as they are, so the tank is not lifted (a notch in the wall — Rule 4).
- **Own wall blocks own shot**: allowed (the player chose the azimuth).
- **A tank is killed by explosion damage on the same turn its ground is dug**: eliminated, not settled (Rule 9).
- **A tank's own shot digs under itself**: it falls and takes fall damage credited to itself (Self, no gauge).
- **Direct hit on a tank standing on a ledge**: the crater centre is the ground under the impact point (Rule 5), so it digs where the tank stands.
- **Fall damage reduces HP below 0**: HP clamps at 0; eliminated in the same step.
- **Arena data with soil thinner than `MIN_SOIL_DEPTH` at a spawn zone**: arena validation rejects it.

## Dependencies

**Upstream:** Deterministic Simulation Core (state, hashing, step order, DetMath `ISqrt`, `roundHalfUp`); Match Setup & Roster (arena, damage scale); Arena & Level (heights, holes, caps).

**Downstream:** Ballistics, Damage, Health & Elimination, Character & Weapon Archetypes, Items, Tank Movement, Practice Mode, CPU AI, Hit Feel & VFX, Camera, Network Turn Sync.

**Change this GDD requires elsewhere (2026-12-02):**
- Items 흙벽 row — 2 m thickness, F4 reference, applied at `UseItem`; Items backlog "Earth Wall barrel azimuth" closed by F4.
- Hit Feel Rule 9 — reveal wait capped at `REVEAL_WAIT_MAX_MS` 250, Low quality 2 ms/frame, `displayHeights`.
- Camera — `TERRAIN_CLEARANCE` reads `displayHeights`.
- Core Open Questions — "float crater math" item resolved by F2 (integer).
- Registry — `chunk_cells`, `reveal_wait_max_ms`, `earth_wall_*`; `terrain_grid_size` deprecated in favour of `arena_grid_size`.

## Tuning Knobs

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `SAFE_FALL_M` | 2 m | 1–4 | feel | Free drop height |
| `FALL_DMG_PER_M` | 5 | 2–10 | feel | Fall punishment |
| Earth Wall distance / length / thickness / raise | 8 / 12 / 2 / 8 m | 5–12 / 8–16 / 1–4 / 4–12 | feel | Cover size |
| `CHUNK_CELLS` | 32 | 16, 32, 64 | gate | Draw calls (64 chunks) vs rebuild size |
| `REVEAL_WAIT_MAX_MS` | 250 | 100–500 | feel | Worst-case reveal delay |
| Prebuild budget per frame | 4 ms (Low 2 ms) | 1–6 | gate | Frame-time safety |
| `MIN_SOIL_DEPTH` | Arena registry | — | gate | Spawn safety |

## Visual/Audio Requirements

- At impact: scorch decal and soil spray/dust only; crater mesh appears at the reveal with a collapse animation (Rule 11, Hit Feel Rule 9).
- Tank drop: short fall with dust and a heavy landing thud; fall damage number shown after settlement like any hit.
- Earth Wall: soil rises over a short animation when its `ItemUsed` result is presented.
- Pit depth encoded in vertex colour (darker with depth, distinct bedrock tint — colours by Art Bible).

## Game Feel

- Digging must feel like a strategy, not an accident: the crater is visible before the next shot.
- Pit depth is readable in the tank view and free view (user decision 2026-12-02); in the X/Z axis views only tank outlines (Camera Rule 3a) and impact markers are guaranteed — a terrain section line is deferred to Alpha with Camera.

## UI Requirements

- Fall damage shown as its own number ("낙하 −270") after settlement (Damage Rule 14).

## Cross-References

- `design/gdd/deterministic-simulation-core.md` — Rules 4, 8, 10, F6
- `design/gdd/ballistics.md` — Rules 1, 5, 7, 10, 14; F (operation order)
- `design/gdd/damage-health-elimination.md` — Rules 8 (a)–(e), 13, 14
- `design/gdd/character-weapon-archetypes.md` — Rule 3 (`R`, `craterR`), F3 beam, validation
- `design/gdd/items.md` — 흙벽, 빅 붐, 텔레포트, 위치 교환, 앵커, 실드, 점프 팩
- `design/gdd/arena-level.md` — Rules 1, 4; `design/gdd/practice-mode.md` — Rule 14, Edge Cases
- `design/gdd/hit-feel-vfx.md` — Rule 9; `design/gdd/camera.md` — Rule 3a, `TERRAIN_CLEARANCE`
- `design/gdd/tank-movement.md` — Rules 5, 7; `design/gdd/match-setup-roster.md` — damage scale

## Acceptance Criteria

**Rules 1–3a / F1**
- **GIVEN** vertex heights 100, 200, 100, 200 cm around a cell, **WHEN** `H` is queried at fx = 0.5, fz = 0.25, **THEN** it returns 1.5 m; on a vertex of height 1,234 cm it returns exactly `float32(1234) / 100f`.
- **GIVEN** the same arena, impact records and commands, **WHEN** replayed twice on the same build (Editor; Web in two browsers), **THEN** every vertex height is byte-identical.
- **GIVEN** x = 127.999 / 128.0 (z = 0), **THEN** on stage / `OffStage`; **GIVEN** a point whose nearest vertex has the `holeMask` bit, **THEN** "no terrain"; **GIVEN** a bedrock (0 cm) crater floor, **THEN** `H` = 0 and not `OffStage`.
- **GIVEN** a crater that lowers a chunk's highest vertex, **THEN** that chunk's `Hmax` equals the new maximum of its (33 × 33) vertices; `Hmax` is absent from the canonical bytes.

**Rules 4–6 / F2, F4**
- **GIVEN** flat ground 2,000 cm and a `Terrain` impact at (0, 20.0, 0) with `craterR` 7 m, **WHEN** finalized, **THEN** the centre vertex is 1,300 cm, the vertex (3, 0) is 1,367 cm, vertices at d ≥ 7 m are unchanged, and no vertex rose.
- **GIVEN** ground 500 cm and the same impact at y = 5.0, **THEN** the centre vertex is exactly 0.
- **GIVEN** a weapon with `craterR` 0, **THEN** no vertex changes; **GIVEN** the Piercer (R 5, `craterR` 2), **THEN** the crater radius is 2 m.
- **GIVEN** Big Boom on a 12 m `craterR` weapon, **THEN** the crater radius is 18 m and, on flat ground with the centre on a vertex at ground height, exactly 1,005 vertices change.
- **GIVEN** a direct `Tank` hit 3 m above flat ground 1,000 cm with `craterR` 7, **THEN** the crater centre is (x, 10.0, z) and the vertex under the tank is 300 cm.
- **GIVEN** a direct `Tank` hit whose impact point is over a hole, **THEN** no crater.
- **GIVEN** a satellite beam strike with `beamHitRadius` 3.0 m, **THEN** a 3 m crater at its ground point.
- **GIVEN** a 2-projectile `Fire` hitting the same spot, **THEN** the result equals applying both craters in either order.
- **GIVEN** a crater at the footprint edge, **THEN** only in-grid vertices change and no error.
- **GIVEN** a tank at (0, 0), `UseItem` azimuth 900, flat 1,000 cm, **WHEN** Earth Wall is used, **THEN** at once vertices x ∈ [−6, 6], z ∈ [7, 9] are 1,800 cm, `Hmax` is updated, and the same turn's `Fire` aimed through the wall hits it.
- **GIVEN** Earth Wall on a 30° slope, **THEN** each wall vertex is its old height + 800 cm (capped at 6,000); **GIVEN** a wall vertex at 5,500 cm, **THEN** 6,000.
- **GIVEN** azimuth 450, **THEN** exactly 26 vertices rise; **GIVEN** azimuth 0, **THEN** x ∈ [7, 9], z ∈ [−6, 6].
- **GIVEN** an enemy tank whose centre is inside the wall rectangle, **THEN** the four corners of its cell are not raised, its height is unchanged and no damage event exists; **GIVEN** a tank on a border cell left below the new surface (`y < H`), **THEN** it is lifted with no damage.
- **GIVEN** replaying the same command log, **THEN** the wall is rebuilt at the same vertices (azimuth from `UseItem`).
- **GIVEN** a hole vertex inside the wall rectangle, **THEN** it is not raised.

**Rules 7–9 / F3**
- **GIVEN** a 1:1 match and a standard tank whose ground drops 7.4 m, **WHEN** finalized, **THEN** the tank's y equals the new surface, x/z unchanged, and it loses 270 HP.
- **GIVEN** drops of 1.9 / 2.000 / 2.001 / 2.1 m (1:1), **THEN** 0 / 0 / 0 / 5 HP; **GIVEN** 4:4 and a 10 m drop, **THEN** 100 HP.
- **GIVEN** enemy fall damage caused by player P's crater, **THEN** P gains gauge and P's hit discount counts it as an enemy hit; a PERFECT defense judgement by the faller does not reduce it.
- **GIVEN** P's own crater drops P, **THEN** credit Self, gauge 0.
- **GIVEN** an explosion that eliminates tank T and digs under it, **THEN** no fall damage event for T.
- **GIVEN** a tank with Anchor whose ground drops 10 m, **THEN** it settles with 0 fall damage; **GIVEN** a Shield, **THEN** fall damage is not multiplied by 0.7.
- **GIVEN** a practice `Inactive` target over a crater, **THEN** it is not settled.

**Rule 10 — Sync**
- **GIVEN** an online match (Alpha), **WHEN** 20 turns with craters and walls are played, **THEN** no per-turn message contains terrain heights, and every client's terrain bytes equal the server's (same build) after each turn.

**Rules 11, 13 — Presentation and practice**
- **GIVEN** a `Fire` whose craters land at ticks 60 and 120 with `lastEventTick` 180, **THEN** the ground on screen is unchanged until the reveal after tick 180 is played; camera clearance uses the old ground until then.
- **GIVEN** the reference laptop (Web), **WHEN** a single R 12 crater is revealed, **THEN** no frame exceeds 16.67 ms and prebuild frames spend ≤ 4 ms on terrain.
- **GIVEN** the worst case — 24 shells × `craterR` 18 m (dual shot + Big Boom) — **THEN** the reveal waits at most 250 ms after its scheduled time and the reveal frame stays ≤ 33 ms on the reference laptop; mobile Web numbers are set by the performance ADR (placeholder).
- **GIVEN** a crater on a chunk border, **THEN** both chunks are rebuilt and normals match along the seam.
- **GIVEN** practice terrain restore after craters and a wall, **THEN** all vertices equal the arena's initial heights, all `Hmax` are recomputed, and tanks are re-seated at `H` with no fall damage.

**F5**
- **GIVEN** a 257 × 257 arena, **WHEN** canonical bytes are produced, **THEN** the terrain section is 132,098 bytes and CPU trial mode allocates no terrain copy per trial.

## Open Questions

- **Grid resolution** — 1 m cells (257²); finer looks better but multiplies memory/hash/mesh cost → Web spike.
- **Fall damage values** — `SAFE_FALL_M` 2, `FALL_DMG_PER_M` 5 → tune at Vertical Slice.
- **Tank sliding on slopes** — vertical drop only in MVP; sliding is a Tank Movement question.
- **Terrain section line in axis views** — Alpha, with Camera (user decision 2026-12-02).
- ~~Raising terrain~~ → Earth Wall (MVP, F4); archetype #12 mounds Full Vision.
