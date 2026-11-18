# Review Log — field-effects.md

## Review — 2026-11-17 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, level-designer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: M
Blocking items: 11 | Recommended: 10
Summary: Core shape (speed kept, heading rotated; telegraph-then-apply lifecycle; match-stream draws; per-tick order with Ballistics) is sound and matches the approved core, Match Setup and Ballistics (F6 slot bytes 23 verified). But draw order and spin timing are undefined, several ACs cannot pass (amplify rounding, wind/terrain-free tornado ACs), the amplifier can be camped for a permanent ×1.5, Practice Rule 14 and Tutorial lesson B are contradicted, and lifetime in raw turn ends breaks readability at 4:4.
Prior verdict resolved: First review
Findings:
- [BLOCKING] per-case draw table (setup / Active telegraph / Dormant telegraph / apply; spin drawn at telegraph, apply copies ghost spin; failure → telegraph none) + draw-count ACs
- [BLOCKING] core F6 (3) enum values (kind, state, spin, telegraph; defaults 0)
- [BLOCKING] numeric contract: rand_unit double → quantise 0.1 m half-to-even → Rule 10 on quantised centre (double squared distance, closed zone, centre-in-zone); Rule 11 float32 squared distance < r²; one dm→m conversion
- [BLOCKING] amplify as AMP_DAMAGE_BP 15000 int; AC golden from Damage F1 (e.g. 236)
- [BLOCKING] Rule 12 AC fixtures (flat, windless, fixed windMul, coordinates); first AC per Ballistics 6c; fuzz wind 0 + seed; far-off-map → horizontal displacement ≤ horizontal path length
- [BLOCKING] amplifier camping: a projectile is affected by a field only after it has been outside that field (per-slot armed bit, in-flight state)
- [BLOCKING] Practice Rule 14: wind acceleration recomputed on every wind write and on state load; Rule 15 practice exception; AC
- [BLOCKING] Tutorial lesson B: PracticeSet FieldPlace(slot, x, z, spin) validated by Rule 10, no draws; constrained correct-aim solve (must amplify / must pass tornado)
- [BLOCKING] Game Feel per guide mode (bend shown only in Assist; Aiming Rules 10/12)
- [BLOCKING] lifetime scaled by participants (decision 1)
- [BLOCKING] per-kind r/h constants table; registry WIND_MAX, FIELD_GAP, VANISH_BP, r/h, referenced_by; Status/Last Verified
- [RULING] tornado bend distance-based (°/m), target ≈ 40° centre pass, cap 90°; cylinder has no lower bound (inside = horizontal test and y ≤ fieldBaseY + h); tutorial placement via FieldPlace; rotation per Ballistics 6c (tick k computed, applied from k+1)
- [RECOMMENDED] telegraph UX (wording, window × scalingN/2, apply animation/toast/audio, wind-change cue); boundary rings = judgement; missing ACs (no-valid-position paths, boundaries, cap partial tick, amp once, tornado+amp same tick, windMul 0/0.5/1.5); RNG ACs absolute counts + n ≥ 100,000; ViewFor AC instead of client; Pillar 5 secondary; Rule 16 practice exception; TANK_CLEARANCE single source; move ghost avoids own cylinder; Arena validation zone + max r inside heightmap and capacity Monte Carlo; F3/F5 example numbers (72°, 8.1)
- [BACKLOG] Player Fantasy + Tuning Knobs sections; wind change-limit playtest; amp vs crater size; more field kinds; high-tier CPU amp seeking; network visibility check; graze resolution
- [DECISION 2026-11-17] lifetime = turn ends × scalingN/2 (telegraph window scaled too); tornado bend distance-based ≈ 40° centre pass, cap 90°; tanks may enter fields, a shot fired inside is affected only after leaving and re-entering; Competitive learns fields from a ghost of my previous shot's trail + field visuals (Alpha; MVP wording only)
Reviewed-Content-Hash: design/gdd/field-effects.md f0da3d6b2f6ddab7354c705c67c97500e8c57fe8
Reviewed-Content-Hash: design/registry/entities.yaml 63b2e410a1ef03d84a1e1a3f9cfa3f80c3851cf6
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
