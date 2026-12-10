# DOROOM DB 현재 구조 (12/11, 마이그레이션 129까지)

> 테이블 30개 + 뷰 1개 (`v_weekly_ranking`). 마이그레이션 기록용 `schema_migration` 은 빼고 셈.
> 만드는 방법: `schema_v2.sql` → `seed_and_test_v2.sql` → `migrations/` 001 ~ 129 (`npm run db:init` 이 순서대로 자동 적용)
> ERD: `server/src/db/erd/ERD_v2_1_overview.png` (관계만), `server/src/db/erd/ERD_v2_2_detail.png` (컬럼까지) — 이 문서와 같은 기준으로 다시 뽑음
> v1 → v2 (11/13) 에서 바뀐 이유는 `DB_v2_summary.md`, `DB_v2_changes_and_decisions.md` 참고. 이 문서는 그 뒤에 바뀐 것까지 반영한 **지금 상태**.

## 1. 테이블 한눈에 보기

| 영역 | 테이블 | 하는 일 |
| --- | --- | --- |
| 회원·재화 | `app_user` | 회원, 보유 셀(`cell_balance`), 장착 칭호 |
|  | `cell_transaction` | 셀이 늘고 준 모든 기록 (금액·잔액·사유·관련 id) |
|  | `reward_mail` | 우편 보상 (주간 랭킹 보상 등) |
|  | `title`, `user_title` | 칭호 목록 / 가진 칭호 |
| 펫 | `pet_grade_rule` | 등급별 만렙·경험치통·장비 칸 수·중복 환급 셀 |
|  | `pet_evolution_rule` | 등급별 성장 단계마다 필요한 레벨·셀·성장석 |
|  | `pet_species` | 펫 종류 (도감) + 고유 능력 |
|  | `ability` | 펫 고유 능력 4종 |
|  | `user_pet` | 가진 펫 (레벨·경험치·성장 단계·배고픔·호감도·대표 펫·스킨) |
|  | `pet_exp_transfer` | 경험치 전승 기록 |
| 펫 스킨 | `pet_skin`, `user_pet_skin` | 스킨 목록 (종마다 1개) / 산 스킨 |
| 돌봄·아이템 | `item`, `user_item` | 아이템 목록 / 가방 |
|  | `pet_interaction_log` | 밥 주기·쓰다듬기·놀아주기·포션 기록 |
| 장비 | `equipment` | 장비 9종 (모자·목걸이·신발 × 노말·레어·레전드) |
|  | `user_equipment` | 가방에 있는 장비 수량 |
|  | `user_pet_equipment` | 펫이 끼고 있는 장비 (칸 1~3) |
| 미니게임 강화 | `stat_code` | 능력치 코드 8개 (펫용 4 · 미니게임용 4) |
|  | `stat_upgrade_rule`, `user_stat_upgrade` | 단계별 강화 비용·효과 / 내 강화 단계 |
| 뽑기 | `gacha_pool` | 펫 뽑기 · 장비 뽑기 (가격·하루 횟수) |
|  | `gacha_grade_rate` | 등급 확률 (노말 85% · 레어 12% · 레전드 3%) |
|  | `gacha_pool_entry` | 뽑기 후보 (도감에 보이는 것 / 실제로 뽑히는 것) |
|  | `gacha_log` | 뽑기 기록 |
| 미니게임 | `stage` | 스테이지 12개 (1-1 ~ 4-3) + 보상 |
|  | `game_run` | 한 판 기록 (출전 펫·점수·보상·버프) |
|  | `user_stage_clear` | 스테이지 첫 클리어 기록 |
|  | `v_weekly_ranking` (뷰) | `game_run` 에서 바로 계산하는 주간 랭킹 |
| 설정 | `game_setting` | 운영 값 5개 (출전 배고픔 기준, 하루 배고픔 감소, 주간 랭킹 셀 보상 3개) |

## 2. 지금 규칙 (DB 값)

| 항목 | 값 | 어디 |
| --- | --- | --- |
| 만렙 | 노말 10 · 레어 20 · 레전드 30 | `pet_grade_rule.max_level` |
| 경험치통 | 모든 등급 같게, Lv.n → n+1 에 n × 100 (만렙까지 4,500 / 19,000 / 43,500) | `pet_grade_rule.base_exp_per_level` = 100 |
| 성장 단계 | Lv.10 → 1단계, Lv.20 → 2단계, Lv.30 → 3단계. 만렙 안에서만 → 노말 1 · 레어 2 · 레전드 3단계까지 | `pet_evolution_rule` |
| 성장 비용 | 셀: 노말 50 / 레어 80·150 / 레전드 120·200·300, 성장석: 단계마다 1개 (상점 100셀) | `pet_evolution_rule.evolve_cell_cost`, `stone_cost` |
| 성장 능력치 배율 | 0단계 1.0 · 1단계 1.2 · 2단계 1.45 · 3단계 1.7 | 서버 `petService.js` |
| 경험치 전승 | 무료. 보낸 펫의 경험치 전부를 같은 등급·윗등급 펫에게, 보낸 펫은 Lv.1·0단계. 성장 단계는 안 넘어감. 만렙 넘치는 경험치는 사라짐 | `pet_exp_transfer` |
| 장비 칸 | 노말 1 · 레어 2 · 레전드 3칸 | `pet_grade_rule.equip_slot_count` |
| 장비 종류 | 모자(HEAD, 체력) · 목걸이(ACCESSORY, 탄속) · 신발(FEET, 이동 속도) | `equipment.slot_type` |
| 장비 셀로 바꾸기 | 노말 10 · 레어 25 · 레전드 60 | `equipment.salvage_cell` |
| 뽑기 | 펫 100셀·하루 10회, 장비 60셀·하루 20회, 둘 다 노말 85 / 레어 12 / 레전드 3% | `gacha_pool`, `gacha_grade_rate` |
| 중복 펫 환급 | 노말 30 · 레어 50 · 레전드 100셀 | `pet_grade_rule.duplicate_refund_cell` |
| 스킨 가격 | 노말 300 · 레어 500 · 레전드 800셀 | `pet_skin.price_cell` |
| 출전 조건 | 배고픔 30 이상, 돌봄 없으면 00시에 20 감소 | `game_setting` |
| 주간 랭킹 보상 | 1위 300 · 2~3위 200 · 4~10위 100셀 (+1위 칭호), 우편으로 | `game_setting`, `reward_mail` |
| 부활 | 없음 (12/10 삭제) | — |

