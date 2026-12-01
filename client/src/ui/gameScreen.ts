import { Game } from '../game/Game';
import { MinigameAudio, zoneMusic } from '../game/audio';
import { asset, areaImage, drawSprite, loadBattle, loadSprite } from '../game/sprites';
import { endlessStages, operations, speakers, stages, type Dialogue } from '../game/stages';
import { endlessStagePool, totalZoneBonus } from '../game/endless';
import { BOSS_TIME_LIMIT, skills, upgradeIds, upgrades, type Levels, type RunResult, type RunSetup, type SkillId, type UpgradeId } from '../game/progress';
import { battlePets, battlePetStats, petSkillCooldownMultiplier } from '../game/petCatalog';
import type { CombatStats, GameResult, GameStartRequest, Pet, PetDetail, StageList, StatUpgrade, UserEquipment } from '../../../shared/types';
import { minigameApi } from '../api/minigame';
import { petGearByPart, petGearChoices, petGearGrades, petGearSlots } from './petGear';
import { formatRankingWeek } from './weeklyRanking';

const icon = (key: string) => `<img src="${asset(`ui/${key}`)}" alt="">`;
const button = (action: string, label: string, key?: string) =>
  `<button type="button" data-action="${action}">${key ? icon(key) : ''}${label}</button>`;
const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;
const returned: readonly Dialogue[] = [['void', '위험 한계 도달. 자동 귀환을 시작합니다.']];
const statCodes = { amount: 'PROJECTILE_COUNT', damage: 'DAMAGE', size: 'PROJECTILE_SIZE', 'max-hp': 'HP' };
const abilityIds: Record<string, SkillId> = { HEAL: 'heal', RAPID_FIRE: 'rapid-fire', SHIELD: 'shield', BULLET_CLEAR: 'clear' };
const sortieScore = (seconds: number, kills: number) => Math.floor(Math.round(seconds * 1000) / 1000) * 10 + kills * 5;
const earned = new Intl.NumberFormat('ko-KR', { signDisplay: 'exceptZero' });
const cooldownDisplay = new Intl.NumberFormat('ko-KR', { maximumFractionDigits: 2 });
const damageDisplay = new Intl.NumberFormat('ko-KR', { maximumFractionDigits: 3 });
const percentDisplay = new Intl.NumberFormat('ko-KR', { style: 'percent', maximumFractionDigits: 1 });
const buffIcons = new Map([
  ['INVINCIBLE', 'buff-invincible'], ['EXP_BOOST', 'buff-exp'], ['CELL_BOOST', 'buff-cell'],
]);
const audioChannels = { bgm: 'BGM', sfx: '효과음' } as const;
const gradeLabels = { NORMAL: '일반', RARE: '희귀', LEGEND: '전설' } as const;
const navigationSounds = new Set([
  'main', 'modes', 'map', 'map-point', 'intro', 'endless', 'next-line', 'skip-line', 'retry', 'result-map',
  'upgrades', 'pets', 'rank', 'settings',
]);
function minigameLevels(stats: StatUpgrade[]): Levels {
  return Object.fromEntries(upgradeIds.map(id => {
    const value = stats.find(stat => stat.scope === 'MINIGAME' && stat.statCode === statCodes[id])?.valueBonus ?? 0;
    return [id, id === 'damage' || id === 'size' ? value / 10 : value];
  })) as Levels;
}

