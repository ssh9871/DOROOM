"""DOROOM 펫 스킨 v2 — 새 기본 모델(generate.py, 2026-11-29 버전) 위에 스킨 장식을 다시 얹는다.
친구가 만든 build_skin_glbs.py 의 도우미 함수(띠·리본·보석 등)를 그대로 쓰고,
좌표만 새 몸통(가운데 y .80, 크기 1.12 x 1.12 x 1.0, 모서리 둥글기 .28, 앞면 z .50)에 맞췄다.
강아지·고양이·판다·구미호는 기본 모델이 그대로라 친구가 만든 GLB 를 그대로 쓴다.
"""
import math, sys, importlib.util
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('skinlib', ROOT / 'build_skin_glbs.py')
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
g = L.g; GOLD = L.GOLD; IVORY = L.IVORY; DARK = L.DARK; TAU = math.tau
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else L.DEST   # 기본: client/public/assets/pet/skins/
OUT.mkdir(exist_ok=True, parents=True)
F = g.Pet.FRONT
_band = L.band
def _band_round(p, name, y, h, color, w=1.15, d=1.03, r=.29, zc=0): _band(p, name, y, h, color, w, d, r, zc)
L.band = _band_round   # 친구 도우미(스카프·왕관 등)가 쓰는 띠도 새 몸통 모서리에 맞게

def band(p, name, y, h, color, w=1.15, d=1.03, r=.29, zc=0):
    """몸통을 한 바퀴 두르는 띠 (새 몸통의 둥근 모서리 r .28 에 맞춤)"""
    _band(p, name, y, h, color, w, d, r, zc)
def recolor(p, m): L.recolor(p, m)
def named(p, prefix, color): L.named(p, prefix, color)
def drop(p, *names): L.drop(p, *names)
def shift(p, prefix, dx=0, dy=0, dz=0):
    for a in p.parts:
        if a['name'].startswith(prefix):
            x, y, z = a['pos']; a['pos'] = (x + dx, y + dy, z + dz)


def surface_hit(T, o, dvec):
    """점 o 에서 dvec 방향으로 쏜 광선이 몸통 삼각형 T 에 처음 닿는 점과 그 면의 법선"""
    o = np.asarray(o, float); dv = np.asarray(dvec, float); dv = dv / np.linalg.norm(dv)
    a, b_, c = T[:, 0], T[:, 1], T[:, 2]; e1 = b_ - a; e2 = c - a
    p = np.cross(dv, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s_ = o - a
    u = (s_ * p).sum(1) * inv; q = np.cross(s_, e1); v = (dv * q).sum(1) * inv; t = (e2 * q).sum(1) * inv
    hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-6)
    i = np.where(hit, t, np.inf).argmin(); assert hit[i], (o, dv)
    n = np.cross(e1[i], e2[i]); n /= np.linalg.norm(n)
    return o + dv * t[i], n

def decal_geo(grid, H, lift=.006):
    """표면 위 점 격자 (점, 바깥 방향) → 그 방향으로 lift 만큼만 띄운 얇은 막. 방향이 격자 전체에서 고르게 바뀌어 틈이 안 생김"""
    rows, cols = len(grid), len(grid[0]); P = []; N = []
    for row in grid:
        for pt, n in row:
            q = pt + n * lift; P.append((q[0], q[1] + H, q[2])); N.append(tuple(n))
    idx = []
    for r in range(rows - 1):
        for c in range(cols - 1):
            a = r * cols + c; b_ = a + 1; c_ = a + cols; d_ = c_ + 1
            idx += [a, b_, d_, a, d_, c_]
    # 법선(정점 평균)을 격자 기준으로 다시 맞춤
    P = [tuple(map(float, p)) for p in P]; N = [tuple(map(float, n)) for n in N]
    return g.orient(P, N, idx)

