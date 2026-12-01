-- 112: 강아지·고양이 스킨을 기본 몸통 모양을 살린 모델로 교체 (11/30 창규)
--  몸통 모양은 기본과 같고, 몸통 크기가 기본과 같게 보이도록 전체 높이를 맞춤 (시바는 쫑긋 귀·말린 꼬리 추가)
UPDATE pet_skin SET model_height = 0.80 WHERE code = 'dog-shiba';   -- 쫑긋 귀·말린 꼬리만큼 전체 높이가 커짐
UPDATE pet_skin SET model_height = 0.73 WHERE code = 'cat-ragdoll';
-- 블루탱 스킨: 도감 그림대로 다시 만든 모델 (지느러미가 커져서 전체 높이 기준값 조정)
UPDATE pet_skin SET model_height = 0.73 WHERE code = 'fish-bluetang';
-- 파이어 보어 스킨: 불꽃 갈기를 낮고 둥글게 다듬음 (전체 높이 기준값 조정)
UPDATE pet_skin SET model_height = 0.89 WHERE code = 'boar-fire';
