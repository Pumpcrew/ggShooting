# Review Log — aiming.md

## Review — 2026-11-23 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: M
Blocking items: 7 | Recommended: 9
Summary: Hold-to-charge, charge lock, pre-aim and mode guides fit Pillars 1/2/4, but the doc predates the core command contract: Fire lacks turnTick/itemSlot and there is no item-selection rule; "fire at the deadline while charging" contradicts core Rule 4a (authority Timeout, late Fire dropped); the float-seconds charge is frame-rate dependent and its AC cannot pass; selection/power have no path to the authority (DelayPreview) or allies; the Rule 10 guide table contradicts Match Setup, Practice, Tutorial and Precision Aim; the competitive guide cannot be drawn with PredictPath as specified; movement ↔ charge is undefined.
Prior verdict resolved: First review
Findings:
- [BLOCKING] Fire format (turnTick, itemSlot, core Rule 5 codes) + item selection rule
- [BLOCKING] timeout while charging vs core Rule 4a (auto-release, local order, TurnRestart)
- [BLOCKING] float charge formula / frame-rate dependence / AC 600 ± 7
- [BLOCKING] selection & power sync to authority and allies (AimSelection)
- [BLOCKING] guide table vs Match Setup / Practice / Tutorial / Precision Aim (effectiveGuide)
- [BLOCKING] competitive guide drawing vs PredictPath; Off-mode blocked check; recompute triggers
- [BLOCKING] movement ↔ charge (Stop first, inputs ignored)
- [RECOMMENDED] state table; gauge 10,000 / lead projectile / barrel 1° vs 0.1°; last power details + IV rows; accessibility toggle; macro defense; afterimage scope; AC precision; guide angle sweep; registry/refs/sections
- [DECISION 2026-11-23] charge measured from input-event integer ms: powerTenths = min(1000, 50 + floor(heldMs × 2 / 5))
- [DECISION 2026-11-23] competitive guide drawn only up to PredictPath count, no impact marker (Ballistics unchanged)
- [DECISION 2026-11-23] charging at the deadline: client auto-fires at TURN_TICK_MAX − 30 (tick 1,770)
- [DECISION 2026-11-23] tap-to-start / tap-to-fire toggle charge option in all modes; one CHARGE_RATE for every device
Reviewed-Content-Hash: design/gdd/aiming.md 638b9549127db97156e773dd5c475c0ff33cfcad
Reviewed-Content-Hash: design/registry/entities.yaml 94dc1629c34b052767cc36501dca1f3a9666073c
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Reduced-scope check — 2026-11-23 (systems-designer, lead-programmer, qa-lead) — Verdict: FAIL → fixed → Approved
- All three: B1, B3–B7 resolved; every number reproduced (0→50, 1,374→599, 1,375→600, 2,375→1000, 2,000 ms→850; guide 15.27/38.18 m, 59%)
- FAIL items fixed: auto-fire turnTick = max(1,770, current tick) on the first frame the clock reaches ≥ 1,770 (multi-tick frames, late charge start), heldMs = frame time − press time; command tick rule (submitted before the frame's AdvanceTo, ≥ watermark); event-time conversion heldMs = floor((release − press) × 1000)
- [DECISION 2026-11-23] Precision Aim is used and consumed immediately via UseItem (+10% stays, no other item that turn) — stops pick-look-cancel; Items Rule 5 and core Rule 4 wording updated
- [DECISION 2026-11-23] last power is Team (allies draw the pre-charge guide); AimSelection.powerTenths = current charge or last power; IV row updated
- Also applied: practice TargetFire on my turn blocks charging (Space = defense); state table (toggle charge entry, turn-end event, rejected-after-turn-change → PreAim); macro detection on repeated powerTenths; buffer = max(GUIDE_TICKS_*), assist range 60–120; recompute on other tanks' movement; last value always sent; Output Range "y = 0 launch"; tutorial A–E in the table; AC (local-only same-frame preview, 24 fps auto-fire, late charge, practice defense, Precision Aim); cascades: Input (Charging context, Rule 6 ref, Rules 2–10), Field Effects ref, Settings 조작 tab toggle (default off), HUD Rule 11 (gauge 10,000, item slots, auto-fire warning), registry revised dates and referenced_by
- Backlog for Items review: Position Swap has no target field in UseItem; Earth Wall uses barrel azimuth which is not in MatchState/commands (determinism)
Reviewed-Content-Hash: design/gdd/aiming.md 8d0f518e696692cbedef5f69ea7e8f0532b6c465
Reviewed-Content-Hash: design/registry/entities.yaml 2f2e1e56a9a05081e32bd5d0c3d9e0d300c0e2a6
