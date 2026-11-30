# Menus & Local Match Lobby — Review Log

## Review — 2026-11-30 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: ux-designer, systems-designer, ui-programmer, qa-lead, creative-director
Blocking items: 8 (after creative-director merge) | Recommended: 5
Summary: Flow skeleton (short menu, remembered settings, one-input replay) is right, but: first-run 3-click AC impossible (auto difficulty panel); default-tier rules conflict and the T-change formula yields 0; items stale (9 → 15 kinds, itemsEnabled, CPU loadouts concrete); lobby → setup field table, stored-value sanitising and rejection handling missing; Random references wrong (Arena F3/IArenaPicker) and character RNG undefined; pause/exit semantics and CPU-only match stop action undefined; derived stats undefined vs Damage Rule 13; end-of-match visibility of defense error ms conflicts with IV Rule 9; practice flow missing from the screen table. Pillar 2 citation wrong (MVP "one more match" hypothesis); one-screen 4:4 lobby conflicts with anti-pillar "NOT 한 화면에 모든 정보".
Prior verdict resolved: First review
- [DECISION 2026-11-30] First run: no automatic difficulty panel; default tier 3 with a "CPU 난이도" chip in the lobby
- [DECISION 2026-11-30] Pause menu "메인 메뉴로 나가기" = Surrender (recorded) and skip the results screen
- [DECISION 2026-11-30] No CPU-only (spectate) matches from the lobby at MVP; human slot required; CPU-only matches are test-harness only
- [DECISION 2026-11-30] CPU difficulty shown as one overall bar + tier name; two-layer lobby (main layer + "팀 편집" sheet)

## Reduced-scope checks — 2026-11-30 — 2 rounds → PASS (systems-designer R1, qa-lead R1, ux-designer R2, ui-programmer R2)
- R1 FAIL (ux, uip): practice target start distance/character undefined; Tutorial Rule 1 prompt vs 3-input target; FullscreenExit could never clear; timeline icons 44 dp vs Input 48 dp.
- Fixes: Rule 12 target distance (default 90 m) and target character (default Nova); Tutorial Rule 1 → non-blocking banner; PauseReason state vs one-shot (FullscreenExit), Portrait only on touch devices, pause-screen Esc/back; 48 dp; wind/field changes from turn-boundary ViewFor snapshots; bar formula uses BARS knob; AC fixture wording.
- Cascades: information-visibility Rule 9 (defense error/calibration Self after match), match-setup-roster Edge Case (CPU-only = test harness) + Rule 1 ref, practice-mode (Menus rule numbers, default map, d source), tutorial (Rule 1 banner, refs), camera/audio (refs).
Status → Approved 2026-11-30. Commit: 37d4de4.
