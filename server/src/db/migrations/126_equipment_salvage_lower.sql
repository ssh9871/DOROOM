-- 🟩 장비 셀로 바꾸기 환원량 낮춤 (12/7 창규): 노말 20→10 · 레어 60→25 · 레전드 200→60
--  장비 뽑기 1회 60셀 기준
--   - 레전드 1개 = 뽑기 1회값 (60셀)
--   - 평균 환원 = .85×10 + .12×25 + .03×60 ≈ 13셀 → 뽑기값의 약 22%
--  (이미 125를 적용한 DB도 이 파일로 새 값이 들어감)
UPDATE equipment SET salvage_cell = CASE grade WHEN 'NORMAL' THEN 10 WHEN 'RARE' THEN 25 ELSE 60 END;
