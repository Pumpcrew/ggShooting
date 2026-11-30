# Contextual HUD — Review Log

## Review — 2026-11-30 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: ux-designer, ui-programmer, qa-lead, accessibility-specialist, creative-director
Blocking items: 7 (after creative-director merge) | Recommended: 9
Summary: Principles (clear centre, contextual display, no hidden numbers) fit Pillar 4. Blocking: enemy hidden-value slots contradict approved Information Visibility / Special Gauge ("?"); fixed camera safe rect vs user layout edit/scale; HUD state machine and playback-timeline contract undefined (results visible before playback — Pillar 3; Defense start/end vs DTJ judgeOpenAt / PreRoll; CutIn, Paused, Practice missing); scale/unit/area math (px vs dp, scale order, 120% breaks the 25% AC, zone count, C band/centre overlap, touch targets below 48 dp); damage-number colours viewer rule and conditional AC; missing elements (end turn, cancel charge, ±0.1°, round counter, practice panel, tutorial goal text); timer number/caption ACs. Accessibility checklist (Settings Rules 6–10) downgraded to required checklist.
Prior verdict resolved: First review
- [DECISION 2026-11-30] Enemy hidden values: gauge slot shown as "?"; no delay slot for anyone but self
- [DECISION 2026-11-30] Camera safe rectangle stays fixed; HUD edit/scale is constrained so no element enters it
- [DECISION 2026-11-30] Keep the full HUD editor at MVP (2026-11-12 decision stands)
- [DECISION 2026-11-30] HUD panel opacity slider (50–100%) instead of a high-contrast mode for now; mobile view buttons collapse to one button + expand; wind dial moves to the T zone next to the timer

## Reduced-scope checks — 2026-11-30 — 4 rounds → PASS (ux-designer R2, qa-lead R4, ui-programmer R4, accessibility-specialist R4)
- R1 FAIL: text floor vs autoFit; phone fit (BR/BL/team lists at 360–432 dp); DefenseShown entry vs Camera 6b protectFrom; FlightMine entry; practice target-fire flow; non-flight Finalize; F2 touching edges; notch/dpi fixtures.
- Fixes: clamping text floor (autoFit/○ on panels only); Rule 1d phone layout with fixed dp margins (sides 168, bottom 144, top 56) and feasibility table at 800 × 360 dp; protectFrom entry; single FlightMine entry; practice flow; Finalize-receipt rule; intersection-area overlap; dpi fixtures.
- R2 FAIL: Camera F2–F5 hard-coded PC rect ratios → Camera now computes centre/SAFE_W/SAFE_H from the HUD rect (phone AC); 4:4 phone tiles → corner boxes 0.25 W × 112 dp, tiles 96 × 52; notch AC 928 dp.
- R3 FAIL: cornerBoxes fixed at y 0.75 → CORNER_Y0 per device class; tile status-icon slot (✕ > READY > ×1.5); enemy tiles "?".
- Cascades: information-visibility (AC), camera (16a, F2–F5, AC), input (Rule 7), tutorial (V/A), settings-accessibility (Rules 1, 6, 9 formula, 10), registry (hud_area_budget, camera_safe_rect, hud_fade_ms, hud_alert_ms).
Status → Approved 2026-11-30. Commit: pending.
