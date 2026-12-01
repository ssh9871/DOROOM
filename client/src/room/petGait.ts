import { Quaternion, Vector3 } from '@babylonjs/core/Maths/math.vector';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';

/**
 * 🟩 생성 모델 펫(뼈대·걷기 애니메이션 없음)의 다리 걷기 동작 (창규)
 * 강아지·고양이·판다·구미호는 모델 안의 Walk 애니메이션을 쓰고,
 * 나머지 생성 모델은 이름이 붙은 다리 부품(foot_*, leg_*, side_foot)을 코드로 번갈아 움직인다.
 * 다리 장식은 이름을 'foot_L_front__anklet' 처럼 지으면 그 다리를 따라 움직인다.
 * 다리 부품이 없는 펫(물고기 등)은 null → 지금처럼 통통 튀며 따라온다.
 *
 * - 발(foot_*)은 몸통과 만나는 엉덩이 높이를 축으로 시계추처럼 앞뒤로 흔든다 → 다리 윗부분이 몸통에서 빠져나오지 않음
 * - 네 발 펫은 강아지·고양이 Walk 처럼 몸통(다리를 뺀 나머지)이 걸음마다 좌우로 살짝 기울고 고개를 돌린다
 *
 * 다리 좌표는 모델 원본 단위(펫 높이 약 1.7)라서, 아래 값도 그 단위 기준이다.
 */
type Leg = { node: TransformNode; x: number; y: number; z: number; turn: Quaternion; phase: number; stride: number; lift: number; swing: number; hip: number };
export type PetGait = { update(moving: boolean, seconds: number): void };

const STEP_RATE = 13;      // 걷는 중 위상 속도 (rad/s) → 약 0.48초에 한 주기 (강아지 Walk 0.5초와 비슷)
const HIP = .26;           // 생성 모델 몸통 아랫면 높이 (다리가 몸통에 들어가는 곳) — 발을 흔드는 축
const BODY_ROLL = .07;     // 몸통 좌우 기울기 (rad, 약 4° — 강아지 Walk 과 같은 크기)
const BODY_YAW = .06;      // 몸통 좌우 돌리기 (rad)

