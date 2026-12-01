-- 🟩 모자(HELMET) 체력: 게임 속 하트 칸으로 노말 +1 / 레어 +2 / 레전드 +3 (12/1 창규)
--  게임 체력 = 기본 5칸 × (펫 체력 ÷ 100) 이라서 펫 체력 20 = 하트 1칸
--  (이전 값 10 / 20 / 35 는 반올림 때문에 실제로 +1 / +1 / +2 칸이었음)
UPDATE equipment SET stat_value = CASE grade WHEN 'NORMAL' THEN 20 WHEN 'RARE' THEN 40 WHEN 'LEGEND' THEN 60 END
 WHERE line_code = 'HELMET';
