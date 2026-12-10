-- 🟩 안 쓰는 것 정리 (12/11 창규) — 서버·클라이언트·미니게임·스크립트 어디에서도 안 쓰는 것만
--  1) 장비 합치기 칸 3개 삭제: next_equipment_id, merge_count, merge_cell_cost
--     (12/7 부터 합치기 대신 "셀로 바꾸기"만 씀 — 125 참고)
--  2) 셀 사유 EQUIP_MERGE · RANK_REWARD 삭제
--     - EQUIP_MERGE: 합치기는 한 번도 안 만들어짐 → 테스트 데이터로 남은 기록은 ADMIN 으로 (금액·잔액은 그대로)
--     - RANK_REWARD: 주간 랭킹 보상은 우편 → MAIL_CLAIM 으로 들어옴. 혹시 기록이 남아 있으면 그 사유는 남겨 둠
--  3) 장비 칸 종류 BODY(몸) 삭제 — 장비는 모자(HEAD) · 목걸이(ACCESSORY) · 신발(FEET) 3종만
--  4) 뽑기 후보 weight 삭제 — 확률은 등급 단위(gacha_grade_rate), 등급 안에서는 같은 확률 (100 참고)
--  5) pet_grade_rule.transfer_ratio 삭제 — 경험치 전승은 비율 없이 경험치 전부를 옮김 (127 참고)
--  6) stage.difficulty_config 삭제 — 전부 빈 값({}), 난이도는 미니게임 코드(client/src/game)에서 정함
--  7) 설정값 DUPLICATE_REFUND_CELL 삭제 — 중복 펫 환급은 pet_grade_rule.duplicate_refund_cell 사용 (101 참고)
--  ※ 펫 '거북이'(turtle)는 102 에서 사용 안 함 처리됨. 시드의 게임 기록이 가리키고 있어서 기록을 지키려고 남겨 둠

-- 1) 장비 합치기 칸
ALTER TABLE equipment DROP COLUMN IF EXISTS next_equipment_id;
ALTER TABLE equipment DROP COLUMN IF EXISTS merge_count;
ALTER TABLE equipment DROP COLUMN IF EXISTS merge_cell_cost;

-- 2) 셀 사유
UPDATE cell_transaction SET reason = 'ADMIN' WHERE reason = 'EQUIP_MERGE';
DO $$
DECLARE allowed TEXT;
BEGIN
  SELECT string_agg(quote_literal(r), ',' ORDER BY r) INTO allowed FROM (
    SELECT unnest(ARRAY['GAME_REWARD','STAGE_FIRST_CLEAR','MAIL_CLAIM','PET_GACHA','EQUIP_GACHA','DUPLICATE_REFUND',
                        'EVOLVE','ITEM_PURCHASE','STAT_UPGRADE','ADMIN','SKIN_PURCHASE','EQUIP_SALVAGE']) AS r
    UNION SELECT DISTINCT reason FROM cell_transaction) t;
  ALTER TABLE cell_transaction DROP CONSTRAINT IF EXISTS cell_transaction_reason_check;
  EXECUTE format('ALTER TABLE cell_transaction ADD CONSTRAINT cell_transaction_reason_check CHECK (reason IN (%s))', allowed);
END $$;

-- 3) 장비 칸 종류 (BODY 장비가 남아 있으면 여기서 멈춤 → 확인 후 다시)
ALTER TABLE equipment DROP CONSTRAINT IF EXISTS equipment_slot_type_check;
ALTER TABLE equipment ADD CONSTRAINT equipment_slot_type_check CHECK (slot_type IN ('HEAD','ACCESSORY','FEET'));

-- 4) 뽑기 후보 weight
ALTER TABLE gacha_pool_entry DROP COLUMN IF EXISTS weight;

-- 5) 전승 비율
ALTER TABLE pet_grade_rule DROP COLUMN IF EXISTS transfer_ratio;

-- 6) 스테이지 난이도 설정 (빈 값)
ALTER TABLE stage DROP COLUMN IF EXISTS difficulty_config;

-- 7) 안 쓰는 설정값
DELETE FROM game_setting WHERE setting_key = 'DUPLICATE_REFUND_CELL';
