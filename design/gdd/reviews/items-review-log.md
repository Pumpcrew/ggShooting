# Items — Review Log

## Review — 2026-12-02 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: systems-designer, economy-designer, game-designer, qa-lead
Creative director verdict: NEEDS REVISION (not MAJOR — 15 items, delay cost and no pay-to-win fit Pillars 2/5; command shapes, teleport landing, ID table and cross-doc drift blocking)
Blocking items: 7 | Recommended: 9

Blocking (merged): B1 Position Swap target field; B2 teleport landing algorithm + DT 4a contradiction; B3 Precision Aim scope (Pillar 1) + skip-after-precision-aim edge case; B4 item ID table / registry; B5 Repair Kit + Skip dominance; B6 gold economy (CPU in N, abuse gaps, float formula, ranked time-to-win); B7 HUD/Input UI refs.

- [DECISION 2026-12-02] Precision Aim: guide 150 ticks only; landing marker only if the shot lands within those 150 ticks
- [DECISION 2026-12-02] Loadout: the same item at most 2 slots
- [DECISION 2026-12-02] Ranked item queue (Alpha): loadout price cap (LOADOUT_PRICE_CAP 450, Claude default value)
- [DECISION 2026-12-02] Earth Wall: vertices of cells under other tanks are not raised (no lifting enemies)
- Claude defaults: UseItem.targetIndex + codes; teleport F4 integer (10 m clearance, 0.5 m × 10 push away from nearest tank, OffStage → fail, Damage 8(a0)); ID table 0–14 + effect ids; Dual Shot not with special; Big Boom on beam; defensive duration intentional; Team Repair 3D ≤ 30 m; gold F2 integer, humans only, AFK/leave 0, friendly daily cap 200, UTC day; per-item prices (Dual Shot 150, Team Repair 120, Wind Breaker 100, Precision Aim 80).

### Revision (2026-12-02)
- [FIXED] Rule 0 ID table; Rules 1–3 effect details; Rule 4 selection / auto-fire / practice; Rule 5 / 5a UseItem fields and swap; Rule 6 combinations; Rule 8 duplicate cap + LoadoutInvalid; Rule 9 ranked price cap, CPU loadout; Rules 12–15 gold; States table; F1–F4 labels, F2 integer, F4 teleport; Player Fantasy; Tuning Knobs; UI (HUD 1d, Input Rule 4, swap picker, wall preview); ACs.
- Cascades: core UseItem targetIndex; Destructible Terrain Rule 4 / F4 (cells under other tanks) + Rule 4a teleport; Damage 8(a0); Aiming Rule 12 marker within ticks; Match Setup code 11; CPU AI 12k; registry items + loadout / gold / teleport constants.
- Round 1 (systems-designer, economy-designer, game-designer, qa-lead): economy, game, qa PASS; systems FAIL — Archetypes still described Prism Burst (special) + Dual Shot.
- [FIXED] Archetypes interactions / F output / edge case → special + Dual Shot rejected; F4 OffStage(P) always fails, int64 floorDiv push, axis-aligned 7 m AC, hole drop = OutOfBounds; F1 range wording; AFK = no Fire or timeouts + skips ≥ 50%; registry gold bp constants; Match Setup AC duplicate cap; core AC targetIndex; DT F4 cell = floor(x + 128); earth-wall notch escape AC; price-cap tuning range ≥ 400 + Alpha metric.
- Round 2: systems PASS. All four PASS.
- Verdict: APPROVED 2026-12-02.

- Commit: d1d94cb
