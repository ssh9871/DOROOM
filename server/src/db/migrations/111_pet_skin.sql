-- 111: 펫 스킨 (11/30 창규)
--  - 종(species)마다 스킨 1개. 스킨을 사면 그 종 펫에게 낄 수 있다 (한 사람에 같은 종 펫은 1마리)
--  - 가격은 펫 등급별: 노말 300셀 / 레어 500셀 / 레전드 800셀
--  - 모델·그림은 client/public/assets/pet/skins/pet-{종}.glb, client/public/assets/pets/skins/pet-{종}.png
--  - model_height: 스킨 장식(모자·불꽃 등)이 붙어도 몸통이 기본 펫과 같은 크기로 보이게 맞춘 전체 높이

CREATE TABLE IF NOT EXISTS pet_skin (
    skin_id       SERIAL        PRIMARY KEY,
    code          VARCHAR(40)   NOT NULL UNIQUE,
    species_id    INT           NOT NULL REFERENCES pet_species(species_id) ON DELETE CASCADE,
    name          VARCHAR(30)   NOT NULL,
    price_cell    INT           NOT NULL CHECK (price_cell >= 0),
    model_url     VARCHAR(300),
    image_url     VARCHAR(300),
    model_height  NUMERIC(4,2),
    is_active     BOOLEAN       NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS idx_pet_skin_species ON pet_skin (species_id);

-- 산 스킨
CREATE TABLE IF NOT EXISTS user_pet_skin (
    user_id      INT          NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE,
    skin_id      INT          NOT NULL REFERENCES pet_skin(skin_id) ON DELETE CASCADE,
    acquired_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, skin_id)
);

-- 펫이 끼고 있는 스킨 (없으면 기본 모습)
ALTER TABLE user_pet ADD COLUMN IF NOT EXISTS skin_id INT REFERENCES pet_skin(skin_id) ON DELETE SET NULL;

-- 셀 사용 사유에 스킨 구매 추가
ALTER TABLE cell_transaction DROP CONSTRAINT IF EXISTS cell_transaction_reason_check;
ALTER TABLE cell_transaction ADD CONSTRAINT cell_transaction_reason_check CHECK (reason IN
    ('GAME_REWARD','STAGE_FIRST_CLEAR','MAIL_CLAIM','RANK_REWARD',
     'PET_GACHA','EQUIP_GACHA','DUPLICATE_REFUND',
     'EVOLVE','ITEM_PURCHASE','EQUIP_MERGE','STAT_UPGRADE','ADMIN','SKIN_PURCHASE'));

INSERT INTO pet_skin (code, species_id, name, price_cell, model_url, image_url, model_height)
SELECT v.code, s.species_id, v.name,
       CASE s.grade WHEN 'NORMAL' THEN 300 WHEN 'RARE' THEN 500 ELSE 800 END,
       '/assets/pet/skins/pet-' || s.code || '.glb', '/assets/pets/skins/pet-' || s.code || '.png', v.model_height
  FROM (VALUES
  ('dog', 'dog-shiba', '블랙탄 시바견', 0.79),
  ('cat', 'cat-ragdoll', '랙돌', 0.79),
  ('lion', 'lion-silver', '은빛 갈기 백사자', 0.91),
  ('elephant', 'elephant-india', '인도 장식 코끼리', 0.69),
  ('monkey', 'monkey-king', '손오공', 0.98),
  ('crab', 'crab-merchant', '상인 게', 0.67),
  ('penguin', 'penguin-aviator', '비행사 펭귄', 0.82),
  ('chick', 'chick-flame', '불꽃 병아리', 1.06),
  ('bee', 'bee-queen', '여왕벌', 1.07),
  ('tiger', 'tiger-white', '백호', 0.87),
  ('giraffe', 'giraffe-explorer', '탐험가 기린', 0.95),
  ('parrot', 'parrot-tropical', '열대 앵무새', 0.8),
  ('boar', 'boar-fire', '파이어 보어', 1.01),
  ('pig', 'pig-pigsy', '저팔계', 0.77),
  ('cow', 'cow-crystal', '수정 황소', 0.9),
  ('rabbit', 'rabbit-snow', '눈토끼', 1.01),
  ('polarbear', 'polarbear-moon', '반달가슴곰', 0.76),
  ('deer', 'deer-rudolph', '루돌프', 0.91),
  ('koala', 'koala-sleepy', '잠꾸러기 코알라', 0.89),
  ('beaver', 'beaver-pink', '분홍 비버', 0.8),
  ('fish', 'fish-bluetang', '블루탱', 0.75),
  ('caterpillar', 'caterpillar-yellow', '노란 애벌레', 0.89),
  ('panda', 'panda-martial', '삿갓 무술가 판다', 0.84),
  ('gumiho', 'gumiho-dark', '어둠 구미호', 1.1)
  ) AS v(species_code, code, name, model_height)
  JOIN pet_species s ON s.code = v.species_code
ON CONFLICT (code) DO NOTHING;
