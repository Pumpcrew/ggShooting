# 경기장 & 레벨 (Arena & Level)

> **상태 (Status)**: Approved (2026-11-30 — first review 2026-11-26 NEEDS REVISION; 3 reduced-scope rounds 2026-11-30)
> **작성 (Author)**: user + Claude (level-designer review — 레벨 디자인은 사용자가 Claude에게 위임, 2026-11-12)
> **최종 수정 (Last Updated)**: 2026-11-26
> **최종 검증 (Last Verified)**: 2026-11-26
> **언어**: 한국어
> **구현 기둥 (Implements Pillar)**: Pillar 4 (Readable Chaos), Pillar 1 (Skill Decides), Pillar 5 (Comeback Window)

## Summary (요약)

경기장은 **하늘에 떠 있는 정사각형 전투 플랫폼**이다. 지형은 높이맵(256 m × 256 m, 1 m 격자)이고,
가장자리는 끝없는 낭떠러지라 밖으로 떨어지면 탈락한다. 경기장 데이터는 높이맵, 팀 시작 구역, 대체 시작 위치,
필드 효과 구역·슬롯, 테마로 이루어지며, **두 팀에게 완전히 점대칭**이다(팀 1 값은 로더가 팀 0 값에서 만든다).
빌드 때 검증기가 공정성(대칭·도달성·가장자리 등)을 확인하고, 경기장 내용 해시가 리플레이를 지킨다.
MVP 경기장은 1개 — **"잔해 분지"**(양쪽 고지대, 가운데 분지, 높고 짧은 중앙 능선과 그 양 끝의 경사로).

> **빠른 참조** — 계층: `Gameplay` · 우선순위: `MVP` · 핵심 의존: `Match Setup & Roster, Field Effects, Destructible Terrain, Ballistics`

## Overview (개요)

포트리스의 맵은 지형 자체가 전략이다: 높은 곳이 유리하고, 언덕 뒤에 숨고, 상대 밑을 파서 떨어뜨린다.
VECTOR DUEL의 경기장도 같은 역할을 하되, 3D라서 "측면 각"과 "방위"가 더해진다. 세계관(먼 미래)에 맞춰
경기장은 **궤도 도시 잔해 위에 띄운 전투 플랫폼**이다 — 가장자리 낭떠러지(장외 탈락)가 자연스럽고, 아래로
구름과 도시 불빛(비발광 저명도 점 — Art Bible §6)이 보여 배경이 낮은 채도로도 깊이감을 준다(컨셉 Visual Anchor 1). 이 GDD는 경기장 데이터 형식,
공정성·검증 규칙, 높이 기준, MVP 경기장 설계, 그리고 출시 경기장 20개의 계획을 정한다(사용자 결정 2026-11-12, 2026-11-26).

## Player Fantasy (플레이어 판타지)

"이 판은 이렇게 푼다." 첫 턴에 능선을 보고 높게 넘길지, 능선 끝으로 돌아 측면에서 칠지 고른다. 매치가 진행되며
능선이 깎이고 크레이터가 생겨, 같은 맵도 판마다 다른 전장이 된다. 어느 팀에서 시작해도 똑같이 공정하다.

## Detailed Design (상세 설계)

### Core Rules (핵심 규칙)

**데이터 형식**

1. **경기장 데이터 = 높이맵 + 정의 파일 (`schemaVersion` 1).**
   - **높이맵:** 257 × 257 정점, **원시 배열 `.r16`(uint16 little-endian)** — 이미지 가져오기(sRGB 변환·압축)는 쓰지 않는다.
     값 = 높이(cm, Destructible Terrain Rule 1), 0–6,000. **축 규약:** 정점 (i, j)는 월드 `x = i − 128`, `z = j − 128`(m); 파일 순서는
     `index = i × 257 + j`(i가 바깥 루프 — 코어 F6 (8)의 row-major와 같다). `GRID_SIZE` 257, `CELL_SIZE` 1 m, 영역 x, z ∈ [−128, 128]은 **전역 상수**다
     (Destructible Terrain F1의 `x0, z0` = −128); 다른 값의 경기장은 검증기가 거부한다.
   - **정의 파일(JSON):**

     | 필드 | 타입 | 단위·범위 | 필수 | 설명 |
     |---|---|---|---|---|
     | `schemaVersion` | int | 1 | 예 | 형식 버전 |
     | `arenaId` | string | `[a-z0-9_]+` | 예 | 고유 ID |
     | `kind` | enum | `Arena` / `Training` | 예 | 검증 프로필(Rule 9a) |
     | `name`, `theme` | string | — | 예 | 이름·테마 키(아트) |
     | `fieldBaseY` | int | cm, 0–6,000 | 예 | 필드 꼭대기 기준 높이(Rule 3) |
     | `startZone0` | rect int | cm, (xMin, xMax, zMin, zMax) | 예 | 팀 0 시작 구역(팀 1은 로더가 점대칭으로 만듦) |
     | `alternates0` | (x, z) int × 4 | cm | 예 | 팀 0 대체 시작 위치(팀 1은 점대칭) |
     | `practiceOrigin`, `practiceForwardDeg` | (x, z) int, int | cm; deg 0–359(0° = +X, 90° = +Z) | 예 | 연습 모드 시작점·정면(Practice Mode Rule 3, F1 `f`와 같은 단위) |
     | `fieldZone` | rect int | cm, 원점 대칭이어야 함 | 예 | 필드 효과 구역(xMin = −xMax, zMin = −zMax) |
     | `fieldSlots` | enum[] | `Tornado` / `Amplifier` | 예 | 슬롯 순서 = 추첨 순서·`FieldPlace` 번호 |
     | `fixedFields` | {slot, x, z, spin}[] | cm(10 cm 배수 — 필드 중심은 데시미터 정수, Field Effects F4), spin ±1 | `Training`만 | 고정 필드(Tutorial Rule 8 강좌 B) |
     | `holeMask` | 257 × 257 비트(별도 파일) | 1 = 구멍 | 아니오 | 장외 취급 칸(Rule 4) |

     최대 높이는 경기장 필드가 아니라 전역 상수 `ARENA_MAX_HEIGHT`(Rule 3)이다. 카메라 기본값은 두지 않는다(Camera F3가 탱크 배치로 자동 맞춤).
     **단위 변환:** 정의 파일의 cm 정수는 로더가 `(float)cm / 100f`(float32 m)로 바꿔 쓴다(시작 구역·대체 위치·`practiceOrigin`·`fieldZone`).
     `fixedFields`는 `qx = cm / 10`(데시미터 정수)으로 바꿔 Field Effects F4 값으로 쓴다 — 10 cm 배수가 아니면 `ARENA_FORMAT`.
