# Hit Feel & VFX — Review Log

## Review — 2026-11-30 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: game-designer, gameplay-programmer, technical-artist, qa-lead, creative-director
Blocking items: 10 (after creative-director merge) | Recommended: 6
Summary: Ratio-based intensity and "no time manipulation before judgement" fit Pillar 3 / DTJ 10, but: pct uses `dealt`, unknown at impact on every device; no presentation clock (DTJ 9 playback has no stretch term → catch-up jump); late-confirmed judgement leaves my main hit without hit stop; curve saturates at ordinary hits (≈11%) so big hits don't stand out and 4:4 tempo suffers; overlap/cap algorithm undefined; grade cues colour-only and GREAT green clashes with HUD heal; crater batch reveal cost; unmeasurable performance/readability/flash rules; HUD Rule 3 cascade (one judgement per target per flight).
Prior verdict resolved: First review
- [DECISION 2026-11-30] Intensity at impact: every device uses rawDamage (pending hit with falloff); the judge device uses its own grade's judged value for hits on itself
- [DECISION 2026-11-30] Curve rebase: ordinary hit = mid (hit stop 40 + 5 × pct, shake saturates at pct 30); slow motion only for pct ≥ 25, eliminations and special-weapon hits
- [DECISION 2026-11-30] Late confirmation: if my judgement confirms within 150 ms after the reference impact, hit stop starts at the confirm frame; later → shake only
- [DECISION 2026-11-30] PERFECT parry stop: fixed ~120 ms stop + gold flash (inside the per-flight cap; off with reduce motion)

## Reduced-scope checks — 2026-11-30 — 3 rounds → PASS (technical-artist R1, qa-lead R3, game-designer R3, gameplay-programmer R3)
- R1 FAIL: elimination decided at impact (needs settlement); Fall has no pending raw value; numbers shown at impact contradict Damage Rule 14; F1 rounding.
- Fixes: elimination presentation and HUD ✕ at max(playback tick, settlement receipt); Fall/RingOut use settled dealt; non-judge devices show no number until settlement; RoundHalfAwayFromZero; ring-out shake with distF/effective; practice ring-out shake only; reduce motion removes the fixed parry stop only.
- R2 FAIL: late-elimination stop length (Rule 2a vs AC) → same moment min(200, F1 + 50), late +50 only; judge-device kill check → min(Σ judged, capEff).
- Cascades: defense-timing-judgement (Rule 9 note), camera (11a), contextual-hud (3a numbers/HP/✕, Rule 3/14/AC one judgement per flight), audio (F1 variable), destructible-terrain (AC prebuild), settings-accessibility (Rule 1 quality auto, Rule 9 parry), registry (max_time_stretch_s, parry_stop_ms, late_hitstop_max_ms, max_particles).
Status → Approved 2026-11-30. Commit: 789fbfb.