export function createPetGait(meshes: AbstractMesh[], actor: TransformNode): PetGait | null {
  const model = actor.getChildren()[0] as TransformNode | undefined;
  if (!model) return null;
  const legName = (name: string) => name.split('__')[0];
  const parts = meshes.filter(mesh => /^(foot_|leg_|side_foot)/.test(mesh.name) && !mesh.name.includes('__'));
  if (!parts.length) return null;
  // 다리 장식(발찌 등)은 그 다리에 붙여서 같이 움직이게 한다
  for (const deco of meshes.filter(mesh => mesh.name.includes('__'))) {
    const leg = parts.find(part => part.name === legName(deco.name));
    if (leg) deco.setParent(leg);
  }
  const feet = parts.filter(mesh => mesh.name.startsWith('foot_'));
  const biped = feet.length === 2 && parts.length === 2;   // 병아리·펭귄·앵무새: 두 발로 뒤뚱뒤뚱
  const crawler = parts.some(mesh => mesh.name === 'side_foot');   // 애벌레: 앞에서 뒤로 물결치듯
  const quadruped = feet.length === 4 && !crawler;

  // 네 발 펫: 다리를 뺀 나머지 부품(몸통·얼굴·장식)을 하나로 묶어 몸통 중심에서 살짝 기울인다
  let torso: TransformNode | null = null;
  const holder = parts[0].parent as TransformNode | null;
  if (quadruped && holder) {
    torso = new TransformNode('gait_torso', parts[0].getScene());
    torso.parent = holder;
    torso.position.set(0, .8, 0);   // 몸통 가운데
    for (const child of holder.getChildren() as TransformNode[]) {
      if (child === torso || parts.includes(child as AbstractMesh)) continue;
      child.setParent(torso);
    }
  }

  const legs: Leg[] = parts.map(node => {
    const { x, y, z } = node.position;
    let phase: number;
    let stride = 0, lift = .10, swing = .38, hip = HIP;
    if (node.name.startsWith('leg_')) {
      // 게 다리 leg_{-1|1}_{0..2}: 한쪽 0·2번과 반대쪽 1번이 같이 움직이는 삼각 보행
      const [, side, index] = node.name.split('_').map(Number);
      phase = ((side > 0 ? 0 : 1) + index) % 2 * Math.PI;
      stride = .05; lift = .09; swing = 0; hip = y;
    } else if (crawler) {
      // 앞발부터 뒤로 차례차례 (z 가 클수록 먼저)
      phase = -z * 4.5 + (x < 0 ? 0 : Math.PI / 3);
      stride = .05; lift = .08; swing = .2; hip = y;
    } else if (biped) {
      phase = x < 0 ? 0 : Math.PI;
      lift = .12; swing = .34;
    } else {
      // 네 발: 대각선 짝(왼앞+오른뒤 / 오른앞+왼뒤)이 같이 나가는 종종걸음
      const front = node.name.endsWith('_front');
      const left = node.name.includes('_L_');
      phase = front === left ? 0 : Math.PI;
    }
    // glTF 부품은 rotationQuaternion 으로 돌므로, 원래 회전에 앞뒤 흔들림을 곱해서 쓴다
    const turn = node.rotationQuaternion?.clone() ?? Quaternion.FromEulerVector(node.rotation);
    node.rotationQuaternion = turn.clone();
    return { node, x, y, z, turn, phase, stride, lift, swing, hip };
  });
  const base = { y: model.position.y, rz: model.rotation.z };
  const scale = model.scaling.y || 1;
  const tilt = new Quaternion();
  let cycle = 0;
  let amount = 0;   // 0 = 서 있음, 1 = 걷는 중 (멈출 때 부드럽게 제자리로)
  return {
    update(moving, seconds) {
      const dt = Math.min(Math.max(seconds, 0), .05);
      amount += ((moving ? 1 : 0) - amount) * Math.min(1, dt * (moving ? 10 : 6));
      if (moving) cycle += dt * STEP_RATE;
      // 몸 전체는 한 걸음마다 살짝 오르내림 (월드 단위 약 2.5cm). 발은 그만큼 내려서 바닥에 붙어 있게 한다
      const bob = (1 - Math.cos(cycle * 2)) / 2 * .025 * amount;
      model.position.y = base.y + bob;
      model.rotation.z = base.rz + (biped ? Math.sin(cycle) * .1 * amount : 0);   // 두 발 펫은 좌우로 뒤뚱
      if (torso) {
        // 강아지·고양이처럼 몸통만 걸음에 맞춰 좌우로 기울고 살짝 고개를 돌림 (다리는 그대로 바닥을 디딤)
        torso.rotation.z = Math.sin(cycle) * BODY_ROLL * amount;
        torso.rotation.y = Math.sin(cycle + Math.PI / 2) * BODY_YAW * amount;
      }
      for (const leg of legs) {
        const t = cycle + leg.phase;
        const a = Math.sin(t) * leg.swing * amount;        // 앞뒤 흔들기 각도 (+ = 발이 앞으로)
        const up = (Math.max(0, Math.cos(t)) * leg.lift - bob / scale) * amount;   // 앞으로 내딛는 동안만 들어 올림
        // 엉덩이(hip)를 축으로 돌린 위치: 축 아래 d 만큼 떨어진 발 중심이 앞(z)·위로 움직인다
        const d = leg.y - leg.hip;
        leg.node.position.set(
          leg.x,
          leg.hip + d * Math.cos(a) + up,
          leg.z - d * Math.sin(a) + Math.sin(t) * leg.stride * amount,
        );
        if (leg.swing) leg.turn.multiplyToRef(Quaternion.RotationAxisToRef(Vector3.Right(), -a, tilt), leg.node.rotationQuaternion!);
      }
    },
  };
}
