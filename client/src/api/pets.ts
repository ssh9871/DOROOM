// 🟩 펫 창(P) API  담당: 창규
import type { ExpTransferPreview, ExpTransferResult, Item, Pet, PetDetail, PetGear, SalvageResult } from '../../../shared/types';
import { authRequest } from './shop';

export const getMyPets = () => authRequest<Pet[]>('/pets');
// 대표 펫(마이룸에서 따라다니는 펫) 장착·해제
export const setRepresentativePet = (userPetId: number, isRepresentative: boolean) =>
  authRequest<Pet>(`/pets/${userPetId}`, { method: 'PATCH', body: JSON.stringify({ isRepresentative }) });
// 펫 상세 (칸 3개 + 전투 능력치) · 장비 장착(교체 포함) · 해제
export const getPetDetail = (userPetId: number) => authRequest<PetDetail>(`/pets/${userPetId}`);
export const equipToPet = (userPetId: number, slotNo: number, equipmentId: number) =>
  authRequest<PetDetail>(`/pets/${userPetId}/equipments/${slotNo}`, { method: 'PUT', body: JSON.stringify({ equipmentId }) });
export const unequipFromPet = (userPetId: number, slotNo: number) =>
  authRequest<PetDetail>(`/pets/${userPetId}/equipments/${slotNo}`, { method: 'DELETE' });
// 내 펫 전부의 장비 칸 (누가 어떤 장비를 끼고 있는지)
export const getPetGear = () => authRequest<PetGear[]>('/pets/equipments');
// 돌보기·성장: 밥·간식·장난감 주기 / 쓰다듬기 / 경험치 포션 / 진화
// quantity: 한 번에 쓸 개수 (생략 = 1개). 밥 주기 응답의 quantity 는 실제로 쓴 개수 (가득 차면 덜 씀)
export const feedPet = (userPetId: number, itemId: number, quantity = 1) =>
  authRequest<{ pet: Pet; used: Item; quantity: number }>(`/pets/${userPetId}/feed`, { method: 'POST', body: JSON.stringify({ itemId, quantity }) });
export const patPet = (userPetId: number) => authRequest<Pet>(`/pets/${userPetId}/pat`, { method: 'POST' });
export const usePetPotion = (userPetId: number, itemId: number, quantity = 1) =>
  authRequest<Pet>(`/pets/${userPetId}/use-potion`, { method: 'POST', body: JSON.stringify({ itemId, quantity }) });
export const evolvePet = (userPetId: number) => authRequest<Pet>(`/pets/${userPetId}/evolve`, { method: 'POST' });
// 경험치 전승: from 펫이 모은 경험치 전부 → to 펫 (같은 등급·윗등급만, from 은 Lv.1·0단계로). preview 는 DB를 안 바꿈
export const previewExpTransfer = (fromUserPetId: number, toUserPetId: number) =>
  authRequest<ExpTransferPreview>(`/pets/transfer-exp/preview?fromUserPetId=${fromUserPetId}&toUserPetId=${toUserPetId}`);
export const transferPetExp = (fromUserPetId: number, toUserPetId: number) =>
  authRequest<ExpTransferResult>('/pets/transfer-exp', { method: 'POST', body: JSON.stringify({ fromUserPetId, toUserPetId }) });
// 장비 셀로 바꾸기: 가방에 있는 장비 quantity개 → 등급별 셀 (노말 10 · 레어 25 · 레전드 60)
export const salvageEquipment = (equipmentId: number, quantity = 1) =>
  authRequest<SalvageResult>('/equipments/salvage', { method: 'POST', body: JSON.stringify({ equipmentId, quantity }) });
