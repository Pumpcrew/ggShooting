# Audio — Review Log

## Review — 2026-11-30 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: audio-director, sound-designer, unity-specialist, qa-lead, creative-director
Blocking items: 8 (after creative-director merge) | Recommended: 4
Summary: Principles (results after judgement, pct-scaled explosions, readable cues, crisis layer) fit Pillars 1/3/4/5, but: Unity Web mixer supports group volume only (no filters/streaming) so lowShelf/hit-stop filter/streaming rules are unimplementable and iOS silent mode differs by load type; grade sound timing on non-judge devices; track-open tone is an audio count-in forbidden by DTJ V/A; crisis layer always on in practice (roundLimit 0), float boundary, no hysteresis; Rule 17 auto-resume contradicts Menus 8/17; presentation-clock coupling undefined; missing sound event table and voice priority; unmeasurable ACs.
Prior verdict resolved: First review
- [DECISION 2026-11-30] Per-map BGM staging: Vertical Slice 1 song (Debris Basin) + crisis stem + menu/results music; Alpha 20 songs + per-map BGM menu (Rule 13b)
- [DECISION 2026-11-30] Track-open warning moves to the playback start of the flight targeting me (variable lead → not a count-in), once per flight
- [DECISION 2026-11-30] Enemy charging: no sound on my device (charge sound only for me and allies)
- [DECISION 2026-11-30] Crisis layer off in practice; tutorial uses the HP condition only; all builds use pre-rendered layers + volume control only (no mixer filters)

## Reduced-scope checks — 2026-11-30 — 2 rounds → PASS (unity-specialist R1, audio-director R2, sound-designer R2, qa-lead R2)
- R1 FAIL: Rule 7 judge-device impact loudness raw vs Rule 5 judged; AC track-open silence impossible when the track opens at playbackAnchor; preRoll flights give a fixed 700 ms warning (count-in); explosion budget needed future knowledge.
- Fixes: impact uses feelPct at that moment (raw before / judged after confirmation); no separate track-open sound, preRollMs > 0 flights get no warning; online explosion budget (window max rule, cut smallest voice); elimination sound at Hit Feel Rule 13 time; firing per spawn tick; allied charge −6 dB; F2 example with real max HP; music/UI ignoreListenerPause; memory measurement; loop spec; engine checks → implementation ADR.
- Cascades: game-concept Audio Needs, settings-accessibility Rule 1 sound tab, registry max_voices / crisis_hp_gap.
Status → Approved 2026-11-30. Commit: pending.