1a. **경기장 내용 해시.** 데이터를 구울 때 높이맵 바이트 + `holeMask` + 정의 파일의 정규화 JSON(키 정렬, 공백 없음)으로 64비트
    `arenaContentHash`(코어 해시 함수, F6)를 만든다(정의 파일 중 `name`·`theme`는 표시 전용이라 해시에서 뺀다 — 이름만 고쳐도 리플레이가 유지된다).
    **검증 캐시:** V04 결과는 Ballistics 상수(`power_to_speed`, `g_base`, `pivot_offset_y`, `barrel_length`, `tank_hit_radius`, `tank_hit_center_y`)에도 달려 있으므로, 빌드는
    `arenaContentHash` + 이 상수들의 튜닝 해시를 검증 캐시 키로 쓰고, 튜닝 값이 바뀌면 모든 경기장의 V04·V04b를 다시 돌린다. 매치 설정과 리플레이에 `arenaId`와 함께 저장하고, 로드할 때 다르면 거부한다
    (경기장을 고친 뒤 옛 리플레이가 조용히 다르게 재현되지 않게). 온라인 데이터 해시 확인에도 넣는다(Technical Setup).
1b. **코어 경계 값.** 코어 canonical bytes의 "arena bounds i32 × 6"(코어 F6 (4))은 mm 단위 `(xMin −128,000, xMax 128,000, zMin −128,000,
    zMax 128,000, yMin = KILL_Y −20,000, yMax = ARENA_MAX_HEIGHT 60,000)`이다(전역 상수라 경기장마다 같다). `yMax`는 지형 높이 상한이며
    탄의 천장이 아니다 — 탄은 60 m 위로도 날 수 있고, 탄의 종료 조건은 Ballistics Rules 6d, 9만 따른다.
2. **좌표 기준.** 팀 0은 −X(서쪽), 팀 1은 +X(동쪽)에서 시작한다. 높이 0 = 기반암(Destructible Terrain Rule 2).
3. **높이 기준값.**
   - 기반암 0 m. 탱크가 설 수 있는 곳의 지면은 기반암보다 `MIN_SOIL_DEPTH`(8 m) 이상 높아야 한다(시작 구역·대체 위치·`practiceOrigin`은 필수).
   - 최대 높이 `ARENA_MAX_HEIGHT`(60 m) — 지형 성형(흙 쌓기)도 이 위로 못 올림(Destructible Terrain Rule 4).
   - `fieldBaseY`: 필드 효과 원기둥 **꼭대기의 기준 높이**(꼭대기 = `fieldBaseY + h`). 원기둥에는 아래 경계가 없다(Field Effects Rules 5, 11). 보통 분지 바닥 높이.
4. **장외.** 높이맵 영역 밖은 낭떠러지다. 영역 안의 **구멍**은 `holeMask`로만 표시한다(MVP 경기장에는 없음; 구멍 정점의 높이값은 0으로 저장).
   높이 0은 기반암이며 구멍이 아니다 — 기반암은 뚫리지 않는다. 탄의 장외 종료는 Ballistics Rules 6d, 9를 따른다(`KILL_Y` −20 m 아래, 또는 가장자리에서
   `OOB_MARGIN_M` 40 m를 넘고 그 축에서 바깥으로 움직이며 바람도 바깥일 때).

**공정성**

5. **대칭.** 모든 `Arena`는 중심(0, 0)에 대해 **점대칭**이다: 높이 `h[i][j] = h[256 − i][256 − j]`(정확히, 0 cm), `holeMask`도 같다. 팀 1 시작 구역·
   대체 위치는 로더가 팀 0 값에서 만들고, 필드 구역은 원점 대칭으로만 정의되므로 위치형 데이터의 비대칭은 생길 수 없다. 바람·필드 배치는 무작위지만 같은
   분포에서 나오므로 공정하다.
6. **도달성.** 각 팀 시작 구역·대체 위치의 모든 표본점에서 상대 시작 구역 중심(과 상대 대체 위치 각각)으로 **지형에 막히지 않고 닿는 조준이 하나 이상**
   있어야 한다(F2 reachability_check — 바람 0, 필드 없음, 기본 무기 speedMul 1·gMul 1, 초기 지형). 이 보장은 **무풍·기본 무기 기준**이다: 맞바람이나
   사거리가 짧은 무기에서는 시작 직후 닿지 않을 수 있다(그런 무기의 허용 여부는 Character & Weapon Archetypes Rule 3a 검증). 분석식 참고값:
   평지 최대 사거리 `RANGE_MAX` 180 m(파워 100·45°). 추가로 **최대 교차 거리**(F5 `max_cross_distance`)가 `RANGE_MAX` 이하여야 한다(V04b) — MVP 175.3 m.
   F2는 정해진 표적점만 보므로, 구역 모서리끼리의 거리는 F5가 따로 막는다.
7. **가장자리 여유.** 시작 구역·대체 위치는 경기장 가장자리에서 `ARENA_EDGE_MARGIN_M`(40 m) 이상 떨어진다.
8. **겹침 금지.** `holeMask` 칸은 시작 구역·대체 위치·`practiceOrigin` 반경 `TANK_CLEARANCE` 3 m 안에 없다. 필드 구역은 시작 구역과 겹치지 않고,
   대체 위치는 필드 구역에서 그 경기장 필드 슬롯의 최대 r + 3 m보다 멀다.

**검증 (빌드 시 자동, 실패하면 빌드 거부 — 런타임은 검사하지 않고 해시만 확인)**

9. **검증기 표.** 경사는 **정점과 4방향 이웃(대각선 제외)의 정수 높이 차 `|Δh|`(cm, 이웃 간격 1 m)** 로 판정한다(Tank Movement와 같은 높이 차 기준). 각도 상한은
   빌드 전에 cm 정수 상한으로 바꿔 쓴다: 20° → `|Δh| ≤ 36 cm`(tan 20° × 100 = 36.4의 내림), 60° → 173 cm, 85° → `|Δh| ≤ 1,143 cm`(1,143.0의 내림). 검증기는 정수만 비교한다.

   | ID | 검사 | 통과 조건 | 오류 코드 |
   |---|---|---|---|
   | V01 | 형식 | `schemaVersion` 1, 257 × 257, 축 규약, 필수 필드 | `ARENA_FORMAT` |
   | V02 | 높이 범위 | 모든 정점 0 ≤ h ≤ 6,000 cm | `ARENA_HEIGHT` |
   | V03 | 대칭(Rule 5) | 높이·`holeMask` 정확히 일치, 필드 구역 원점 대칭 | `ARENA_SYMMETRY` |
   | V04 | 도달성(Rule 6, F2) | 모든 표본점·쌍에서 해 존재 | `ARENA_REACH` |