## 3. v2(11/13) 이후 바뀐 것

| 마이그레이션 | 날짜 | 바뀐 것 |
| --- | --- | --- |
| 001 | 11/14 | `stat_code` 테이블 추가 (미니게임 강화 4종), 스테이지 4개 → 12개 |
| 002 ~ 004 | 11/23 ~ 11/26 | 점수 셀 보상(`game_run.score_reward_cell`), 입장 버프 3종(무적·경험치·셀), `game_run.start_request_id`(중복 결제 방지) |
| 100 | 11/23 | `gacha_grade_rate` 추가 — 뽑기를 등급 먼저, 등급 안에서는 같은 확률 |
| 101 | 11/24 | 중복 펫 환급을 등급별로 (`pet_grade_rule.duplicate_refund_cell`), 펫 뽑기 천장 없음 |
| 102 ~ 105 | 11/26 | 펫 24종 (노말 22 · 레어 판다 · 레전드 구미호), `gacha_pool_entry.is_drawable`, 시연 펫 능력 |
| 106 ~ 108 | 11/27 | 장비 신발(FEET) 추가, 장비 레전드도 뽑기에서, 장비 이름 모자·목걸이 |
| 109 ~ 110 | 11/27 | 경험치 포션 이름, 펫 24종 전부 뽑히게 |
| 111 ~ 112 | 11/30 | `pet_skin`, `user_pet_skin` 추가, `user_pet.skin_id` |
| 113 ~ 116 | 12/1 | 성장석 이름, 성장 단계 0~3, 호감도 0부터, 모자 체력 하트 칸 |
| 117 ~ 124 | 12/3 | 스킨 모델 다시 만듦, 스킨 이름 |
| 125 ~ 126 | 12/7 | 장비 합치기 대신 셀로 바꾸기 (`equipment.salvage_cell`, 사유 `EQUIP_SALVAGE`) |
| 127 | 12/10 | 만렙 10/20/30, 경험치통 n×100, 경험치 전승(`pet_exp_transfer.exp_moved`·`exp_wasted`), 부활 삭제(`pet_evolution_rule.grants_revive`, `game_run.revive_used`) |
| 128 | 12/11 | 안 쓰는 것 정리 (아래 4장) |
| 129 | 12/11 | 성장할 때 성장석도 씀 (`pet_evolution_rule.stone_cost`, 단계마다 1개) |

## 4. 128에서 정리한 것 (어디에서도 안 쓰던 것)

| 삭제 | 이유 |
| --- | --- |
| `equipment.next_equipment_id`, `merge_count`, `merge_cell_cost` | 장비 합치기 폐지 (12/7) |
| 셀 사유 `EQUIP_MERGE`, `RANK_REWARD` | 합치기는 안 만들어짐, 랭킹 보상은 우편(`MAIL_CLAIM`)으로 받음. 이미 기록이 있으면 그 사유는 남김 |
| 장비 칸 종류 `BODY` | 장비는 모자·목걸이·신발 3종 |
| `gacha_pool_entry.weight` | 확률은 `gacha_grade_rate` (등급 단위) |
| `pet_grade_rule.transfer_ratio` | 전승은 비율 없이 경험치 전부를 옮김 |
| `stage.difficulty_config` | 전부 빈 값, 난이도는 미니게임 코드에서 정함 |
| `game_setting` 의 `DUPLICATE_REFUND_CELL` | 중복 환급은 등급별 값 사용 |

## 5. 남겨 둔 것 (안 쓰지만 이유가 있음)

| 항목 | 남긴 이유 |
| --- | --- |
| 펫 '거북이' (`pet_species.code = 'turtle'`, 사용 안 함) | 시드의 게임 기록이 가리키고 있어서, 기록을 지키려고 남김. 도감·뽑기에는 안 나옴 |
| 칭호 '마지막 동기화 완수' (`OP4_CLEAR`) | 주는 코드는 아직 없음. 미니게임 쪽에서 작전 4 클리어 보상으로 붙일 수 있게 남김 |

## 6. 같이 쓰는 테이블 (바꾸기 전에 두 팀 합의)

`app_user`, `user_pet`, `cell_transaction`, `game_run` — 펫 팀과 미니게임 팀이 같이 씀.
