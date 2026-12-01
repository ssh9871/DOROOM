-- 진화석 → 성장석 이름 변경, 모든 등급 만렙 30, 10레벨마다 1단계 성장 (Lv.10 → 2단계, Lv.20 → 3단계)
UPDATE item SET name = '성장석' WHERE code = 'EVOLVE_STONE';

UPDATE pet_grade_rule SET max_level = 30;

UPDATE pet_evolution_rule SET required_level = 10 WHERE evolution_stage = 2;
UPDATE pet_evolution_rule SET required_level = 20 WHERE evolution_stage = 3;

-- 이미 30레벨을 넘은 펫은 30레벨(만렙, 경험치 0)로 맞춤
UPDATE user_pet SET level = 30, exp = 0 WHERE level > 30;
UPDATE user_pet SET exp = 0 WHERE level = 30;