| V04b | 교차 거리(Rule 6, F5) | `max_cross_distance ≤ RANGE_MAX`(180 m) | `ARENA_REACH` |
   | V05 | 가장자리(Rule 7) | 시작 구역·대체 위치 ≥ 40 m | `ARENA_EDGE` |
   | V06 | 흙 깊이(Rule 3) | 시작 구역·대체 위치·`practiceOrigin` 정점 h ≥ 800 cm | `ARENA_SOIL` |
   | V07 | 시작 구역 경사 | 시작 구역 사각형에서 수평 거리 ≤ 3 m인 정점과 대체 위치 반경 3 m 정점의 4방향 `|Δh|` ≤ 36 cm(20°) | `ARENA_START_SLOPE` |
   | V08 | 가장자리 턱 | 고리 = `i` 또는 `j` ∈ {0–3, 253–256}인 정점; 각 정점과 **바깥 방향 이웃**(i ≤ 3이면 i − 1, i ≥ 253이면 i + 1, j도 같음; 모서리 정점은 두 방향 모두; 영역 밖 이웃은 없음)의 `|Δh|` ≤ 1,143 cm(85° — 주행으로 어디서나 장외에 나갈 수 있음, Tank Movement Rule 11) | `ARENA_EDGE_LIP` |
   | V09 | 대체 위치 간격 | 팀 안 서로 ≥ 20 m, 상대 시작 구역·대체 위치에서 > 10 m(Match Setup Rule 8) | `ARENA_ALT_SPACING` |
   | V10 | 겹침(Rule 8) | 구멍·필드 구역·대체 위치 조건 | `ARENA_OVERLAP` |
   | V11 | 필드 구역 정합 | 필드 구역 + 토네이도 최대 r ≤ 128 m(Ballistics Rule 6d) 그리고 가장자리에서 40 m 이상 안쪽 | `ARENA_FIELD_EDGE` |
   | V12 | 필드 수용력 | 슬롯 j마다 `A_excl = 8·π(r_j+3)² + Σ_k≠j 2·π(r_j+r_k+FIELD_GAP)² + π(2r_j+FIELD_GAP)²`, `(A_excl / A_zone)⁶⁴ ≤ 10⁻⁶`(유효 비율 ≥ 19.4%) | `ARENA_FIELD_CAPACITY` |
   | V13 | 연습 원점 | `practiceOrigin`이 팀 0 시작 구역 안, Practice Mode Rule 5 (a)(b) | `ARENA_PRACTICE_ORIGIN` |
   | V14 | 내용 해시 | `arenaContentHash` 계산·기록 | `ARENA_HASH` |

9a. **검증 프로필.** `kind = Arena`는 V01–V14 전부. `kind = Training`(훈련장과 변형 — Tutorial Rule 8)은 V03(대칭)·V04(도달성)를 건너뛰고, V12(수용력)는
    **모든 슬롯이 `fixedFields`로 고정될 때만** 건너뛴다(고정되지 않은 슬롯이 하나라도 있으면 그 슬롯은 추첨되므로 V12를 적용 — Tutorial Rule 8 강좌 A는 수용력을 통과한다).
    `fixedFields`는 Field Effects Rule 10(가장자리·겹침)을 만족해야 한다(`ARENA_FIXED_FIELD`). `Training`은 Random·밴 목록에 들어가지 않는다.

**MVP 경기장: "잔해 분지 (Debris Basin)" — 설계 (사용자 결정 2026-11-26: 능선을 높고 짧게, 양 끝 경사로)**

10. **형태 — 높이 함수 `h(x, z)`(m, 정점에 구워 `floor(h × 100 + 0.5)` cm — 높이는 모두 양수라 half-up).** 서쪽 절반을 정의하고 동쪽은 점대칭이다. 단면 `hx(x)`(구간 선형):

    | 구간 | x (m) | 높이 | 경사 |
    |---|---|---|---|
    | 서쪽 끝 | −128 ~ −104 | 16 → 22 m(바깥이 낮음) | 14° |
    | **서쪽 고지대(팀 0 시작)** | −104 ~ −55 | 22 m | 0° |
    | 서쪽 비탈 | −55 ~ −30 | 22 → 12 m | 21.8° |
    | **분지 바닥** | −30 ~ 30 | 12 m | 0° |

    - **남북(z):** `|z| ≤ 90`이면 `hx(x)`, `|z| > 90`이면 `hx(x) + (16 − hx(x)) × (|z| − 90) / 38`(가장자리 쪽으로 16 m에 수렴, ≤ 9°).
    - **중앙 능선:** `h = max(바닥, ridge(x, z))`, `ridge(x, z) = min(rx(|x|), rz(|z|))`:
      `rx(a)` = 46 (a ≤ 4, 평평한 마루 8 m), `46 − (a − 4) × 34 / 8`(4 < a ≤ 12, 옆면 76.8°), −∞(a > 12);
      `rz(a)` = 46 (a ≤ 25), `46 − (a − 25) × tan 35°`(a > 25 — `|z|` ≈ 73.6에서 바닥 12 m와 만남). **양 끝 경사로 35°**는 Tank Movement에서 ×1 구간인
      40° 이하라 걸어서 넘을 수 있다. 옆면은 60°를 넘으므로 옆면으로 내려가면 낙하(Tank Movement Rule 7)다 — 넘어가려면 경사로를 쓴다(Edge Cases).
    - **바위 엄폐물(부분 엄폐):** 팀 0 쪽 3개, 시작 구역 **앞(동쪽)** 고지대 끝·비탈 머리에 중심 (−53, 0), (−53, −30), (−53, 30), 반경 5 m, 높이 +4 m
      (코사인 돔 `4 × (1 + cos(π d / 5)) / 2`를 바탕 높이에 더함); 팀 1은 점대칭. 바위 가장자리(x −58)는 시작 구역(x ≤ −62)에서 4 m 떨어져 V07의 3 m 띠
      밖이다. 돔 최대 경사 51.5°에 비탈 21.8°가 겹쳐도 정점 높이 차 최대 164 cm(58.6°) < 173 cm(60°)라 바위에서는 낙하가 없다. 낮게 날아오는 탄과
      직사 빔 일부를 막고, F2 도달성(V04)에는 영향이 없다(기준 하니스로 확인 — 373 표본 × 5 표적 모두 통과).
    - **설계 의도:** 고지대 중앙에서 상대 고지대 중앙으로는 **약 30° 이하의 낮은 사격이 능선에 막히고**(F2 기준 해는 31°부터), 더 높은 포물선은 넘는다. 능선이 짧아
      시작 구역 끝(z ≈ 40)에서 상대 대체 위치(z 30)로는 능선 경사로 위를 낮게 지나는 **측면 사선**이 열린다(F2 기준 23°부터) — 3D 방위 조준과 X/Z 축 시점 교차 검증이 첫 턴부터 필요하다(Pillar 1).
      능선은 파괴 가능 지형이라 깎이며 사선이 열린다(R 7 크레이터 4–6발로 마루가 고지대 높이까지 내려감 — Pillar 4·5).
