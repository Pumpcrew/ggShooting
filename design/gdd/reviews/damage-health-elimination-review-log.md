# Review Log — damage-health-elimination.md

## Review — 2026-11-18 (first review, full) — Verdict: MAJOR REVISION NEEDED
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: L
Blocking items: 10 | Recommended: 6
Summary: The integer damage formula F2 overflows int64 (numerator ≈ 2.3·10²³, denominator N×10²⁰ alone > int64; Int128/BigInteger unavailable or banned); approved docs are contradicted (Practice beam AC, Items repair vs "HP never regenerates", stale step letters make ACs fail); float enters the HP path; pending-hit, event and results contracts are incomplete; Pillar 5 is unsupported. Spec fixes plus design decisions → MAJOR.
Prior verdict resolved: First review
Findings:
- [BLOCKING] F2 overflow → data rule: every non-falloff bp factor is a multiple of 100; p = B×NUM×falloffBp×(amp/100)×(def/100)×(atk/100)×(idef/100), q = N×10¹²; bound 2p+q ≤ 4.7·10¹⁵ AC; damage range 1–1,170
- [BLOCKING] beam direct: horizontal < beamHitRadius → 10,000, kind Beam; outside → no damage (beam R is crater only); pending hit tick = strikeTick, projectile = marker index, amplified from marker
- [BLOCKING] float in HP path: distances and fall heights quantised to mm (round half up once), integer F1; fall formula stays in Destructible Terrain F3 (integer); AC per core Rule 10 (same runtime/build) + integer unit tests EditMode = dotnet test
- [BLOCKING] Rule 10 vs Items: heal only by items (repair 15% floor, team repair 8% within 30 m 3D, index order), maxHp clamp, on UseItem acceptance outside Finalize, Heal event (no gauge/discount), not for eliminated; anchor/jump pack fall exemptions in 8(c)/8(e); itemAtkBp, itemDefBp (shield snapshot at Fire), Big Boom R in pending hit; delete "Changes elsewhere: none"
- [BLOCKING] stale step letters (States 8d → 8f, Interactions fall 8c → 8e, Edge Cases 8c ×2 → 8e, AC 8d → 8f)
- [BLOCKING] total apply order: pending hit {target, attacker, projectile, tick, base, falloffBp, ampBp, itemAtkBp, itemDefBp, kind}, key (tick, attacker, projectile, target), event order = apply order; 8(e) per tank ascending: recorded cliff falls then settle fall; core Rule 6 points here
- [BLOCKING] Rule 9 event {tick, target, creditTo, projectile?, rawDamage, dealt, kind, relation, grade incl. None, amplified}; Rule 5 no defense phase → 10,000 grade None
- [BLOCKING] Rule 13/States: outcome None; Surrender/PracticeExit/ScriptEnd rows; per-participant totals derived from the event stream outside MatchState (core F6 unchanged)
- [BLOCKING] practice branch (Practice Rule 9: events and gauge, hp unchanged) in 8(a)/(d)/(e); practice return hook (e′) between 8(e) and 8(f)
- [BLOCKING] ranges (teamHp 0–2,875, teamMax 2,124–2,875, R 3–18), dates, Rule 6 "F2" (Field Effects, registry)
- [RULING] OffStage(pos) predicate (outside footprint or over a hole) owned by Destructible Terrain, referenced by 8(d), DT 4a, TM 5(c); move ends immediately, HP/elimination only in 8(d)
- [RECOMMENDED] round-limit UI as team HP ratio %; "900 vs 900" same class; min-1 AC with test weapon B 1; coverage ACs; Player Fantasy; rawDamage to Hit Feel for PERFECT halving
- [BACKLOG] Tuning Knobs; per-turn team HP record for Menus 9a graph; debris collision; ranked draw handling
- [DECISION 2026-11-18] keep Pillar 5 with an invariant: non-RingOut damage of one Fire ≤ 50% of the lowest maxHp (data validation on worst combinations); Self damage gets no delay discount (Ally keeps −10%); damage measured from the tank hit-sphere surface — the visible explosion radius R touching the sphere deals damage, no inner plateau (INNER_FULL removed), examples and ACs recomputed
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 88774f221bf78eed92832f729420de308ea32f74
Reviewed-Content-Hash: design/registry/entities.yaml a08966e237223f6b95c1946ed2721b9aebf73400
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Review — 2026-11-18 (re-review 2, full) — Verdict: APPROVED with errata (E1–E15)
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents that did not see the rewrite; main review did only mechanical checks
Scope signal: M (errata; cascades to tank-movement, practice-mode, core, destructible-terrain, archetypes, hit-feel-vfx, menus, special-gauge)
Blocking items: 15 errata (1 rule fixed by the senior ruling, 14 mechanical) | Recommended: 7
Summary: All first-review blockers resolved; every new number reproduces. The rewrite created: a cap applied after judgement that erases defense payoff on multi-shell weapons (Meteor Rain amp + Power Up 1,644; GREAT = MISS on a light tank), Tank Movement's float fall formula, Practice Rule 9 vs the cap, no Heal output contract, undefined test harness, F1 literals and edge value. All four specialists endorse the runtime cap.
Prior verdict resolved: Yes
Findings:
- [RULE E1] capEff = floor(maxHp × ONE_FIRE_CAP_BP × defenseBp × itemDefBp / 10¹²); 8(a) min(damage, capEff − alreadyDealtThisFire); F4 range (light 2,125: PERFECT 531 / GREAT 796 / MISS 1,062; shield MISS 743); remove "current worst 1,073", cite Meteor 1,644 and Prism × Dual Shot 2,340; AC PERFECT < GREAT < MISS
- [ERRATUM E2] header/Summary/Player Fantasy: a Fire's explosions take at most half of max HP; falls and ring-outs are exceptions
- [ERRATUM E3] event fields judged and capped; capped-to-0 hit still emits (dealt 0, capped); Special Gauge dealt range from 0
- [ERRATUM E4] Hit Feel Rule 12 raw → judged → dealt, "MAX" when capped; Rule 9 amplified flash within R (or a short glint)
- [ERRATUM E5] Practice Rule 9: no HP-0 drop, but the one-Fire cap applies; practice cap AC
- [ERRATUM E6] Tank Movement cliff_fall → dropMm + Destructible Terrain F3; edge case |x| or |z| ≥ 128 is OffStage; Rule 5(c) moves the tank to the target (x, z) then ends the move
- [ERRATUM E7] UseItem accepted → Public ItemUsed{participant, turnTick, slot, heals[]}; Heal{turnTick, source, target, amount = actual increase}, none if 0; totals from TurnResolved + ItemUsed; healed = received; Team Repair per-axis mm, int64, ≤ 30,000²; boundary AC; Menus 9a wording; golden totals AC
- [ERRATUM E8] Anchor/Jump Pack: cliff fall judged by effects at its recorded tick (stored in the record, no retroactive exemption); settle fall at Finalize; fall 0 → no event; AC
- [ERRATUM E9] 8(e): a tank taken to 0 by a cliff fall stops being processed; settle-fall credit = that turn's Fire actor; Fall/RingOut tick = Fire's lastEventTick (push) or recorded turnTick (cliff fall / self ring-out); not a sort key
- [ERRATUM E10] F1 with SPLASH_EDGE_BP and TANK_HIT_RADIUS_MM; RMm = roundHalfUp(R × 1000) at load, Big Boom (RMm × 15000 + 5000) / 10000; falloff range 5,000–10,000; ".5" edge case wording; Tuning note on TANK_HIT_RADIUS
- [ERRATUM E11] Archetypes F3 beam integer test hMm² < 2600² (int64, per-axis mm)
- [ERRATUM E12] core Rule 8 4-key order, "HP already 0", edge case aligned with DHE 8(a)
- [ERRATUM E13] DT Rule 7 "in DHE 8(e), tanks with HP > 0 that are not Inactive"
- [ERRATUM E14] harness: core Test fixtures TestState builder + InjectImpact, ForceGrades, InjectCliffFall; DHE pure entries F1, F2, CapEff, BuildPendingHits, ApplyDamageStep; AC header points to both
- [ERRATUM E15] F2 AC run `checked`; golden table B{1,5,60} × N{2,4,6,8} × falloff{5,000, 5,001, 10,000} × amp{10,000, 15,000, 17,500} × grade/item; 100-bp validation also for amp_damage_bp and defense_grade_bp
- [RECOMMENDED] CPU expected damage min(sum, remaining capEff) and Items Rule 6 note; non-failing lint report (worst MISS/GREAT vs cap) + Alpha cap trigger rate; coverage ACs (Anchor all falls, Big Boom splash, Shield excludes Fall, practice ring-out e′, Surrender, beam amp flag, beam AC preconditions); registry referenced_by fixes + one_fire_cap formula; HUD HP ratio % cascade; stronger Direct feedback; low-damage shots-to-kill ±14% caveat
- [DECISION 2026-11-18] multi-shell specials keep their data; watch with the lint report and the Alpha cap trigger rate
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 144dd71517a51a3a0f5fe015840e2576178ad1e1
Reviewed-Content-Hash: design/registry/entities.yaml 2d4caf581f6377ac376f2136fbd59f6a0ff54fcb
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Errata check — 2026-11-19 (reduced scope: lead-programmer, qa-lead, systems-designer) — Verdict: PASS after fixes → Approved
- lead-programmer: PASS (E3, E6–E9, E12–E14); recommended fixes applied (InjectCliffFall records item-effect state; Hit Feel dealt 0–, 0 ms hitstop on capped-0; Tuning table restored; settle credit = attacker of the Fire being finalized; Interactions row judged/capped)
- systems-designer / qa-lead: FAIL → fixed: Practice cap AC (judged 12 × 250, dealt 1,250, 6th on dealt 0 + capped); F4 Prism example → amplifier + Dual Shot 1,800 / amplifier + Power Up 1,170 (one item per turn); registry one_fire_cap_bp notes → capEff formula
- Also applied: edge falloff 5,000–5,002; dMm range 0–21,300; FE AMP_DAMAGE_BP multiple of 100; GREAT shares the raw → judged display; practice cap AC injection/forced MISS; fall overkill clamp wording (capped false); Heal.source meaning; Items Rule 4 "before Fire"; InjectImpact accepts beam strikes
- Backlog: Menus results show healed?; event tick timeline label; TM F dropMm variable row; splash_falloff → cpu-ai referenced_by weak
Reviewed-Content-Hash: design/gdd/damage-health-elimination.md 35ebed7becef9feac5a69e712fd8a7bf27a68e1d
Reviewed-Content-Hash: design/registry/entities.yaml 35d30f89fccdcc96797d901cbfc41544ce825410