def skins():
    pets = {p.id: p for p in g.pet_models()}

    # 사자 — 은빛 갈기 백사자
    p = pets['lion']; recolor(p, {'F4A93A': 'F3EFE7', 'D8643A': 'BAC0D0', 'F2D2B4': 'EFE5D3', 'EE9C80': 'E9C9C2'})
    L.eye_iris(p, 'CDA45E')

    # 코끼리 — 인도 장식 (등 덮개·이마 장식·금 발찌)
    GOLDC_HEX = 'E8B84A'
    p = pets['elephant']; recolor(p, {'9C99DC': '96949E', '8783CC': '8E8B97'})
    # 등 덮개: 붙인 상자 대신 몸통 표면에 직접 칠함 (빨간 천 + 가장자리 금테 + 옆구리 금 마름모) → 모서리에서도 몸에 딱 붙음
    GREY, RED, GOLDC = (0x96, 0x94, 0x9E), (0xB0, 0x2A, 0x44), (0xE8, 0xB8, 0x4A)
    def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
    def soft(d, w=.012): return min(1, max(0, d / w + .5))
    def elephant_paint(q):
        x, y, z = q
        edge = min(y - .64, .02 - z)              # 천 경계(아래 y .64, 앞 z .02)까지 거리, 안쪽이 +
        col = mix(GREY, GOLDC, soft(edge))         # 경계 바로 안쪽은 금테
        col = mix(col, RED, soft(edge - .055))     # 금테 안쪽은 빨간 천
        if abs(x) > .45:                           # 옆구리 금 마름모
            col = mix(col, GOLDC, soft(1 - abs(z + .33) / .075 - abs(y - .92) / .11, .15))
        return ''.join(f'{round(v):02X}' for v in col)
    p.parts[0]['geo'] = g.boxmesh((1.12, 1.12, 1.0), .28, 30); p.parts[0]['color'] = 'FFFFFF'; p.parts[0]['paint'] = elephant_paint
    for s in (-1, 1):
        # 천 아래 가장자리에 매달린 금 술 (몸 옆면에 붙여서)
        for z in (-.42, -.30, -.18, -.06):
            p.path('tassel', [(s * .555, .66, z), (s * .575, .60, z), (s * .58, .53, z)], [.016, .02, .034], GOLDC_HEX)
            p.ell('tassel_bead', (s * .565, .655, z), (.026, .026, .026), GOLDC_HEX)
        # 발찌: 다리 노드 이름을 따라 붙여서(foot_..__anklet) 걸을 때 다리와 같이 움직임
        for z in (-.27, .27):
            leg = 'foot_' + ('L' if s < 0 else 'R') + ('_back' if z < 0 else '_front')
            L.ellipse(p, leg + '__anklet', (s * .31, .13, z), (.152, .152), GOLDC_HEX, .024, plane='xz')
            L.ellipse(p, leg + '__anklet', (s * .31, .07, z), (.152, .152), 'B02A44', .016, plane='xz')
    for s in (-1, 1): p.ell('ear_inner', (s * .672, .90, .13), (.012, .25, .21), 'D9A3AE')
    tilt = g.quat((1, 0, 0), -.5)
    gold_pts = [(-.15, -.04, 0), (0, -.13, 0), (.15, -.04, 0), (.17, .09, 0), (-.17, .09, 0)]   # 반시계 방향
    cloth_pts = [(-.125, -.03, 0), (0, -.105, 0), (.125, -.03, 0), (.14, .075, 0), (-.14, .075, 0)]
    p.mesh('forehead_gold', g.prism(gold_pts, .025, .03), (0, 1.20, .445), GOLD, rot=tilt)
    p.mesh('forehead_cloth', g.prism(cloth_pts, .025, .03), (0, 1.20, .46), 'B52D43', rot=tilt)
    p.ell('forehead_jewel', (0, 1.19, .485), (.04, .055, .03), '37B8BB', tilt)

    # 원숭이 — 손오공 (금테 머리띠·빨간 스카프 매듭)
    p = pets['monkey']; recolor(p, {'E38C55': 'C9834A', 'F8BE9E': 'F2C9A8'})
    HOOP = 'F3C42A'   # 도감 그림처럼 밝은 노란 금테
    band(p, 'gold_headband', 1.18, .13, HOOP, 1.19, 1.07)
    for s in (-1, 1):
        pts = []
        for t in np.linspace(0, TAU * 1.15, 32):
            r = .09 * (1 - t / (TAU * 1.4)); pts.append((s * (.09 + r * math.cos(t)), 1.18 + r * math.sin(t), .54))
        p.path('headband_spiral', pts, [.028] * len(pts), HOOP)
    L.scarf(p, .40, 'C92D3B', 1.17, 1.05)

    # 게 — 상인 게 (하늘색 셔츠·흰 깃·검은 벨트·금 버클). 게 몸통: 가운데 y .62, 아래 .14
    p = pets['crab']; recolor(p, {'F25A38': 'D84636', 'E2453A': 'BE302E'})
    shift(p, 'mouth', dy=.05); shift(p, 'tongue', dy=.05)
    band(p, 'shirt', .26, .25, '79B7D4', 1.18, 1.03)
    L.triangle_collar(p, .40, .52)
    band(p, 'black_belt', .19, .065, '24232A', 1.19, 1.045)
    L.ellipse(p, 'buckle', (0, .19, .545), (.075, .05), GOLD, .017)
    p.path('buckle_prong', [(-.06, .19, .565), (.015, .19, .565)], [.008, .008], GOLD)

    # 펭귄 — 황제펭귄
    p = pets['penguin']; recolor(p, {'4A4565': '262B34', 'DCD3F2': 'F4EFE3', 'F08A3A': 'EAA13C'})
    for s in (-1, 1): p.ell('emperor_ear_patch', (s * .43, 1.0, .47), (.09, .20, .05), 'EFB239')

    # 병아리 — 불꽃 병아리 (주황 몸·불꽃 볏·노란 턱 깃털)
    p = pets['chick']; recolor(p, {'F9C02E': 'EC851E', 'F07A2E': 'EBC354', 'F27C30': 'F2D26E'}); drop(p, 'crest')
    # 불꽃 볏: 꽃잎 모양 불꽃 3장 (바깥 주황, 안쪽 노랑)
    for x, tilt, hh in [(-.19, .45, .32), (0, 0, .44), (.19, -.45, .34)]:
        p.ell('flame_crest', (x, 1.36 + hh * .75, .0), (.15, hh, .10), 'F2A72E', g.quat((0, 0, 1), tilt))
        p.ell('flame_core', (x * .9, 1.34 + hh * .6, .05), (.07, hh * .62, .06), 'F7D547', g.quat((0, 0, 1), tilt))
    for x in np.linspace(-.36, .36, 7):
        p.path('yellow_ruff', [(float(x), .56, .50), (float(x) * 1.1, .44 - abs(float(x)) * .07, .53)], [.065, .002], 'F3C72B')

    # 꿀벌 — 여왕벌 (자두색 줄 3개·왕관·털 목도리·보석 목걸이)
    p = pets['bee']; recolor(p, {'F7B932': 'EDBB37', '3C3446': '513047', 'DCD6F4': 'DED1EE', 'CFC8EE': 'D3C4EA'})
    p.band('plum_stripe', (0, .80, -.30), (1.135, 1.135, .10), '513047')
    p.band('plum_stripe', (0, .80, -.46), (1.135, 1.135, .07), '513047')
    L.crown(p, 1.39)
    band(p, 'ermine_wrap', .36, .12, IVORY, 1.18, 1.06)
    for i, (x, yy, z) in enumerate(L.outline(1.17, 1.05, .36, .29, steps=4)):
        p.ell('ermine_fur', (x, yy, z), (.095, .07, .07), IVORY)
        if i % 3 == 0: p.ell('ermine_spot', (x, yy, z + .064 if z > 0 else z - .064), (.018, .03, .009), '322936')
    L.ellipse(p, 'necklace', (0, .45, .55), (.24, .07), GOLD, .012, start=math.pi, end=TAU)
    L.jewel(p, (0, .36, .575), 'B62540', .043)

    # 호랑이 — 백호
    p = pets['tiger']; recolor(p, {'F28A2E': 'F5F2EB', 'F5B388': 'E7BFC2', '3E3445': '34333D', 'EDE4F2': 'F2EDE5'})
    named(p, 'nose', 'C7858D'); L.eye_iris(p)

    # 기린 — 탐험가 (사파리 모자·크로스 가방). 뿔은 모자 위로 나오게 올림
    p = pets['giraffe']
    shift(p, 'ossicone', dy=.14)
    p.ell('hat_brim', (0, 1.37, -.02), (.62, .04, .55), 'E1C69C')
    p.ell('hat_dome', (0, 1.43, -.03), (.40, .17, .34), 'E8D2B0')
    L.ellipse(p, 'hat_band', (0, 1.44, -.03), (.40, .335), '8E6F52', .024, plane='xz')
    p.box('satchel', (.63, .50, -.12), (.18, .28, .30), '8B8E63', .045)
    p.box('satchel_flap', (.73, .56, -.12), (.025, .16, .29), '95956C', .02)
    p.ell('satchel_clasp', (.75, .50, -.12), (.015, .028, .027), GOLD)
    L.ribbon(p, 'crossbody_front', [(-.57, 1.0, .30), (-.42, .55, .52), (.20, .34, .525), (.55, .36, .40)], .06, '8D6951')
    p.path('strap_side', [(.57, .38, .38), (.64, .52, -.12)], [.032] * 2, '8D6951')
    p.path('strap_back', [(-.57, 1.0, .30), (-.58, 1.05, -.2), (.56, .80, -.50)], [.03] * 3, '8D6951')

    # 앵무새 — 파랑·초록 열대 앵무새
    p = pets['parrot']; recolor(p, {'F05A38': '2A6CC4', 'F28C2E': 'DBB63A', '6B63E0': '2BACA0'}); named(p, 'wing', '3AA86C')
    p.ell('yellow_chest', (0, .50, .50), (.30, .13, .03), 'E7C952')
    for x in (-.05, .05): p.path('forehead_feather', [(x, 1.10, .49), (x + .04, 1.26, .47)], [.035, .005], '9DCB48')

    # 멧돼지 — 파이어 보어 (등줄기를 따라 뒤로 날리는 불꽃 갈기)
    p = pets['boar']; recolor(p, {'C9714B': 'B74332', 'D27E58': 'DC6938', '5A3328': '602B2D', 'F2DDB4': 'EFD18B'}); drop(p, 'bristle_ridge', 'back_step')
    def fire_spine(steps=24):
        # 정수리 앞쪽 → 등 위 → 뒤 모서리를 돌아 → 엉덩이 쪽으로 (몸통 표면 위의 점, 바깥 방향)
        out = []
        for k in range(steps + 1):
            u = k / steps * 1.32
            if u <= .42: out.append(((0, 1.36, .20 - u), (0, 1, 0)))
            elif u <= .86:
                t = (u - .42) / .44 * math.pi / 2; out.append(((0, 1.08 + .28 * math.cos(t), -.22 - .28 * math.sin(t)), (0, math.cos(t), -math.sin(t))))
            else: out.append(((0, 1.08 - (u - .86), -.50), (0, 0, -1)))
        return out
    sp = fire_spine()
    # 갈기 뿌리: 등줄기를 따라 붙은 둥근 띠 + 물결 혹 (앞 빨강 → 뒤 주황)
    # 뒤로 갈수록(엉덩이 쪽) 가늘어지며 몸에 스며들듯 끝남
    rr = [.06] + [.10 * min(1, (len(sp) - 1 - i) / 7) + .02 for i in range(1, len(sp))]
    p.path('fire_ridge', [tuple(q[i] + n[i] * .01 for i in range(3)) for q, n in sp], rr, 'C7362A')
    lobes = sp[1:-1:4]
    for i, (q, n) in enumerate(lobes):
        col = ('C7362A', 'DB4A2A', 'E86A2C')[min(2, i * 3 // len(lobes))]
        k = .85 if i == 0 else min(1, (len(lobes) - i) / 3); a_, b_ = .09 * k, .12 * k   # 뒤쪽 혹은 점점 작게
        p.ell('fire_ridge', tuple(q[j] + n[j] * .07 for j in range(3)), (.12 * k, a_ * abs(n[1]) + b_ * abs(n[2]), b_ * abs(n[1]) + a_ * abs(n[2])), col)
    # 불꽃: 이전 디자인 그대로(등 위에서 뒤로 휘는 물방울 불꽃, 뿌리 빨강 → 주황 → 끝 노랑)
    #       단, 높이를 낮추고 서로 비슷하게, 끝은 덜 뾰족하게(둥근 끝)
    back = np.array([0, 0, -1.])
    for i, ((q, n), hh) in enumerate(zip(lobes, (.33, .26, .19, .14, .10, .07))):   # 갈기 첫머리(정수리) 불이 가장 세고, 뒤로 갈수록 잦아듦
        n = np.array(n)
        lean = back * abs(n[1]) + np.array([0, 1.5, 0]) * abs(n[2])          # 뒷면 불꽃은 몸에 붙어 위로 타오름
        out_k = 1 - .7 * abs(n[2])
        for dx, k, w in [(0, 1.0, (.13, .115, .10, .085, .075, .065)[i])] + ([(sx * .085, .75, .09) for sx in (-1, 1)] if i < 2 else [(sx * .07, .6, .07) for sx in (-1, 1)] if i < 3 else []):
            h = hh * k
            b0 = np.array(q) + n * .05 + np.array([dx, 0, 0])
            ts = (0, .15, .32, .48, .62, .76, .88, 1.0)
            pts = [tuple(map(float, b0 + n * (h * t * out_k) + lean * (h * (1.1 if i < 2 else .9) * t * t) + np.array([dx * .6 * t, 0, 0]))) for t in ts]
            rad = [w * f for f in (.9, 1.12, 1.15, 1.05, .9, .72, .52, .34)]   # 통통한 물방울, 끝은 둥글게
            p.path('fire_bristle', pts[:4], rad[:4], 'E4562A')
            p.path('fire_mid', pts[3:6], rad[3:6], 'F08A2C')
            p.path('fire_core', pts[5:], rad[5:], 'F7C845')
            p.ell('fire_core', pts[-1], (rad[-1],) * 3, 'F7C845')

    # 돼지 — 저팔계 (올리브 두건·선글라스·조끼)
    p = pets['pig']; recolor(p, {'EE80B5': 'E49DB2', 'F294C2': 'E99BAF'}); shift(p, 'ear_', dy=.07, dz=.04)
    p.band('head_wrap', (0, 1.25, -.16), (1.16, .28, .66), '56603B')
    p.ell('head_wrap_knot', (.56, 1.22, -.40), (.08, .07, .08), '56603B')
    for s in (-1, 1): p.ell('head_wrap_tail', (.60 + s * .025, 1.15, -.46 - s * .06), (.05, .13, .035), '56603B', g.quat((0, 0, 1), s * .5))
    for s in (-1, 1):
        p.box('sunglasses_rim', (s * .22, .92, .575), (.38, .25, .06), '22212A', .045)
        p.box('sunglasses_lens', (s * .22, .92, .607), (.31, .18, .015), '34333D', .03)
        p.path('glasses_temple', [(s * .41, .94, .56), (s * .57, .94, .30), (s * .57, .94, -.1)], [.022] * 3, '22212A')
    p.box('glasses_bridge', (0, .94, .59), (.10, .035, .035), '22212A', .01)
    band(p, 'vest_wrap', .35, .22, '62653B', 1.16, 1.04)
    p.box('pink_open_front', (0, .35, .52), (.36, .22, .025), 'E49DB2', .04)
    band(p, 'waist_sash', .26, .05, '69503F', 1.17, 1.05)

    # 소 — 수정 황소 (보라 몸·휜 뿔·수정 갈기·코뚜레·수염·발목 장식)
    p = pets['cow']; drop(p, 'spot', 'horn'); recolor(p, {'E4DCF6': '7343A2', 'F29AA8': 'AC79C0', '7A3A4A': '59345F'})
    for s in (-1, 1): p.path('sweeping_horn', [(s * .30, 1.30, 0), (s * .53, 1.40, .02), (s * .75, 1.53, .01), (s * .77, 1.72, -.015)], [.12, .12, .07, .003], IVORY)
    for j, z in enumerate([.30, .12, -.06, -.24, -.40]):
        L.gemcone(p, 'cyan_crystal', (0, 1.30, z), (.03, 1.80 - j * .05, z - .08), .14, '3DC4E4' if j % 2 else '369FD7')
        for s in (-1, 1): L.gemcone(p, 'cyan_crystal_side', (s * .10, 1.31, z - .03), (s * .20, 1.58 - j * .04, z - .08), .08, '7FDDF0')
    for s in (-1, 1):
        leg = 'foot_' + ('L' if s < 0 else 'R') + '_front'   # 다리 이름을 따라 붙여서 걸을 때 같이 움직임
        p.box(leg + '__cuff', (s * .31, .14, .27), (.31, .11, .31), '42414D', .03)
        for yy in (.085, .195): L.ellipse(p, leg + '__cuff_gold', (s * .31, yy, .27), (.165, .165), GOLD, .012, plane='xz')
        p.ell(leg + '__rivet', (s * .31, .14, .43), (.025, .025, .012), GOLD)
    pts = [(.09 * math.cos(t), .61 + .10 * math.sin(t), .625) for t in np.linspace(math.pi, TAU, 36)]
    p.path('nostril_attached_gold_ring', pts, [.018] * len(pts), GOLD)
    for x in np.linspace(-.20, .20, 7):
        p.path('chin_beard', [(float(x), .46, .53), (float(x) * .8, .31 - .03 * (1 - abs(float(x)) / .22), .55)], [.06, .003], '392C55')

    # 토끼 — 눈토끼 (하얀 몸·파란 눈·귀 눈꽃)
    p = pets['rabbit']; recolor(p, {'D9774B': 'F1F2F3', 'F2A982': 'EBC5CD', 'F6DCCF': 'F6F2EC', 'F6F2F4': 'F4F3F0'})
    L.eye_iris(p); L.snowflake(p, (.36, 1.40, .14))

    # 북극곰 — 반달가슴곰
    p = pets['polarbear']; recolor(p, {'D9D0F4': '303039', 'C4B9EC': '71686B', 'EEE9FB': 'B8A99D'})
    pts = [(float(t) * .38, .30 + .15 * t * t, .51) for t in np.linspace(-1, 1, 40)]
    p.path('ivory_crescent', pts, [.012 + .045 * (1 - float(t) ** 2) for t in np.linspace(-1, 1, 40)], 'F2EADB')

    # 사슴 — 루돌프 (빨간 코·초록 목걸이·방울)
    p = pets['deer']; recolor(p, {'D9784E': 'A76C47', '8A4A30': '694735'}); named(p, 'nose', 'D62C32')
    band(p, 'green_collar', .40, .075, '315949', 1.16, 1.04); L.bell(p, (0, .30, .56), .08)

    # 코알라 — 잠꾸러기 (졸린 눈꺼풀·수면 모자·잠옷)
    p = pets['koala']; recolor(p, {'7F7BA0': 'A6A2AB', 'A9A2CC': 'E3DAD6', 'B8B0DA': 'E7DBD3'})
    for s in (-1, 1): p.ell('sleepy_eyelid', (s * .26, .975, .555), (.165, .10, .07), 'A6A2AB')
    p.path('nightcap', [(0, 1.28, -.02), (.02, 1.46, -.02), (.12, 1.60, -.03), (.30, 1.65, -.05), (.47, 1.53, -.05)], [.40, .33, .23, .13, .03], '33415C')
    band(p, 'hat_brim', 1.32, .07, IVORY, .94, .82, r=.3)
    p.ell('hat_pompom', (.48, 1.50, -.05), (.09, .09, .09), IVORY)
    for x, y in [(-.16, 1.52), (.07, 1.56), (.2, 1.62)]: L.poly(p, 'hat_star', L.star_points(x, y, .30, .027, 5), GOLD)
    band(p, 'pajamas', .34, .20, '33415C'); L.triangle_collar(p, .44, .52)
    for yy in (.37, .29): p.ell('pajama_button', (0, yy, .525), (.018, .018, .012), IVORY)
    for yy in (.245, .44): band(p, 'pajama_piping', yy, .015, IVORY, 1.155, 1.035)

    # 비버 — 분홍 비버
    p = pets['beaver']; recolor(p, {'C97A4E': 'DF99B2', 'F2B48C': 'F1C7D0', '7A4630': 'B06C87'}); named(p, 'nose', '65304E')
    p.ell('ivory_belly', (0, .35, .505), (.27, .11, .02), 'F3E7DE')
    for x, hh in [(-.02, .18), (.04, .12)]: p.path('hair_wisp', [(x, 1.34, 0), (x + .035, 1.34 + hh, 0), (x + .12, 1.35 + hh, 0)], [.02, .015, .001], 'AD5B4D')

    # 물고기 — 블루탱: 도감 그림대로 다시 만듦
    #   파란 몸 + 정수리에서 등 뒤로 흘러 옆구리로 내려오는 남색 무늬(가운데 파란 창),
    #   검은 테두리 큰 파란 등지느러미, 검은 테두리 노란 꼬리지느러미, 노란 옆지느러미
    p = pets['fish']
    drop(p, 'white_band', 'black_band', 'dorsal', 'tail', 'body')
    BLUE, INK, YEL = '1F5FD8', '1E2233', 'F2C81E'
    p.parts.insert(0, dict(name='body', geo=g.boxmesh((1.04, .96, .92), .28, 56), pos=(0, .70, 0), color='FFFFFE', scale=(1, 1, 1), rot=None))
    named(p, 'side_fin', YEL)
    def smooth(pts, n=10):
        # 닫힌 곡선(캣멀-롬)으로 부드럽게 — 뾰족한 꼭짓점 없이 통통한 지느러미
        out = []; m = len(pts)
        for i in range(m):
            p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
            for k in range(n):
                t = k / n; t2, t3 = t * t, t * t * t
                out.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
        return out
    def fin(name, pts, color, depth, zoff=0):
        # 몸 옆에서 본 (z, y) 윤곽 → 세로로 선 지느러미 (y축 90° 회전: 판의 x = -z)
        q = [(-z, y, 0) for z, y in smooth(pts)]
        area = sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))
        if area < 0: q = q[::-1]
        p.mesh(name, g.prism(q, .004, depth, 1), (0, 0, zoff), color, rot=g.quat((0, 1, 0), math.pi / 2))
    def grow(pts, k):
        cz = sum(z for z, _ in pts) / len(pts); cy = sum(y for _, y in pts) / len(pts)
        return [(cz + (z - cz) * k, cy + (y - cy) * k) for z, y in pts]
    dorsal = [(.14, 1.10), (.06, 1.30), (-.08, 1.47), (-.24, 1.52), (-.32, 1.40), (-.34, 1.10)]
    fin('dorsal_edge', grow(dorsal, 1.10), INK, .07); fin('dorsal', dorsal, BLUE, .11)
    tail = [(-.42, .80), (-.60, 1.00), (-.76, 1.08), (-.82, .96), (-.70, .71), (-.82, .46), (-.76, .34), (-.60, .42), (-.42, .62)]
    fin('tail_edge', grow(tail, 1.09), INK, .07); fin('tail', tail, YEL, .11)
    def fish_paint(q):
        x, y, z = q
        # 남색 무늬: 정수리 앞쪽(눈 뒤)에서 시작해 대각선으로 꼬리 아래까지 내려오는 넓은 띠, 위쪽(등)은 모두 남색
        if z > .22: return BLUE
        low = .50 + (z + .46) * (.60 / .68)          # 띠 아래 경계 (앞 위 → 뒤 아래)
        if y < low: return BLUE
        if z < -.05 and y > low + .45: return BLUE   # 등 뒤쪽 윗부분(꼬리 위)은 그림처럼 파란색
        if abs(x) > .30 and ((z + .21) / .13) ** 2 + ((y - .97) / .10) ** 2 < 1: return BLUE   # 옆구리 파란 창
        return INK
    p.paint = {'body': fish_paint}

    # 애벌레 — 노란 애벌레 (노란 몸·뒤쪽 주황·더듬이 하나·볼터치)
    p = pets['caterpillar']; drop(p, 'antenna', 'yellow_back'); recolor(p, {'2FA265': 'EEC62E'})
    p.band('orange_back', (0, .80, -.37), (1.135, 1.135, .27), 'E8902B')
    p.path('single_antenna', [(0, 1.34, .2), (.015, 1.61, .2), (.15, 1.72, .18)], [.038, .024, .016], 'EBC42C')
    p.ell('antenna_bead', (.15, 1.72, .18), (.055, .055, .055), 'DB8F2D')
    for s in (-1, 1): p.ell('cheek_blush', (s * .36, .74, .50), (.055, .035, .012), 'E3A13B')
    return pets

