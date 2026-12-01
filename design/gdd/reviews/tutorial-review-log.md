# Tutorial — Review Log

## Review — 2026-12-01 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: game-designer, ux-designer, systems-designer, qa-lead, creative-director
Blocking items: 6 (after creative-director merge) | Recommended: 7
Summary: "Learn by doing", same code as matches and hidden numbers fit Pillars 1/4, but: exit/skip in local steps 5–6 = Surrender (recorded) and an immediate surrender counted as step-6 success (300 gold); no per-step failure definitions, hint level 2 removes the lesson and hint 3 "answer numbers" undermines Pillar 1; step 4 flow undefined (target fires only after my shot) and per-flight track scale; step 5 success automatic (delay 0 vs 60); training arena in a normal local match not allowed by Match Setup; step 6 time budget; device-specific guidance and guidance panel/skip button undefined.
Prior verdict resolved: First review
- [DECISION 2026-12-01] Step 4: the script makes the target fire at the start of each of my turns; the player only defends
- [DECISION 2026-12-01] Step 5: CPU initial delay 30 (only a light action such as end turn gives a consecutive turn) + one "why" line after success
- [DECISION 2026-12-01] Hint level 3 on aim steps: barrel ghost only, numbers hidden (reward still granted)
- [DECISION 2026-12-01] Tutorial exit/skip: ends without a record (ScriptEnd / PracticeExit), returns to the tutorial menu, resumes at that step's start; step 6 succeeds only on Elimination / RoundLimit

### Revision and reduced-scope rounds (2026-12-01)
- [FIXED] Blocking B1–B7 from the first review: tutorial pause menu + exit/skip without record; per-step failure/hint table (hint 3 = barrel ghost via CPU AI 14b parameters); step 4 script fire with per-flight TRACK_DISPLAY_SCALE; step 5 CPU delay 30 + why line; step 6 Training arena + roundLimitOverride 6 (Claude default); device guidance tokens; guide panel + skip placement.
- Round 1 (game-designer, ux-designer, systems-designer, qa-lead): FAIL ×4 — step 4 second shot never comes (practice has no timeout); no field marks a tutorial match; guide-panel pause conflicted with Menus Rule 8; step 5 retry breaks 0/30 start; round limit 10 left in Match Setup/registry/Audio; CPU AI 14b params missing.
- [FIXED] Practice Mode Rule 15a (TurnRestart + tick-0 repeat fire, CannotShoot fallback), core Rule 4 table source; Match Setup `tutorialScript` (codes 7, 15); Menus Rule 8 `TutorialPanel` cause, pause key P→M (P is Skip Turn — Input Rule 4), Menus Rule 9 tutorial result buttons; step 5 failure → alert + ScriptEnd + restart, move boundary 9,499/9,500 mm, tuning 25–35; round limit 6 propagated; CPU AI 14b params; Input Rule 9a last-used device.
- Round 2: PASS ×4.
- Verdict: APPROVED 2026-12-01.

- Commit: 3e3f0b6
