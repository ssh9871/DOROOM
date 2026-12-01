import type { PetDetail, UserEquipment } from '../../../shared/types.ts';

export const petGearSlots = [
  { type: 'HEAD', label: '모자', image: 'helmet', lineCode: 'HELMET' },
  { type: 'ACCESSORY', label: '목걸이', image: 'glove', lineCode: 'GLOVE' },
  { type: 'FEET', label: '신발', image: 'boots', lineCode: 'BOOTS' },
] as const;

export const petGearGrades = [
  { grade: 'NORMAL', label: '노말' },
  { grade: 'RARE', label: '레어' },
  { grade: 'LEGEND', label: '레전드' },
] as const;

export function petGearByPart(detail: Pick<PetDetail, 'equipments'>) {
  return petGearSlots.map(({ type }) => detail.equipments.find(slot => slot.equipment?.slotType === type)?.equipment ?? null);
}

export function targetPetGearSlot(detail: Pick<PetDetail, 'equipments' | 'equipSlotCount'>, lineCode: string, preferredSlot: number | null = null) {
  const open = detail.equipments.filter(slot => slot.slotNo <= detail.equipSlotCount);
  if (preferredSlot !== null && open.some(slot => slot.slotNo === preferredSlot)) return preferredSlot;
  return open.find(slot => slot.equipment?.lineCode === lineCode)?.slotNo ?? open.find(slot => !slot.equipment)?.slotNo ?? null;
}

export function petGearChoices(detail: Pick<PetDetail, 'equipments' | 'equipSlotCount'>, bag: UserEquipment[], lineCode: string) {
  const slotNo = targetPetGearSlot(detail, lineCode);
  const current = detail.equipments.find(slot => slot.equipment?.lineCode === lineCode);
  const grades = petGearGrades.map(({ grade }) => {
    if (slotNo === null) return null;
    return bag.find(({ equipment, quantity }) => quantity > 0 && equipment.lineCode === lineCode
      && equipment.grade === grade && equipment.equipmentId !== current?.equipment?.equipmentId)?.equipment ?? null;
  });
  return { slotNo, grades, equippedSlot: current?.slotNo ?? null };
}