def palette_recolor_only(species):
    """강아지·고양이 스킨: 기본 몸통 모양은 그대로 두고 색을 바꾼다 (정사각형 털옷 상자 없음). 시바는 쫑긋 귀·말린 꼬리만 덧붙임.
    색 규칙은 스킨 작업자 코드(palette_skin)와 같음 — 시바: 검은 털·크림 턱·황갈색 다리 / 랙돌: 크림 몸·갈색 머리 위·귀·꼬리, 파란 눈"""
    import io, copy, colorsys
    from PIL import Image
    d, b = L.read_glb(L.REPO / 'public' / 'assets' / 'pet' / f'pet-{species}.glb')
    oldanim = copy.deepcopy(d.get('animations', []))
    image = d['images'][0]; v = d['bufferViews'][image['bufferView']]
    im = np.array(Image.open(io.BytesIO(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')) / 255
    rgb = L.rgb; done = set()
    for node in d['nodes']:
        if 'mesh' not in node or node['mesh'] in done: continue
        done.add(node['mesh']); name = node.get('name', '')
        for prim in d['meshes'][node['mesh']]['primitives']:
            attrs = prim['attributes']; pos = L.acc(d, b, attrs['POSITION']); uv = L.acc(d, b, attrs['TEXCOORD_0'])
            raw = im[np.clip((uv[:, 1] * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((uv[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]
            colors = []
            for (x, y, z), c in zip(pos, raw):
                h, sat, val = colorsys.rgb_to_hsv(*c); out = c
                if species == 'dog':
                    # 디자인 그림 배색: 몸 검정 · 튀어나온 주둥이 크림 · 다리 위 황갈색/발 크림 (코·혀·눈은 그대로)
                    if sat > .25 and h < .13:
                        out = rgb('2A2930')
                        if name.startswith('leg'): out = rgb('D9A066') if y > -.17 else rgb('F1E6D2')
                        if name == 'body' and z > .65 and y < .62: out = rgb('F1E6D2')
                    elif sat > .2 and .8 < h: out = rgb('E58AA0')
                elif species == 'cat':
                    if .48 < h < .80 and .07 < sat < .22 and .42 < val < .88:
                        out = rgb('B5A69B') if (name == 'tail' or y > .90 or (abs(x) > .32 and z > .40 and y > .50)) else rgb('ECE5D8')
                    if sat > .45 and .07 < h < .20: out = rgb('83AFCE')
                colors.append(L.linear(np.clip(out, 0, 1)))
            attrs['COLOR_0'] = L.put(d, b, np.array(colors, dtype=np.float32), 'VEC3')
            if species == 'dog' and name == 'body':
                # 늘어진 귀만 떼어냄 (몸통·얼굴 모양은 그대로) → 아래에서 쫑긋한 시바 귀를 붙임
                # 귀 조각 = 세 꼭짓점이 모두 한쪽(|x|≥.12)에 있고 머리 윗부분(y>1.0, z .2~.75)에 있는 삼각형만. 얼굴·머리 면은 남김
                idx = L.acc(d, b, prim['indices']).ravel().reshape(-1, 3); V = pos[idx]
                one_side = (np.sign(V[:, :, 0]).min(1) == np.sign(V[:, :, 0]).max(1)) & (np.abs(V[:, :, 0]).min(1) >= .12)
                ear = one_side & (V[:, :, 1].min(1) > 1.0) & (V[:, :, 2].min(1) > .2) & (V[:, :, 2].max(1) < .75)
                keep = ~ear
                if not keep.all(): prim['indices'] = L.put(d, b, idx[keep].ravel().astype(np.uint32), 'SCALAR', 34963)
                body_tris = V[keep]
    for mat in d['materials']:
        pbr = mat.setdefault('pbrMetallicRoughness', {}); pbr.pop('baseColorTexture', None)
        pbr['baseColorFactor'] = [1, 1, 1, 1]; pbr['roughnessFactor'] = .82; pbr['metallicFactor'] = 0
    if species == 'dog':
        # 시바: 쫑긋한 세모 귀(검정 + 황갈색 안쪽), 위로 말린 꼬리(끝은 크림), 황갈색 눈썹. 몸통 노드에 붙여서 같이 움직임
        extra = g.Pet('dog', 'shiba parts', '2A2930')
        # 좌표는 몸통 노드 기준 + .18 (마이룸 기준 높이)
        TAN, CREAM, BLACK = 'D9A066', 'F1E6D2', '2A2930'
        H = .18
        # 무늬는 몸통 표면에 그대로 붙인 얇은 막(데칼) — 몸통 곡면을 따라가서 뜨지 않음
        T = body_tris   # 귀 떼어낸 뒤의 몸통 삼각형 (몸통 노드 기준)
        def wrap_band(name, y0, y1, color, th=1.15):
            ths = np.linspace(-th, th, 121); ys = np.linspace(y0, y1, max(4, int((y1 - y0) / .01) + 1))
            grid = [[(surface_hit(T, (0, y, 0), (math.sin(a), 0, math.cos(a)))[0], np.array([math.sin(a), 0, math.cos(a)])) for a in ths] for y in ys]
            extra.mesh(name, decal_geo(grid, H), (0, 0, 0), color)
        wrap_band('shiba_chest', .12, .44, CREAM)      # 크림색 가슴
        wrap_band('shiba_cheek_band', .44, .56, TAN)   # 황갈색 볼 띠
        nrm = np.array([0, .62, .78]); nrm /= np.linalg.norm(nrm)
        ax = np.array([1., 0, 0]); ay = np.cross(nrm, ax)
        for sx in (-1, 1):
            # 눈 위 황갈색 점 눈썹 — 이마 경사면에 붙임
            c = np.array([sx * .26, .995, .565]); grid = []
            for v in np.linspace(-1, 1, 7):
                row = []
                for u in np.linspace(-1, 1, 9):
                    k = math.sqrt(max(0, 1 - v * v))
                    q = c + ax * (.075 * u * k) + ay * (.05 * v)
                    row.append((surface_hit(T, q + nrm, -nrm)[0], nrm))
                grid.append(row)
            extra.mesh('tan_eyebrow', decal_geo(grid, H, lift=.005), (0, 0, 0), TAN)
            # 쫑긋 귀: 밑변을 머리 표면보다 살짝 안쪽에 묻어서 붙어 보이게
            xi, xo, zc, dep = .08, .54, .36, .14
            def base_y(x):   # 귀 두께 범위(z) 안에서 가장 낮은 표면 높이 - 조금
                return min(surface_hit(T, (x, 2, z), (0, -1, 0))[0][1] for z in (zc - dep / 2, zc, zc + dep / 2)) - .035
            yi, yo = base_y(sx * xi), base_y(sx * xo)
            ear = [(sx * xi, yi + H, 0), (sx * xo, yo + H, 0), (sx * .39, 1.63 + H, 0)]
            ins = [(sx * .17, yi + H + .10, 0), (sx * .46, yo + H + .12, 0), (sx * .385, 1.52 + H, 0)]
            if sx < 0: ear, ins = ear[::-1], ins[::-1]   # 반시계 방향으로
            extra.mesh('shiba_ear', g.prism(ear, .035, dep), (0, 0, zc), BLACK)
            extra.mesh('shiba_ear_inner', g.prism(ins, .03, .008), (0, 0, zc + dep / 2 + .003), TAN)
        # 꼬리: 엉덩이 위 동그랗게 말린 고리 — 바깥 크림, 가운데 검정 (옆에서 보면 동그라미)
        cy, cz, r = 1.58, -.50, .19
        ring = [(0, cy + r * math.sin(t), cz + r * math.cos(t)) for t in np.linspace(-math.pi / 2, 1.5 * math.pi, 28)]
        extra.path('curled_shiba_tail', [(0, 1.30, -.60), (0, cy - r, cz)] + ring, [.14, .14] + [.13] * len(ring), CREAM)
        extra.ell('shiba_tail_core', (0, cy - .02, cz + .02), (.15, .12, .12), BLACK)
        L.merge_accessories(d, b, extra)
    assert d.get('animations', []) == oldanim
    d.setdefault('extras', {}).update(skinApplied=True, skinSpecies=species, sourceAnimationsPreserved=True, skinBuild='DOROOM skin v2 (recolor only)')
    L.save_glb(OUT / f'pet-{species}.glb', d, b)

if __name__ == '__main__':
    L.DEST = OUT; g.OUT = OUT
    for p in skins().values():
        if p.id == 'penguin': continue   # 펭귄 스킨(비행사 펭귄)은 build_penguin_aviator.py 가 따로 만든다 — 덮어쓰지 않음
        p.export(); L.metadata(OUT / f'pet-{p.id}.glb')
        if getattr(p, 'paint', None):   # 몸통에 무늬 칠하기 (정점 색)
            path = OUT / f'pet-{p.id}.glb'; d, b = L.read_glb(path); L.paint_appended(d, b, p.paint); L.save_glb(path, d, b)
    # 강아지·고양이: 기본 모양 그대로 색만 (정사각형 털옷 상자를 씌우지 않음)
    for sp in ('dog', 'cat'): palette_recolor_only(sp)
    # 판다·구미호: 스킨 작업자 코드 그대로 (애니메이션 보존)
    for sp in ('panda', 'gumiho'): L.palette_skin(sp)
    print('done', len(list(OUT.glob('*.glb'))))
