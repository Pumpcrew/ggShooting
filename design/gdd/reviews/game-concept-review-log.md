# Review Log — game-concept.md

## Review — 2026-11-12 — Verdict: NEEDS REVISION
Review mode: lean · Workflow: standard
Scope signal: XL
Specialists: none (lean)
Blocking items: 3 | Recommended: 5
Summary: 핵심 판타지·기둥은 프로토타입으로 검증되어 방향은 견고하다. 다만 팀전(4:4) 확장에서 매치 시간, 체력·피해 비율, 빈 턴 문제의 세 가지 내부 불일치가 생겨 시스템 분해 전에 해결해야 한다.
Prior verdict resolved: First review
Findings:
- [BLOCKING] Core Identity / Combat Rules: 매치 시간 10~30분 vs 1인당 25턴×인원(4:4=200턴, 약 33~50분) 불일치
- [BLOCKING] Combat Rules: 4:4 체력 625 vs 고정 피해×10 → 필살기 한 방 즉사(타이탄 550, 노바 최대 840), Pillar 5와 충돌
- [BLOCKING] Pillars / Open Questions: 4:4에서 방어 창이 "피격 시에만" 열려 Pillar 2(No Idle Turn)가 성립하지 않음
- [RECOMMENDED] MVP Definition: 16~24주 일정 낙관적(캐릭터 3D 파이프라인 미검증)
- [RECOMMENDED] Visual Identity Anchor: 사람 파일럿 제작 수단 없음(SolidCraft=CAD)
- [RECOMMENDED] Core Identity: 랭크 티어 미정의(매칭·CPU 난이도가 의존)
- [RECOMMENDED] Combat Rules: 바람 45% 변경과 연속 턴의 상호작용 검증 필요
- [RECOMMENDED] Flow State Design: 조준 학습 보조(첫 명중 3~4턴)
Reviewed-Content-Hash: design/gdd/game-concept.md 6b83b94a33fa4e4c066a00ac37fbc6ba06f1a288
Reviewed-Content-Hash: design/registry/entities.yaml dfeacb02917f751cb1dfd88cf490c7ec3d8d2d0f
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: prototypes/vector-duel-concept/REPORT.md 823c6e7f2f2e18df2997dcadbf254d5ba56f7795

## Revision — 2026-11-12 — blockers addressed (awaiting re-review)
- [FIXED] 매치 시간 vs 턴 수: 총 턴 = 50 + 10×(인원−2) (4:4 = 110턴, 약 25~30분)
- [FIXED] 4:4 체력·피해 비율: 피해 배율 = 20 ÷ 인원 (모든 모드 격파 공격 수 동일)
- [FIXED] Pillar 2 빈 턴: 다른 참가자 턴에 다음 턴 조준 미리 준비(이동·발사 제외)

## Review — 2026-11-12 — Verdict: APPROVED
Review mode: lean · Workflow: standard
Scope signal: XL
Specialists: none (lean)
Blocking items: 0 | Recommended: 5
Summary: 직전 리뷰의 블로킹 3건이 모두 해소되었다. 체력 5000÷N과 피해 배율 20÷N으로 모든 모드에서 격파 공격 수가 약 9발로 같고(1:1 2500/280, 4:4 625/70), 총 턴 50+10×(N−2)는 짝수 인원 2/4/6/8에서 50/70/90/110턴으로 매치 약 10~30분과 맞는다. 권장 5건은 각 시스템 GDD·/art-bible로 이관.
Prior verdict resolved: Yes
Findings:
- [RECOMMENDED] MVP Definition: 16~24주 일정 낙관적(캐릭터 3D 파이프라인 미검증)
- [RECOMMENDED] Visual Identity Anchor: 사람 파일럿 제작 수단 없음(SolidCraft=CAD) → /art-bible
- [RECOMMENDED] Core Identity: 랭크 티어 미정의 → 랭크 GDD
- [RECOMMENDED] Combat Rules: 바람 45% 변경과 연속 턴·조준 준비의 상호작용 → 턴 딜레이/바람 GDD
- [RECOMMENDED] Flow State Design: 조준 학습 보조 → 튜토리얼/카메라 GDD
Reviewed-Content-Hash: design/gdd/game-concept.md 1837a41e1e1ecd6d555be655b0b63adc0cee55d6
Reviewed-Content-Hash: design/registry/entities.yaml dfeacb02917f751cb1dfd88cf490c7ec3d8d2d0f
Reviewed-Content-Hash: .claude/skills/design-review/SKILL.md a63d8fba9b7142eeb43791f061e2e1533c429b43
Reviewed-Content-Hash: prototypes/vector-duel-concept/REPORT.md 823c6e7f2f2e18df2997dcadbf254d5ba56f7795
