// 🟦 공통 — 펫 경험치·레벨·전투 능력치·출전 가능 여부.
// 도로팜(레벨업·진화)과 미니게임(게임 시작)이 모두 여기를 호출한다.
import { getSetting } from '../db/pool.js';
import { AppError } from '../utils/errors.js';

// ───────────────────────────────────────────────────────────────
// 펫 기본 능력치 — 11/13 확정 (C안): 레벨은 진화 조건일 뿐 능력치에 영향 없음.
//   전투 능력치 = 등급 기본값 × 진화 단계 배율 (+ 장비 + 영구 강화)
// 숫자는 [가정]. 바꿀 땐 여기만 수정 (나중에 pet_grade_rule / pet_evolution_rule 컬럼으로 옮길 수 있음).
// 미니게임 팀은 getPetCombatStats 결과만 쓰므로 영향 없음.
const BASE_STATS = {
  NORMAL: { ATTACK: 10, MAX_HP: 100, MOVE_SPEED: 100, BULLET_SPEED: 100 },
  RARE:   { ATTACK: 12, MAX_HP: 120, MOVE_SPEED: 100, BULLET_SPEED: 100 },
  LEGEND: { ATTACK: 15, MAX_HP: 150, MOVE_SPEED: 100, BULLET_SPEED: 100 },
};
const EVOLUTION_MULTIPLIER = { 0: 1.0, 1: 1.2, 2: 1.45, 3: 1.7 }; // 성장 단계(0~3)별 배율 [가정]
// ───────────────────────────────────────────────────────────────

/** 오늘(한국 시간) 00시 — 쓰다듬기 하루 1번 판정용 */
export const TODAY_START_KST = `(date_trunc('day', now() AT TIME ZONE 'Asia/Seoul') AT TIME ZONE 'Asia/Seoul')`;

/** 레벨업에 필요한 경험치 = 현재 레벨 × 기본값 (127 부터 모든 등급 100 → Lv.n→n+1 에 n×100) */
export const expToNextLevel = (level, baseExpPerLevel) => level * baseExpPerLevel;

/** Lv.1·경험치 0부터 지금까지 모은 경험치 총량 = base × (1 + 2 + … + (level−1)) + exp */
export const totalExpOf = (level, exp, baseExpPerLevel) => baseExpPerLevel * (level - 1) * level / 2 + exp;

/**
 * 경험치를 더했을 때 결과 (DB는 안 바꿈). 만렙이 되면 남는 경험치는 wasted 로 버려진다.
 * @returns { level, exp, wasted }
 */
export function simulateAddExp(level, exp, add, maxLevel, base) {
  if (level >= maxLevel) return { level, exp: 0, wasted: add };
  let cur = exp + add;
  while (level < maxLevel && cur >= expToNextLevel(level, base)) {
    cur -= expToNextLevel(level, base);
    level += 1;
  }
  if (level >= maxLevel) return { level, exp: 0, wasted: cur };
  return { level, exp: cur, wasted: 0 };
}

/**
 * 경험치 추가 + 레벨업 계산. 최대 레벨에서는 경험치가 쌓이지 않는다.
 * @returns { level, exp, expToNext, leveledUp }
 */
export async function addPetExp(client, userPetId, exp) {
  if (!Number.isInteger(exp) || exp < 0) throw new AppError('VALIDATION', 'exp는 0 이상 정수');

  const { rows } = await client.query(
    `SELECT p.level, p.exp, g.max_level, g.base_exp_per_level
       FROM user_pet p
       JOIN pet_species s ON s.species_id = p.species_id
       JOIN pet_grade_rule g ON g.grade = s.grade
      WHERE p.user_pet_id = $1 FOR UPDATE`, [userPetId]);
  if (!rows.length) throw new AppError('NOT_FOUND', '펫 없음');

  const { max_level: maxLevel, base_exp_per_level: base } = rows[0];
  const before = rows[0].level;

  if (before >= maxLevel) {
    return { level: before, exp: 0, expToNext: 0, leveledUp: false };
  }
  const { level, exp: cur } = simulateAddExp(before, rows[0].exp, exp, maxLevel, base);

  await client.query('UPDATE user_pet SET level = $2, exp = $3 WHERE user_pet_id = $1', [userPetId, level, cur]);
  return {
    level, exp: cur,
    expToNext: level >= maxLevel ? 0 : expToNextLevel(level, base),
    leveledUp: level > before,
  };
}

