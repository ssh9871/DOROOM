// 🟩 도로팜 — 펫 스킨 상점 (창규, 11/30)
import { Router } from 'express';
import { pool, withTransaction } from '../db/pool.js';
import { ok } from '../utils/response.js';
import { AppError } from '../utils/errors.js';
import { wrap } from '../middleware/errorHandler.js';
import { requireAuth } from '../middleware/auth.js';
import { listSkins, buySkin } from '../services/skinService.js';

const router = Router();
router.use(requireAuth);

// GET /skins → PetSkin[]   (owned: 샀는지, userPetId: 그 종 내 펫, equipped: 끼고 있는지)
router.get('/', wrap(async (req, res) => ok(res, await listSkins(pool, req.userId))));

// POST /skins/:skinId/buy → {balance, skin, pet}   셀 차감 + 스킨 지급 + 그 펫에게 바로 착용 (한 트랜잭션)
router.post('/:skinId/buy', wrap(async (req, res) => {
  const skinId = Number(req.params.skinId);
  if (!Number.isInteger(skinId)) throw new AppError('VALIDATION', 'skinId 필요');
  ok(res, await withTransaction(client => buySkin(client, req.userId, skinId)));
}));

export default router;