export function openGame(onClose: () => void, onBalance: (cells: number) => void): () => void {
  const api = minigameApi();
  const audio = new MinigameAudio();
  const overlay = document.createElement('div');
  overlay.id = 'game-fullscreen-overlay';
  overlay.className = 'game-overlay';
  overlay.setAttribute('role', 'dialog');
  overlay.setAttribute('aria-modal', 'true');
  overlay.setAttribute('aria-label', '도로랜드: 펫 정화 작전');
  overlay.innerHTML = `
    <div class="mg-frame">
      <section class="mg-battle" hidden aria-label="전투">
        <aside class="mg-hud mg-mission-hud">
          <div><p class="mg-mode"></p><h2 class="mg-area"></h2></div>
          <p><small>경과 시간</small><span class="mg-time"></span></p>
          <p><small>점수</small><strong class="mg-score"></strong><small>최고 <span class="mg-best"></span></small></p>
          <div class="mg-hud-actions">
            ${button('pause', '일시정지')}
            <button type="button" data-action="skip-boss" hidden>보스로 스킵</button>
          </div>
        </aside>
        <div class="mg-arena">
          <div class="mg-playfield">
            <canvas id="game" width="480" height="720" tabindex="0"
              aria-label="전투 화면. 방향키 또는 WASD 이동, Shift 정밀 이동, E 펫 스킬, Esc 일시정지"></canvas>
            <div class="mg-boss" hidden><label for="mg-boss-hp"></label><progress id="mg-boss-hp"></progress><small class="mg-boss-time" hidden></small></div>
            <p class="mg-warning" role="status" hidden></p>
            <section class="mg-pause" hidden aria-label="일시정지">
              <h2>일시정지</h2>${button('resume', '계속하기')}${button('settings', '설정')}${button('abort', '출동 중단')}
            </section>
          </div>
        </div>
        <aside class="mg-hud mg-survival-hud">
          <div class="mg-hp-line"><strong class="mg-hp"></strong><div class="mg-meter mg-hp-meter" role="progressbar" aria-label="전투 체력" aria-valuemin="0"></div></div>
          <p class="mg-entry-shield" hidden>${icon('buff-invincible')} <strong></strong></p>
          <button type="button" class="mg-skill" data-action="skill"><img alt=""><span><strong></strong><small></small></span></button>
          <p class="mg-keys">방향키 / WASD 이동<br>Shift 정밀 이동<br>Esc 일시정지</p>
        </aside>
      </section>
      <section class="mg-menu"></section>
      <dialog class="mg-settings" aria-labelledby="mg-settings-title">
        <h2 id="mg-settings-title">설정</h2>
        ${Object.entries(audioChannels).map(([channel, label]) => `
          <div class="mg-volume">
            <div class="mg-volume-label"><label for="mg-volume-${channel}">${label}</label><output for="mg-volume-${channel}"></output></div>
            <input id="mg-volume-${channel}" type="range" min="0" max="100" step="1" ${channel === 'bgm' ? 'autofocus' : ''}>
            <button type="button" data-mute="${channel}" aria-label="${label} 음소거" aria-pressed="false">음소거</button>
          </div>`).join('')}
        <form method="dialog" class="mg-settings-actions"><button>닫기</button></form>
      </dialog>
    </div>`;
  const menu = overlay.querySelector<HTMLElement>('.mg-menu')!;
  const battle = overlay.querySelector<HTMLElement>('.mg-battle')!;
  const canvas = overlay.querySelector<HTMLCanvasElement>('canvas')!;
  const pause = overlay.querySelector<HTMLElement>('.mg-pause')!;
  const settings = overlay.querySelector<HTMLDialogElement>('.mg-settings')!;
  const warning = overlay.querySelector<HTMLElement>('.mg-warning')!;
  const bossHud = overlay.querySelector<HTMLElement>('.mg-boss')!;
  const bossLabel = bossHud.querySelector('label')!;
  const bossHp = bossHud.querySelector('progress')!;
  const bossTime = bossHud.querySelector<HTMLElement>('.mg-boss-time')!;
  const skillButton = overlay.querySelector<HTMLButtonElement>('.mg-skill')!;
  const bossSkip = overlay.querySelector<HTMLButtonElement>('[data-action="skip-boss"]')!;
  const pauseButton = overlay.querySelector<HTMLButtonElement>('[data-action="pause"]')!;
  const skillIcon = skillButton.querySelector('img')!;
  const skillLabel = skillButton.querySelector('strong')!;
  const skillStatus = skillButton.querySelector('small')!;
  const mode = overlay.querySelector('.mg-mode')!;
  const area = overlay.querySelector('.mg-area')!;
  const time = overlay.querySelector('.mg-time')!;
  const hp = overlay.querySelector('.mg-hp')!;
  const hpMeter = overlay.querySelector('.mg-hp-meter')!;
  const entryShield = overlay.querySelector<HTMLElement>('.mg-entry-shield')!;
  const entryShieldTime = entryShield.querySelector('strong')!;
  const score = overlay.querySelector('.mg-score')!;
  const best = overlay.querySelector('.mg-best')!;
  const root = document.querySelector<HTMLElement>('#app')!;
  const wasInert = root.inert;
  let disposed = false;
  let debug = false;
  let zone = 0;
  let selected = 0;
  let active: RunSetup | undefined;
  let pending: { mode: RunSetup['mode']; stage: number; request: GameStartRequest } | undefined;
  let starting = false;
  let result: RunResult | undefined;
  let official: GameResult | undefined;
  let runId: number | null = null;
  let saving = false;
  let rewardShown = false;
  let endingTimer = 0;
  let saveError = '';
  let retry = false;
  let upgrade: UpgradeId = 'amount';
  let inspectingPet = 0;
  let selectedPet = 0;
  let gearChange: Promise<PetDetail> | undefined;
  let lines: readonly Dialogue[] = [];
  let line = 0;
  let dialogueDone: () => void;
  let dialogueOnBattle = false;
  let portraitFrame = 0;
  let stageList: StageList;
  let pets: Pet[] = [];
  let stats: StatUpgrade[] = [];
  let cells = 0;
  let clearBonus = 0;
  const bestScores: Record<string, number> = {};
  const stageInfo = (index: number) => stageList.stages.find(stage => stage.displayId === stages[index]?.id);
  const canEnterStage = (index: number) => debug || stageInfo(index)?.unlocked === true;
  const canEnterEndless = () => debug || stageList.endlessUnlocked;
  const changeBalance = (balance: number) => {
    cells = balance;
    onBalance(balance);
  };

  function write(node: Element, value: string): void {
    if (node.textContent !== value) node.textContent = value;
  }

  function syncMeter(meter: Element, value: number, max: number): void {
    if (meter.childElementCount !== max) {
      meter.replaceChildren(...Array.from({ length: max }, () => document.createElement('span')));
      meter.setAttribute('aria-valuemax', String(max));
    } else if (meter.getAttribute('aria-valuenow') === String(value)) return;

    meter.setAttribute('aria-valuenow', String(value));
    Array.from(meter.children).forEach((cell, index) => cell.toggleAttribute('data-filled', index < value));
  }

  function syncBattle(): void {
    if (!active) return;
    syncAudioPause();
    bossSkip.hidden = !debug || !game.canSkipToBoss;
    const current = game.stage;
    const key = active.mode === 'endless' ? 'endless' : current.id;
    const skill = game.pet.skill;
    write(mode, active.mode === 'endless' ? '무한 모드' : '스테이지 모드');
    const info = game.endlessInfo;
    write(area, active.mode === 'endless'
      ? `구역 ${info.zone} · ${operations[current.zone]!} (${info.loop}회차 · 위험도 ${info.tier})`
      : `${current.id} ${current.name}`);
    write(time, clock(game.elapsed));
    write(hp, `${game.player.hp} / ${game.player.maxHp} HP`);
    syncMeter(hpMeter, game.player.hp, game.player.maxHp);
    const shieldSeconds = Math.ceil(game.player.entryShieldRemaining);
    entryShield.hidden = shieldSeconds === 0;
    write(entryShieldTime, `입장 무적 ${shieldSeconds}초`);
    write(score, (sortieScore(game.elapsed, game.purified) + game.zoneBonusScore).toLocaleString());
    write(best, (bestScores[key] ?? 0).toLocaleString());
    const cooldown = Math.ceil(game.pet.cooldownRemaining);
    const effect = Math.ceil(game.pet.effectRemaining);
    const status = effect ? `효과 적용 중 ${effect}초` : cooldown ? `재사용 대기 ${cooldown}초` : '사용 가능';
    write(skillLabel, skills[skill].name);
    write(skillStatus, game.pet.skillLocked ? '호감도 0 · 사용 불가' : `E · ${status}`);
    if (skillIcon.getAttribute('src') !== asset(`ui/skill-${skill}`)) skillIcon.src = asset(`ui/skill-${skill}`);
    skillButton.disabled = game.state !== 'playing' || game.pet.skillLocked || cooldown > 0;
    if (warning.dataset.kind !== game.warning) {
      warning.dataset.kind = game.warning;
      warning.hidden = !game.warning;
      warning.replaceChildren();
      if (game.warning) {
        const zoneChange = game.warning === 'zone-clear';
        // 구역 전환은 보스 정화 때 이미 victory 효과음이 나므로 경고음 생략
        if (game.state === 'playing' && game.warning !== 'boss-in' && !zoneChange)
          audio.effect(game.warning === 'boss' ? 'bossWarning' : 'eliteWarning');
        warning.insertAdjacentHTML('afterbegin', icon(zoneChange ? 'mode-endless' : game.warning === 'elite' ? 'hud-elite' : 'hud-boss'));
        warning.append({
          elite: '엘리트 접근 중', boss: '보스 접근 중', 'boss-in': '보스 등장',
          'zone-clear': `정화 성공 +${totalZoneBonus(game.clearedAreas.slice(-1))}점 · 구역 ${info.zone} ${operations[current.zone]!} 진입`,
        }[game.warning]);
      }
    }
    const boss = game.boss;
    if (game.state === 'playing') {
      audio.setDucked(game.warning === 'boss');
      audio.setMusic(boss ? 'boss' : zoneMusic[current.zone]);
    }
    bossHud.hidden = !boss;
    if (boss) {
      write(bossLabel, current.bossName);
      bossHp.max = boss.maxHp;
      bossHp.value = boss.hp;
      const remaining = game.bossTimeLeft;
      bossTime.hidden = remaining === undefined;
      if (remaining !== undefined) write(bossTime, `정화 제한 ${Math.ceil(remaining)}초`);
    }
    pause.hidden = game.state !== 'paused';
    pauseButton.disabled = game.state !== 'playing';
    if (!pause.hidden && !settings.open && !pause.contains(document.activeElement) && document.activeElement !== canvas) canvas.focus();
  }

  const game = new Game(canvas, syncBattle, finish, audio.effect);
  const syncAudioPause = () => audio.setPaused(document.hidden || game.state === 'paused');

  for (const channel of ['bgm', 'sfx'] as const) {
    const volume = settings.querySelector<HTMLInputElement>(`#mg-volume-${channel}`)!;
    const value = settings.querySelector<HTMLOutputElement>(`output[for="${volume.id}"]`)!;
    const mute = settings.querySelector<HTMLButtonElement>(`[data-mute="${channel}"]`)!;
    const sync = () => {
      const level = audio.level(channel);
      volume.valueAsNumber = level.volume;
      value.value = `${level.volume}%`;
      mute.setAttribute('aria-pressed', String(level.muted));
    };
    volume.addEventListener('input', () => { audio.setVolume(channel, volume.valueAsNumber); sync(); });
    mute.addEventListener('click', () => { audio.toggleMute(channel); sync(); });
    sync();
  }

  function show(html: string, background = '', keepBattle = false, focus?: string): void {
    cancelAnimationFrame(portraitFrame);
    battle.hidden = !keepBattle;
    battle.inert = keepBattle;
    menu.hidden = false;
    menu.classList.toggle('mg-dialogue-over-battle', keepBattle);
    menu.style.setProperty('--mg-menu-art', background ? `url("${asset(background)}")` : 'none');
    menu.innerHTML = html;
    (focus ? menu.querySelector<HTMLElement>(focus) : menu.querySelector<HTMLElement>('h1, h2'))?.focus();
  }

  const heading = (title: string) => `<h1 tabindex="-1">${title}</h1>`;
  const panel = (title: string, content: string) => `<div class="mg-panel">${heading(title)}${content}</div>`;
  const view = (title: string, content: string, back = '', status = '') => `<div class="mg-view">
    <header class="mg-view-heading">${heading(title)}${status}</header>${content}
    <footer class="mg-view-actions">${button('main', '메인화면으로')}${back}</footer>
  </div>`;

  function fail(title: string, error: unknown, action: string, back: string): void {
    show(panel(title, `<p role="alert"></p>${button(action, '다시 시도')} ${button(back, '돌아가기')}`));
    menu.querySelector('[role="alert"]')!.textContent = error instanceof Error ? error.message : '서버에 연결할 수 없어요.';
  }

  async function loadLobby(): Promise<void> {
    show(panel('도로랜드: 펫 정화 작전', `<p role="status">계정 정보를 불러오는 중…</p>${button('exit', '돌아가기')}`));
    try {
      const [user, stagesData, owned, upgradesData, history] = await Promise.all([
        api.account(), api.stages(), api.pets(), api.upgrades(), api.history(),
      ]);
      if (disposed) return;
      stageList = stagesData;
      pets = owned.filter(pet => battlePets.some(asset => asset.speciesCode === pet.species.code) &&
        Object.hasOwn(abilityIds, pet.species.ability.code));
      selectedPet = (pets.find(pet => pet.canSortie) ?? pets[0])?.userPetId ?? 0;
      stats = upgradesData;
      changeBalance(user.cellBalance);
      for (const run of history) {
        const key = run.displayId ?? 'endless';
        if (run.status === 'FINISHED') bestScores[key] = Math.max(bestScores[key] ?? 0, run.score);
      }
      main();
    } catch (error) {
      if (!disposed) fail('계정 정보를 불러오지 못했어요.', error, 'load-lobby', 'exit');
    }
  }

  function main(): void {
    game.returnToMain();
    active = undefined;
    pending = undefined;
    syncAudioPause();
    audio.setMusic('lobby');
    show(`
      <div class="mg-home">
        <div class="mg-home-tools">
          <button type="button" class="mg-debug" data-action="debug" aria-pressed="${debug}">디버그 모드${debug ? ' 켜짐' : ''}</button>
          <div>${button('settings', '설정')}${button('exit', 'DOROBUS로 돌아가기')}</div>
        </div>
        ${heading('도로랜드: 펫 정화 작전')}
        <div class="mg-main-actions">
          ${button('modes', '게임 시작', 'menu-start')}
          ${button('upgrades', '능력치 강화', 'menu-upgrade')}
          ${button('pets', '펫 설정', 'menu-pets')}
          ${button('rank', '랭킹', 'menu-ranking')}
        </div>
      </div>`, 'scenes/main-hangar');
  }

  function modes(): void {
    const open = canEnterEndless();
    show(view('출동 모드 선택', `
      <div class="mg-choices">
        <section style="--mg-mode-art:url('${asset(areaImage(0, 'map'))}')">
          <h2>스테이지 모드</h2><p>작전 지도를 따라 보스를 정화하고 다음 구역을 여세요.</p>
          ${button('map', '작전 지도 열기')}
        </section>
        <section style="--mg-mode-art:url('${asset(areaImage(3, 'battle'))}')">
          ${open ? '' : '<small>4-3 클리어 후 해금</small>'}
          <h2>무한 모드</h2><p>네 구역을 순환하면서 생존 시간과 점수에 도전하세요.</p>
          <button type="button" data-action="endless" ${open ? '' : 'disabled'}>${open ? '무한 모드 입장' : '잠김'}</button>
        </section>
      </div>`));
  }

  function map(focusPoint = false): void {
    const points = stages.map((stage, index) => {
      if (stage.zone !== zone) return '';
      const cleared = stageInfo(index)?.cleared;
      const unlocked = canEnterStage(index);
      const hint = !unlocked ? `${stages[index - 1]!.id} 클리어 필요` : cleared ? '클리어 · 재도전 가능' : '입장 가능';
      return `<button type="button" class="mg-point" data-stage="${index}" style="--x:${stage.pin[0]}%;--y:${stage.pin[1]}%"
        aria-label="${stage.id} ${stage.name}, ${hint}">${icon(cleared ? 'cleared' : unlocked ? 'available' : 'locked')}
        <strong>${stage.id} ${stage.name}</strong><small>${hint}</small></button>`;
    }).join('');
    const tabs = operations.map((name, index) =>
      `<button type="button" data-zone="${index}" aria-pressed="${index === zone}">${index + 1}. ${name}</button>`).join('');
    show(view('작전 지도', `<nav class="mg-tabs" aria-label="작전 구역">${tabs}</nav>
      <div class="mg-map-space"><div class="mg-map" style="background-image:url('${asset(areaImage(zone, 'map'))}')">${points}</div></div>`,
    button('modes', '모드 선택')), '', false, focusPoint ? `[data-stage="${selected}"]` : undefined);
  }

  async function loadEntryBuffs(shop: HTMLElement): Promise<void> {
    const list = shop.querySelector<HTMLElement>('.mg-buff-list')!;
    list.innerHTML = '<p role="status">버프 목록을 불러오는 중…</p>';
    try {
      const buffs = await api.entryBuffs();
      if (!shop.isConnected) return;
      list.replaceChildren();
      for (const { itemId, name, priceCell, effectConfig } of buffs) {
        const { type, sec, percent } = effectConfig;
        const key = typeof type === 'string' ? buffIcons.get(type) : undefined;
        if (!key) continue;
        const label = document.createElement('label');
        label.innerHTML = `<input type="checkbox" name="entry-buff">${icon(key)}<span><strong></strong><small></small></span><span class="mg-cells"></span>`;
        const input = label.querySelector('input')!;
        input.value = String(itemId);
        input.dataset.price = String(priceCell);
        label.querySelector('strong')!.textContent = name;
        const effect = type === 'INVINCIBLE' && typeof sec === 'number' ? `무적 ${sec}초`
          : typeof percent === 'number' ? `${type === 'EXP_BOOST' ? '펫 경험치' : '점수 보상 셀'} ${1 + percent / 100}배` : '';
        label.querySelector('small')!.textContent = effect;
        label.querySelector('.mg-cells')!.textContent = `${priceCell.toLocaleString()}셀`;
        list.append(label);
      }
      if (!list.childElementCount) list.textContent = '선택할 수 있는 입장 버프가 없어요.';
    } catch {
      if (shop.isConnected) list.innerHTML = `<p role="status">입장 버프를 불러오지 못했어요.</p>${button('reload-buffs', '다시 불러오기')}`;
    }
  }

  function intro(runMode: RunSetup['mode'] = 'stage', isRetry = false): void {
    const isStage = runMode === 'stage';
    const stage = stages[isStage ? selected : endlessStages[0]]!;
    const allowed = isStage ? canEnterStage(selected) : canEnterEndless();
    retry = isRetry;
    pending = undefined;
    const entryAction = isStage ? 'enter' : 'enter-endless';
    const details = isStage ? `<p>${stage.intro}</p>
      <dl class="mg-brief-details"><div><dt>목표</dt><dd>${stage.objective}</dd></div><div><dt>보스</dt><dd>${stage.bossName}</dd></div></dl>
      <p>5분까지 일반 웨이브 · 이후 보스전</p>
      ${selected > 0 ? `<p>보스전은 ${BOSS_TIME_LIMIT}초 동안 진행돼요. 발사체 개수·피해량을 강화하거나 펫 설정에서 출전 펫을 바꿔 보세요.</p>` : ''}`
      : '<p>네 구역을 순환하며 오래 살아남으세요.</p>';
    const shop = allowed ? `<section class="mg-section mg-entry-shop" aria-labelledby="mg-entry-title">
      <header class="mg-section-heading"><h2 id="mg-entry-title">입장 버프</h2><span class="mg-cells">${icon('hud-cell')} 보유 ${cells.toLocaleString()}셀</span></header>
      ${debug ? '<p>디버그 모드에서는 입장 버프를 사용할 수 없어요.</p>' : ''}
      <fieldset ${debug ? 'disabled' : ''} aria-labelledby="mg-entry-title">
        <div class="mg-buff-list"></div>
      </fieldset>
      ${debug ? '' : '<p>선택한 버프는 입장할 때 결제돼요.</p>'}
      <div class="mg-entry-actions"><output>선택 합계 0셀</output>${button(entryAction, isStage ? '입장' : '전투 시작')}</div>
      <p class="mg-entry-status" role="status"></p>
    </section>` : '';
    const locked = allowed ? '' : `<p>${isStage ? stages[selected - 1]?.id ?? '이전 스테이지' : '4-3'} 클리어 후 입장할 수 있어요.</p>`;
    show(view(isStage ? `${stage.id} ${stage.name}` : '무한 모드 입장',
      `<div class="mg-columns"><section class="mg-section">${details}${locked}</section>${shop}</div>`,
      button(isStage ? 'map-point' : 'modes', isStage ? '지도로' : '모드 선택')),
    isStage ? areaImage(stage.zone, 'map') : 'scenes/main-hangar');
    const entryShop = menu.querySelector<HTMLElement>('.mg-entry-shop');
    if (entryShop) {
      entryShop.addEventListener('change', () => {
        const total = Array.from(entryShop.querySelectorAll<HTMLInputElement>('input:checked:not(:disabled)'))
          .reduce((sum, input) => sum + Number(input.dataset.price), 0);
        write(entryShop.querySelector('output')!, `선택 합계 ${total.toLocaleString()}셀`);
        entryShop.querySelector<HTMLButtonElement>(`[data-action="${entryAction}"]`)!.disabled = total > cells;
        write(entryShop.querySelector('.mg-entry-status')!, total > cells ? '선택한 버프를 구매하기에 셀이 부족해요.' : '');
      });
      void loadEntryBuffs(entryShop);
    }
  }

  function begin(runMode: RunSetup['mode']): void {
    if (starting) return;
    const isStage = runMode === 'stage';
    const index = isStage ? selected : endlessStages[0];
    const allowed = isStage ? canEnterStage(index) : canEnterEndless();
    if (!allowed) return;
    if (!pets.find(pet => pet.userPetId === selectedPet)?.canSortie) {
      show(panel('출전할 수 있는 펫을 선택해 주세요.', button('pets', '펫 설정') + button('modes', '돌아가기')));
      return;
    }
    active = undefined;
    result = undefined;
    official = undefined;
    rewardShown = false;
    audio.setMusic('lobby');
    saveError = '';
    const entryBuffItemIds = debug ? [] : Array.from(
      menu.querySelectorAll<HTMLInputElement>('input[name="entry-buff"]:checked:not(:disabled)'), input => Number(input.value));
    const request: GameStartRequest = {
      mode: isStage ? 'STAGE' : 'ENDLESS',
      stageNo: isStage ? stageInfo(index)?.stageNo : undefined,
      userPetId: selectedPet,
      practice: debug,
      ...(entryBuffItemIds.length > 0 && { entryBuffItemIds, startRequestId: crypto.randomUUID() }),
    };
    pending = { mode: runMode, stage: index, request };
    void confirmEntry();
  }

  async function confirmEntry(): Promise<void> {
    if (!pending || starting) return;
    const { mode: runMode, stage: index, request } = pending;
    const stage = stages[index]!;
    starting = true;
    show(panel(stage.name, `<p role="status">출동을 준비하는 중…</p>${button('exit', '돌아가기')}`), areaImage(stage.zone, 'map'));
    let sent = false;
    try {
      await loadBattle(runMode === 'endless' ? endlessStagePool.map(i => stages[i]!) : [stage]);
      if (disposed) return;
      menu.querySelector<HTMLButtonElement>('[data-action="exit"]')!.disabled = true;
      sent = true;
      const start = await api.start(request);
      if (disposed) {
        if (start.runId !== null) await api.abort(start.runId);
        return;
      }
      runId = start.runId;
      if (start.balance !== undefined) changeBalance(start.balance);
      clearBonus = start.stage?.clearBonusScore ?? 0;
      const { ability, ...combat } = start.combatStats;
      const skill = abilityIds[ability.code]!;
      const pet = { ...battlePets.find(candidate => candidate.speciesCode === start.pet.species.code)!, ...combat,
        affection: start.pet.affection,
        ability: { id: skill, name: ability.name, effectValue: ability.effectValue, cooldownSec: ability.cooldownSec } };
      stats = start.upgrades;
      const seconds = start.appliedBuffs.find(buff => buff.effectConfig.type === 'INVINCIBLE')?.effectConfig.sec;
      const entryShieldSeconds = !request.practice && typeof seconds === 'number' && Number.isFinite(seconds)
        ? Math.max(0, seconds) : 0;
      active = { mode: runMode, stage: index, levels: minigameLevels(stats), skill, pet, entryShieldSeconds };
    } catch (error) {
      if (disposed) return;
      const status = (error as { status?: number } | null)?.status;
      const rejected = status !== undefined && status >= 400 && status < 500 && status !== 408;
      const paymentUnknown = sent && request.startRequestId && !rejected;
      fail(paymentUnknown ? '출동 결과를 확인하지 못했어요.' : '입장하지 못했어요.', error, 'confirm-entry',
        paymentUnknown ? 'exit' : runMode === 'endless' ? 'endless' : 'intro');
      return;
    } finally {
      starting = false;
    }
    pending = undefined;
    if (runMode === 'stage') dialogue(stage.start, index === 0 ? tutorial : play, false);
    else play();
  }

  function play(): void {
    if (!active) return;
    cancelAnimationFrame(portraitFrame);
    menu.hidden = true;
    battle.hidden = false;
    battle.inert = false;
    audio.stopEffects();
    game.startRun(active);
    audio.effect('launch');
    canvas.focus();
  }

  function tutorial(): void {
    show(panel('제로의 조작 안내', `<img class="mg-tutorial-portrait" src="${asset('portraits/portrait-zero')}" alt="제로">
      <p>방향키 또는 WASD로 이동하고, Shift를 누르면 천천히 움직여요. 정화 펄스는 자동으로 발사돼요.</p>
      <p>E 또는 오른쪽 스킬 버튼을 누르면 펫이 도와줘요. Esc로 출동을 멈추거나 계속할 수 있어요.</p>
      <p>오른쪽에서 HP를 확인하세요. 엘리트가 떨어뜨린 물약을 먹으면 1 HP를 회복해요.</p>
      ${button('play', '전투 시작')}`), areaImage(0, 'map'));
  }

  function dialogue(data: readonly Dialogue[], done: () => void, keepBattle: boolean): void {
    lines = data;
    line = 0;
    dialogueDone = done;
    dialogueOnBattle = keepBattle;
    showLine();
  }

  function showLine(): void {
    const [who, text, tag] = lines[line]!;
    const index = active!.stage;
    const stage = stages[index]!;
    const overBattle = dialogueOnBattle && tag !== 'harmony';
    show(`<div class="mg-dialogue">
      ${tag ? '<canvas width="64" height="64" class="mg-portrait" aria-hidden="true"></canvas>'
        : `<img class="mg-portrait" src="${asset(`portraits/portrait-${who}`)}" alt="">`}
      <div><h2 tabindex="-1">${speakers[who]}</h2><p></p>
      <button type="button" data-action="next-line" aria-keyshortcuts="Space Enter">다음</button>
      ${retry || stageInfo(index)?.cleared && !dialogueOnBattle ? button('skip-line', '건너뛰기') : ''}</div>
      </div>`, overBattle ? '' : areaImage(stage.zone, 'map'), overBattle);
    menu.querySelector('p')!.textContent = text;
    if (!tag) return;
    const portrait = menu.querySelector('canvas')!;
    const ctx = portrait.getContext('2d')!;
    ctx.imageSmoothingEnabled = false;
    const started = performance.now();
    void loadSprite('portraits/neiti', true).then(() => {
      const animate = (now: number) => {
        if (disposed || !portrait.isConnected) return;
        ctx.clearRect(0, 0, 64, 64);
        drawSprite(ctx, 'portraits/neiti', 32, 32, { tag, time: (now - started) / 1000 });
        portraitFrame = requestAnimationFrame(animate);
      };
      portraitFrame = requestAnimationFrame(animate);
    }).catch(() => {});
  }

  function finish(run: RunResult): void {
    result = run;
    const stage = stages[run.stage]!;
    audio.setMusic();
    audio.setDucked(false);
    audio.stopEffects();
    syncAudioPause();
    const duration = audio.effect(({ clear: 'victory', return: 'retreat', abort: 'click' } as const)[run.outcome]);
    void saveResult();
    const ending = run.mode === 'stage' && run.outcome === 'clear' && stage.id === '4-3';
    if (ending) endingTimer = window.setTimeout(() => audio.setMusic('ending'), duration * 1000);
    if (run.mode === 'stage' && run.outcome !== 'abort')
      dialogue(run.outcome === 'clear' ? stage.clear : run.bossTimeout
        ? [['void', '정화 제한 시간이 끝났습니다. 자동 귀환을 시작합니다.']] : returned, () => {
        if (ending) {
          window.clearTimeout(endingTimer);
          audio.setMusic();
        }
        showResult();
      }, true);
    else showResult();
  }

  async function saveResult(): Promise<void> {
    if (!result || runId === null || saving) return;
    const run = result;
    const id = runId;
    saving = true;
    saveError = '';
    try {
      if (run.outcome === 'abort') {
        await api.abort(id);
      } else {
        official = await api.finish(id, {
          survivalMs: Math.round(run.seconds * 1000), killCount: run.purified,
          reachedWave: run.reachedWave ?? 0, cleared: run.outcome === 'clear', reviveUsed: false,
          ...(run.mode === 'endless' && { clearedAreas: run.clearedAreas ?? [] }),
        });
        const key = run.mode === 'stage' ? stages[run.stage]!.id : 'endless';
        bestScores[key] = Math.max(bestScores[key] ?? 0, official.score);
        const updatedPet = official.pet;
        if (updatedPet) pets = pets.map(pet => pet.userPetId === updatedPet.userPetId ? updatedPet : pet);
        changeBalance(official.balance);
        if (official.cleared) {
          const current = stageInfo(run.stage);
          const next = stageInfo(run.stage + 1);
          if (current) current.cleared = true;
          if (next) next.unlocked = true;
          else stageList.endlessUnlocked = true;
        }
      }
      runId = null;
    } catch (error) {
      saveError = error instanceof Error ? error.message : '서버에 연결할 수 없어요.';
    } finally {
      saving = false;
      if (!disposed && menu.querySelector('.mg-tally')) showResult();
    }
  }

  function showResult(): void {
    const run = result!;
    const stage = stages[run.stage]!;
    const stageSettlement = run.mode === 'stage' && run.outcome !== 'abort' && !debug;
    const title = { clear: stageSettlement ? '스테이지 클리어' : '작전 완료', return: '귀환', abort: '출동 중단' }[run.outcome];
    const next = stages[run.stage + 1];
    let unlock = '';
    if (official?.firstClearBonus) {
      if (!next) unlock = '반복 송신 종료 · 무한 모드 해금';
      else if (!stageInfo(run.stage + 1)?.cleared) unlock = `새 지점 ${next.id} ${next.name} 해금`;
    }
    const clearCells = official ? official.rewardCell - official.scoreRewardCell : 0;
    if (!rewardShown && official && (official.rewardCell + official.firstClearBonus > 0 || official.expGained > 0)) {
      rewardShown = true;
      audio.effect('reward');
    }
    const tally = stageSettlement ? `<div class="mg-stage-result" data-outcome="${run.outcome}">
      ${official ? `
        <dl class="mg-result-totals">
          <div><dt>${icon('hud-cell')} 획득 셀</dt><dd>${earned.format(official.rewardCell + official.firstClearBonus)}셀</dd></div>
          <div><dt>펫 경험치</dt><dd>${earned.format(official.expGained)} XP</dd></div>
        </dl>
        <dl class="mg-result-breakdown">
          <div><dt>점수 보상</dt><dd>${earned.format(official.scoreRewardCell)}셀</dd></div>
          ${clearCells > 0 ? `<div><dt>클리어 보상</dt><dd>${earned.format(clearCells)}셀</dd></div>` : ''}
          ${official.firstClearBonus > 0 ? `<div><dt>첫 클리어 보너스</dt><dd>${earned.format(official.firstClearBonus)}셀</dd></div>` : ''}
        </dl>` : ''}
      <dl class="mg-tally mg-result-stats">
        ${official ? `<div><dt>${icon('hud-score')} 최종 점수</dt><dd>${official.score.toLocaleString()}점</dd></div>` : ''}
        <div><dt>${icon('hud-time')} 생존 시간</dt><dd>${clock(run.seconds)}</dd></div>
        <div><dt>정화 수</dt><dd>${run.purified.toLocaleString()}기</dd></div>
      </dl>
    </div>` : `<dl class="mg-tally"><dt>생존 시간</dt><dd>${clock(run.seconds)}</dd>
      <dt>정화 수</dt><dd>${run.purified}기</dd>
      ${run.mode === 'endless' ? `<dt>도달 구역</dt><dd>${run.reachedZone ?? 1}구역 (보스 정화 ${run.clearedAreas?.length ?? 0}회)</dd>` : ''}
      ${official ? `<dt>최종 점수</dt><dd>${official.score}점</dd>
        <dt>출동 보상</dt><dd>${official.rewardCell}셀</dd>
        <dt>첫 클리어 보상</dt><dd>${official.firstClearBonus}셀</dd>
        <dt>펫 경험치</dt><dd>${official.expGained}</dd>`
        : debug && run.outcome !== 'abort' ? `<dt>연습 점수</dt><dd>${sortieScore(run.seconds, run.purified) + (run.outcome === 'clear' ? clearBonus : 0) + totalZoneBonus(run.clearedAreas ?? [])}점</dd>` : ''}</dl>`;
    show(panel(title, `
      <p>${run.mode === 'stage' ? `${stage.id} ${stage.name}` : '무한 모드'}</p>
      ${debug ? '<p>디버그 연습 · 기록과 보상 제외</p>' : ''}
      ${run.bossTimeout ? '<p>보스 정화 시간 초과</p>' : ''}
      ${tally}
      ${unlock ? `<p class="mg-unlock">${icon('cleared')}${unlock}</p>` : ''}
      ${saving ? '<p role="status">결과를 확인하는 중…</p>' : saveError ? `<p role="alert"></p>${button('save-result', '저장 다시 시도')}` : ''}
      ${runId !== null ? '' : `<div class="mg-actions">${button('retry', '다시 도전')}
        ${run.mode === 'stage' ? button('result-map', '지도') : ''}
        ${unlock && !next ? button('endless', '무한 모드 출동') : ''}${button('main', '메인으로')}</div>`}`),
      run.mode === 'stage' ? areaImage(stage.zone, 'map') : 'scenes/main-hangar');
    const alert = menu.querySelector('[role="alert"]');
    if (alert) alert.textContent = saveError;
  }

  function showUpgrades(message = '', focus?: string): void {
    const stat = (id: UpgradeId) => stats.find(row => row.scope === 'MINIGAME' && row.statCode === statCodes[id]);
    const current = stat(upgrade);
    const cost = current?.nextCellCost ?? null;
    const definition = upgrades[upgrade];
    show(view('능력치 강화', `
      <div class="mg-columns">
        <div class="mg-upgrade-list">${upgradeIds.map(id =>
          `<button type="button" data-upgrade="${id}" aria-pressed="${id === upgrade}">${icon(`stat-${id}`)} ${upgrades[id].name}
            <small>${stat(id)?.level ?? 0} / ${stat(id)?.maxLevel ?? 0}단계</small></button>`).join('')}</div>
        <section class="mg-section"><h2>${definition.name}</h2>
          ${current ? `<div class="mg-meter mg-upgrade-meter" role="progressbar" aria-label="강화 단계" aria-valuemin="0"></div>
          <dl class="mg-upgrade-compare"><div><dt>현재 효과</dt><dd>${definition.effect(current.level)}</dd></div>
            <div><dt>다음 단계</dt><dd>${cost === null ? '최대' : definition.effect(current.level + 1)}</dd></div></dl>` : ''}
          <button type="button" data-action="buy" ${cost === null || cells < cost ? 'disabled' : ''}>
            ${!current ? '강화 정보 없음' : cost === null ? '최대 단계' : cells < cost ? `${cost.toLocaleString()}셀 · 셀 부족` : `${cost.toLocaleString()}셀로 강화`}
          </button>
          <p role="status"></p></section>
      </div>`, '', `<span class="mg-cells">${icon('hud-cell')} 보유 ${cells.toLocaleString()}셀</span>`), 'scenes/main-hangar', false, focus);
    if (current) syncMeter(menu.querySelector('.mg-upgrade-meter')!, current.level, current.maxLevel);
    menu.querySelector('[role="status"]')!.textContent = message;
  }

  function showPets(message = '', focus?: string): void {
    const owned = pets.find(pet => pet.userPetId === inspectingPet);
    if (!owned) {
      show(view('펫 설정', '<p>출전에 사용할 보유 펫이 없어요.</p>'), 'scenes/main-hangar');
      return;
    }
    const ability = owned.species.ability;
    const multiplier = petSkillCooldownMultiplier(owned.affection);
    const cooldownStatus = multiplier === null ? '스킬 사용 불가'
      : `재사용 대기 ${cooldownDisplay.format(ability.cooldownSec * multiplier)}초 (배율 ${percentDisplay.format(multiplier)})`;
    const skill = abilityIds[ability.code]!;
    const description = skill === 'rapid-fire'
      ? `5초 동안 자동 발사 빈도가 ${Math.round((ability.effectValue - 1) * 100)}% 증가해요.`
      : skills[skill].description;
    const portrait = battlePets.find(pet => pet.speciesCode === owned.species.code)?.sprite;
    const isSelected = owned.userPetId === selectedPet;
    show(view('펫 설정', `
      <div class="mg-columns">
        <div class="mg-pet-list">${pets.map(candidate => {
          const sprite = battlePets.find(pet => pet.speciesCode === candidate.species.code)?.sprite;
          return `<button type="button" data-pet="${candidate.userPetId}" aria-pressed="${candidate === owned}">
            ${sprite ? `<img src="${asset(`${sprite}-preview`)}" alt="">` : ''}<span><strong></strong>
            <small>${!candidate.canSortie ? '출전 불가' : candidate.userPetId === selectedPet ? '출전 펫' : `Lv. ${candidate.level}`}</small></span></button>`;
        }).join('')}</div>
        <section class="mg-section">
          <div class="mg-pet-heading">${portrait ? `<img src="${asset(`${portrait}-preview`)}" alt="">` : ''}
            <div><h2></h2><small>Lv. ${owned.level} · ${gradeLabels[owned.species.grade]} · 진화 ${owned.evolutionStage}단계</small></div></div>
          <div class="mg-pet-combat" aria-live="polite"><p>능력치를 불러오는 중…</p></div>
          <h3>${icon(`skill-${skill}`)} ${skills[skill].name}</h3><p>${description}</p>
          <small>${cooldownStatus} · 포만도 ${owned.hunger}/100 · 호감도 ${owned.affection}/100</small>
          <div class="mg-pet-actions">
            <button type="button" data-action="equip" ${owned.canSortie && !isSelected ? '' : 'disabled'}>${isSelected ? '현재 출전 펫' : '출전 펫으로 선택'}</button>
            <ul class="mg-gear-slots" aria-label="장착 장비">${petGearSlots.map(({ label, image }, index) => `
              <li><button type="button" class="mg-gear-trigger" data-gear-part="${index}" aria-expanded="false" aria-controls="mg-gear-options-${index}">
                <img src="/assets/equipment/equip-${image}-normal.png" alt=""><strong>${label}</strong><span>—</span>
              </button><div class="mg-gear-options" id="mg-gear-options-${index}" role="group" aria-label="${label} 장비 교체" hidden></div></li>`).join('')}</ul>
          </div>
          <p class="mg-gear-status" role="status">장비 정보를 불러오는 중…</p><p class="mg-pet-status" role="status"></p>
        </section>
      </div>`), 'scenes/main-hangar', false, focus);
    menu.querySelector('h2')!.textContent = owned.nickname ?? owned.species.name;
    for (const candidate of pets) {
      menu.querySelector(`[data-pet="${candidate.userPetId}"] strong`)!.textContent = candidate.nickname ?? candidate.species.name;
    }
    menu.querySelector('.mg-pet-status')!.textContent = message;
    const combatPanel = menu.querySelector('.mg-pet-combat')!;
    const renderCombat = (combat: CombatStats) => {
      const { damage, maxHp, moveSpeedScale, bulletSpeedScale } = battlePetStats(combat, minigameLevels(stats));
      combatPanel.innerHTML = `<dl>
        <div><dt>1발 피해</dt><dd>${damageDisplay.format(damage)}</dd></div>
        <div><dt>최대 HP</dt><dd>${maxHp}</dd></div>
        <div><dt>이동 속도</dt><dd>${percentDisplay.format(moveSpeedScale)}</dd></div>
        <div><dt>탄속</dt><dd>${percentDisplay.format(bulletSpeedScale)}</dd></div>
      </dl>`;
    };
    const petId = owned.userPetId;
    const gearList = menu.querySelector('.mg-gear-slots')!;
    const triggers = gearList.querySelectorAll<HTMLButtonElement>('.mg-gear-trigger');
    const gearStatus = menu.querySelector('.mg-gear-status')!;
    let detail: PetDetail | undefined;
    let bag: UserEquipment[] = [];
    let openPart: number | null = null;
    let gearBusy = false;

    const renderGear = () => {
      const equipped = detail ? petGearByPart(detail) : [];
      triggers.forEach((trigger, index) => {
        const part = petGearSlots[index]!;
        const current = equipped[index];
        const expanded = openPart === index;
        trigger.toggleAttribute('data-equipped', Boolean(current));
        trigger.setAttribute('aria-expanded', String(expanded));
        trigger.querySelector('span')!.textContent = current
          ? `${current.name === part.label ? '장착' : current.name} · ${gradeLabels[current.grade]}`
          : detail ? '미장착' : '—';
        trigger.querySelector('img')!.src = current?.imageUrl ?? `/assets/equipment/equip-${part.image}-normal.png`;
        const options = gearList.querySelector<HTMLElement>(`#mg-gear-options-${index}`)!;
        options.hidden = !expanded;
        if (!expanded) return;
        const choices = detail ? petGearChoices(detail, bag, part.lineCode) : null;
        options.innerHTML = petGearGrades.map(({ grade, label }, gradeIndex) => `
          <button type="button" data-gear-grade="${gradeIndex}" ${gearBusy || !choices?.grades[gradeIndex] ? 'disabled' : ''}>
            <img src="/assets/equipment/equip-${part.image}-${grade.toLowerCase()}.png" alt="">${label}
          </button>`).join('') + `<button type="button" data-gear-off ${gearBusy || choices?.equippedSlot == null ? 'disabled' : ''}>장비 해제</button>`;
      });
    };

    const refreshGear = async (message = '', updatedDetail?: PetDetail) => {
      if (gearChange) await gearChange.catch(() => undefined);
      if (!gearList.isConnected) return;
      const [pet, inventory] = await Promise.allSettled([updatedDetail ?? api.petDetail(petId), api.inventory()]);
      if (!gearList.isConnected) return;
      detail = pet.status === 'fulfilled' ? pet.value : undefined;
      bag = inventory.status === 'fulfilled' ? inventory.value.equipments : [];
      gearBusy = false;
      renderGear();
      const refreshError = !detail ? '장비 정보를 불러오지 못했어요.'
        : inventory.status === 'rejected' ? '가방 장비를 불러오지 못했어요.' : '';
      gearStatus.textContent = [message, refreshError].filter(Boolean).join(' ');
      if (detail) renderCombat(detail.combatStats);
      else void api.petCombatStats(petId).then(combat => {
        if (combatPanel.isConnected) renderCombat(combat);
      }).catch(() => {
        if (combatPanel.isConnected) combatPanel.textContent = '능력치를 불러오지 못했어요. 펫을 다시 선택해 주세요.';
      });
    };

    gearList.addEventListener('click', async event => {
      const target = (event.target as Element).closest<HTMLButtonElement>('button');
      if (!target || target.disabled) return;
      if (target.dataset.gearPart !== undefined) {
        const index = Number(target.dataset.gearPart);
        openPart = openPart === index ? null : index;
        renderGear();
        return;
      }
      if (openPart === null || !detail || gearBusy || gearChange) return;
      const part = petGearSlots[openPart]!;
      const choices = petGearChoices(detail, bag, part.lineCode);
      const unequip = target.hasAttribute('data-gear-off');
      const slotNo = unequip ? choices.equippedSlot : choices.slotNo;
      const equipment = choices.grades[Number(target.dataset.gearGrade)];
      if (slotNo === null || (!unequip && !equipment)) return;

      gearBusy = true;
      triggers[openPart]!.focus({ preventScroll: true });
      renderGear();
      gearStatus.textContent = '장비를 바꾸는 중…';
      let updatedDetail: PetDetail | undefined;
      let message = unequip ? `${part.label} 장비를 해제했어요.` : `${part.label} 장비를 장착했어요.`;
      try {
        gearChange = equipment ? api.equipPetGear(petId, slotNo, equipment.equipmentId) : api.unequipPetGear(petId, slotNo);
        updatedDetail = await gearChange;
      } catch (error) {
        message = error instanceof Error ? error.message : '장비를 바꾸지 못했어요.';
      } finally {
        gearChange = undefined;
      }
      await refreshGear(message, updatedDetail);
    });
    void refreshGear();
  }

  async function showRank(): Promise<void> {
    show(view('주간 랭킹', '<p role="status">순위를 불러오는 중…</p>'), 'scenes/main-hangar');
    const loadingView = menu.firstElementChild!;
    try {
      const { weekStart, myRank, entries: rows } = await api.ranking();
      if (!loadingView.isConnected) return;
      show(view('주간 랭킹', `
        <div class="mg-rank-summary"><strong>내 순위</strong><strong>${myRank ? `${myRank.rank}위 · ${myRank.bestScore.toLocaleString()}점` : '기록 없음'}</strong></div>
        ${rows.length ? '<table class="mg-ranking" aria-label="이번 주 무한 모드 순위"><thead><tr><th scope="col">순위</th><th scope="col">닉네임</th><th scope="col">최고 점수</th></tr></thead><tbody></tbody></table>'
          : '<p>이번 주 플레이 기록이 없어요.</p>'}`, '', `<small>${formatRankingWeek(weekStart)}</small>`), 'scenes/main-hangar');
      const tbody = menu.querySelector('tbody');
      rows.forEach(row => {
        const tr = document.createElement('tr');
        for (const value of [`${row.rank}위`, row.nickname, row.bestScore.toLocaleString()]) {
          const cell = document.createElement('td');
          cell.textContent = value;
          tr.append(cell);
        }
        tbody?.append(tr);
      });
    } catch (error) {
      if (loadingView.isConnected) fail('순위를 불러오지 못했어요.', error, 'rank', 'main');
    }
  }

  overlay.addEventListener('click', async event => {
    if (settings.contains(event.target as Node)) return;
    audio.unlock();
    const target = (event.target as Element).closest<HTMLButtonElement>('button');
    if (!target) {
      if (game.state === 'playing' && menu.hidden) canvas.focus({ preventScroll: true });
      return;
    }
    if (target.disabled) return;
    const action = target.dataset.action;
    if (navigationSounds.has(action ?? '') || ['zone', 'stage', 'upgrade', 'pet'].some(key => key in target.dataset))
      audio.effect('click');
    if (target.dataset.zone !== undefined) { zone = Number(target.dataset.zone); map(); menu.querySelector<HTMLElement>(`[data-zone="${zone}"]`)?.focus(); return; }
    if (target.dataset.stage !== undefined) { selected = Number(target.dataset.stage); intro(); return; }
    if (target.dataset.upgrade) { upgrade = target.dataset.upgrade as UpgradeId; showUpgrades('', `[data-upgrade="${upgrade}"]`); return; }
    if (target.dataset.pet) { inspectingPet = Number(target.dataset.pet); showPets('', `[data-pet="${inspectingPet}"]`); return; }
    switch (action) {
      case 'debug': debug = !debug; main(); menu.querySelector<HTMLElement>('.mg-debug')?.focus(); break;
      case 'exit': onClose(); break;
      case 'load-lobby': void loadLobby(); break;
      case 'main': main(); break;
      case 'modes': modes(); break;
      case 'map': map(); break;
      case 'map-point': map(true); break;
      case 'intro': intro(); break;
      case 'enter': begin('stage'); break;
      case 'confirm-entry': void confirmEntry(); break;
      case 'endless': intro('endless'); break;
      case 'enter-endless': begin('endless'); break;
      case 'reload-buffs': void loadEntryBuffs(menu.querySelector('.mg-entry-shop')!); break;
      case 'next-line': if (++line < lines.length) showLine(); else dialogueDone(); break;
      case 'skip-line': dialogueDone(); break;
      case 'play': play(); break;
      case 'settings': settings.showModal(); break;
      case 'skill': game.activatePetSkill(); canvas.focus(); break;
      case 'skip-boss': if (debug && game.canSkipToBoss) { game.skipToBoss(); canvas.focus(); } break;
      case 'pause': game.pause(); pause.querySelector<HTMLButtonElement>('[data-action="resume"]')!.focus(); break;
      case 'resume': game.resume(); canvas.focus(); break;
      case 'abort': game.abort(); break;
      case 'save-result': void saveResult(); showResult(); break;
      case 'retry': if (result) { selected = result.stage; intro(result.mode, true); } break;
      case 'result-map': selected = result!.stage; zone = stages[selected]!.zone; audio.setMusic('lobby'); map(true); break;
      case 'upgrades': showUpgrades(); break;
      case 'buy': {
        show(panel('능력치 강화', '<p role="status">구매를 확인하는 중…</p>'));
        let message = '강화했어요.';
        try {
          const purchase = await api.buy(statCodes[upgrade]);
          stats = stats.map(stat => stat.statCode === purchase.upgrade.statCode ? purchase.upgrade : stat);
          changeBalance(purchase.balance);
        } catch (error) {
          message = error instanceof Error ? error.message : '구매 결과를 확인하지 못했어요.';
          try {
            const [user, currentStats] = await Promise.all([api.account(), api.upgrades()]);
            stats = currentStats;
            changeBalance(user.cellBalance);
          } catch {
            if (!disposed) fail('강화 정보를 불러오지 못했어요.', error, 'load-lobby', 'exit');
            break;
          }
        }
        if (!disposed) showUpgrades(message, `[data-upgrade="${upgrade}"]`);
        break;
      }
      case 'pets': inspectingPet = selectedPet; showPets(); break;
      case 'equip': {
        selectedPet = inspectingPet;
        showPets('출전 펫을 선택했어요.', `[data-pet="${inspectingPet}"]`);
        break;
      }
      case 'rank': showRank(); break;
    }
  });

  const onDialogueKeyDown = (event: KeyboardEvent): void => {
    if (menu.hidden || settings.open || event.isComposing || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key !== ' ' && event.key !== 'Enter') return;
    const next = menu.querySelector<HTMLButtonElement>('[data-action="next-line"]');
    if (!next) return;
    if (!event.repeat && event.target instanceof HTMLButtonElement && event.target !== next) return;
    event.preventDefault();
    if (!event.repeat) next.click();
  };

  overlay.addEventListener('keydown', event => {
    if (settings.open) return;
    if (event.key === 'Escape' && !event.repeat && event.target !== canvas && !battle.hidden && !battle.inert) {
      event.preventDefault();
      if (game.state === 'paused') game.resume();
      else game.pause();
      canvas.focus();
      return;
    }
    if (event.key !== 'Tab') return;
    const focusable = Array.from((menu.hidden ? battle : menu).querySelectorAll<HTMLElement>(
      'button:not(:disabled), input:not(:disabled), canvas[tabindex="0"]'))
      .filter(element => !element.closest('[hidden]'));
    const first = focusable[0];
    const last = focusable.at(-1);
    if (event.shiftKey && (document.activeElement === first || !focusable.includes(document.activeElement as HTMLElement))) {
      event.preventDefault();
      last?.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first?.focus();
    }
  });

  root.inert = true;
  document.body.append(overlay);
  document.body.classList.add('in-game');
  window.addEventListener('keydown', onDialogueKeyDown);
  syncAudioPause();
  audio.setMusic('lobby');
  audio.unlock();
  void loadLobby();
  game.start();
  document.addEventListener('visibilitychange', syncAudioPause);
  return () => {
    disposed = true;
    if (runId !== null && !result) void api.abort(runId).catch(console.error);
    cancelAnimationFrame(portraitFrame);
    window.clearTimeout(endingTimer);
    window.removeEventListener('keydown', onDialogueKeyDown);
    document.removeEventListener('visibilitychange', syncAudioPause);
    game.stop();
    audio.dispose();
    overlay.remove();
    root.inert = wasInert;
    document.body.classList.remove('in-game');
  };
}