/**
 * 전투 능력치 합산 → CombatStats (명세서 7장).
 * = 펫 기본값(등급·레벨·진화) + 장착 장비 + 영구 스탯 강화
 * 소유자 검증 포함: 다른 사람 펫이면 NOT_FOUND.
 */
export async function getPetCombatStats(db, userId, userPetId) {
  const { rows } = await db.query(
    `SELECT p.level, p.evolution_stage, s.grade,
            a.ability_id, a.code AS ability_code, a.name AS ability_name, a.effect_value, a.cooldown_sec
       FROM user_pet p
       JOIN pet_species s ON s.species_id = p.species_id
       JOIN ability a ON a.ability_id = s.innate_ability_id
      WHERE p.user_pet_id = $1 AND p.user_id = $2`, [userPetId, userId]);
  if (!rows.length) throw new AppError('NOT_FOUND', '펫 없음');
  const pet = rows[0];

  // 1) 기본값 = 등급 기본값 × 진화 배율 (레벨 무관)
  const base = BASE_STATS[pet.grade];
  const mul = EVOLUTION_MULTIPLIER[pet.evolution_stage] ?? 1;
  const stats = {};
  for (const code of Object.keys(base)) stats[code] = Math.floor(base[code] * mul);

  // 2) 장착 장비
  const eq = await db.query(
    `SELECT e.stat_code, e.stat_value
       FROM user_pet_equipment upe JOIN equipment e ON e.equipment_id = upe.equipment_id
      WHERE upe.user_pet_id = $1`, [userPetId]);
  for (const r of eq.rows) stats[r.stat_code] = (stats[r.stat_code] ?? 0) + Number(r.stat_value);

  // 3) 영구 스탯 강화 (계정 전체 적용 [가정]). scope='PET' 코드만 합산 — 미니게임용(PROJECTILE_COUNT 등)은 GameStart.upgrades 로 따로 전달
  const up = await db.query(
    `SELECT u.stat_code, r.value_bonus
       FROM user_stat_upgrade u
       JOIN stat_upgrade_rule r ON r.stat_code = u.stat_code AND r.level = u.level
       JOIN stat_code c ON c.stat_code = u.stat_code AND c.scope = 'PET'
      WHERE u.user_id = $1 AND u.level > 0`, [userId]);
  for (const r of up.rows) stats[r.stat_code] = (stats[r.stat_code] ?? 0) + Number(r.value_bonus);

  return {
    attack: stats.ATTACK ?? 0,
    maxHp: stats.MAX_HP ?? 0,
    moveSpeed: stats.MOVE_SPEED ?? 0,
    bulletSpeed: stats.BULLET_SPEED ?? 0,
    ability: {
      abilityId: pet.ability_id, code: pet.ability_code, name: pet.ability_name,
      effectValue: Number(pet.effect_value), cooldownSec: pet.cooldown_sec,
    },
  };
}

/** 배고픔이 기준(game_setting SORTIE_MIN_HUNGER) 미만이면 PET_TOO_HUNGRY */
export async function assertPetCanSortie(db, userId, userPetId) {
  const { rows } = await db.query(
    'SELECT hunger FROM user_pet WHERE user_pet_id = $1 AND user_id = $2', [userPetId, userId]);
  if (!rows.length) throw new AppError('NOT_FOUND', '펫 없음');
  const min = await getSetting(db, 'SORTIE_MIN_HUNGER', 30);
  if (rows[0].hunger < min) throw new AppError('PET_TOO_HUNGRY', `배고픔이 ${min} 이상이어야 출전할 수 있습니다`);
  return true;
}

