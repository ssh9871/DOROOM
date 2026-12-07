-- 판다 스킨: 삿갓을 머리 위로 올려 전체 키가 커져서, 몸 크기가 다른 펫과 같도록 모델 높이를 맞춤
UPDATE pet_skin SET model_height = 0.87 WHERE code = 'panda-martial';
