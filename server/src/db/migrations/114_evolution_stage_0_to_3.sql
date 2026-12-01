-- 성장 단계 0~3: Lv.1~9 = 0단계, Lv.10 → 1단계, Lv.20 → 2단계, Lv.30(만렙) → 3단계
ALTER TABLE pet_evolution_rule DROP CONSTRAINT pet_evolution_rule_evolution_stage_check;
ALTER TABLE pet_evolution_rule ADD CONSTRAINT pet_evolution_rule_evolution_stage_check CHECK (evolution_stage BETWEEN 0 AND 3);
ALTER TABLE user_pet DROP CONSTRAINT user_pet_evolution_stage_check;
ALTER TABLE user_pet ADD CONSTRAINT user_pet_evolution_stage_check CHECK (evolution_stage BETWEEN 0 AND 3);
ALTER TABLE user_pet ALTER COLUMN evolution_stage SET DEFAULT 0;

-- 규칙: 단계별 요구 레벨·셀 (최종 3단계 = 1회 부활)
DELETE FROM pet_evolution_rule;
INSERT INTO pet_evolution_rule (grade, evolution_stage, required_level, evolve_cell_cost, grants_revive) VALUES
 ('NORMAL', 0,  1,   0, false), ('NORMAL', 1, 10,  50, false), ('NORMAL', 2, 20, 100, false), ('NORMAL', 3, 30, 150, true),
 ('RARE',   0,  1,   0, false), ('RARE',   1, 10,  80, false), ('RARE',   2, 20, 150, false), ('RARE',   3, 30, 220, true),
 ('LEGEND', 0,  1,   0, false), ('LEGEND', 1, 10, 120, false), ('LEGEND', 2, 20, 200, false), ('LEGEND', 3, 30, 300, true);

-- 기존 펫: 한 단계씩 내리고, 레벨로 갈 수 있는 단계를 넘지 않게
UPDATE user_pet SET evolution_stage = GREATEST(0, LEAST(evolution_stage - 1, level / 10));
