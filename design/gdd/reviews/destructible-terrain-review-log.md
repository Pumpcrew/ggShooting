# Destructible Terrain — Review Log

## Review — 2026-12-02 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: systems-designer, gameplay-programmer, technical-artist, qa-lead
Creative director verdict: NEEDS REVISION (not MAJOR — Fortress dig/drop core and determinism skeleton sound; spec gaps and drift vs Items / Archetypes / Hit Feel)
Blocking items: 6 | Recommended: 8

Blocking (merged): B1 float crater math vs byte-identical AC; B2 craterR vs R naming, Big Boom 18 m range; B3 Earth Wall timing / shape / tank lift / order with craters; B4 F1 operation order; B5 presentation (Visual line contradiction, CHUNK_CELLS, display heightmap, reveal cap, mobile budget, seams); B6 axis-view pit readability.

- [DECISION 2026-12-02] Earth Wall: applied immediately at UseItem; each vertex raised 8 m from its own height (follows the ground), perpendicular to the barrel azimuth, capped
- [DECISION 2026-12-02] Direct tank hit: crater centred on the ground under the impact point
- [DECISION 2026-12-02] Pit readability: relax the MVP requirement (tank / free views); terrain section line in axis views deferred to Alpha with Camera
- Claude defaults: integer crater F2 (mm quantised once, int64 d² < R², ISqrt, floorDiv cm); craterR 0–18; CHUNK_CELLS 32 (64 chunks); Hmax derived/unhashed; displayHeights; REVEAL_WAIT_MAX_MS 250; Low 2 ms/frame; wall thickness 2 m.

### Revision (2026-12-02)
- [FIXED] Rules 1, 3, 3a, 4 (Earth Wall F4), 4a, 5 (craterR, crater centre), 6 (total order), 7 (Damage 8(e), below-surface, Items exemptions), 8, 9, 10 (determinism unit), 11 (displayHeights, prebuild, cap, seams, decal bake), 13 (practice restore); F1 op order; F2 integer; F3 ranges; F4 wall; Player Fantasy; Tuning Knobs; ACs; Cross-Refs.
- Cascades: Items 흙벽 row + AC; Hit Feel Rule 9 cap / Low budget / displayHeights; Camera TERRAIN_CLEARANCE; core Open Question resolved; registry chunk_cells, reveal_wait_max_ms, earth_wall_*, terrain_grid_size deprecated.
- Round 1 (systems-designer, gameplay-programmer, technical-artist, qa-lead): FAIL ×4 — Earth Wall azimuth not in any command; F4 azimuth convention opposite to Ballistics; F4 int32 overflow / whole-grid loop; direct-hit crater centre H timing and no-terrain case; impossible d = 3.5 m vertex in example/AC.
- [FIXED] core UseItem gains azimuthTenths (ValueOutOfRange; clients always send current azimuth), Items Rule 5; F4 cos/sin per Ballistics Rule 1, ±7 m bounding square, int64; lift every tank with y < H after a raise (Damage 8(e) below-surface line); crater centre H before 8(b), no terrain → no crater; F2 example vertex (3, 0) = 1,367 cm, exact counts 145 / 437 / 1,005; Big Boom (c × 3 + 1) / 2; reveal frame ≤ 33 ms; wall / practice restore presentation; core DetMath ISqrt + roundHalfUp; CPU AI Earth Wall azimuth.
- Round 2: PASS ×4.
- Verdict: APPROVED 2026-12-02.

- Commit: 76d9893
