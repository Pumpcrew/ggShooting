# Review Log — information-visibility.md

## Review — 2026-11-12 — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: L
Specialists: none (lean)
Blocking items: 3 | Recommended: 2
Summary: "보내지 않음으로 강제" 원칙과 분류표는 타당하다. 그러나 Self 등급이 분류표에만 반영되어 본문·UI·AC 여러 곳이 딜레이를 Team으로 적고 있고, 매치 종료 공개 범위가 Rule 9와 다른 곳에서 모순되며, 포신 방향이 MatchState 밖인지 ViewFor 안인지 모호하다.
Prior verdict resolved: First review
Findings:
- [BLOCKING] Summary / Rules 1·5 / Interactions / Dependencies / Formulas / UI / AC Rules 1–3: 딜레이를 Team으로 표기(분류표·Turn Delay는 Self)
- [BLOCKING] States / Edge Cases / AC Rule 9: "종료 시 전부 공개"가 Rule 9의 딜레이 예외와 모순
- [BLOCKING] Rules 4·7 / AC: 포신 방향이 MatchState 밖 vs ViewFor 포함, CPU·로컬 매치의 출처 미정
- [RECOMMENDED] Rule 3 / Formulas: 0.1° 포신 동기화로 적의 각도·방위 숫자가 사실상 공개 — 결정 필요
- [RECOMMENDED] Formulas barrel_sync_quantize: 방위 범위 −180–180 vs Aiming 0.0–359.9
Reviewed-Content-Hash: design/gdd/information-visibility.md 1722afaad757f90ba1a189eaa6399c73d4baac22
Reviewed-Content-Hash: design/registry/entities.yaml 2d77adf93e0163887add91f41bbf4ae69a2e9b80
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md 31ff61b0909928cf16262ab3cd57a88b807f552e
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 57804e51b024a2c504816fa5d3cf4548ce9716fa
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 241cc21328bc812ce84ff074e9b3a29798881d76
Reviewed-Content-Hash: design/gdd/aiming.md 803b722f07b36ead407978c7d2cbfab2e620b234

## Revision — 2026-11-12 — blockers addressed (awaiting re-review)
- [FIXED] 딜레이 = Self로 본문·표·UI·AC 통일, "Four classes"
- [FIXED] 매치 종료 공개: 딜레이 값·비용·할인은 Self 유지로 상태 표·Edge Case·AC 통일
- [FIXED] 포신 방향: 권위의 presentation-sync 저장소(MatchState 밖), CPU·로컬 출처 명시, ViewFor에 병합
- [FIXED] 사용자 결정: 적에게는 포신 1° 단위, 아군 0.1° (레지스트리 barrel_sync_quantum_enemy 추가); 방위 범위 0.0–359.9
- [OPEN] 리플레이 재시뮬레이션과 Self 딜레이의 충돌 → Replay GDD

## Review — 2026-11-12 (re-review) — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: L
Specialists: none (lean)
Blocking items: 1 | Recommended: 3
Summary: 지난 블로킹 3건(Self 딜레이 통일, 종료 시 공개 범위, 포신 저장소)은 모두 해결되었다. 그러나 코어 개정으로 MatchState에 들어간 지형 높이맵 등이 Rule 3 분류표에 없어, Rule 1에 따라 Authority-only가 되고 AC Rules 1–3의 빌드 검사가 실패한다.
Prior verdict resolved: Yes
Findings:
- [BLOCKING] Rule 3 / AC Rules 1–3: 분류표에 지형 높이맵·경기장 경계·phase·lastActedTurn·필드 슬롯 상태·아이템 사용 플래그·지난 파워 눈금 없음(Terrain Rule 12는 Public)
- [RECOMMENDED] Overview: 등급을 3개로 서술(Rule 1은 4개)
- [RECOMMENDED] Formulas public_turn_order: lastActedTurn 범위 ≥ 0 vs 초기값 −1
- [RECOMMENDED] Rule 3: 적 cpuTier Team vs 로컬 로비에서 플레이어가 적 티어를 직접 설정(Menus Rule 4a)
(해시 미기록 — 리뷰한 문서를 같은 세션에서 바로 수정했으므로 다음 /design-review는 전체 재리뷰를 수행해야 함)

