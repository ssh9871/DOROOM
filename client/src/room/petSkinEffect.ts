// 🟩 스킨 효과 (창규): 특정 스킨을 장착한 펫 주위로 날리는 입자 효과. 마이룸에서 따라다니는 펫에 붙는다.
//   bamboo  — 무술가 판다: 발밑에서 대나무 잎이 뒤로 흩날리고, 흰 바람 줄기가 뒤로 휙휙 지나간다
//   foxfire — 월하 구미호: 보랏빛 여우불 3개가 몸 주위를 빙글빙글 돌며 작은 불티를 흘리고, 발밑엔 옅은 보랏빛 안개,
//             뒤로는 작은 초승달 모양 가루가 바람에 흩날리고, 달빛 가루가 반짝임
//   (모두 걸을 때만 나오고, 멈추면 새로 나오지 않음)
import type { Scene } from '@babylonjs/core/scene';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { Color4 } from '@babylonjs/core/Maths/math.color';
import { ParticleSystem } from '@babylonjs/core/Particles/particleSystem';
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture';
import type { Particle } from '@babylonjs/core/Particles/particle';
import { MeshBuilder } from '@babylonjs/core/Meshes/meshBuilder';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Mesh } from '@babylonjs/core/Meshes/mesh';

export type SkinEffect = 'bamboo' | 'foxfire';

/** 스킨 코드 → 효과 (없으면 효과 없음) */
export const skinEffectOf = (skinCode?: string | null): SkinEffect | null =>
  skinCode === 'panda-martial' ? 'bamboo' : skinCode === 'gumiho-dark' ? 'foxfire' : null;

/** 대나무 잎: 가늘고 길쭉한 잎 (양 끝 뾰족) + 가운데 잎맥, 밝은 연두 ~ 짙은 초록 */
function bambooLeafTexture(scene: Scene) {
  const size = 64;
  const tex = new DynamicTexture('skin-bamboo-leaf', { width: size, height: size }, scene, false);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.clearRect(0, 0, size, size);
  ctx.save();
  ctx.translate(32, 32);
  ctx.rotate(-Math.PI / 4);                      // 대각선으로 눕혀 텍스처 칸을 길게 씀
  ctx.beginPath();
  ctx.moveTo(-30, 0);                            // 잎자루 쪽 끝
  ctx.bezierCurveTo(-18, -9, 10, -8, 30, 0);     // 위 가장자리
  ctx.bezierCurveTo(10, 7, -18, 8, -30, 0);      // 아래 가장자리
  ctx.closePath();
  const fill = ctx.createLinearGradient(-30, 0, 30, 0);
  fill.addColorStop(0, 'rgba(70,128,52,1)');
  fill.addColorStop(.55, 'rgba(112,176,72,1)');
  fill.addColorStop(1, 'rgba(160,206,96,1)');
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.strokeStyle = 'rgba(48,96,40,.9)';
  ctx.lineWidth = 1.2;
  ctx.stroke();
  ctx.beginPath();                               // 가운데 잎맥
  ctx.moveTo(-27, 0); ctx.lineTo(26, 0);
  ctx.strokeStyle = 'rgba(214,236,160,.85)';
  ctx.lineWidth = 1.1;
  ctx.stroke();
  ctx.restore();
  tex.hasAlpha = true;
  tex.update();
  return tex;
}

/** 바람 줄기: 가운데가 진하고 양 끝으로 갈수록 사라지는 가는 흰 선 (세로 방향 — 움직이는 쪽으로 늘어남) */
function windStreakTexture(scene: Scene) {
  const w = 16, h = 128;
  const tex = new DynamicTexture('skin-wind-streak', { width: w, height: h }, scene, false);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.clearRect(0, 0, w, h);
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, 'rgba(255,255,255,0)');
  g.addColorStop(.35, 'rgba(255,255,255,.9)');
  g.addColorStop(.7, 'rgba(255,255,255,.6)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.ellipse(w / 2, h / 2, 3.6, h / 2, 0, 0, Math.PI * 2);
  ctx.fill();
  tex.hasAlpha = true;
  tex.update();
  return tex;
}

