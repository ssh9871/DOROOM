import { Engine } from '@babylonjs/core/Engines/engine';
import { Scene } from '@babylonjs/core/scene';
import { Vector3, Matrix } from '@babylonjs/core/Maths/math.vector';
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color';
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight';
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import { MeshBuilder } from '@babylonjs/core/Meshes/meshBuilder';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture';
import { GlowLayer } from '@babylonjs/core/Layers/glowLayer';
import { loadModel } from './model';
import { buildPetRoom } from './petRoomDecor';
import { createSkinEffect, type SkinEffect } from './petSkinEffect';
import { airborne, blocked, flatWorld, nearShop, petRadius, nearPortal, portalPosition, roomLimit, stepFollowing, stepMotion, type Motion } from './movement';
import { petRoomLayout } from './petRoomMap';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { Texture } from '@babylonjs/core/Materials/Textures/texture';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import type { AnimationGroup } from '@babylonjs/core/Animations/animationGroup';
import { loadPicturePet, type Companion } from './petPicture';
import { createPetGait, type PetGait } from './petGait';
import type { YardPet } from './petYard';
import '@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent';

/** 마이룸에서 따라다니는 펫. 3D 모델(modelPath)이 있으면 그걸, 없으면 그림(imageUrl)을 세워서 보여준다. */
export type RoomPet = { id?: string; name: string; modelPath?: string | null; imageUrl?: string | null; height?: number; effect?: SkinEffect | null };   // id: userPetId, height: 모델 전체 높이 (기본 .75), effect: 스킨 효과


