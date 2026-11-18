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

## Review — 2026-11-18 (re-review 2, full) — Verdict: APPROVED with errata (E1–E11)
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, level-designer, creative-director (senior) — fresh agents that did not see the revision; main review did only mechanical checks
Scope signal: S–M (errata; cascades to practice-mode, tutorial, arena-level, ballistics, information-visibility, core, cpu-ai, aiming)
Blocking items: 11 errata (5 mechanical, 6 rule texts fixed by the senior ruling) | Recommended: 8
Summary: All first-review blockers resolved. New: two arithmetically failing ACs (cap, centre pass phase), "stays" not encodable, telegraph wording vs the scaled window, practice re-draw/FieldPlace ghosts never cleared, tutorial lesson B order/data missing, undefined Arena capacity Monte Carlo, unarmed-projectile events. Rulings close every open point; a reduced-scope check replaces a 3rd full review.
Prior verdict resolved: Yes
Findings:
- [ERRATUM E1] cap AC: turned 89°, 1.5° tick → θ 1°, exactly 90°, then 0; events still emitted
- [ERRATUM E2] centre-pass AC fixture centre (0,0), start (−30, y, 0), +X, CCW, gMul 0, wind 0; golden 30 m/s 39.0° (26 ticks), 15 m/s 39.75° (53 ticks) ± 0.01°; F3 range ≈ 39–40.5° (phase), 3 m 31.5–33° / 42–43.5°, 6 m 16.5° / 30–31.5°; ±3/±6 ACs
- [ERRATUM E3] single-tick AC: velocity right after tick k's rotation step
- [ERRATUM E4] core Test fixtures: test loader may set round_limit 0 and disable victory; wind and 4:4 lifecycle ACs use it
- [ERRATUM E5] telegraph 4 = stays (Rule 8, 9, canonical table, tiny-zone AC, core F6 note, Rule 17 AC)
- [RULE E6] changeIn = turnsLeft Public while telegraph ≠ none; HUD "이번 턴 끝나면" if 1 else "N턴 끝 후"; IV Rule 3 + AC
- [RULE E7] turn-end per slot in order: decrement → apply at 0 / telegraph at LIFE_SCALE → next slot (cannot coincide)
- [RULE E8] practice re-draw and FieldPlace are not moves; own column and ghost excluded; every pin setting clears telegraph and ghost; FieldPlace accepted in any state; AC
- [RULE E9] tutorial lesson B: wind 0 pin → both slots off → FieldPlace tornado (slot 0) → FieldPlace amplifier (slot 1); coordinates/spin in the lesson-B arena variant data; hint 3 constrained solve (top-tier trial, timeline has enteredTornado/amplified and hits; else unconstrained + skip highlight) in CPU AI body; AC all seeds
- [RULE E10] Arena capacity: deterministic bound (A_excl/A_zone)^64 ≤ 1e-6 (valid ≥ 19.4%; MVP 21.6%); no Monte Carlo (failing arenas rejected in MVP); split correctness (zone + tornado max r ≤ ARENA_HALF_M, Ballistics 6d) from design 40 m; FE F4 worst 21.6%, 1.8e-7; Tuning r ≤ 9, r_t + r_a ≤ 16 on MVP zone
- [RULE E11] enteredTornado/leftTornado only for armed slots; unarmed exit arms silently (Ballistics Rule 11, FE Rule 11)
- [RULING] tank in tornado: partial cover wording (low shots crossing ≥ 10 m can miss 3–5 m); no new CPU rule (tier difference intended; cpu-ai wording)
- [RECOMMENDED] quantise AC 12.25 → 122, −12.25 → −122; drop trivial displacement AC (→ max |v_h| ≤ launch × (1 + 1e-5)); fuzz distribution; telegraph draw counts per outcome + seed fixture file; coverage (state load a_wind, amp top exit/re-entry, tornado+amp same tick, Piercing underground, practice tank check, same-value wind no cue); side-entry edge lines; wording (d_h, "every field change", slow-circle edge, F5 ≈ 5.4); registry field_gap_m, size keys, referenced_by; FieldPlace ValueOutOfRange, core rejection list, MVP slot 0 = tornado, 1 = amplifier; arena dates
- [DECISION 2026-11-18] wind change chance scaled by LIFE_SCALE (4500/2584/1807/1388 bp, ≈ 30% unchanged between my turns in every format); previous-shot trail ghost in all MVP modes; Pillar 5 removed from the header
Reviewed-Content-Hash: design/gdd/field-effects.md 90878824928f0d51b31cb6af1e424c85e269f479
Reviewed-Content-Hash: design/registry/entities.yaml a05ddfcc8b500908177027a6c5915a218f3e24b4
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Errata check — 2026-11-18 (reduced scope, after re-review 2) — Verdict: APPROVED
Specialists: qa-lead, systems-designer, level-designer, game-designer (wording/decisions only) — fresh agents; checked only that E1–E11 and the 2026-11-18 decisions were applied correctly and are reproducible
Summary: qa-lead, level-designer and game-designer PASS; systems-designer FAIL on two one-line items (E5: F4 Output Range still said "telegraph none"; E8: practice "on" for a Dormant slot did not say it excludes its own column/ghost) — both fixed. All golden values reproduce in float32 (cap 90.000; centre pass 39.0°/26 and 39.75°/53, offsets both sides; single tick (29.98972, 0.78531); wind bp 4500/2584/1807/1388 → 0.3025 unchanged between my turns in every format; capacity bound amplifier 21.58% / tornado 36.94% vs 19.42%).
Prior verdict resolved: Yes
Findings:
- [FIX, applied] E5 F4 Output Range → telegraph stays (4); E8 practice "on" (Dormant), re-draw and FieldPlace are not moves (FE Rule 10, Practice Rule 14)
- [CLEANUP, applied] tank-in-tornado numbers from simulation (≥ 12 m crossing → ≈ 3–4.5 m; L 10 m 2.3 m hit; L 13 m 3.9 m) in FE Rule 12, Edge Cases, cpu-ai; stays shows "그대로" without a count; F4 ≈ 21.6% (21.58%); F3 range qualified 15–30 m/s; centre-pass AC y 10 / fieldBaseY 0 and strict < note; Step exposes turned; wind AC 1:1; tiny-zone fixture condition; core round_limit 0 = no check; core F3 example rand_chance; IV turnsLeft row note; lesson-B field zone = MVP zone; game-concept and systems-index wind 45% (1:1, scaled); registry wind_change_bp revised 2026-11-18
- [BACKLOG] FieldPlace rejection ACs (spin on amplifier / missing on tornado; FieldPlace on an off slot); side-entry visuals; high-tier CPU amplifier preference; wind change limit playtest
Reviewed-Content-Hash: design/gdd/field-effects.md 1551664e109fdb33f0dc4c6acebfbea5db54ecd0
Reviewed-Content-Hash: design/registry/entities.yaml a08966e237223f6b95c1946ed2721b9aebf73400
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