/** 여우불: 아래는 둥글고 위로 뾰족하게 흔들리는 불꽃, 가운데는 거의 흰 연보라 → 바깥은 보라로 번짐 */
function foxfireTexture(scene: Scene) {
  const size = 64;
  const tex = new DynamicTexture('skin-foxfire', { width: size, height: size }, scene, false);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.clearRect(0, 0, size, size);
  const glow = ctx.createRadialGradient(32, 40, 2, 32, 38, 30);   // 바깥 은은한 빛
  glow.addColorStop(0, 'rgba(190,140,255,.55)');
  glow.addColorStop(1, 'rgba(120,60,200,0)');
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, size, size);
  ctx.beginPath();                                                // 불꽃 모양: 둥근 밑동에서 위로 가늘게 휘어 올라간 뾰족한 끝
  ctx.moveTo(35, 2);
  ctx.bezierCurveTo(33, 14, 46, 24, 45, 40);
  ctx.bezierCurveTo(44, 54, 20, 55, 19, 42);
  ctx.bezierCurveTo(18, 32, 27, 28, 28, 18);
  ctx.bezierCurveTo(30, 24, 33, 20, 35, 2);
  const core = ctx.createRadialGradient(32, 42, 1, 32, 36, 22);
  core.addColorStop(0, 'rgba(250,240,255,1)');
  core.addColorStop(.35, 'rgba(190,130,255,1)');
  core.addColorStop(.8, 'rgba(130,60,215,.85)');
  core.addColorStop(1, 'rgba(110,40,200,0)');
  ctx.fillStyle = core;
  ctx.fill();
  tex.hasAlpha = true;
  tex.update();
  return tex;
}

/** 구름 안개: 부드러운 원 여러 개를 겹친 몽글몽글한 안개 덩어리 (가장자리는 자연스럽게 사라짐) */
function fogTexture(scene: Scene, name: string, seed: number) {
  const size = 128;
  const tex = new DynamicTexture(name, { width: size, height: size }, scene, false);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.clearRect(0, 0, size, size);
  let r = seed;
  const rand = () => { r = (r * 9301 + 49297) % 233280; return r / 233280; };   // 매번 같은 모양
  // 뭉게구름: 가장자리 둘레에 동글동글한 덩어리를 돌려 붙이고 가운데를 채움 (테두리가 몽실몽실하게 보임)
  const blob = (x: number, y: number, rad: number, a: number) => {
    const g = ctx.createRadialGradient(x, y - rad * .15, 0, x, y, rad);
    g.addColorStop(0, `rgba(255,255,255,${a})`);
    g.addColorStop(.55, `rgba(255,255,255,${a * .75})`);
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, rad, 0, Math.PI * 2); ctx.fill();
  };
  blob(64, 68, 40, .5);
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * Math.PI * 2 + rand() * .5, d = 26 + rand() * 8;
    blob(64 + Math.cos(a) * d, 66 + Math.sin(a) * d * .78, 16 + rand() * 9, .55);
  }
  for (let i = 0; i < 5; i++) blob(44 + rand() * 40, 48 + rand() * 34, 12 + rand() * 8, .35);
  tex.hasAlpha = true;
  tex.update();
  return tex;
}

/** 영혼 잔상 띠: 가로로 긴 부드러운 빛줄기 (가운데 밝고 위아래·양끝으로 사라짐) */
function spiritWispTexture(scene: Scene) {
  const w = 32, h = 128;
  const tex = new DynamicTexture('skin-spirit-wisp', { width: w, height: h }, scene, false);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.clearRect(0, 0, w, h);
  for (const [rx, a] of [[14, .35], [7, .7], [3, 1]] as const) {   // 바깥 번짐 → 밝은 심
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, 'rgba(255,255,255,0)');
    g.addColorStop(.3, `rgba(255,255,255,${a})`);
    g.addColorStop(.75, `rgba(255,255,255,${a * .8})`);
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.ellipse(w / 2, h / 2, rx, h / 2, 0, 0, Math.PI * 2); ctx.fill();
  }
  tex.hasAlpha = true;
  tex.update();
  return tex;
}

