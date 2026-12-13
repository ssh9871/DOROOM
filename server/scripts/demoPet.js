import { pool, withTransaction } from '../src/db/pool.js';

const url = new URL(process.env.DATABASE_URL);
if (process.env.NODE_ENV === 'production' || !['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) {
  throw new Error('로컬 개발 DB에서만 실행할 수 있습니다.');
}

const names = ['구름냥', '초코콩', '밤토리', '파도타기', '모찌곰', '달토끼', '민트별', '감자왕', '두부집사', '새벽여우'];
const scores = [9870, 8430, 7250, 6180, 5090, 4460, 3350, 2520, 1680, 870];

const rankingsOnly = process.argv.includes('--rankings-only');
if (process.argv.slice(2).some(arg => arg !== '--rankings-only')) throw new Error('지원하지 않는 옵션입니다.');

try {
  await withTransaction(async db => {
    if (!rankingsOnly) {
      const { rows } = await db.query("SELECT user_id FROM app_user WHERE login_id IN ('kim','lee') FOR UPDATE");
      if (rows.length !== 2) throw new Error('kim, lee 계정이 필요합니다. db:init을 먼저 실행하세요.');
      const ids = rows.map(row => row.user_id);
      await db.query('DELETE FROM user_stage_clear WHERE user_id = ANY($1)', [ids]);
      await db.query("DELETE FROM game_run WHERE user_id = ANY($1) AND mode='STAGE' AND cleared", [ids]);
      await db.query('DELETE FROM user_stat_upgrade WHERE user_id = ANY($1)', [ids]);

    }
    const result = await db.query(`
      WITH entrants AS (
        INSERT INTO app_user(login_id, password_hash, nickname)
        SELECT 'rank_demo_' || i, '!disabled', nick
          FROM unnest($1::text[]) WITH ORDINALITY AS t(nick, i)
        ON CONFLICT (login_id) DO UPDATE SET nickname = excluded.nickname
          WHERE app_user.password_hash = '!disabled'
        RETURNING user_id, login_id
      )
      SELECT user_id FROM entrants ORDER BY split_part(login_id, '_', 3)::int`, [names]);
    if (result.rowCount !== names.length) throw new Error('더미 ID와 기존 계정이 충돌합니다.');
    const bots = result.rows.map(row => row.user_id);
    const week = "date_trunc('week', now() AT TIME ZONE 'Asia/Seoul')";
    // seed_and_test_v2.sql inserts two simultaneous, petless sample runs on fresh installs.
    await db.query(`DELETE FROM game_run g USING app_user u
      WHERE g.user_id = u.user_id AND g.mode = 'ENDLESS' AND g.status = 'FINISHED'
        AND g.week_start = ${week}::date AND g.user_pet_id IS NULL
        AND g.started_at = g.ended_at AND g.survival_ms = 0 AND g.kill_count = 0
        AND (u.login_id, g.species_id, g.pet_level_snapshot, g.score)
          IN (('lee', 3, 1, 900), ('kim', 2, 2, 700))`);
    await db.query(`DELETE FROM game_run WHERE user_id = ANY($1) AND mode='ENDLESS'
      AND week_start IN (${week}::date, ${week}::date + 7)`, [bots]);
    await db.query(`
      INSERT INTO game_run(user_id, species_id, pet_level_snapshot, pet_stage_snapshot,
        mode, status, week_start, score, reached_wave, kill_count, survival_ms, started_at, ended_at)
      SELECT uid, 3, 1, 1, 'ENDLESS', 'FINISHED', week_start, score, 12-i, 220-19*i,
        360000-30000*i, finish-(360-30*i)*interval '1 second', finish
      FROM unnest($1::bigint[], $2::int[]) WITH ORDINALITY AS t(uid, score, i)
      CROSS JOIN (VALUES
        (${week}::date, now()),
        (${week}::date + 7, (${week} + interval '7 days') AT TIME ZONE 'Asia/Seoul')
      ) AS weeks(week_start, finish)`, [bots, scores]);
  });
  if (!rankingsOnly) console.log('kim, lee 스테이지 및 강화 초기화 완료.');
  console.log('이번 주와 다음 주 무한모드 더미 기록 각 10건 적용.');
} finally {
  await pool.end();
}
