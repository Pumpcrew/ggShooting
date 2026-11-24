# Special Gauge — Review Log

## Review — 2026-11-23 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: game-designer, systems-designer, lead-programmer, qa-lead, creative-director
Blocking items: 6 | Recommended: 11
Summary: Integer formulas and all AC arithmetic reproduce. Blocking: defense bonus source undefined (spread could pay per hit), HUD % rounding, pre-aim special selection timing vs Aiming, missing/contradicting practice path (override start value, target-fire Finalize, crisis off, Target gauge), cross-runtime determinism AC, and Team visibility being computable from public events. Design risks: ring-out instant Ready (+12,000), crisis boost for the leading team in team modes, comeback structure, frame-class charge speed. Cut-in conflicted with the defense deadline.
Prior verdict resolved: First review
- [DECISION 2026-11-23] Gauge stays Team (keep room for mind games); computability from public events recorded as a known limitation
- [DECISION 2026-11-23] Per Fire per (creditTo, target) credit capped at 50% of target maxHp (max 6,000)
- [DECISION 2026-11-23] Crisis boost = own HP <= 30% AND own team HP ratio <= opponent's
- [DECISION 2026-11-23] Keep comeback-by-defense structure (stated as Player Fantasy) and frame-class charge difference (stated as intended, monitored)
- [CASCADE] Special cut-in: SPECIAL_CUTIN_MS 600 plays before playback tick 0 on all devices and is added to the defense deadline (Defense Timing Judgement Rules 9, 13, F2; Hit Feel Rule 14)
Reviewed-Content-Hash: (first review, pre-revision content not hashed)

## Review — 2026-11-24 — Verdict: APPROVED (reduced-scope check, fixes applied)
Scope signal: S
Specialists: systems-designer, lead-programmer, qa-lead
Blocking items: 2 (fixed) | Recommended: 6 (fixed)
Summary: B1–B6 and R3–R7 resolved; all formula/AC numbers reproduce. Fixed: 2:2 ACs used impossible maxHp 2,500 (now 1,250 with integer team totals); heavy-target Nova 1,665/7 → 1,669/6 (plus Lumen 1,920/6, Sylva 1,460/7); credit cap moved onto the gain so odd maxHp gives exactly 6,000; crisis (a)/(b) both after the damage step, eliminated members count hp 0 in teamHp, opponent wipe → no crisis, 1:1 behaviour stated with AC; special reset applies even if the attacker is eliminated; cut-in deadline ACs (5,220 / 5,820 ms) in SG and DTJ; "short" cut-in 300 ms with deadline unchanged; teamHp ranges; efficiency wording; stale cross-refs (aiming Rule 9, DTJ Rules 5–6, concept 50% cap, registry referenced_by).
Carried to Items review: Position Swap UseItem target field; Earth Wall barrel azimuth not in MatchState; teleport landing OffStage check.
Reviewed-Content-Hash: design/gdd/special-gauge.md 9a9509c8004cc1c08e0f8ce0966cb94205a3cf7d
Reviewed-Content-Hash: design/registry/entities.yaml 4f51e7ccadeee03a9d990199700f38a88e194142
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
