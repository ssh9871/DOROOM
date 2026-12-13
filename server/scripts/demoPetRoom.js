// 🟩 펫룸 시연 준비 (창규, 12/13) — demo_pet 브랜치 전용. 실행할 때마다 kim 계정을 아래 상태로 다시 맞춘다.
//  - 셀 1,000,000 (차이만큼 ADMIN 기록으로 맞춤)
//  - 아이템 넉넉하게: 사료·쿠키·공·경험치 포션·성장석 99개, 입장 버프 3종 20개
//  - 펫: 강아지·고양이·판다·구미호는 없음 (시연 때 뽑기로 보여줌, 도감에서 골라 지정 뽑기 가능)
//        나머지 펫 20종은 전부 보유 (Lv.1 · 0단계)
//  - 사자: Lv.9 · 경험치 700/900 → 경험치 포션(+200) 1개면 바로 Lv.10 → 성장하기 시연
//  - 배고픔 35 · 호감도 10 (밥 주기·쓰다듬기 시연), 오늘 쓰다듬은 기록 지움
//  - 대표 펫 없음 → 마이룸에 처음 들어가면 장착한 펫이 없음
//  - 없어지는 펫이 끼고 있던 장비는 가방으로 돌려줌
// 규칙(만렙·확률·가격 등)은 main 그대로. 로컬 DB에서만 실행된다.
import { pool, withTransaction } from '../src/db/pool.js';
import { addCell } from '../src/services/cellService.js';

const url = new URL(process.env.DATABASE_URL);
if (process.env.NODE_ENV === 'production' || !['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) {
  throw new Error('로컬 개발 DB에서만 실행할 수 있습니다.');
}

const LOGIN = 'kim';
const CELLS = 1_000_000;
const ITEMS = { BASIC_FOOD: 99, COOKIE: 99, BALL: 99, EXP_POTION_S: 99, EVOLVE_STONE: 99,
                BUFF_INVINCIBLE: 20, BUFF_EXP_BOOST: 20, BUFF_CELL_BOOST: 20 };
const DRAW_LATER = ['dog', 'cat', 'panda', 'gumiho'];   // 시연 때 뽑을 펫
const HUNGER = 35, AFFECTION = 10;
const LION = { code: 'lion', level: 9, exp: 700 };       // Lv.9 → 10 에 900 필요, 포션 +200

try {
  const summary = await withTransaction(async db => {
    const { rows: users } = await db.query('SELECT user_id FROM app_user WHERE login_id = $1 FOR UPDATE', [LOGIN]);
    if (!users.length) throw new Error(`${LOGIN} 계정이 필요합니다. db:init을 먼저 실행하세요.`);
    const userId = users[0].user_id;

    // 1) 시연 때 뽑을 펫 4종 삭제 (끼고 있던 장비는 가방으로)
    const { rows: gone } = await db.query(
      `SELECT p.user_pet_id FROM user_pet p JOIN pet_species s ON s.species_id = p.species_id
        WHERE p.user_id = $1 AND s.code = ANY($2)`, [userId, DRAW_LATER]);
    const goneIds = gone.map(r => r.user_pet_id);
    if (goneIds.length) {
      await db.query(
        `INSERT INTO user_equipment (user_id, equipment_id, quantity)
         SELECT $1, equipment_id, COUNT(*) FROM user_pet_equipment WHERE user_pet_id = ANY($2) GROUP BY equipment_id
         ON CONFLICT (user_id, equipment_id) DO UPDATE SET quantity = user_equipment.quantity + EXCLUDED.quantity`,
        [userId, goneIds]);
      await db.query('DELETE FROM user_pet WHERE user_pet_id = ANY($1)', [goneIds]);   // 장비 칸·돌봄·전승 기록은 같이 지워지고, 게임 기록은 펫 칸만 비워짐
    }

    // 2) 나머지 펫 전부 보유 + 상태 맞추기 (대표 펫 없음)
    await db.query('UPDATE user_pet SET is_representative = false WHERE user_id = $1', [userId]);
    const { rowCount: petCount } = await db.query(
      `INSERT INTO user_pet (user_id, species_id, level, exp, evolution_stage, hunger, affection, is_representative)
       SELECT $1, s.species_id, 1, 0, 0, $3, $4, false
         FROM pet_species s
        WHERE s.is_active AND s.code <> ALL($2)
       ON CONFLICT (user_id, species_id) DO UPDATE
         SET level = 1, exp = 0, evolution_stage = 0, hunger = $3, affection = $4, is_representative = false`,
      [userId, DRAW_LATER, HUNGER, AFFECTION]);
    await db.query(
      `UPDATE user_pet p SET level = $3, exp = $4 FROM pet_species s
        WHERE s.species_id = p.species_id AND p.user_id = $1 AND s.code = $2`,
      [userId, LION.code, LION.level, LION.exp]);
    await db.query(
      `DELETE FROM pet_interaction_log l USING user_pet p
        WHERE l.user_pet_id = p.user_pet_id AND p.user_id = $1 AND l.interaction_type = 'PET'
          AND l.created_at >= date_trunc('day', now() AT TIME ZONE 'Asia/Seoul') AT TIME ZONE 'Asia/Seoul'`, [userId]);

    // 3) 아이템
    await db.query(
      `INSERT INTO user_item (user_id, item_id, quantity)
       SELECT $1, i.item_id, q.qty::int FROM jsonb_each_text($2::jsonb) AS q(code, qty) JOIN item i ON i.code = q.code
       ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = EXCLUDED.quantity`,
      [userId, JSON.stringify(ITEMS)]);

    // 4) 셀 (차이만큼 ADMIN 기록 → 셀 기록과 잔액이 어긋나지 않게)
    const { rows: bal } = await db.query('SELECT cell_balance FROM app_user WHERE user_id = $1', [userId]);
    const diff = CELLS - bal[0].cell_balance;
    if (diff !== 0) await addCell(db, userId, diff, 'ADMIN');

    return { removed: goneIds.length, pets: petCount };
  });
  console.log(`kim 펫룸 시연 준비 완료: 펫 ${summary.pets}종 보유 (강아지·고양이·판다·구미호 ${summary.removed}마리 정리), `
    + `사자 Lv.${LION.level} (포션 1개면 Lv.10), 배고픔 ${HUNGER}·호감도 ${AFFECTION}, 대표 펫 없음, 셀 ${CELLS.toLocaleString()}, 아이템 넉넉하게.`);
} finally {
  await pool.end();
}
