# Review Log — defense-timing-judgement.md

## Review — 2026-11-23 (first review, full) — Verdict: NEEDS REVISION
Review mode: full · Workflow: standard
Specialists: game-designer, systems-designer, qa-lead, lead-programmer, creative-director (senior) — fresh agents; main review did only mechanical checks (receipts, structure, registry grep)
Scope signal: M
Blocking items: 8 | Recommended: 9
Summary: Judging on the defender's playback clock with server regrade and private CPU streams fits Pillars 2/3, but the reference time is frame-quantised (30 fps 0–33 ms jitter vs ±70), round mode unspecified, the window close is undefined against calibration and Hit Feel Rule 5, DefenseResult does not map to core DefenseResults, CPU defaults match no tier (AC cannot pass), gauge units disagree with Special Gauge, practice targets/target fire on my turn are not covered, very short flights give no cue, and IV Rule 3 lacks the new data. Windows are so lenient that σ 40 ms gives 92% PERFECT.
Prior verdict resolved: First review
Findings:
- [BLOCKING] clock definition; window open/close + calibration; DefenseInput/DefenseResults contract; CPU draw rule and AC; practice targets/target fire; gauge units; short-flight cue; IV rows
- [RECOMMENDED] window leniency; ally-hit gauge farming; early-press decoys (satellite marker); input definition and pause/focus; deadline arithmetic; accessibility; visibility timing; AC coverage; docs/sections/cross-refs
- [DECISION 2026-11-23] windows narrowed to PERFECT ±50 / GREAT ±120 ms (tuning knobs; playtest target median PERFECT 50–65%)
- [DECISION 2026-11-23] ally-shot defense keeps the damage reduction but gives no gauge bonus (enemy shots only)
- [DECISION 2026-11-23] EARLY_LOCK_MS 400: post-calibration Δ in [−400, −121] → MISS, earlier presses ignored; reference shell highlighted
- [DECISION 2026-11-23] MIN_CUE_LEAD_MS 700: presentation pre-roll when the reference impact is closer than 700 ms; pre-roll added to the deadline
Reviewed-Content-Hash: design/gdd/defense-timing-judgement.md cf838377e4873a28aac7813a3284b9397e164bb6
Reviewed-Content-Hash: design/registry/entities.yaml f83f7b24bac345f646ae4bb36b08ea5e75d1996d
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

## Review — 2026-11-23 — Verdict: APPROVED (reduced-scope check, fixes applied)
Scope signal: M
Specialists: systems-designer, lead-programmer, qa-lead
Blocking items: 4 (all fixed) | Recommended: 11 (fixed)
Summary: B1–B8 from the first review resolved; all numbers reproduce (PERFECT σ40 79.3% / σ60 60.0%, deadlines 5,220 / 30,720, satellite refTick 200, pre-roll 300). New blockers fixed: authority check 6 now grades post-calibration Δ ∉ [−400, +120] as MISS + anomaly; preRollMs = max(0, 700 − ceil(refTick×1000/60)) and deadline uses max(MIN_CUE_LEAD_MS, ceil(...)); local authority uses no deadline (settles when all targets are confirmed); web timestamp AC now measurable (mod 1000/60 into 17 × 1 ms bins, no bin > 20%, ≥ 8 bins). Also: calibration sign wording, pointerdown only on the defense button, PreRoll as Open sub-state, skipped-tick events, cut-in before playbackAnchor, TRACK_DISPLAY_SCALE semantics, SAT_BEAM_DELAY lower bound > EARLY_LOCK max, CPU bands ±0.8/1.4/1.8/1.8 shared with CPU AI Rule 17, Hit Feel Rule 12 neutral effect, Damage Rule 14 wording, Input DefenseResults naming, registry referenced_by, aiming.md cross-ref.
Carried to Items review: Position Swap UseItem target field; Earth Wall barrel azimuth not in MatchState; teleport landing OffStage check.
Reviewed-Content-Hash: design/gdd/defense-timing-judgement.md fbd903d3b1e81a2ba306ab9fc72185289446bdb9
Reviewed-Content-Hash: design/registry/entities.yaml 033a024425c1fcf4f02026ef935f58c58091b5dc
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43

- [CASCADE 2026-11-23/24 from Special Gauge review] Special cut-in `cutInMs` (600 for a special Fire, else 0) plays before playbackAnchor and is added to the deadline (Rules 9, 13, F2; AC refTick 180 special → 5,820 ms). Cross-ref Special Gauge Rules 5–6.