async function selectPets(db, userId, userPetId = null) {
  const { rows } = await db.query(
    `SELECT p.user_pet_id, p.nickname, p.level, p.exp, p.evolution_stage, p.hunger, p.affection, p.is_representative,
            s.species_id, s.name AS species_name, s.grade, s.model_url, s.code AS species_code, s.image_url,
            g.max_level, g.base_exp_per_level,
            a.ability_id, a.code AS ability_code, a.name AS ability_name, a.effect_value, a.cooldown_sec,
            k.skin_id, k.code AS skin_code, k.name AS skin_name, k.model_url AS skin_model_url, k.image_url AS skin_image_url, k.model_height AS skin_model_height,
            EXISTS (SELECT 1 FROM pet_interaction_log l WHERE l.user_pet_id = p.user_pet_id AND l.interaction_type = 'PET'
                       AND l.created_at >= ${TODAY_START_KST}) AS patted_today
       FROM user_pet p
       JOIN pet_species s ON s.species_id = p.species_id
       JOIN pet_grade_rule g ON g.grade = s.grade
       JOIN ability a ON a.ability_id = s.innate_ability_id
       LEFT JOIN pet_skin k ON k.skin_id = p.skin_id
      WHERE p.user_id = $1 AND ($2::bigint IS NULL OR p.user_pet_id = $2)
      ORDER BY p.is_representative DESC, p.user_pet_id`, [userId, userPetId]);
  const min = await getSetting(db, 'SORTIE_MIN_HUNGER', 30);
  return rows.map(row => toPetDto(row, min));
}

export function listPets(db, userId) {
  return selectPets(db, userId);
}

export async function getPet(db, userId, userPetId) {
  if (userPetId == null) throw new AppError('NOT_FOUND', '펫 없음');
  const [pet] = await selectPets(db, userId, userPetId);
  if (!pet) throw new AppError('NOT_FOUND', '펫 없음');
  return pet;
}

export function toPetDto(r, sortieMinHunger) {
  return {
    userPetId: r.user_pet_id,
    species: {
      speciesId: r.species_id, name: r.species_name, grade: r.grade, modelUrl: r.model_url,
      code: r.species_code, imageUrl: r.image_url,
      ability: { abilityId: r.ability_id, code: r.ability_code, name: r.ability_name,
                 effectValue: Number(r.effect_value), cooldownSec: r.cooldown_sec },
    },
    nickname: r.nickname,
    level: r.level, exp: r.exp, maxLevel: r.max_level,
    expToNext: r.level >= r.max_level ? 0 : expToNextLevel(r.level, r.base_exp_per_level),
    totalExp: totalExpOf(r.level, r.exp, r.base_exp_per_level),   // Lv.1부터 모은 경험치 (전승하면 이만큼 넘어감)
    evolutionStage: r.evolution_stage,
    hunger: r.hunger, affection: r.affection,
    isRepresentative: r.is_representative,
    canSortie: r.hunger >= sortieMinHunger,
    pattedToday: !!r.patted_today,   // 오늘 쓰다듬었는지 (쓰다듬기는 펫마다 하루 1번)
    // 끼고 있는 스킨 (없으면 null = 기본 모습)
    skin: r.skin_id ? { skinId: r.skin_id, code: r.skin_code, name: r.skin_name, modelUrl: r.skin_model_url,
                        imageUrl: r.skin_image_url, modelHeight: r.skin_model_height === null ? null : Number(r.skin_model_height) } : null,
  };
}

/**
 * 대표 펫(마이룸에서 따라다니는 펫) 장착·해제. withTransaction 안에서 호출.
 * 한 사람에 대표 펫은 1마리 (uq_user_pet_one_rep) → 다른 펫을 먼저 내린 뒤 올린다.
 */
export async function setRepresentative(client, userId, userPetId, on) {
  const own = await client.query(
    'SELECT 1 FROM user_pet WHERE user_id = $1 AND user_pet_id = $2 FOR UPDATE', [userId, userPetId]);
  if (!own.rows.length) throw new AppError('NOT_FOUND', '펫 없음');
  if (on) {
    await client.query(
      'UPDATE user_pet SET is_representative = FALSE WHERE user_id = $1 AND is_representative AND user_pet_id <> $2',
      [userId, userPetId]);
  }
  await client.query('UPDATE user_pet SET is_representative = $3 WHERE user_id = $1 AND user_pet_id = $2',
    [userId, userPetId, on]);
  return getPet(client, userId, userPetId);
}
