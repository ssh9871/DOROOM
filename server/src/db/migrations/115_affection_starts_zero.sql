-- 호감도는 0에서 시작 → 상호작용(쓰다듬기 +5, 사료 +5, 쿠키 +10, 공 +20)으로 오름
ALTER TABLE user_pet ALTER COLUMN affection SET DEFAULT 0;
UPDATE item SET affection_restore = 5 WHERE code = 'BASIC_FOOD';
