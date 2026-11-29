// 🟩 펫 스킨 API (서버: server/src/routes/skins.js, PUT /pets/:id/skin)  담당: 창규
import type { Pet, PetSkin } from '../../../shared/types';
import { authRequest } from './shop';

export const getSkins = () => authRequest<PetSkin[]>('/skins');
// 사면 셀이 빠지고 그 펫에게 바로 입혀짐
export const buySkin = (skinId: number) =>
  authRequest<{ balance: number; skin: PetSkin; pet: Pet }>(`/skins/${skinId}/buy`, { method: 'POST' });
// 산 스킨 입히기 (skinId) · 벗기기 (null)
export const setPetSkin = (userPetId: number, skinId: number | null) =>
  authRequest<Pet>(`/pets/${userPetId}/skin`, { method: 'PUT', body: JSON.stringify({ skinId }) });
