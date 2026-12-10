// 🟩 경험치 전승 (12/10 창규·길 결정, 마이그레이션 127)
//  - 보낸 펫이 Lv.1부터 모은 경험치 전부를 받는 펫에게 더한다 (모든 등급 경험치통이 같아서 노말 Lv.10 → 레어 Lv.1 = 레어 Lv.10)
//  - 같은 등급끼리, 또는 윗등급으로만
//  - 보낸 펫은 Lv.1 · 경험치 0 · 0단계로 돌아간다 (장비·스킨·배고픔·호감도는 그대로)
//  - 받는 펫이 만렙에 닿으면 남는 경험치는 사라진다 → preview 로 미리 보여 준다
//  - 셀 비용 없음 (무료)
// 경험치 변동은 공통 함수 addPetExp 만 사용한다.
import { AppError } from '../utils/errors.js';
import { addPetExp, getPet, simulateAddExp, totalExpOf } from './petService.js';

const idOf = (value, name) => {
  const id = Number(value);
  if (!Number.isSafeInteger(id) || id <= 0) throw new AppError('VALIDATION', `${name} 오류`);
  return id;
};

/** 두 펫 읽기 (lock = true 면 행 잠금, 잠그는 순서는 id 순서 → 동시에 반대로 전승해도 교착 없음) */
async function loadPair(db, userId, fromId, toId, lock) {
  const { rows } = await db.query(
    `SELECT p.user_pet_id, p.level, p.exp, p.evolution_stage, s.grade,
            g.grade_order, g.max_level, g.base_exp_per_level
       FROM user_pet p
       JOIN pet_species s ON s.species_id = p.species_id
       JOIN pet_grade_rule g ON g.grade = s.grade
      WHERE p.user_id = $1 AND p.user_pet_id = ANY($2::int[])
      ORDER BY p.user_pet_id ${lock ? 'FOR UPDATE OF p' : ''}`, [userId, [fromId, toId]]);
  const from = rows.find(r => r.user_pet_id === fromId);
  const to = rows.find(r => r.user_pet_id === toId);
  if (!from || !to) throw new AppError('NOT_FOUND', '펫 없음');
  return { from, to };
}

/** 전승하면 어떻게 되는지 계산 (DB는 안 바꿈). 막히는 경우는 blockedReason 에 이유 */
async function plan(db, userId, fromUserPetId, toUserPetId, lock) {
  const fromId = idOf(fromUserPetId, 'fromUserPetId');
  const toId = idOf(toUserPetId, 'toUserPetId');
  if (fromId === toId) throw new AppError('VALIDATION', '같은 펫에게는 전승할 수 없어요');
  const { from, to } = await loadPair(db, userId, fromId, toId, lock);

  const expMoved = totalExpOf(from.level, from.exp, from.base_exp_per_level);
  const after = simulateAddExp(to.level, to.exp, expMoved, to.max_level, to.base_exp_per_level);

  let blockedReason = null;
  if (to.grade_order < from.grade_order) blockedReason = '같은 등급이나 더 높은 등급 펫에게만 전승할 수 있어요';
  else if (expMoved === 0) blockedReason = '보낼 경험치가 없어요';
  else if (to.level >= to.max_level) blockedReason = '받는 펫이 이미 최대 레벨이에요';

  return {
    from, to, blockedReason,
    preview: {
      fromUserPetId: fromId, toUserPetId: toId,
      expMoved, expWasted: after.wasted,
      fromLevel: from.level,
      toLevelBefore: to.level, toLevelAfter: after.level, toExpAfter: after.exp,
      toMaxLevel: to.max_level,
      blockedReason,
    },
  };
}

/** GET /pets/transfer-exp/preview?fromUserPetId&toUserPetId → ExpTransferPreview */
export async function previewExpTransfer(db, userId, fromUserPetId, toUserPetId) {
  return (await plan(db, userId, fromUserPetId, toUserPetId, false)).preview;
}

/** POST /pets/transfer-exp {fromUserPetId, toUserPetId} → {from: Pet, to: Pet, transfer: ExpTransfer} */
export async function transferExp(client, userId, fromUserPetId, toUserPetId) {
  const { from, to, blockedReason, preview } = await plan(client, userId, fromUserPetId, toUserPetId, true);
  if (blockedReason) throw new AppError('VALIDATION', blockedReason);

  await addPetExp(client, to.user_pet_id, preview.expMoved);
  await client.query('UPDATE user_pet SET level = 1, exp = 0, evolution_stage = 0 WHERE user_pet_id = $1', [from.user_pet_id]);

  const { rows } = await client.query(
    `INSERT INTO pet_exp_transfer (user_id, from_user_pet_id, to_user_pet_id, from_level, to_level_before, to_level_after,
                                   exp_moved, exp_wasted)
     VALUES ($1, $2, $3, $4, $5, $6, $7, $8) RETURNING transfer_id`,
    [userId, from.user_pet_id, to.user_pet_id, from.level, to.level, preview.toLevelAfter,
     preview.expMoved, preview.expWasted]);

  return {
    from: await getPet(client, userId, from.user_pet_id),
    to: await getPet(client, userId, to.user_pet_id),
    transfer: {
      transferId: Number(rows[0].transfer_id),
      fromUserPetId: from.user_pet_id, toUserPetId: to.user_pet_id,
      fromLevel: from.level, toLevelBefore: to.level, toLevelAfter: preview.toLevelAfter,
      expMoved: preview.expMoved, expWasted: preview.expWasted,
    },
  };
}
