# Input — Review Log

## Review — 2026-12-01 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: ux-designer, unity-specialist, gameplay-programmer, qa-lead
Creative director verdict: NEEDS REVISION (not MAJOR — direction sound; doc dated 11-12 lagged the approved Aiming / HUD / Practice / Menus / Settings / DTJ; arithmetic and web-platform gaps)
Blocking items: 9 | Recommended: 6

Blocking (merged): B1 context state machine (own flight, defense-only target fire, tutorial block, toggle charge, moving + Space, reject / TurnRestart, items); B2 key-repeat counts off by one (formula gives 4/10/26/46/86); B3 rebinding conflict scope (Camera always on) + reserved keys; B4 no action IDs (tutorial tokens, keyBindings storage); B5 touch layout duplicated with HUD, HUD Rule 20 "keys 1–6"; B6 cm units on web; B7 web timestamps + isTrusted need a jslib path; B8 focus-loss triggers; B9 core command names (SkipTurn, UseItem).

- [DECISION 2026-12-01] Charge cancel: Esc stays (cancel while charging, otherwise menu) + rebindable secondary key C; M is always the pause key; fullscreen Esc → FullscreenExit pause also cancels the charge
- [DECISION 2026-12-01] Phone aim pad: a drag that starts on the pad keeps aiming until release even outside the pad (pointer capture); pad size unchanged
- Claude defaults (CD): keep the repeat formula and fix the documented counts (1 s = +10°); isTrusted online only (DTJ combo); dp = CSS px, nominal 1 cm = 63 dp; touch layout owned by HUD.

### Revision (2026-12-01)
- [FIXED] Rules 2/2a context table + explicit transition table (OwnFlight, DefenseOnly, ActionBlocked, Global); Rule 3 re-arm flag, moving + Space, toggle charge incl. touch; Rule 4 action-ID table (tokens, rebindability), CancelCharge Esc + C, Menu Esc/M; Rule 5 + F1 counts 4/10/26/46/86, event-clock repeats, clamp / wrap; Rule 6a conflict scope context ∪ Camera ∪ Global, reserved keys, layout-aware display; 6b binding-override JSON in settings@v1.keyBindings; Rule 7 layout → HUD, 7a pointer capture + accumulated drag; Rule 8 tap gesture; Rule 9 dp definition; Rule 10 vibration via jslib, Hit Feel owns hit durations, other durations; Rule 11 jslib web path + single clock; Rule 13 input-loss triggers; Rule 14 online-only isTrusted; 14a browser defaults; F2 dp units; Player Fantasy; Tuning Knobs; ACs.
- Cascades: HUD Rule 20 view keys; Aiming AC Shift+W; Hit Feel 17a formula ownership; DTJ Rule 9 jslib required; Tutorial AC {Fire}→G; registry key_repeat_*, dp_per_cm, pad/rotate constants.
- Round 1 (2026-12-02 after usage reset): FAIL ×4 — first-match transition table let DefenseOnly / TurnRestart / FlightPresentationEnded overwrite ActionBlocked; OwnFlight entry/exit; turn-start timing; jslib path ambiguous (who raises the action).
- [FIXED] Rule 2a → base context + priority flags (menuOpen > eliminated > tutorialBlock > targetFirePending > ownFlightActive > base), presentation-timed turn starts, TargetFireScheduled event; Rule 11 path (a): Unity raises actions, jslib ring buffer pairs timestamps / isTrusted; reserved keys spelled out; Tab preventDefault; Hit Feel 17a "길이".
- Round 2: unity-specialist PASS; ux / gameplay / qa FAIL — ownFlightActive never cleared when Fire is dropped (TurnEnded / WrongPhase); TutorialPanel counted as menu; online auto-fire dropped by Rule 14; pairing window.
- [FIXED] clear rows for dropped Fire and elimination; menuOpen excludes TutorialPanel; auto-fire checked against the charge-start press; pairing = oldest unpaired record since the previous frame, touch by position.
- Round 3: ux, gameplay PASS; qa FAIL — base stayed Charging after Fire (gap before next turn start).
- [FIXED] base context Waiting from Fire sent to next presented turn start; AC.
- Round 4: qa PASS. All four PASS.
- Verdict: APPROVED 2026-12-02.

- Commit: 356d2c1