## Revision — 2026-11-12 (after re-review) — blockers addressed (awaiting re-review)
- [FIXED] Rule 3 분류표에 8행 추가(지형·경계 Public, 상태·설정 Public, lastActedTurn Public, 필드 슬롯 상태 Public, 아이템 사용 플래그, 판정 전 피해 숫자 미전송, 지난 파워 눈금 Self), AC 추가
- [FIXED] Overview 4등급, lastActedTurn ≥ −1, cpuTier 로컬 로비 예외 명시
- [FIXED] Rule 4 저장소 초기값 = Match Setup Rule 9, Rule 6 턴별 메시지 = ViewFor + 뷰 해시 + 지형 해시 + 이벤트(코어 Rule 10)
- [OPEN] 리플레이 재시뮬레이션과 Self 딜레이의 충돌 → Replay GDD (변동 없음)

## Review — 2026-11-13 (re-review 2) — Verdict: APPROVED
Review mode: lean · Workflow: standard
Scope signal: L
Specialists: none (lean)
Blocking items: 0 | Recommended: 0
Summary: 11-12 재리뷰의 블로킹(분류표 누락)과 권장 3건이 모두 반영되어 코어 Rule 3의 모든 MatchState 필드에 등급이 있다. 리뷰 중 코어에 추가된 `scalingN`을 설정 행(Public)에 넣었다. 같은 세션이 수정과 리뷰를 모두 했으므로, 의존 문서(코어·매치 설정)가 Approved될 때 교차 사실을 다시 확인할 것. 열린 항목: 리플레이 vs Self 딜레이(Replay GDD).
Prior verdict resolved: Yes
Findings:
- none
Reviewed-Content-Hash: design/gdd/information-visibility.md 0ec19b09105984eaa4d11582d93e374246b34118
Reviewed-Content-Hash: design/registry/entities.yaml fb40b56c9fdbe0cb8b1aff60ee6008cc3ea6112a
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: design/gdd/deterministic-simulation-core.md d87b242ca5ecfab5da4b4889bcfb16cc2aaa06f1
Reviewed-Content-Hash: design/gdd/match-setup-roster.md 9a3b3764a027fa350f6e7ff4e8a7797309a8a979
Reviewed-Content-Hash: design/gdd/turn-delay-economy.md 241cc21328bc812ce84ff074e9b3a29798881d76
Reviewed-Content-Hash: design/gdd/aiming.md 803b722f07b36ead407978c7d2cbfab2e620b234
Reviewed-Content-Hash: design/gdd/destructible-terrain.md 37be8c9bc6b264824e775270db63639602f10ba5
Reviewed-Content-Hash: design/gdd/items.md b3fcca9458ad8daa4bb0cd58ee2b2e43d02ad59f
Reviewed-Content-Hash: design/gdd/menus-local-lobby.md 9d97aa64ddb230559a7b723a3a70ab72dac7bb8c

## Revision — 2026-11-16 — cross-document rename (no rule change)
- Rule 3 table: "turn limit" → "rounds completed, round limit" (core Rule 8 now counts rounds, user decision 2026-11-13); controller kind gains "target"; Edge Case wording "round limit". Status kept Approved; the next /design-review of this GDD will see the changed hash and re-review.

## Revision — 2026-11-16 (re-review 5 of core) — cross-document fix
- Rule 2 and Rules 1–3 AC: names and cpuTier reach a recipient through Match Setup's roster projection; ViewFor + roster projection together hold the Public/Team rows (core Rule 11). Status kept Approved; the next review will see the changed hash.
