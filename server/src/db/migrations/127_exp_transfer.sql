-- 🟩 경험치 전승 (12/10 창규·길 결정)
--  - 만렙: 노말 10 · 레어 20 · 레전드 30
--  - 경험치통은 모든 등급 같게: Lv.n → n+1 에 n × 100 (레벨이 오를수록 통이 커짐)
--    → 노말 만렙까지 4,500 · 레어 19,000 · 레전드 43,500
--  - 전승 = 보낸 펫이 Lv.1부터 모은 경험치 전부를 받는 펫에게 더함 (같은 경험치통이라 노말 Lv.10 → 레어 Lv.1 = 레어 Lv.10)
--  - 같은 등급끼리, 또는 윗등급으로만 (노말→노말·레어·레전드, 레어→레어·레전드, 레전드→레전드)
--  - 보낸 펫은 Lv.1 · 경험치 0 · 0단계로 돌아감
--  - 받는 펫이 만렙에 닿으면 남는 경험치는 사라짐 (화면에서 미리 알려줌)
--  - 셀 비용 없음 (12/10 결정: 무료)
--  - 성장 단계: 만렙 안에서만 (노말 1단계 · 레어 2단계 · 레전드 3단계), 단계 배율 1.0 / 1.2 / 1.45 / 1.7 은 그대로
--  - 부활 삭제: pet_evolution_rule.grants_revive, game_run.revive_used 컬럼 삭제
--  ※ pet_grade_rule.transfer_ratio 는 이제 쓰지 않음 (경험치를 그대로 옮기므로)

-- 1) 만렙·경험치통
UPDATE pet_grade_rule SET base_exp_per_level = 100;
UPDATE pet_grade_rule SET max_level = 10 WHERE grade = 'NORMAL';
UPDATE pet_grade_rule SET max_level = 20 WHERE grade = 'RARE';
UPDATE pet_grade_rule SET max_level = 30 WHERE grade = 'LEGEND';

-- 2) 만렙으로 갈 수 없는 성장 단계 규칙 삭제 (노말은 1단계까지, 레어는 2단계까지, 레전드는 3단계까지)
DELETE FROM pet_evolution_rule r USING pet_grade_rule g
 WHERE g.grade = r.grade AND r.required_level > g.max_level;

-- 3) 기존 펫을 새 규칙에 맞춤
--    만렙을 넘은 펫 → 만렙(경험치 0), 나머지는 지금 레벨의 경험치통을 넘지 않게
UPDATE user_pet p SET level = g.max_level, exp = 0
  FROM pet_species s JOIN pet_grade_rule g ON g.grade = s.grade
 WHERE s.species_id = p.species_id AND p.level >= g.max_level;
UPDATE user_pet SET exp = LEAST(exp, level * 100 - 1) WHERE exp >= level * 100;
--    레벨로 갈 수 있는 단계를 넘지 않게
UPDATE user_pet p SET evolution_stage = (
    SELECT COALESCE(MAX(r.evolution_stage), 0) FROM pet_evolution_rule r
     WHERE r.grade = s.grade AND r.required_level <= p.level)
  FROM pet_species s
 WHERE s.species_id = p.species_id
   AND p.evolution_stage > (SELECT COALESCE(MAX(r.evolution_stage), 0) FROM pet_evolution_rule r
                             WHERE r.grade = s.grade AND r.required_level <= p.level);

-- 4) 전승 기록에 옮긴 경험치·사라진 경험치 추가
ALTER TABLE pet_exp_transfer ADD COLUMN IF NOT EXISTS exp_moved  INT NOT NULL DEFAULT 0 CHECK (exp_moved  >= 0);
ALTER TABLE pet_exp_transfer ADD COLUMN IF NOT EXISTS exp_wasted INT NOT NULL DEFAULT 0 CHECK (exp_wasted >= 0);
CREATE INDEX IF NOT EXISTS idx_pet_exp_transfer_user ON pet_exp_transfer (user_id, created_at DESC);

-- 5) 부활 삭제 (12/10 결정)
ALTER TABLE pet_evolution_rule DROP COLUMN IF EXISTS grants_revive;
ALTER TABLE game_run DROP COLUMN IF EXISTS revive_used;