11. **팀 시작 구역:** 팀 0 x ∈ [−78, −62], z ∈ [−40, 40]; 팀 1은 점대칭. 최대 교차 거리(F5) 175.3 m.
12. **대체 시작 위치(팀 0):** (−70, −30), (−70, −10), (−70, 10), (−70, 30); 팀 1은 점대칭(간격 20 m — V09).
12a. **연습 원점:** `practiceOrigin` (−70, 0), `practiceForwardDeg` 0(+X). 잔해 분지의 연습 표적은 능선 옆면(|x| ≤ 12, |z| < 73.6)에 놓을 수 없다(Practice Mode Rule 5 (e) 경사 검사).
13. **필드:** `fieldBaseY` = 12 m(꼭대기 — 토네이도 67 m, 증폭기 47 m). 슬롯: 0 = 토네이도, 1 = 증폭기. 필드 구역 x ∈ [−45, 45], z ∈ [−60, 60].
    크기는 Field Effects Rule 5 표(토네이도 r 7 h 55, 증폭기 r 9 h 35). 수용력: 증폭기 21.6%, 토네이도 36.9%(V12 통과).
14. **테마:** 궤도 잔해 위 플랫폼. 지면은 금속판·흙이 섞인 어두운 저채도 색, 가장자리 아래로 구름층. 탄 궤적·필드는 고채도 발광. 밤 하늘, 멀리 행성 고리.
14a. **훈련장(`kind = Training`):** 평평한 지면 12 m(능선·고지대 없음), 시작 구역·대체 위치·`practiceOrigin`은 MVP와 같은 값, 필드 구역 MVP와 같음.
     변형 2개: 지형 강좌(언덕·절벽, Tutorial Rule 8), 필드 강좌(`fixedFields` — 토네이도·증폭기 고정 좌표와 스핀, Tutorial Rule 8).

**출시까지 경기장 계획**

15. **출시 경기장 20개 (사용자 결정 2026-11-12, 2026-11-26: Alpha 전에 20개를 직접 제작, Craft 앱 사용).** 각 경기장은 지형 문제를 하나씩 던지며 모두 Rules 5–9를
    따른다. **제작 경로:** 지형 형상·아트는 Craft 앱(`/Applications/Craft` — SolidCraft로 지형 형상, TextureCraft·MaterialCraft로 지면 재질, LightCraft로 조명 등)으로
    만들고, 그 결과를 `.r16` 높이맵과 정의 파일로 **굽는(bake) 도구**를 거쳐 검증기(Rule 9)를 통과시킨다. 굽기 도구와 검증기는 **두 번째 경기장 전에** 자동화한다
    (경기장 수정 → 굽기 → 검증 → 해시가 한 번에). 구상안(이름은 가제):

    | # | 가제 | 지형 문제 |
    |---|---|---|
    | 1 | 잔해 분지 (MVP) | 높고 짧은 중앙 능선 — 높은 포물선·측면 사선 |
    | 2 | 협곡 | 좁고 긴 골짜기 — 측면 각, 방위 정밀 |
    | 3 | 계단 탑 | 높이 차가 큰 층 — 낙하·높이 우위 |
    | 4 | 섬 군도 | 깊은 도랑 위 얇은 흙 다리로 이어진 섬 — 다리를 파면 바닥 0 m 도랑(벽 > 85°)이 되어 고립 |
    | 5 | 평원 | 엄폐 없음 — 바람 읽기 위주 |
    | 6 | 쌍둥이 탑 | 가운데 높은 탑 두 개 — 탑 위 저격 vs 탑 무너뜨리기 |
    | 7 | 분화구 | 큰 원형 구덩이 둘레 — 구덩이로 떨어뜨리기 |
    | 8 | 안장 갑판 | 안장형 판 `h = c + a·x·z`(점대칭) — 위치마다 다른 기울기의 사선 |
    | 9 | 미로 벽 | 낮은 벽 격자 — 벽 파괴로 길 만들기 |
    | 10 | 얇은 판 | 흙이 얇은 지역(기반암 근처) — 크레이터가 금방 바닥에 닿음 |
    | 11 | 고원 계단 | 넓은 계단식 단 — 단 끝 절벽 |
    | 12 | 링 | 가운데가 빈 고리형 지형(바닥 낮음) — 둘레 이동전 |
    | 13 | 언덕 군락 | 작은 언덕 여러 개 — 숨기·드러내기 |
    | 14 | 중앙 산 | 경기장 가운데 큰 산 — 넘겨 쏘기, 산 깎기 |
    | 15 | 다리 하나 | 두 대지가 깊은 도랑 위 긴 흙 다리 하나로 연결 — 다리 쟁탈(파면 도랑) |
    | 16 | 가장자리 절벽 | `holeMask`로 낭떠러지가 시작 구역 근처까지 파고듦(40 m 규칙 안에서) — 장외 위협 |
    | 17 | 계곡 십자 | 십자 모양 골짜기 — 네 방향 측면 각 |
    | 18 | 부유 파편 | 높낮이가 다른 판 여러 장과 사이의 `holeMask` 틈 — 판 사이 장외 |
    | 19 | 폭풍 지대 | 넓은 평지 + 필드 슬롯 4(토네이도 2, 증폭기 2) — 필드 구역 약 120 × 160 m 이상(V12) |
    | 20 | 요새 | 양 팀 앞에 두꺼운 흙 방벽 — 방벽 깎기 공방 |

    단계별 수: MVP 1 · Vertical Slice 1(완성 품질) · **Alpha 20**(직접 제작) · 출시 20(폴리싱). 경기장을 고치면 `arenaContentHash`가 바뀌어 옛 리플레이는 거부된다(Rule 1a).
16. **경기장 선택 (사용자 결정 2026-11-12).** 친선전(사설 방)과 로컬 AI 대전에서는 **방장만** 경기장을 고른다(로컬 AI 대전은 기기 주인이 방장). 선택 목록 =
    사용 가능한 `Arena` 전부 + **"Random"**. 다른 참가자는 선택을 볼 수만 있다. 온라인 매칭(방장 없음)은 항상 Random. **온라인 매치는 밴픽 단계에서 각 팀이
    맵 1개를 밴한 뒤 방장이 남은 맵 중에서 고른다**(Ban/Pick Phase Rule 5) — 밴이 있으려면 사용 가능한 경기장이 3개 이상이어야 한다(2개 이하면 밴 단계를 건너뜀).
