// 🟩 도로팜 — 장비 (명세서 4장)
// 12/7 창규: 장비 합치기(3개 → 다음 등급) 대신 "셀로 바꾸기"로 변경.
//  - GET  /equipments          장비 도감 (등급별 능력치·셀로 바꿀 때 받는 셀)
//  - POST /equipments/salvage  가방에 있는 장비 n개 → 등급별 셀 (펫이 끼고 있는 건 제외)
import { Router } from 'express';
import { ok } from '../utils/response.js';
import { AppError } from '../utils/errors.js';
import { wrap } from '../middleware/errorHandler.js';
import { requireAuth } from '../middleware/auth.js';
import { pool, withTransaction } from '../db/pool.js';
import { addCell } from '../services/cellService.js';
import { useEquipment, equipmentDto } from '../services/inventoryService.js';

const router = Router();
router.use(requireAuth);

router.get('/', wrap(async (req, res) => {
  const { rows } = await pool.query(
    'SELECT * FROM equipment WHERE is_active ORDER BY line_code, CASE grade WHEN \'NORMAL\' THEN 1 WHEN \'RARE\' THEN 2 ELSE 3 END');
  ok(res, rows.map(equipmentDto));
}));

/** {equipmentId, quantity=1} → {equipmentId, quantity(남은 개수), gainedCell, balance} */
router.post('/salvage', wrap(async (req, res) => {
  const equipmentId = Number(req.body?.equipmentId);
  const quantity = req.body?.quantity === undefined ? 1 : Number(req.body.quantity);
  if (!Number.isInteger(equipmentId) || equipmentId <= 0) throw new AppError('VALIDATION', 'equipmentId가 필요합니다');
  if (!Number.isInteger(quantity) || quantity <= 0 || quantity > 999) throw new AppError('VALIDATION', 'quantity는 1~999');
  const result = await withTransaction(async (client) => {
    const eq = await client.query('SELECT salvage_cell FROM equipment WHERE equipment_id = $1', [equipmentId]);
    if (!eq.rows.length) throw new AppError('NOT_FOUND', '없는 장비');
    const each = eq.rows[0].salvage_cell;
    if (each <= 0) throw new AppError('VALIDATION', '셀로 바꿀 수 없는 장비');
    await useEquipment(client, req.userId, equipmentId, quantity);             // 가방에 모자라면 NOT_ENOUGH_ITEM
    const gainedCell = each * quantity;
    const balance = await addCell(client, req.userId, gainedCell, 'EQUIP_SALVAGE', equipmentId);
    const left = await client.query(
      'SELECT quantity FROM user_equipment WHERE user_id = $1 AND equipment_id = $2', [req.userId, equipmentId]);
    return { equipmentId, quantity: left.rows[0]?.quantity ?? 0, gainedCell, balance };
  });
  ok(res, result);
}));

export default router;