/** 초승달: 은은하게 빛나는 달빛 초승달 (은백색 ~ 연한 금빛 테두리 + 바깥 빛번짐) */
function crescentTexture(scene: Scene) {
  const size = 64;
  const tex = new DynamicTexture('skin-crescent', { width: size, height: size }, scene, false);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.clearRect(0, 0, size, size);
  const glow = ctx.createRadialGradient(28, 32, 6, 28, 32, 31);   // 달무리
  glow.addColorStop(0, 'rgba(150,100,240,.7)');
  glow.addColorStop(1, 'rgba(120,70,220,0)');
  ctx.fillStyle = glow; ctx.fillRect(0, 0, size, size);
  ctx.save();                                                     // 테두리: 조금 큰 보라 초승달을 먼저
  ctx.beginPath(); ctx.arc(28, 32, 21, 0, Math.PI * 2); ctx.fillStyle = 'rgba(150,100,230,1)'; ctx.fill();
  ctx.globalCompositeOperation = 'destination-out';
  ctx.beginPath(); ctx.arc(38, 26, 17, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  ctx.save();                                                     // 큰 원에서 오른쪽으로 비킨 원을 빼서 초승달
  ctx.beginPath(); ctx.arc(28, 32, 19, 0, Math.PI * 2); ctx.closePath();
  const body = ctx.createLinearGradient(10, 14, 40, 52);
  body.addColorStop(0, 'rgba(255,246,200,1)');
  body.addColorStop(1, 'rgba(236,212,150,1)');
  ctx.fillStyle = body; ctx.fill();
  ctx.globalCompositeOperation = 'destination-out';
  ctx.beginPath(); ctx.arc(37, 27, 17, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  tex.hasAlpha = true;
  tex.update();
  return tex;
}

/** 반짝이 가루: 작은 빛 점 */
function sparkTexture(scene: Scene) {
  const size = 32;
  const tex = new DynamicTexture('skin-spirit-spark', { width: size, height: size }, scene, false);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.clearRect(0, 0, size, size);
  const g = ctx.createRadialGradient(16, 16, 0, 16, 16, 15);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(.25, 'rgba(255,255,255,.8)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, size, size);
  tex.hasAlpha = true;
  tex.update();
  return tex;
}

export function createSkinEffect(scene: Scene) {
  const origin = new Vector3();
  const ps = new ParticleSystem('skin-bamboo', 220, scene);
  ps.particleTexture = bambooLeafTexture(scene);
  ps.emitter = origin;
  ps.minEmitBox = new Vector3(-.35, .02, -.35);   // 발 근처에서 생김
  ps.maxEmitBox = new Vector3(.35, .22, .35);
  ps.color1 = new Color4(1, 1, 1, 1);           // 그림 색 그대로
  ps.color2 = new Color4(.92, 1, .9, 1);
  ps.colorDead = new Color4(.9, 1, .85, 0);
  ps.minSize = .16;
  ps.maxSize = .26;
  ps.minLifeTime = 1.6;
  ps.maxLifeTime = 2.6;
  ps.minEmitPower = .3;
  ps.maxEmitPower = .7;
  ps.gravity = new Vector3(0, -.9, 0);           // 천천히 내려앉음
  ps.minAngularSpeed = -2.4;
  ps.maxAngularSpeed = 2.4;                      // 빙글빙글 돌며 떨어짐
  ps.minInitialRotation = 0;
  ps.maxInitialRotation = Math.PI * 2;
  ps.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  ps.updateSpeed = 1 / 60;
  ps.emitRate = 0;
  // 바람에 흩날림: 펫 뒤쪽으로 밀려나면서 좌우로 살랑살랑, 너무 빨리 떨어지지 않게
  const back = new Vector3(0, 0, -1);
  ps.direction1 = new Vector3(-.5, .7, -1);
  ps.direction2 = new Vector3(.5, 1.2, -.4);
  const baseUpdate = ps.updateFunction;
  ps.updateFunction = (particles: Particle[]) => {
    baseUpdate(particles);
    for (const p of particles) {
      const q = p as Particle & { _seed?: number };
      const seed = q._seed ?? (q._seed = Math.random() * 10);
      const t = p.age;
      p.position.x += Math.sin(t * 2.8 + seed) * .008 + back.x * .004;
      p.position.z += Math.cos(t * 2.2 + seed) * .006 + back.z * .004;
      if (p.direction.y < -.5) p.direction.y = -.5;
    }
  };
  ps.start();
  // 바람 줄기: 걸을 때만, 발 근처에서 뒤쪽으로 빠르게 지나가는 가는 흰 선 (진행 방향으로 늘어나 보임)
  const windOrigin = new Vector3();
  const wind = new ParticleSystem('skin-wind', 60, scene);
  wind.particleTexture = windStreakTexture(scene);
  wind.emitter = windOrigin;
  wind.minEmitBox = new Vector3(-.45, .02, -.2);   // 발 높이 근처
  wind.maxEmitBox = new Vector3(.45, .28, .35);
  wind.color1 = new Color4(1, 1, 1, 1);
  wind.color2 = new Color4(.9, .98, .95, .85);
  wind.colorDead = new Color4(1, 1, 1, 0);
  wind.minSize = .08;
  wind.maxSize = .11;
  wind.minScaleY = 6;
  wind.maxScaleY = 9;                           // 길쭉한 선
  wind.minLifeTime = .45;
  wind.maxLifeTime = .7;
  wind.minEmitPower = 2.2;
  wind.maxEmitPower = 3.0;
  wind.billboardMode = ParticleSystem.BILLBOARDMODE_STRETCHED;   // 날아가는 방향으로 선이 늘어섬
  wind.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  wind.updateSpeed = 1 / 60;
  wind.emitRate = 0;
  wind.start();
  // 여우불: 몸 주위에서 피어올라 천천히 떠오르며 좌우로 흔들리다 사라짐 (빛이 더해지는 방식이라 은은하게 빛남)
  const fireOrigin = new Vector3();
  const fire = new ParticleSystem('skin-foxfire', 80, scene);
  fire.particleTexture = foxfireTexture(scene);
  fire.emitter = fireOrigin;
  fire.minEmitBox = new Vector3(-.5, .15, -.5);
  fire.maxEmitBox = new Vector3(.5, .7, .5);
  fire.color1 = new Color4(1, 1, 1, 1);
  fire.color2 = new Color4(.9, .85, 1, 1);
  fire.colorDead = new Color4(.6, .4, 1, 0);
  fire.minSize = .05;
  fire.maxSize = .08;
  fire.minScaleY = 1.25; fire.maxScaleY = 1.5;   // 세로로 길쭉한 불꽃
  fire.minLifeTime = .35;
  fire.maxLifeTime = .6;
  fire.direction1 = new Vector3(-.15, .6, -.15);
  fire.direction2 = new Vector3(.15, 1, .15);
  fire.minEmitPower = .05;
  fire.maxEmitPower = .15;
  fire.gravity = new Vector3(0, .15, 0);           // 살짝 떠오름
  fire.blendMode = ParticleSystem.BLENDMODE_STANDARD;   // 밝은 바닥에서도 잘 보이게
  fire.isBillboardBased = true;
  fire.updateSpeed = 1 / 60;
  fire.emitRate = 0;
  fire.addSizeGradient(0, .07); fire.addSizeGradient(.3, .09); fire.addSizeGradient(1, .02);   // 불티: 작게 피었다 꺼짐 (값은 실제 크기)
  const fireBase = fire.updateFunction;
  fire.updateFunction = (particles: Particle[]) => {
    fireBase(particles);
    for (const p of particles) {
      const q = p as Particle & { _seed?: number };
      const seed = q._seed ?? (q._seed = Math.random() * 10);
      p.position.x += Math.sin(p.age * 6 + seed) * .004;      // 일렁임
      p.position.z += Math.cos(p.age * 5 + seed) * .004;
    }
  };
  // 도는 여우불 3개 (항상 같은 모양의 불꽃 판이 펫을 바라보는 카메라 쪽을 향함)
  const orbTex = foxfireTexture(scene);
  const orbMat = new StandardMaterial('skin-foxfire-orb', scene);
  orbMat.diffuseTexture = orbTex;
  orbMat.useAlphaFromDiffuseTexture = true;
  orbMat.emissiveColor = new Color3(1, 1, 1);
  orbMat.disableLighting = true;
  orbMat.backFaceCulling = false;
  const orbs = [0, 1, 2].map(i => {
    const m = MeshBuilder.CreatePlane('skin-foxfire-' + i, { size: .38 }, scene);
    m.material = orbMat; m.alphaIndex = 10; m.billboardMode = Mesh.BILLBOARDMODE_ALL; m.isPickable = false; m.setEnabled(false);
    return m;
  });
  let orbAngle = 0, orbShow = 0, lastT = 0;
  // 불티는 도는 여우불 자리에서 생김
  fire.startPositionFunction = (_world, pos) => {
    const o = orbs[Math.floor(Math.random() * orbs.length)].position;
    pos.set(o.x + (Math.random() - .5) * .06, o.y - .05 + Math.random() * .08, o.z + (Math.random() - .5) * .06);
  };
  fire.start();
  // 보랏빛 안개: 발밑에 낮게 깔렸다가 뒤로 천천히 퍼지며 옅어짐
  // 달빛 아래 보라색 안개: 걸으면 몸 뒤로 짙은 보라 안개가 몽글몽글 깔려 천천히 피어오르며 퍼지고(아래 층),
  // 그 위를 달빛 받은 은은한 연보라 안개가 덮음(위 층) → 지나간 자리에 2초쯤 남아 사라짐
  const mistOrigin = new Vector3();
  const fogLayer = (name: string, seed: number, cap: number) => {
    const f = new ParticleSystem(name, cap, scene);
    f.particleTexture = fogTexture(scene, name + '-tex', seed);
    f.emitter = mistOrigin;
    f.minInitialRotation = 0; f.maxInitialRotation = Math.PI * 2;
    f.minAngularSpeed = -.5; f.maxAngularSpeed = .5;   // 천천히 굴러가며 피어남
    f.blendMode = ParticleSystem.BLENDMODE_STANDARD;
    f.updateSpeed = 1 / 60; f.emitRate = 0;
    return f;
  };
  const mist = fogLayer('skin-mist', 7, 120);                     // 아래 층: 짙은 보라 (#7845C5 ~ #38234F)
  mist.minEmitBox = new Vector3(-.3, .4, -.3); mist.maxEmitBox = new Vector3(.3, .5, .3);
  mist.addColorGradient(0, new Color4(.47, .27, .77, 0));
  mist.addColorGradient(.15, new Color4(.47, .27, .77, .85));
  mist.addColorGradient(.6, new Color4(.36, .2, .58, .6));
  mist.addColorGradient(1, new Color4(.22, .14, .31, 0));
  mist.addSizeGradient(0, .45); mist.addSizeGradient(.4, 1.05); mist.addSizeGradient(1, 1.5);   // 뭉게뭉게 부풀어 오름   // 퍼지며 커짐 (실제 크기)
  mist.minLifeTime = 1.9; mist.maxLifeTime = 2.7;
  mist.minEmitPower = .12; mist.maxEmitPower = .3;
  mist.gravity = new Vector3(0, .12, 0);                          // 천천히 피어오름
  mist.start();
  const sheen = fogLayer('skin-mist-moon', 23, 60);               // 위 층: 달빛 받은 연보라 (#D7C9FF ~ #A176FF)
  sheen.minEmitBox = new Vector3(-.3, .55, -.3); sheen.maxEmitBox = new Vector3(.3, .75, .3);
  sheen.addColorGradient(0, new Color4(.84, .79, 1, 0));
  sheen.addColorGradient(.2, new Color4(.84, .79, 1, .7));
  sheen.addColorGradient(.7, new Color4(.63, .46, 1, .4));
  sheen.addColorGradient(1, new Color4(.63, .46, 1, 0));
  sheen.addSizeGradient(0, .3); sheen.addSizeGradient(.4, .75); sheen.addSizeGradient(1, 1.05);
  sheen.minLifeTime = 1.3; sheen.maxLifeTime = 2.0;
  sheen.minEmitPower = .1; sheen.maxEmitPower = .25;
  sheen.gravity = new Vector3(0, .1, 0);
  sheen.start();
  // 초승달 가루: 아주 작은 초승달들이 몸 주위에서 많이 생겨 뒤로 흩날리며 빙글빙글 돌다 사라짐
  const spiritOrigin = new Vector3();
  const spirit = new ParticleSystem('skin-crescent', 220, scene);
  spirit.particleTexture = crescentTexture(scene);
  spirit.emitter = spiritOrigin;
  spirit.minEmitBox = new Vector3(-.35, .15, -.35);
  spirit.maxEmitBox = new Vector3(.35, .8, .35);
  spirit.addColorGradient(0, new Color4(1, 1, 1, 0));
  spirit.addColorGradient(.15, new Color4(1, 1, 1, 1));         // 피어나
  spirit.addColorGradient(.7, new Color4(.95, .92, 1, .85));
  spirit.addColorGradient(1, new Color4(.85, .8, 1, 0));        // 사라짐
  spirit.addSizeGradient(0, .06); spirit.addSizeGradient(.15, .14); spirit.addSizeGradient(1, .09);   // 작은 가루   // 실제 크기
  spirit.minLifeTime = 1.1; spirit.maxLifeTime = 1.9;
  spirit.minEmitPower = .3; spirit.maxEmitPower = .7;
  spirit.gravity = new Vector3(0, -.35, 0);                     // 흩날리다 천천히 내려앉음
  spirit.minInitialRotation = 0; spirit.maxInitialRotation = Math.PI * 2;
  spirit.minAngularSpeed = -3; spirit.maxAngularSpeed = 3;      // 빙글빙글
  spirit.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  spirit.updateSpeed = 1 / 60;
  spirit.emitRate = 0;
  const spiritBase = spirit.updateFunction;
  spirit.updateFunction = (particles: Particle[]) => {
    spiritBase(particles);
    for (const p of particles) {                                // 바람에 살랑살랑
      const q = p as Particle & { _seed?: number };
      const seed = q._seed ?? (q._seed = Math.random() * 6.28);
      p.position.x += Math.sin(p.age * 3 + seed) * .005;
      p.position.z += Math.cos(p.age * 2.4 + seed) * .005;
      if (p.direction.y < -.45) p.direction.y = -.45;
    }
  };
  spirit.start();
  const sparks = new ParticleSystem('skin-spirit-sparks', 160, scene);
  sparks.particleTexture = sparkTexture(scene);
  sparks.emitter = spiritOrigin;
  sparks.minEmitBox = new Vector3(-.3, .15, -.3);
  sparks.maxEmitBox = new Vector3(.3, .8, .3);
  sparks.color1 = new Color4(1, .98, .9, 1);   // 달빛 가루 (은백 ~ 연보라)
  sparks.color2 = new Color4(.85, .8, 1, 1);
  sparks.colorDead = new Color4(.8, .75, 1, 0);
  sparks.minSize = .05; sparks.maxSize = .09;
  sparks.minLifeTime = 1.0; sparks.maxLifeTime = 1.8;
  sparks.minEmitPower = .1; sparks.maxEmitPower = .3;
  sparks.gravity = new Vector3(0, .05, 0);
  sparks.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  sparks.updateSpeed = 1 / 60;
  sparks.emitRate = 0;
  sparks.start();
  let kind: SkinEffect | null = null;
  return {
    /** 장착한 스킨의 효과 (null = 끔) */
    set(next: SkinEffect | null) { kind = next; ps.emitRate = wind.emitRate = fire.emitRate = mist.emitRate = sheen.emitRate = spirit.emitRate = sparks.emitRate = 0; if (kind !== 'foxfire') { orbShow = 0; orbs.forEach(m => m.setEnabled(false)); } },
    /** 매 프레임: 펫 위치·바라보는 방향(라디안)·걷는 중인지 */
    update(position: Vector3, heading: number, moving: boolean) {
      origin.copyFrom(position);
      back.set(-Math.sin(heading), 0, -Math.cos(heading));          // 펫 뒤쪽
      ps.direction1.set(back.x * 1.0 - .5, .9, back.z * 1.0 - .5);   // 발밑에서 뒤로 살짝 날아올랐다 떨어짐
      ps.direction2.set(back.x * .4 + .5, 1.5, back.z * .4 + .5);
      ps.emitRate = kind === 'bamboo' && moving ? 30 : 0;                        // 걸을 때만 (멈추면 남은 잎만 떨어지고 끝)
      windOrigin.copyFrom(position);
      wind.direction1.set(back.x * 1 - back.z * .06, .02, back.z * 1 + back.x * .06);   // 뒤쪽으로 (살짝 퍼짐)
      wind.direction2.set(back.x * 1 + back.z * .06, .08, back.z * 1 - back.x * .06);
      wind.emitRate = kind === 'bamboo' && moving ? 22 : 0;         // 바람은 걸을 때만
      fireOrigin.copyFrom(position);
      mistOrigin.copyFrom(position).addInPlace(back.scale(.35));     // 안개는 몸 뒤쪽에서
      mist.direction1.set(back.x * .7 - .35, .05, back.z * .7 - .35);
      mist.direction2.set(back.x * .7 + .35, .2, back.z * .7 + .35);
      sheen.direction1.set(back.x * .6 - .3, .1, back.z * .6 - .3);
      sheen.direction2.set(back.x * .6 + .3, .3, back.z * .6 + .3);
      fire.emitRate = kind === 'foxfire' && moving ? 18 : 0;
      // 여우불 3개: 걸을 때 나타나 몸 주위를 돌고, 멈추면 서서히 사라짐
      const now = performance.now(), dt = Math.min(.1, (now - (lastT || now)) / 1000); lastT = now;
      orbShow = Math.max(0, Math.min(1, orbShow + (kind === 'foxfire' && moving ? 3 : -2) * dt));
      orbAngle += dt * 2.2;
      orbs.forEach((m, i) => {
        m.setEnabled(orbShow > 0);
        if (!orbShow) return;
        const a = orbAngle + i * Math.PI * 2 / 3, flick = 1 + Math.sin(orbAngle * 7 + i * 2) * .08;
        m.position.set(position.x + Math.cos(a) * .62, position.y + .55 + Math.sin(orbAngle * 2 + i) * .07, position.z + Math.sin(a) * .62);
        m.scaling.set(orbShow * flick, orbShow * flick * (1 + Math.sin(orbAngle * 9 + i) * .06), 1);
        m.visibility = orbShow;
      });
      mist.emitRate = kind === 'foxfire' && moving ? 36 : 0;
      sheen.emitRate = kind === 'foxfire' && moving ? 14 : 0;
      spiritOrigin.copyFrom(position);
      spiritOrigin.addInPlace(back.scale(.25));                     // 몸 뒤쪽에서 시작
      spirit.direction1.set(back.x - .6, .4, back.z - .6);           // 뒤쪽으로 넓게 흩날림
      spirit.direction2.set(back.x + .6, 1.1, back.z + .6);
      sparks.direction1.set(back.x * .4 - .25, .1, back.z * .4 - .25);
      sparks.direction2.set(back.x * .4 + .25, .4, back.z * .4 + .25);
      spirit.emitRate = kind === 'foxfire' && moving ? 40 : 0;
      sparks.emitRate = kind === 'foxfire' && moving ? 18 : 0;
    },
    /** 펫이 없거나 일시정지: 새 잎은 그만 (남은 잎은 자연스럽게 떨어짐) */
    stop() { ps.emitRate = wind.emitRate = fire.emitRate = mist.emitRate = sheen.emitRate = spirit.emitRate = sparks.emitRate = 0; orbShow = 0; orbs.forEach(m => m.setEnabled(false)); },
    dispose() { ps.dispose(); wind.dispose(); fire.dispose(); mist.dispose(); sheen.dispose(); spirit.dispose(); sparks.dispose(); orbs.forEach(m => m.dispose()); orbMat.dispose(); },
  };
}
