# Review Log — tank-movement.md

## Review — 2026-11-23 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: M
Blocking items: 7 | Recommended: 8
Summary: View-relative driving, budget-for-delay and instant ring-out fit Pillar 1, but four core rules do not work as written: with bilinear H a driven cliff fall almost never triggers (7 m single-cell cliff drops ≤ 1.17 m/tick; AC "250" fails); float budget/moveMm accumulation gives 151 ticks / 19,950 mm; the 10 m gap blocks tanks already closer from moving away; the cross-runtime position AC contradicts core Rule 10. Direction from the camera, item/practice hooks are undefined, and pit escape depends on input device (CD reproduction: free 1° steering escapes every MVP crater, 8-way keys trap at R ≥ 5).
Prior verdict resolved: First review
Findings:
- [BLOCKING] driven cliff fall (fall segment), [BLOCKING] integer progress / moveMm, [BLOCKING] gap deadlock, [BLOCKING] determinism AC, [BLOCKING] direction rule, [BLOCKING] item/practice hooks, [BLOCKING] pit/climb rule
- [RECOMMENDED] state table; AC fixtures; edge contract and hole warning; sliding; point-of-no-return; speed meaning; missing ACs; header/registry/refs
- [DECISION 2026-11-23] slope cost tiers: uphill ≤ 40° ×1, 40–85° ×3 (budget and delay), > 85° blocked — no permanent trap
- [DECISION 2026-11-23] direction latched when the key combination changes (camera changes do not re-send)
- [DECISION 2026-11-23] driven fall = consecutive descent ticks steeper than 60°, one fall per segment
- [DEFAULT] no sliding in MVP; speed is presentational (fall detection is speed-independent)
Reviewed-Content-Hash: design/gdd/tank-movement.md 0b95bc518593766e91cf2610341313a3d5bd690a
Reviewed-Content-Hash: design/registry/entities.yaml 2f2e1e56a9a05081e32bd5d0c3d9e0d300c0e2a6
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Reduced-scope check — 2026-11-23 (systems-designer, lead-programmer, qa-lead) — Verdict: FAIL → fixed → Approved
- All three: B2–B5, B7 resolved; reproduced 150/160/144 ticks and 20,000/16,000/24,000 mm, gap stop 10.100 m (moveMm 400), 35° ramp 10,000, 7 m cliff 7,000 mm → 250 for all frames from an integer start, R 7 crater escape in one turn (11–13 m)
- FAIL items fixed: per-tick order fixed as ① step ② off-stage (×1, counted) ③ slope multiplier decided once on the full step ④ budget truncation without re-deciding ⑤ gap ⑥ execute (rem only on moved ticks); fall segment closed only by a non-steep moving tick, ring-out, turn end or Position Swap (Stop/blocked ticks pause it — no splitting exploit); DHE Rule 8(e) and event tick = the segment's first tick; teleport removed from "remaining budget after" (it is a Fire); progress as rem 0–59 (no int32 overflow), rem/usedMm/segment reset at turn start and practice TurnRestart; practice AC "continues across TurnRestart"
- Also applied: cliff fixture (dir 0, integer 5.000 m start), 45° AC on the heavy frame, 12 m wall from the base vertex, crater-entry damage range 20–115, R 7/R 12 escape ranges, "speed-independent" qualified, state paragraph (usedMm = core F6 field, rem/segment turn-scoped), registry rename climb_easy_deg + edge_warn_m referenced_by + cliff_slope_deg note, HUD edge warning incl. holes, Input/CPU AI/core AC/TDE row wording; new ACs (Stop-splitting, budget truncation)
- Backlog for Items review: teleport landing correction (≤ 5 m push) needs an OffStage check
Reviewed-Content-Hash: design/gdd/tank-movement.md 6347e985fafded49498e5539f16736477ee5b39a
Reviewed-Content-Hash: design/registry/entities.yaml f83f7b24bac345f646ae4bb36b08ea5e75d1996d
