// 🟩 도로팜 — 펫 스킨 (창규, 11/30)
// 종마다 스킨 1개. 사면 user_pet_skin 에 기록되고, 그 종 펫(user_pet.skin_id)에 낀다.
import { AppError } from '../utils/errors.js';
import { addCell } from './cellService.js';
import { getPet } from './petService.js';

export function skinDto(r) {
  return {
    skinId: r.skin_id, code: r.code, name: r.name, priceCell: r.price_cell,
    modelUrl: r.model_url, imageUrl: r.image_url, modelHeight: r.model_height === null ? null : Number(r.model_height),
    species: { speciesId: r.species_id, code: r.species_code, name: r.species_name, grade: r.grade },
    owned: !!r.owned,
    userPetId: r.user_pet_id ?? null,        // 그 종의 내 펫 (없으면 null → 아직 못 만난 펫)
    equipped: !!r.equipped,                  // 그 펫이 지금 이 스킨을 끼고 있는지
  };
}

const SKIN_SELECT = `
  SELECT k.*, s.code AS species_code, s.name AS species_name, s.grade,
         (o.skin_id IS NOT NULL) AS owned, p.user_pet_id, (p.skin_id = k.skin_id) AS equipped
    FROM pet_skin k
    JOIN pet_species s ON s.species_id = k.species_id
    LEFT JOIN user_pet_skin o ON o.skin_id = k.skin_id AND o.user_id = $1
    LEFT JOIN LATERAL (SELECT user_pet_id, skin_id FROM user_pet
                        WHERE user_id = $1 AND species_id = k.species_id ORDER BY user_pet_id LIMIT 1) p ON TRUE
   WHERE k.is_active`;

/** 스킨 목록: 등급(노말→레어→레전드) → 종 순서 */
export async function listSkins(db, userId) {
  const { rows } = await db.query(`${SKIN_SELECT}
    ORDER BY CASE s.grade WHEN 'NORMAL' THEN 0 WHEN 'RARE' THEN 1 ELSE 2 END, s.species_id`, [userId]);
  return rows.map(skinDto);
}

async function oneSkin(db, userId, skinId) {
  const { rows } = await db.query(`${SKIN_SELECT} AND k.skin_id = $2`, [userId, skinId]);
  if (!rows.length) throw new AppError('NOT_FOUND', '판매 중인 스킨이 아닙니다');
  return rows[0];
}

/** 스킨 구매 → {balance, skin, pet}. 그 종 펫이 있어야 살 수 있고, 사면 바로 낀다 */
export async function buySkin(client, userId, skinId) {
  const skin = await oneSkin(client, userId, skinId);
  if (skin.owned) throw new AppError('VALIDATION', '이미 가진 스킨이에요');
  if (!skin.user_pet_id) throw new AppError('VALIDATION', '이 펫을 먼저 만나야 스킨을 살 수 있어요');
  const balance = await addCell(client, userId, -skin.price_cell, 'SKIN_PURCHASE', skinId);
  await client.query('INSERT INTO user_pet_skin (user_id, skin_id) VALUES ($1, $2)', [userId, skinId]);
  await client.query('UPDATE user_pet SET skin_id = $3 WHERE user_id = $1 AND user_pet_id = $2', [userId, skin.user_pet_id, skinId]);
  return { balance, skin: skinDto(await oneSkin(client, userId, skinId)), pet: await getPet(client, userId, skin.user_pet_id) };
}

/** 스킨 끼기·벗기 (skinId null = 기본 모습) → Pet */
export async function setPetSkin(client, userId, userPetId, skinId) {
  const { rows } = await client.query(
    'SELECT species_id FROM user_pet WHERE user_id = $1 AND user_pet_id = $2 FOR UPDATE', [userId, userPetId]);
  if (!rows.length) throw new AppError('NOT_FOUND', '펫 없음');
  if (skinId !== null) {
    const skin = await oneSkin(client, userId, skinId);
    if (skin.species_id !== rows[0].species_id) throw new AppError('VALIDATION', '이 펫에게 맞지 않는 스킨이에요');
    if (!skin.owned) throw new AppError('VALIDATION', '아직 사지 않은 스킨이에요');
  }
  await client.query('UPDATE user_pet SET skin_id = $3 WHERE user_id = $1 AND user_pet_id = $2', [userId, userPetId, skinId]);
  return getPet(client, userId, userPetId);
}