17. **Random.** "Random"이면 매치 설정을 만들 때 권위(서버, 로컬은 기기)가 사용 가능한 경기장 중 하나를 **균등 확률**로 고른다(F3). 직전 매치와 같은 맵이 나와도
    그대로 진행한다. 이 뽑기는 매치 시드와 별개다(경기장은 `Setup` 전에 정해져야 함 — Match Setup Rule 1). 난수원은 **주입 가능한 인터페이스**(`IArenaPicker`)이고,
    실제 빌드는 서버 암호학적 난수·로컬 기기 난수, 테스트는 시드 PRNG를 쓴다. 뽑힌 경기장은 로딩 화면에서 모두에게 공개되고, 매치 설정에 `arenaId`와
    `arenaContentHash`가 남는다.

### States and Transitions (상태와 전이)

경기장 데이터는 매치 중 바뀌지 않는다(지형 변화는 Destructible Terrain의 상태). 매치 `Setup`에서 읽고 지형 상태를 초기화한다.

### Interactions with Other Systems (다른 시스템과의 상호작용)

| 시스템 | 상호작용 |
|---|---|
| Deterministic Simulation Core | 경계 값(Rule 1b), 높이맵 canonical bytes, 해시 함수(`arenaContentHash`) |
| Destructible Terrain | 초기 높이맵, 영역(전역 상수), 최대 높이, 크레이터 |
| Match Setup & Roster | 시작 구역, 대체 시작 위치, 경기장 선택(`arenaId`, `arenaContentHash`) |
| Field Effects | 필드 구역·슬롯, `fieldBaseY`, 고정 필드(Training) |
| Ballistics | 경계·장외(Rules 6d, 9), 도달성 검사의 탄도(trial) |
| Tank Movement | 지형·경사 단계·낙하·가장자리 |
| Character & Weapon Archetypes | 무기 사거리 검증(Rule 3a) |
| CPU AI | 이동 후보·사선 판단(능선 픽스처 `Ridge`) |
| Camera System | 전체 시점 맞춤(F3), 축 시점 격자 |
| Practice Mode / Tutorial | `practiceOrigin`, 훈련장·변형 |
| Ban/Pick Phase / Menus & Local Match Lobby | 밴·선택 UI |
| 환경 아트 (Craft 앱) | 지형 형상·재질·조명, 굽기 도구 |

## Formulas (공식)

### F1 — point_symmetry_check

`symmetric ⇔ ∀ (i, j): h[i][j] = h[256 − i][256 − j] ∧ hole[i][j] = hole[256 − i][256 − j]`

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| h[i][j] | uint16 (cm) | 0–6,000 | 높이맵 | 정점 높이(i ↔ x, j ↔ z) |
| hole[i][j] | bit | 0–1 | `holeMask` | 구멍 |

**Output Range:** 참/거짓. 66,049 정점 비교.
**Example:** h[30][100] = 2,200(x −98, z −28), h[226][156] = 2,200 → 통과; 한쪽이 2,201이면 실패.

### F2 — reachability_check

시작 구역의 2 m 격자 정점(구역 꼭짓점 포함)과 대체 위치마다, 상대 표적점(상대 시작 구역 중심과 상대 대체 위치 4개)에 대해:

1. 사수 위치 = 표본점 `(x, H(x, z), z)`, 표적 구 중심 = `(tx, H(tx, tz) + TANK_HIT_CENTER_Y, tz)`(`TANK_HIT_CENTER_Y` 1.5 m, 반경 `TANK_HIT_RADIUS` 3 m).
   `azimuthTenths` = 표적을 향한 방위를 0.1°로 반올림한 정수.
2. 각도 `angleTenths` = 0, 10, …, 890(1° 간격)마다 **정수 `powerTenths` 이분 탐색**: `lo` = 50, `hi` = 1000; 술어 `far(p)` = trial의 기록이 표적 구이거나 착탄 수평
   거리 ≥ 사수–표적 수평 거리. `far(1000)`이 거짓이면 그 각도는 실패. `hi − lo > 1`인 동안 `m = (lo + hi) / 2`(정수 나눗셈), `far(m)`이면 `hi = m`, 아니면 `lo = m`
   (최대 10회). 끝나면 `hi`, `lo` 순서로 trial을 돌려 **기록이 표적 구(`Tank`)이면** 그 각도는 성공.
3. trial = 코어 trial 그대로(Ballistics Rules 2–10 — F1 방향, F2 포구 = 피벗 2.2 m + 포신 3.5 m·발사 검사, F3 semi-implicit Euler, 바람 0, 필드 없음, 기본 무기
   speedMul 1·gMul 1, 초기 지형). 표적 구는 가상 탱크 하나뿐이고 사수 자신의 구는 넣지 않는다.
4. 한 각도라도 성공하면 그 쌍은 통과. 빌드 시에만 실행한다.

**비용:** 쌍당 최대 90 각도 × 12 trial. 각도를 45°부터 바깥으로(45, 44, 46, …) 시도하고 첫 성공에서 멈추면 MVP는 쌍당 보통 12–40 trial이다(최악 1,865쌍 × 1,080 ≈ 200만 trial).
점대칭(V03 통과 후)이므로 팀 0 → 팀 1 방향만 검사한다 — 팀 1 → 팀 0 쌍은 같은 경로의 거울이다.

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| 표본 간격 | m | 2 | data file | 시작 구역 격자 |
| 각도 간격 | ° | 1 | data file | 0–89 |
| POWER_TO_SPEED, G | float | 0.6, 20 | Ballistics | 탄속·중력 |

| TANK_HIT_CENTER_Y, TANK_HIT_RADIUS | float | 1.5, 3.0 m | Ballistics | 표적 구 |
| powerTenths | int | 50–1000 | Ballistics F2 | 이분 탐색 변수 |

**Output Range:** 통과/실패와 실패 쌍 목록. MVP: 9 × 41 = 369 표본 + 대체 4 → 373 × 5 = 1,865쌍.
**Example (MVP, 기준 하니스 2026-11-30 — 위 절차를 float64로 돌린 참고값; 커밋 골든은 런타임 trial로 다시 만든다):**

| 쌍 | 해가 있는 최저 각도 (`powerTenths`) | 그 아래 |
|---|---|---|
| (−70, 0) → (70, 0) 중앙 | 31° (923), 32° (898) | 0–30° 해 없음(능선 마루 46 m에 막힘) |
| (−70, 30) → (70, 30) | 27° (958) | 26° 이하 해 없음 |
| (−62, 40) → (70, 30) 측면 | 23° (998), 24° (958) … 29° (890) | 22° 이하는 파워 1000으로도 짧음(사거리 한계) |

MVP 전체 V04: 1,865쌍 모두 통과(실패 0).

### F5 — max_cross_distance

