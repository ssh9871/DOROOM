-- 🟩 장비 합치기 대신 "셀로 바꾸기" (12/7 창규 결정)
--  - 장비 3개 → 다음 등급 합치기는 쓰지 않는다. 가방에 있는 장비를 1개씩(또는 여러 개) 셀로 돌려받는다.
--  - 받는 셀은 등급마다 다름: 노말 10 · 레어 25 · 레전드 60 (12/7 저녁 낮춤 — 126 참고)
--  - 펫이 끼고 있는 장비는 못 바꾼다 (가방에 있는 것만)
ALTER TABLE equipment ADD COLUMN IF NOT EXISTS salvage_cell INT NOT NULL DEFAULT 0 CHECK (salvage_cell >= 0);
UPDATE equipment SET salvage_cell = CASE grade WHEN 'NORMAL' THEN 10 WHEN 'RARE' THEN 25 ELSE 60 END;

-- 셀 사유에 장비 환원 추가
ALTER TABLE cell_transaction DROP CONSTRAINT IF EXISTS cell_transaction_reason_check;
ALTER TABLE cell_transaction ADD CONSTRAINT cell_transaction_reason_check CHECK (reason IN
    ('GAME_REWARD','STAGE_FIRST_CLEAR','MAIL_CLAIM','RANK_REWARD',
     'PET_GACHA','EQUIP_GACHA','DUPLICATE_REFUND',
     'EVOLVE','ITEM_PURCHASE','EQUIP_MERGE','STAT_UPGRADE','ADMIN','SKIN_PURCHASE','EQUIP_SALVAGE'));
