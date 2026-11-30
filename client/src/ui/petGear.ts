import type { PetDetail } from '../../../shared/types.ts';

export const petGearSlots = [
  { type: 'HEAD', label: '모자', image: 'helmet' },
  { type: 'ACCESSORY', label: '목걸이', image: 'glove' },
  { type: 'FEET', label: '신발', image: 'boots' },
] as const;

export function petGearByPart(detail: Pick<PetDetail, 'equipments'>) {
  return petGearSlots.map(({ type }) => detail.equipments.find(slot => slot.equipment?.slotType === type)?.equipment ?? null);
}
