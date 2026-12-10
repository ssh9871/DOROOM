-- 🟩 성장할 때 성장석도 씀 (12/11 창규 결정)
--  - 성장하기 = 셀 + 성장석. 성장석 개수는 단계마다 정할 수 있게 pet_evolution_rule.stone_cost 에 둠
--  - 지금은 모든 등급·단계 1개 (0단계 규칙은 0개)
--  - 성장석(item code EVOLVE_STONE)은 펫 상점에서 100셀
ALTER TABLE pet_evolution_rule ADD COLUMN IF NOT EXISTS stone_cost INT NOT NULL DEFAULT 0 CHECK (stone_cost >= 0);
UPDATE pet_evolution_rule SET stone_cost = 1 WHERE evolution_stage >= 1;