`max_cross_distance = max over 꼭짓점 a ∈ 팀 0 시작 구역(4개) ∪ 팀 0 대체 위치, b ∈ 팀 1 시작 구역(4개) ∪ 팀 1 대체 위치 of √((ax − bx)² + (az − bz)²)`(m, double)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| 시작 구역 꼭짓점 | (x, z) m | 영역 안 | data file | `startZone0`와 그 점대칭 |
| 대체 위치 | (x, z) m | 영역 안 | data file | `alternates0`와 그 점대칭 |
| RANGE_MAX | m | 180 | registry `range_max_flat_m` | 비교 상한 |

**Output Range:** 0–362 m. 사각형 사이 거리의 최댓값은 꼭짓점 쌍에서 나오므로 꼭짓점만 본다. V04b, Character & Weapon Archetypes Rule 3a(주무기 사거리), Ballistics 튜닝 제약(`RANGE_MAX`)이 이 값을 쓴다.
**Example:** MVP (−78, −40) ↔ (78, 40): √(156² + 80²) = 175.3 m → 통과. 구역을 z ±60으로 넓히면 √(156² + 120²) = 196.8 m → `ARENA_REACH`.

### F3 — random_arena

`arenaId = enabled[picker.Next(len(enabled))]`(`IArenaPicker` — 실제: 서버 암호학적 난수·로컬 기기 난수, modulo 편향 없는 거부 샘플링; 테스트: 시드 PRNG)

**Variables:**
| Variable | Type | Range | Source | Description |
|----------|------|-------|--------|-------------|
| enabled | list | 1–20 | data file | 사용 가능한 `Arena` 목록(밴 뒤 남은 목록) |

**Output Range:** 각 경기장 확률 1/len(enabled)(20개면 5%).
**Example:** 20개 중 7번째 → "분화구".

### F4 — soil_depth_check

`∀ 시작 구역·대체 위치·practiceOrigin 정점: h ≥ MIN_SOIL_DEPTH (800 cm)`

**Output Range:** MVP 고지대 2,200 cm → 통과(필살기 크레이터 R 12 m로 파도 기반암까지 10 m 여유).
**Example:** 고지대 22 m, 기가 임팩트 직격 → 바닥 10 m.

## Edge Cases (예외 상황)

