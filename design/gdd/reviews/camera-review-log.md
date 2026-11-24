# Camera — Review Log

## Review — 2026-11-24 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: ux-designer, gameplay-programmer, lead-programmer, qa-lead, creative-director
Blocking items: 8 | Recommended: 10
Summary: View types and presentation-only principle sound; example numbers correct. Blocking: S1 trigger/timing vs DTJ judgeOpenAt, PreRoll and special cut-in (0.3 s interpolation ate 25–43% of the cue); S5 unreachable and satellite framing undefined; follow formula contradictions and degenerate direction (headwind reversal 36 m jump); defense view had no FOV and lost steep shells; incomplete state machine; flight presentation end undefined; axis views occluded by terrain; no tutorial view-use event.
Prior verdict resolved: First review
- [DECISION 2026-11-24] Situation decided once at Fire; S1 pose set during cut-in / PreRoll; no auto transition inside [judgeOpenAt, judgeCloseAt]
- [DECISION 2026-11-24] S1 default action = defense view (others keep shell follow)
- [DECISION 2026-11-24] Axis views: tanks/shells/guide drawn on top with outline; centre = my tank–selected target midpoint, Tab cycles; terrain clipping deferred to Alpha
- [DECISION 2026-11-24] During the judgement window, touches starting within 24 dp of the defense button are ignored (no camera, no override)

## Review — 2026-11-24 — Verdict: APPROVED (reduced-scope checks, 2 rounds, fixes applied)
Scope signal: M
Specialists: gameplay-programmer, lead-programmer, qa-lead
Blocking items: round 1 — 7 (safe-area fit, fps AC, state rows, playback order, empty shell set, MyTurnStart, satellite gaps); round 2 — 1 (overview zoom cap) — all fixed
Summary: Numeric safe rect (x 0.10–0.90, y 0.30–0.86, data from HUD) with lens shift to (0.5, 0.58) for O/axis/auto views; F2–F5 point-fit into it (defense zoom 1–1.5, 600 m cap + arrow, defense pose locked for the protection window over the remaining trajectory); presentation FlightPlaybackQueue (FlightReceived / FlightPlaybackStart / FlightPresentationEnded(id), fixed timeline holds, once per flight); MyTurnStart = turn-start presentation (local waits for queue; practice S0 after target flight); empty shell set holds last terminal point; protection window uses TRACK_DISPLAY_SCALE and defers holds to judgeCloseAt; 240 Hz substep smoothing with fps ACs (≤ 0.05 m at 30/60/120); ICameraView YawDeg = atan2(f.z, f.x); overview zoom cap 3.5 (corner case 3.29); far clip 2,000 m. Cascades: Input 4/8, Settings 4/9, HUD 1/8, Tutorial, Hit Feel 15, Practice 15, DTJ 9/9a, Core 4a, registry.
Open: online playback-queue wait vs defense deadline (Network Turn Sync, Alpha); terrain clipping in axis views (Alpha).
Reviewed-Content-Hash: design/gdd/camera.md c6580726c3eab2a7dfd5017511109faa766c8788
Reviewed-Content-Hash: design/registry/entities.yaml 6dd78bf7dbbad5791461c0733870b2a14fc7dd13
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
