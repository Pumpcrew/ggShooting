# Settings & Accessibility — Review Log

## Review — 2026-12-01 — Verdict: NEEDS REVISION
Scope signal: M
Specialists: ux-designer, accessibility-specialist, ui-programmer, qa-lead
Creative director verdict: NEEDS REVISION (not MAJOR — direction sound, references stale after the 11-30/12-01 rewrites of HUD, Hit Feel, Audio, Camera, Menus)
Blocking items: 8 | Recommended: 9

Blocking (merged): B1 in-match entry path via gear (no PauseReason, resume target, online MISS risk); B2 storage key vs HUD deviceClass, judge offset device-local; B3 no settings@v1 schema / migration / clamp / blocked detection; B4 application-timing exceptions incomplete; B5 reduce-motion set misses parry stop, camera fade + yaw cap, cut-in 3 levels, sliders while on; B6 Rule 1 refs/items (rotation sensitivity undefined, cut-in levels, language owner); B7 high-contrast trajectory has no values; B8 untestable ACs (canonical list, numeric contrast, subtitle AC with subtitles OFF + Audio Rule 8 list).

- [DECISION 2026-12-01] Gear in match: local / practice / tutorial pause with a new cause `Settings` and resume on close; online never pauses and the settings window auto-closes when my judgement track or my turn starts
- [DECISION 2026-12-01] Storage scope: HUD layout, HUD scale and text size per HUD deviceClass (phone / standard); judge offset (and graphics quality) device-local, not account-synced
- [DECISION 2026-12-01] Reduce motion: individual effect settings greyed while on; cut-in becomes short (300 ms), not off
- [DECISION 2026-12-01] Turn-time accessibility: "턴 시간 넉넉히" ×1.5 for Local CPU matches only (practice has no timer); never online/ranked

### Revision (2026-12-01)
- [FIXED] Rule 1 rewritten as the canonical item table (ID, range/step, default, timing, scope, in-match lock, owner); Rule 3a settings-screen keyboard/focus; Rule 4 timing table; Rule 5 locks; Rule 5a settings@v1 (scopes, clamp, unknown keys, write-read-back detection); 5b reset excludes accessibility + judge offset; 5c entry table; Rules 6–11 numeric contrast, text-size scope/overflow, reduce motion (F2), 9a photosensitivity notice, 10 subtitles + always-on signals = Audio Rule 8, 11 high contrast values, 11a turn time; F1–F3; Player Fantasy; Tuning Knobs; ACs.
- Cascades: Menus Rule 8 cause `Settings`, Rule 3b photosensitivity; Input Rule 6a online auto-close + local pause, ROTATE_DEG_PER_CM / ROTATE_KEY_DEG_PER_S; DTJ Rule 11 device-local + practice track outside match; Hit Feel Rule 18 cut-in short under reduce motion; Audio Rule 1 volume composition, Rule 8 auto-fire warning tick; Camera Rule 9 ref; Match Setup `turnTimePct` + code 15; core Rule 4a turnTickMax; Aiming Rule 8; HUD Rule 6; Items V/A icon shape; registry turn_time_extended_pct.
- Round 1 (ux-designer, accessibility-specialist, ui-programmer, qa-lead): FAIL ×4 — auto-fire / warning ticks still fixed (1,710 / 1,770) in HUD Rule 11 and Aiming Rule 8; HUD lacked deviceClass names; minor text mismatches.
- [FIXED] Aiming Rule 8 / F / AC autoFireTick = TURN_TICK_MAX − 30; HUD Rules 6, 11 + tables + ACs per-match; HUD Rule 1d deviceClass phone | standard, Rules 18–19 per class; Settings Rule 10 visual cue per Audio Rule 8, photosensitivity text canonical, load clamp-then-round, storage-failure detection on the backing store, turn-time ACs; Menus Rule 9 marker; Audio AC 2,610.
- Round 2: PASS ×4.
- Verdict: APPROVED 2026-12-01.

- Commit: 11645df