- **능선이 완전히 깎임**: 분지가 평평해지면 바람·필드 위주 전투가 된다 — 의도된 매치 후반 변화.
- **능선 옆면으로 내려감**: 옆면 76.8° > 60°라 낙하(Tank Movement Rule 7, 피해)다. 능선을 넘어가려면 양 끝 경사로(35°)를 쓴다; CPU는 낙하 예상 후보를 제외한다(CPU AI Rule 10).
- **고지대 가장자리 아래 파기**: 고지대 끝 비탈이 깎여 절벽이 생길 수 있다 — 절벽 낙하는 Tank Movement 규칙.
- **4:4에서 시작 구역 혼잡**: 16 × 80 m 구역에 4대 — 10 m 간격으로 충분(Match Setup AC 참조).
- **필드가 능선 위에 놓임**: 허용. 필드 원기둥은 아래 경계 없이 꼭대기까지라 능선(46 m)과 크레이터 안까지 덮는다(증폭기 꼭대기 47 m).
- **비대칭 아트 소품**: 충돌이 없는 장식만 비대칭 허용(높이맵·충돌에는 영향 없음).
- **흙 쌓기로 최대 높이 도달**: 60 m에서 멈춤.
- **다리를 판 뒤(#4, #15)**: 바닥은 기반암 0 m 도랑이고 구멍이 아니다 — 떨어지면 낙하 피해, 벽이 85°를 넘으면 그 턴에는 나올 수 없다.
- **경기장을 고친 뒤 옛 리플레이**: `arenaContentHash` 불일치로 거부(Rule 1a).

## Dependencies (의존성)

**상위 (Upstream):** Match Setup & Roster, Field Effects, Destructible Terrain(데이터를 받는 쪽이지만 형식은 이 GDD가 정의), Ballistics(도달성 탄도), Deterministic Simulation Core(해시·경계).

**하위 (Downstream):** Ballistics(경계), Tank Movement, CPU AI, Camera System, Practice Mode, Tutorial, Ban/Pick Phase, Menus & Local Match Lobby, 환경 아트.

**이 GDD가 요구하는 다른 문서 변경 (2026-11-26 반영):**
- Destructible Terrain F1 — `x0, z0`(−128), `GRID_SIZE`(257)의 Source를 전역 상수로.
- Deterministic Simulation Core F6 (4) — arena bounds 6값 정의(Rule 1b 참조); 매치 설정에 `arenaContentHash`.
- Character & Weapon Archetypes Rule 3a — 무기 데이터 검증에 "주무기 무풍 최대 사거리 ≥ 사용 가능한 경기장의 최대 교차 거리" 추가.
- CPU AI AC 픽스처 `Ridge`, Camera AC — 능선 높이 30 m → 46 m.
- Match Setup & Roster — 매치 설정에 `arenaContentHash`; Ban/Pick — 경기장 3개 미만이면 밴 생략.
- Field Effects Rules 5, 11(기존 반영), Destructible Terrain `MIN_SOIL_DEPTH` 8 m·`ARENA_MAX_HEIGHT_CM` 6,000(기존 반영).
- Practice Mode Rule 5 (e) 경사 검사(≤ 36 cm/m), F1 예시 정정(튜토리얼은 훈련장) — 2026-11-30 반영.
- Registry: `arena_edge_margin_m`, `arena_grid_size`, `arena_start_slope_max_cm`, `arena_edge_lip_max_cm`, `arena_content_hash`; `tank_hit_center_y` 참조 추가.

## Tuning Knobs (조정 값)

| Knob | Default | Safe range | Category | Effect |
|---|---|---|---|---|
| `MIN_SOIL_DEPTH` | 8 m | 6–12 | gate | 시작 위치 기반암 여유 |
| `ARENA_MAX_HEIGHT` | 60 m | 고정 | — | 전역 높이 상한 |
| `ARENA_EDGE_MARGIN_M` | 40 m | 30–60 | gate | 시작 위치 장외 여유 |
| 대체 위치 간격 | 20 m | ≥ 20 | gate | Match Setup Rule 8 |
| 시작 구역 경사 상한 | 20° | 10–30 | gate | 스폰 안정 |
| 가장자리 턱 경사 상한 | 85° | — | gate | Tank Movement Rule 11 |
| 도달성 표본 / 각도 간격 | 2 m / 1° | 1–4 / 0.5–2 | gate | 검증 정밀도 |
| MVP 능선 마루 / 길이 / 경사로 | 46 m / \|z\| ≤ 25 / 35° | 42–52 / 15–35 / 25–40° | feel | 막히는 각도·측면 사선 |

## Visual/Audio Requirements (시각/청각 요구사항)

- 가장자리 너머로 구름층·도시 불빛(비발광, L* ≤ 25 점). 가장자리 안쪽에 정적 발광 사선 띠 4 m(강도 1.0, 블룸 제외)(장외 경계 가독성 — Art Bible §6).
- 능선 옆면(낙하 구간)은 절벽 재질로, 양 끝 경사로는 걸을 수 있는 재질로 구분해 보인다.
- 바람 소리는 고지대에서 더 크게.
- 아트 제작은 Craft 앱으로(Rule 15).

## UI Requirements (UI 요구사항)

- 경기장 선택(로비, 방장만 조작): 이름, 위에서 본 미리보기 이미지, 맨 위에 "Random"(물음표 아이콘). 다른 참가자에게는 선택 결과만 보임.
- Random 선택 시 로딩 화면에서 뽑힌 경기장 이름·미리보기를 크게 공개.
- 축 시점 격자(Camera)는 경기장 영역 전체에.

## Game Feel (게임 감각)

- 첫 사격부터 "능선을 높게 넘길까, 끝으로 돌아 측면에서 칠까"를 고민하게 만든다 — 튜토리얼은 능선 없는 훈련장으로 시작한다.

## Cross-References (상호 참조)

- `design/gdd/destructible-terrain.md` — Rules 1–5, F1
- `design/gdd/deterministic-simulation-core.md` — F6, Rule 10, 13
- `design/gdd/match-setup-roster.md` — Rules 1, 8, 10, spawn_candidate
- `design/gdd/field-effects.md` — Rules 5, 10, 11
- `design/gdd/ballistics.md` — Rules 2–10, F1, F3
- `design/gdd/tank-movement.md` — Rules 5, 7, 11
- `design/gdd/character-weapon-archetypes.md` — Rule 3a
- `design/gdd/camera.md` — F3, 축 시점
- `design/gdd/cpu-ai.md` — Rule 10, 픽스처
- `design/gdd/practice-mode.md` — Rules 3, 5, F1
- `design/gdd/tutorial.md` — Rule 8
- `design/gdd/ban-pick-phase.md` — Rule 5
- `design/gdd/menus-local-lobby.md` — 경기장 선택

## Acceptance Criteria (인수 기준)

검증기 AC는 작은 테스트 경기장(정의 파일 + 높이맵 생성 함수)으로 한다. 각 검증은 경계값에서 통과, 경계 + ε에서 해당 오류 코드로 실패해야 한다.

**Rules 1–4 — 형식**
- **GIVEN** MVP 경기장 데이터, **WHEN** 로드, **THEN** 지형 상태가 257 × 257이고 값이 높이맵과 같으며, 정점 (i, j) = (28, 128)이 월드 (−100, 0)의 높이 22 m다(축 규약).
- **GIVEN** 높이맵을 PNG로 넣음 또는 256 × 256, **THEN** `ARENA_FORMAT`. **GIVEN** 정점 6,001 cm, **THEN** `ARENA_HEIGHT`.
- **GIVEN** 같은 데이터를 두 번 굽기, **THEN** 같은 `arenaContentHash`; 정점 하나를 1 cm 바꾸면 해시가 다르고, 옛 해시로 저장된 리플레이 로드는 거부된다.
- **GIVEN** 매치 설정의 `arenaContentHash`가 로드한 경기장 해시와 1비트 다름, 또는 없는 `arenaId`, **WHEN** 설정 제출, **THEN** `UnknownArena`(Match Setup Rule 3 표 7)로 거부.
- **GIVEN** `practiceForwardDeg` 360 또는 −1, **THEN** `ARENA_FORMAT`; 0과 359는 통과. **GIVEN** `fixedFields` x = 1,005 cm, **THEN** `ARENA_FORMAT`; 1,000 cm는 통과하고 필드 중심 qx = 100 dm.
- **GIVEN** 코어 canonical bytes, **THEN** arena bounds가 (−128,000, 128,000, −128,000, 128,000, −20,000, 60,000).

**Rules 5–9 — 검증기 (V01–V14)**
- **GIVEN** 정점 하나를 1 cm 바꿈, **THEN** `ARENA_SYMMETRY`. **GIVEN** `holeMask` 한 칸만 비대칭, **THEN** `ARENA_SYMMETRY`. **GIVEN** 필드 구역 xMin ≠ −xMax, **THEN** `ARENA_SYMMETRY`.
- **GIVEN** MVP 시작 구역을 z ±60으로 넓힘, **THEN** V04b `ARENA_REACH`(F5 196.8 m > 180 m — F2 표적점까지는 159.7–173.2 m라 V04만으로는 통과하므로 V04b가 막는다).
  **GIVEN** 상대 표적 하나를 둘러싼 지형 벽(시험 경기장, 높이 60 m), **THEN** V04 `ARENA_REACH`와 실패 쌍 목록.
- **GIVEN** 시작 구역 가장자리 거리 40.0 m / 39.9 m, **THEN** 통과 / `ARENA_EDGE`. **GIVEN** 시작 구역 정점 800 / 799 cm, **THEN** 통과 / `ARENA_SOIL`.
- **GIVEN** 시작 구역 경계에서 3 m 안 정점과 그 4방향 이웃의 높이 차 36 cm / 37 cm, **THEN** 통과 / `ARENA_START_SLOPE`; 경계에서 3.0 m 밖(4 m) 정점의 차 200 cm는 통과. 대각선 이웃만 37 cm 차이면 통과(대각선 제외).
- **GIVEN** 고리 정점 i = 2와 바깥 이웃 i = 1의 차 1,143 cm / 1,144 cm, **THEN** 통과 / `ARENA_EDGE_LIP`. **GIVEN** i = 4와 i = 3의 차 2,000 cm(고리 밖 정점), **THEN** V08은 통과.
  **GIVEN** 모서리 정점 (0, 0), **THEN** 바깥 이웃이 없어 검사하지 않고, (1, 1)은 (0, 1)과 (1, 0) 두 방향을 검사한다.
- **GIVEN** 대체 위치 간격 20.0 / 19.9 m, 상대와 10.1 / 10.0 m, **THEN** 통과 / `ARENA_ALT_SPACING`.
- **GIVEN** 구멍 칸이 대체 위치 3 m 안, 또는 대체 위치가 필드 구역에서 r + 3 m 안, **THEN** `ARENA_OVERLAP`.
- **GIVEN** 필드 구역 x ±80, r 9, **THEN** 가장자리까지 39 m라 `ARENA_FIELD_EDGE`. **GIVEN** 필드 구역 30 × 30 m, MVP 슬롯, **THEN** `ARENA_FIELD_CAPACITY`. **GIVEN** MVP, **THEN** 수용력 증폭기 21.6%, 토네이도 36.9%.
- **GIVEN** `practiceOrigin`이 시작 구역 밖, **THEN** `ARENA_PRACTICE_ORIGIN`.
- **GIVEN** MVP `practiceOrigin` (−70, 0), f = 0, Practice Mode F1 + Rule 5, **THEN** d 90 n 2 → (20, ±10) 통과; d 150 L 0 → (80, 0) 통과; d 60 L 0 → (−10, 0)은 능선 옆면이라
  Rule 5 (e) 실패(능선 옆면 높이 차 425 cm/m), 로비 재시도 규칙(F1 Output Range)이면 d 50 → (−20, 0) 통과; d 20 L 100 → (−50, 100) 통과(3 m 안 최대 33 cm — 기준 36 cm에 가까우므로 이 값을 골든으로 고정); d 180 L 0 → (110, 0) 통과(가장자리 13 m);
  d 90 L 120 → (20, 120) 통과, d 90 L 124 → (20, 124)는 (a) 실패(`|z|` > 123). (모두 n = 1, 초기 지형.)
- **GIVEN** 훈련장(`Training`, 대칭 아님), **THEN** V03·V04를 건너뛰고 나머지 통과; `fixedFields`가 가장자리에 걸리면 `ARENA_FIXED_FIELD`. Random·밴 목록에 없다.
  **GIVEN** 슬롯 2개 모두 `fixedFields`로 고정, 필드 구역 30 × 30 m, **THEN** V12를 건너뛰어 통과; 슬롯 하나만 고정이면 `ARENA_FIELD_CAPACITY`.

**Rules 10–14 — MVP 경기장**
- **GIVEN** MVP 경기장, **THEN** V01–V14 모두 통과.
- **GIVEN** (−70, 0) → (70, 0), F2 절차(런타임 trial), **THEN** 0–28°에서는 성공 각도가 없고 32°에서는 성공한다(경계 31° 부근 ±1°는 float32 차이 여유로 검사하지 않음).
  **GIVEN** (−62, 40) → (70, 30), **THEN** 24–29°의 각 각도에서 성공한다(측면 사선 — 중앙에서 막히는 각도대). 정확한 성공 각도·`powerTenths` 목록은 런타임 trial로 만든 커밋 골든과 같다.
- **GIVEN** MVP 높이맵, **THEN** 바위 3쌍의 중심 정점이 (−53, 0)/(53, 0) 등에서 바탕 + 400 cm이고, 바위 주변 모든 4방향 `|Δh|` ≤ 173 cm(60°), 시작 구역 3 m 띠의 `|Δh|` = 0.
- **GIVEN** 탱크가 능선 경사로(35°)로 이동, **THEN** 낙하 없이 넘어간다(Tank Movement ×1 구간). **GIVEN** 옆면으로 이동, **THEN** 낙하 판정.
- **GIVEN** `TestState` A: 탱크 0 (−70, 0), 탱크 1 (70, 0), 바람 `windLevel` 5·`windDirDeg` 30(Field Effects Rule 1 상태 값 — `TestState`의 바람 항목으로 주입), 필드 없음, 탱크 0의 `Fire`(각도 350, 방위 30, `powerTenths` 900);
  거울 B: 탱크 i를 A의 탱크 i 위치의 (−x, −z)에 두고(탱크 0 = (70, 0)) 바람 `windLevel` 5·`windDirDeg` 210, **탱크 0이** 같은 각도·파워, 방위 `(30 + 1800) mod 3600` = 1830으로 `Fire`,
  **WHEN** 각각 한 번 해석, **THEN** B의 기록 지점 = A 기록 지점의 (−x, y, −z)이고 차이 ≤ 1 mm, 기록 종류(`Terrain`/`Tank`)·맞은 탱크 index·tick이 같다(지형 점대칭 + 탄도에
  방향 편향 없음). 무작위 방위·각도·파워 1,000개(시드 `0xA7E4`, 방위는 모두 `(φ + 1800) mod 3600`으로 거울)로 반복해도 같다 — 단, A 또는 B에서 어느 tick의 세그먼트
  표본이 지형 표면에서 1 mm 안을 지난 사격(스침)은 float32 보간 오차로 접촉 tick이 바뀔 수 있어 기록 종류·맞은 index만 비교한다.
  (같은 시드 매치 쌍의 전체 결과는 추첨 순서가 팀 순서를 따르므로 거울이 아니다 — 아래 통계 검사로만 본다.)
- **(ADVISORY)** **GIVEN** 미러 쌍 2,000개 자동 대전(무승부 제외, CPU 티어·캐릭터 고정), **THEN** 팀 0 승률 양측 이항검정 p ≥ 0.01.
- 4:4 스폰은 Match Setup AC(10,000 시드)를 따른다.

**Rules 16–17 — 선택·Random**
- **GIVEN** 친선전 대기실, **THEN** 방장만 경기장 목록을 바꿀 수 있고 다른 참가자의 조작은 거부된다.
- **GIVEN** 시드 PRNG를 주입한 `IArenaPicker`, 경기장 20개, 20,000번 뽑기, **THEN** 커밋된 기준 결과와 같고, χ² 균등성 검정 p ≥ 0.001; 밴 뒤 18개에서도 같다. 구현은 modulo 편향이 없다(거부 샘플링 단위 테스트).
- **GIVEN** Random으로 시작한 매치의 리플레이, **THEN** 같은 `arenaId`·`arenaContentHash`·시드로 재현된다.
- **GIVEN** 사용 가능한 경기장 2개, 온라인 밴픽, **THEN** 밴 단계 없이 선택.

## Open Questions (미해결 질문)

- ~~능선 높이 30 m로 첫 명중이 늦어짐~~ → 결정(2026-11-26): 능선을 46 m·짧게 바꿈, 튜토리얼은 능선 없는 훈련장.
- ~~경기장 순서와 시기~~ → 결정(2026-11-12): Alpha 이후에 정함(20개 구상안 Rule 15).
- ~~경기장 아트~~ → 결정(2026-11-26): Craft 앱(`/Applications/Craft`)으로 직접 제작, 굽기 도구로 데이터화.
- ~~Random에서 직전 경기장 제외 여부~~ → 결정(2026-11-12): 제외하지 않음.
- **Craft 앱 → 높이맵 굽기 형식** — SolidCraft 등에서 어떤 형식(메시·높이 이미지)으로 내보내 `.r16`로 바꿀지는 제작 착수 때 확인(앱별 내보내기 형식).
- **기반암까지 파인 칸을 구멍으로 만들지** — 지금은 만들지 않는다(도랑). 진짜 "끊어지는 다리"가 필요해지면 Destructible Terrain 규칙 변경으로 검토.