export function createRoom(canvas: HTMLCanvasElement, nameTag: HTMLElement, loading: HTMLElement, options: {
  petRoom: boolean;
  shopHint: HTMLElement;
  onShop: () => void;
  portalHint: HTMLElement;
  onPortal: () => void;
  onPetStatus: (message: string) => void;
}) {
  if (!Engine.isSupported()) throw new Error('WebGL is not supported');
  const engine = new Engine(canvas, true, { stencil: true });
  const scene = new Scene(engine);
  const layout = options.petRoom ? petRoomLayout : { limit: roomLimit, portal: portalPosition, shop: portalPosition, world: flatWorld };
  const { world } = layout;
  const portalY = 1.6 + world.height(layout.portal.x, layout.portal.z);
  let cameraGround = 0;
  scene.clearColor = new Color4(.19, .15, .11, 1);
  const camera = new FreeCamera('room-camera', new Vector3(0, 8.7, -12), scene);
  camera.minZ = .1;
  camera.fov = .85;
  const cameraTarget = new Vector3(0, 1, 0);
  camera.setTarget(cameraTarget);
  const ambient = new HemisphericLight('ambient', new Vector3(0, 1, 0), scene);
  ambient.intensity = .55;
  ambient.groundColor = new Color3(.43, .30, .18);
  const sun = new DirectionalLight('sun', new Vector3(-.55, -1, .55), scene);
  sun.position.set(7, 13, -7);
  sun.intensity = .7;
  const shadows = new ShadowGenerator(1024, sun);
  shadows.useBlurExponentialShadowMap = true;
  shadows.blurKernel = 24;
  shadows.darkness = .35;

  const floorMaterial = new StandardMaterial('warm-floor', scene);
  floorMaterial.diffuseColor = new Color3(.78, .49, .24);
  floorMaterial.specularColor = Color3.Black();
  const floor = MeshBuilder.CreateGround('floor', { width: 20, height: 20 }, scene);
  floor.material = floorMaterial;
  floor.receiveShadows = true;

  const wood = new DynamicTexture('wood', { width: 512, height: 512 }, scene, false);
  const ctx = wood.getContext();
  ctx.fillStyle = '#644021';
  ctx.fillRect(0, 0, 512, 512);
  for (let plank = 0; plank < 8; plank++) {
    ctx.fillStyle = plank % 2 ? '#6b4728' : '#76502c';
    ctx.fillRect(plank * 64 + 2, 0, 60, 512);
    for (let line = 0; line < 10; line++) {
      ctx.strokeStyle = `rgba(34,19,8,${.08 + line % 3 * .025})`;
      ctx.lineWidth = 1 + line % 2;
      ctx.beginPath();
      ctx.moveTo(plank * 64 + 5 + line * 5, 0);
      ctx.lineTo(plank * 64 + 3 + line * 5, 170);
      ctx.lineTo(plank * 64 + 10 + line * 5, 340);
      ctx.lineTo(plank * 64 + 5 + line * 5, 512);
      ctx.stroke();
    }
  }
  wood.update();
  wood.uScale = 4;
  const wallMaterial = new StandardMaterial('wooden-walls', scene);
  wallMaterial.diffuseTexture = wood;
  wallMaterial.specularColor = Color3.Black();
  for (const [x, z, rotation] of [[0, 10, 0], [-10, 0, Math.PI / 2], [10, 0, Math.PI / 2]]) {
    const wall = MeshBuilder.CreateBox('wall', { width: 20, height: 7, depth: .25 }, scene);
    wall.position.set(x, 3.5, z);
    wall.rotation.y = rotation;
    wall.material = wallMaterial;
    wall.receiveShadows = true;
  }
  const trimMaterial = new StandardMaterial('trim-material', scene);
  trimMaterial.diffuseColor = new Color3(.23, .13, .07);
  trimMaterial.specularColor = Color3.Black();
  const trim = MeshBuilder.CreateBox('back-trim', { width: 20, height: .2, depth: .3 }, scene);
  trim.position.set(0, .1, 9.8);
  trim.material = trimMaterial;

  const portalMaterial = new StandardMaterial('portal-glow', scene);
  portalMaterial.emissiveColor = new Color3(.4, .85, 1);
  portalMaterial.diffuseColor = new Color3(.02, .15, .6);
  portalMaterial.disableLighting = true;
  const portal = MeshBuilder.CreateTorus('pet-room-portal', { diameter: 3, thickness: .07, tessellation: 96 }, scene);
  portal.rotation.x = Math.PI / 2;
  portal.scaling.x = .7;
  portal.position.set(layout.portal.x, portalY, layout.portal.z);
  portal.material = portalMaterial;
  const glow = new GlowLayer('portal-glow', scene, { blurKernelSize: 32 });
  glow.intensity = .85;
  glow.addIncludedOnlyMesh(portal);
  const innerMaterial = new StandardMaterial('portal-inner', scene);
  innerMaterial.diffuseColor = new Color3(.3, .45, 1);
  innerMaterial.emissiveColor = new Color3(.2, .32, .8);
  innerMaterial.alpha = .28;
  innerMaterial.backFaceCulling = false;
  const inner = MeshBuilder.CreateDisc('portal-inner', { radius: 1.46, tessellation: 96 }, scene);
  inner.position.set(layout.portal.x, portalY, layout.portal.z + .03);
  inner.scaling.x = .7;
  inner.material = innerMaterial;

  const petRoom = options.petRoom ? buildPetRoom(scene, shadows, glow) : undefined;

  const keys = new Set<string>();
  const motion: Motion = { x: 0, y: 0, z: 0, velocityY: 0 };
  let jumpRequested = false;
  let disposed = false;
  let paused = false;
  let petVersion = 0;
  let companion: Companion | undefined;
  let companionAnimation = '';
  let companionGait: PetGait | null = null;   // 다리 부품을 코드로 움직이는 생성 모델 펫 (창규)
  let actor: Awaited<ReturnType<typeof loadModel>> | undefined;
  let animation = '';
  const resetKeys = () => { keys.clear(); jumpRequested = false; };
  const skinEffect = createSkinEffect(scene);   // 🟩 스킨 장착 효과 (창규)
  const clearPet = (model: Companion) => {
    model.container.meshes.forEach(mesh => shadows.removeShadowCaster(mesh));
    model.container.dispose();
    model.actor.dispose();
  };
  const setPet = async (pet: RoomPet | null) => {
    const version = ++petVersion;
    skinEffect.set(pet?.effect ?? null);   // 🟩 스킨 효과 (창규)
    if (companion) { clearPet(companion); companion = undefined; }
    companionGait = null;
    companionAnimation = '';
    if (disposed) return;
    petRoom?.syncYardPets(pet);
    options.onPetStatus(pet ? '펫을 불러오고 있어요.' : '');
    if (!pet) return;
    try {
      const model: Companion = pet.modelPath ? await loadModel(scene, pet.modelPath, pet.height ?? .75)
        : pet.imageUrl ? loadPicturePet(scene, pet.imageUrl, 1.2)
        : (() => { throw new Error('펫 모델·그림 없음'); })();
      if (disposed || version !== petVersion) { clearPet(model); return; }
      companion = model;
      // 걷기 애니메이션이 없는 3D 모델은 다리 부품을 직접 움직인다 (다리가 없으면 null → 통통 튀기)
      companionGait = model.container.animationGroups.length || !pet.modelPath ? null : createPetGait(model.container.meshes, model.actor);
      const sideX = motion.x + 1.4;
      const spawnX = Math.abs(sideX) <= layout.limit && !blocked(world, sideX, motion.z, petRadius) ? sideX : motion.x;
      model.actor.position.set(spawnX, world.height(spawnX, motion.z), motion.z);
      model.container.meshes.forEach(mesh => shadows.addShadowCaster(mesh));
      options.onPetStatus('');
    } catch (error) {
      if (disposed || version !== petVersion) return;
      options.onPetStatus('펫을 불러오지 못했어요. 펫 창(P)에서 해제 후 다시 장착해주세요.');
      console.error(error);
    }
  };
  const keyDown = (event: KeyboardEvent) => {
    if (paused || document.activeElement !== canvas || !actor || !loading.hidden) return;
    if (event.code === 'KeyE' && !event.repeat && options.petRoom && nearShop(motion, layout.shop, world)) {
      event.preventDefault();
      resetKeys();
      options.onShop();
      return;
    }
    if (event.code === 'KeyE' && !event.repeat && nearPortal(motion, layout.portal, world)) {
      event.preventDefault();
      paused = true;
      resetKeys();
      options.onPortal();
      return;
    }
    if (!['KeyW', 'KeyA', 'KeyS', 'KeyD', 'Space'].includes(event.code)) return;
    event.preventDefault();
    keys.add(event.code);
    if (event.code === 'Space' && !event.repeat) jumpRequested = true;
  };
  const keyUp = (event: KeyboardEvent) => { keys.delete(event.code); };
  const focusCanvas = () => { if (!paused && !document.querySelector('dialog[open]')) canvas.focus(); };
  const resize = () => engine.resize();
  const visibility = () => { if (document.hidden) resetKeys(); };
  window.addEventListener('keydown', keyDown);
  window.addEventListener('keyup', keyUp);
  window.addEventListener('blur', resetKeys);
  window.addEventListener('resize', resize);
  document.addEventListener('visibilitychange', visibility);
  canvas.addEventListener('blur', resetKeys);
  canvas.addEventListener('pointerdown', focusCanvas);

  void (async () => {
    try {
      try {
        actor = await loadModel(scene, 'avatar/robot.glb', 1.9);
      } catch (error) {
        if (disposed) return;
        console.warn('원본 아바타를 불러오지 못해 대체 GLB를 사용합니다.', error);
        actor = await loadModel(scene, 'avatar/simple-robot.glb', 1.9);
      }
      if (disposed) { actor.container.dispose(); return; }
      actor.actor.rotation.y = Math.PI;
      actor.container.meshes.forEach(mesh => shadows.addShadowCaster(mesh));
      await scene.whenReadyAsync();
      if (disposed) return;
      loading.hidden = true;
      nameTag.hidden = false;
      focusCanvas();
    } catch (error) {
      if (disposed) return;
      loading.textContent = '아바타를 불러오지 못했습니다. 나가기 후 다시 입장해주세요.';
      console.error(error);
    }
  })();

  engine.runRenderLoop(() => {
    if (disposed) return;
    const seconds = engine.getDeltaTime() / 1000;
    const pulse = (Math.sin(performance.now() / 550) + 1) / 2;
    glow.intensity = .7 + pulse * .3;
    innerMaterial.alpha = .2 + pulse * .12;
    if (actor && loading.hidden) {
      const x = Number(keys.has('KeyD')) - Number(keys.has('KeyA'));
      const z = Number(keys.has('KeyW')) - Number(keys.has('KeyS'));
      stepMotion(motion, x, z, jumpRequested, seconds, layout.limit, world);
      jumpRequested = false;
      actor.actor.position.set(motion.x, motion.y, motion.z);
      if (x || z) actor.actor.rotation.y = Math.atan2(x, z);
      const next = airborne(motion, world) ? 'Jump' : x || z ? 'Run' : 'Idle';   // 테라스 위에서도 바닥 기준으로 판단
      if (next !== animation) {
        actor.container.animationGroups.forEach(group => group.stop());
        const group = actor.container.animationGroups.find(group => group.name.endsWith(`|${next}`));
        group?.start(next !== 'Jump');
        animation = next;
      }
      // 카메라는 점프가 아니라 지형 높이를 부드럽게 따라갑니다.
      cameraGround += (world.height(motion.x, motion.z) - cameraGround) * Math.min(1, seconds * 4);
      cameraTarget.set(motion.x, 1 + cameraGround, motion.z);
      camera.position.set(motion.x, 8.7 + cameraGround, motion.z - 12);
      camera.setTarget(cameraTarget);
      options.portalHint.hidden = paused || !nearPortal(motion, layout.portal, world);
      options.shopHint.hidden = paused || !options.petRoom || !nearShop(motion, layout.shop, world);
      if (!companion || paused) skinEffect.stop();
      if (companion && !paused) {
        const position = companion.actor.position;
        // 장애물에 막혀 너무 멀어지면 플레이어 곁으로 바로 옵니다.
        if (Math.hypot(motion.x - position.x, motion.z - position.z) > 9) position.set(motion.x, 0, motion.z);
        const moving = stepFollowing(position, motion, seconds, layout.limit, world);
        position.y = world.height(position.x, position.z);
        // 걷기 동작이 없는 모델: 다리가 있으면 다리를 번갈아 움직이고, 다리가 없는 모델·그림 펫은 걸을 때 통통 튀게 한다
        if (companionGait) companionGait.update(moving, seconds);
        else if (moving && !companion.container.animationGroups.length) position.y += Math.abs(Math.sin(performance.now() / 1000 * 11)) * .08;
        if (moving) companion.actor.rotation.y = Math.atan2(motion.x - position.x, motion.z - position.z);
        if (moving) companion.face?.(motion.x - position.x);
        skinEffect.update(position, companion.actor.rotation.y, moving);
        const nextPetAnimation = moving ? 'Walk' : 'Idle';
        if (nextPetAnimation !== companionAnimation) {
          companion.container.animationGroups.forEach(group => group.stop());
          companion.container.animationGroups.find(group => group.name.endsWith(`|${nextPetAnimation}`))?.start(true);
          companionAnimation = nextPetAnimation;
        }
      }
    }
    scene.render();
    if (actor && !nameTag.hidden) {
      const position = Vector3.Project(new Vector3(motion.x, motion.y + 2.5, motion.z), Matrix.IdentityReadOnly, scene.getTransformMatrix(), camera.viewport.toGlobal(engine.getRenderWidth(), engine.getRenderHeight()));
      nameTag.style.left = `${position.x / engine.getRenderWidth() * canvas.clientWidth}px`;
      nameTag.style.top = `${position.y / engine.getRenderHeight() * canvas.clientHeight}px`;
    }
  });

  const dispose = () => {
    disposed = true;
    ++petVersion;
    resetKeys();
    window.removeEventListener('keydown', keyDown);
    window.removeEventListener('keyup', keyUp);
    window.removeEventListener('blur', resetKeys);
    window.removeEventListener('resize', resize);
    document.removeEventListener('visibilitychange', visibility);
    canvas.removeEventListener('blur', resetKeys);
    canvas.removeEventListener('pointerdown', focusCanvas);
    engine.stopRenderLoop();
    scene.dispose();
    engine.dispose();
  };
  return {
    dispose,
    setPet: (pet: RoomPet | null) => { void setPet(pet); },
    // 펫 정원 마당에서 돌아다닐 보유 펫 전체 (장착 펫은 마당에서 빠지고 플레이어를 따라다님)
    setYardPets: (pets: YardPet[]) => { petRoom?.setYardPets(pets); },
    setPaused(value: boolean) {
      paused = value;
      resetKeys();
      if (paused) { options.portalHint.hidden = true; options.shopHint.hidden = true; }
    },
  };
}
