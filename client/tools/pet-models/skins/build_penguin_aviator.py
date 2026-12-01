"""비행사 펭귄 스킨 GLB 만들기 — 컨셉 그림(public/assets/pets/skins/pet-penguin.png)에 맞춘 모양.

실행: python3 client/tools/pet-models/skins/build_penguin_aviator.py
결과: client/public/assets/pet/skins/pet-penguin.glb (이 파일만 덮어씀)

그림의 특징
- 가로가 조금 더 넓은 납작한 파란 큐브 몸
- 머리 위를 통째로 덮는 둥근 노란 비행 헬멧: 위쪽 솔기 2줄, 앞 가장자리 통풍구 3개, 단추 달린 귀덮개
- 펭귄 하트 모양 흰 얼굴(가운데 위가 파랗게 V자로 파임) → 아래까지 흰색
- 두꺼운 주황 동그란 고글 + 큰 눈, 고글 사이 노란 콧등, 둥근 주황 부리
- 옆으로 뻗은 큰 둥근 날개, 주황 발 2개 (이름 foot_* → 걷기 동작이 그대로 적용됨)
"""
import importlib.util, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('petgen', HERE.parent / 'generate.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
g.OUT = HERE.parents[2] / 'public' / 'assets' / 'pet' / 'skins'

BLUE, WHITE = '2C5FC2', 'F4F2EC'
YELLOW, YELLOW_DARK = 'F6C93A', 'D9A62A'
ORANGE, BEAK, FEET = 'F07D1E', 'F38A2A', 'F5962E'
TAU = math.tau


def ring(p, name, center, radius, thick, color, steps=36):
    """앞을 보는(xy 평면) 두꺼운 고리 — 고글 테"""
    pts = [(center[0] + radius * math.cos(t), center[1] + radius * math.sin(t), center[2])
           for t in [TAU * i / steps for i in range(steps + 1)]]
    p.path(name, pts, [thick] * len(pts), color)


p = g.make('penguin-aviator', '비행사 펭귄', BLUE)
F = .50
# 몸: 그림처럼 가로가 조금 더 넓고 키는 살짝 낮게 (y .24~1.28)
p.body(size=(1.20, 1.04, 1.0), center=(0, .76, 0), r=.26)
p.feet(FEET, 2)

# 하트 모양 흰 얼굴: 위쪽 둥근 두 봉우리 + 아래로 넓게 (가운데 위는 파란 V)
for s in (-1, 1):
    p.ell('face', (s * .19, .93, F - .02), (.21, .22, .05), WHITE)
p.box('face', (0, .60, F - .03), (.80, .60, .07), WHITE, .26)

# 큰 눈 (고글 렌즈 안을 흰자로 채움) — 그림처럼 눈동자가 살짝 안쪽 아래를 봄
for s in (-1, 1):
    p.ell('eye_white_' + str(s), (s * .215, .86, F + .03), (.165, .17, .05), 'FBFBFD')
    p.ell('pupil_' + str(s), (s * .215 - s * .03, .835, F + .075), (.075, .085, .03), '1F1D24')
    p.ell('eye_glint_' + str(s), (s * .215 - s * .055, .875, F + .102), (.022, .022, .01), 'FFFFFF')

# 고글: 두꺼운 주황 테 + 노란 콧등 + 헬멧 옆으로 이어지는 끈
for s in (-1, 1):
    ring(p, 'orange_goggle_rim', (s * .215, .86, F + .065), .185, .042, ORANGE)
    p.path('goggle_strap', [(s * .39, .86, F + .05), (s * .55, .86, .40), (s * .61, .86, .18)], [.034] * 3, ORANGE)
p.box('goggle_bridge', (0, .87, F + .09), (.10, .065, .06), 'F4B23A', .02)

# 둥근 주황 부리 (고글 아래 가운데)
p.ell('beak', (0, .68, F + .07), (.105, .075, .085), BEAK)

# 날개: 옆으로 크게 뻗은 둥근 지느러미
for s in (-1, 1):
    p.ell('flipper', (s * .70, .66, .04), (.22, .15, .25), rot=g.quat((0, 0, 1), -s * .30))

# 헬멧: 머리 위를 통째로 덮는 둥근 덮개 (몸보다 살짝 넓고, 앞쪽 가장자리가 고글 바로 위까지)
p.box('yellow_flight_helmet', (0, 1.20, -.01), (1.30, .40, 1.12), YELLOW, .19)
p.ell('yellow_flight_helmet', (0, 1.34, -.01), (.60, .14, .53), YELLOW)          # 위쪽을 볼록하게
# 위쪽 솔기 2줄 (앞→뒤)
for x in (-.20, .20):
    p.path('helmet_seam', [(x, 1.35, .50), (x, 1.445, .30), (x, 1.47, 0), (x, 1.445, -.30), (x, 1.35, -.50)],
           [.022] * 5, YELLOW_DARK)
# 앞쪽 통풍구 3개
for x in (-.26, 0, .26):
    p.box('helmet_vent', (x, 1.21, .565), (.14, .05, .03), YELLOW_DARK, .022)
# 귀덮개 + 단추 (고글 끈이 귀덮개 아래로 지나감)
for s in (-1, 1):
    # 그림처럼 헬멧에서 이어져 얼굴 옆(앞쪽 모서리 가까이)으로 늘어진 둥근 혀 모양, 고글 끈이 그 아래로 들어감
    turn = g.quat((0, 1, 0), -s * .35)   # 바깥 면이 살짝 앞을 보도록 돌려 정면에서도 보이게
    p.box('helmet_earflap', (s * .605, .95, .25), (.11, .30, .36), YELLOW, .055, rot=turn)
    p.ell('helmet_earflap', (s * .605, .80, .25), (.055, .17, .18), YELLOW, rot=turn)
    p.ell('helmet_button', (s * .668, .83, .272), (.03, .06, .06), YELLOW_DARK, rot=turn)

info = p.export()
print(info)
# export 는 pet-{id}.glb 로 저장 → 게임이 읽는 이름으로 바꿈
(g.OUT / 'pet-penguin-aviator.glb').replace(g.OUT / 'pet-penguin.glb')
