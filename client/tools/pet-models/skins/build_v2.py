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

def panda_skin():
    """판다 스킨: 작업자 원본 GLB(애니메이션 포함) 위에 색을 바꾸고 장식을 붙인다. 옷은 몸통 표면에 딱 붙인 얇은 막."""
    import io, colorsys
    from PIL import Image
    d, b = L.read_glb(L.REPO / 'public' / 'assets' / 'pet' / 'pet-panda.glb'); oldanim = __import__('copy').deepcopy(d.get('animations', []))
    image = d['images'][0]; v = d['bufferViews'][image['bufferView']]
    im = np.array(Image.open(io.BytesIO(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')) / 255
    done_ = set(); BT = None
    for node in d['nodes'][:]:
        if 'mesh' not in node or node['mesh'] in done_: continue
        done_.add(node['mesh'])
        for prim in d['meshes'][node['mesh']]['primitives']:
            at = prim['attributes']; pos = L.acc(d, b, at['POSITION']); uv = L.acc(d, b, at['TEXCOORD_0'])
            raw = im[np.clip((uv[:, 1] * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((uv[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]
            cols = []
            for c, q in zip(raw, pos):
                h, s_, val = colorsys.rgb_to_hsv(*c); out = c
                if node['name'] == 'body' and val < .3 and q[1] + .14 < .50: out = L.rgb('E9DCC0')   # 몸통 아래 검은 부분 → 도복 색
                if val > .7 and s_ < .25: out = L.rgb('F4EFE6')
                if .5 < h < .75 and s_ > .3: out = L.rgb('F4EFE6')
                cols.append(L.linear(np.clip(out, 0, 1)))
            at['COLOR_0'] = L.put(d, b, np.array(cols, dtype=np.float32), 'VEC3')
            idx = L.acc(d, b, prim['indices']).ravel().reshape(-1, 3)
            if node['name'] == 'body':
                # 원래 이마 장식(회색 띠)·파란 허리띠는 없앰
                samp = raw[idx].mean(1); hs = np.array([colorsys.rgb_to_hsv(*c) for c in samp])
                keep = ~((hs[:, 0] > .5) & (hs[:, 0] < .76) & (hs[:, 1] > .3))
                prim['indices'] = L.put(d, b, idx[keep].ravel().astype(np.uint32), 'SCALAR', 34963)
                BT = np.array([[pos[k] + (0, .14, 0) for k in tri] for tri in idx])
    for mat in d['materials']:
        pbr = mat.setdefault('pbrMetallicRoughness', {}); pbr.pop('baseColorTexture', None); pbr['baseColorFactor'] = [1, 1, 1, 1]; pbr['roughnessFactor'] = .82; pbr['metallicFactor'] = 0
    # 귀를 조금 올려서 삿갓 챙 위 양옆으로 보이게
    for node in d['nodes']:
        if node.get('name') in ('ear-left', 'ear-right'):
            t = node['translation']; node['translation'] = [t[0] * 1.04, t[1] + .10, t[2]]
    x = g.Pet('panda', 'skin accessories', '282932')
    CREAM, TAN, RED, STRAW, STRAW_D = 'E9DCC0', 'C9AE7E', 'C8323C', 'DDBB7C', 'B48F55'
    def ring(name, ybot, ytop_fn, color, lift, n_a=161, n_v=7):
        rows = []
        for v_ in np.linspace(0, 1, n_v):
            row = []
            for a in np.linspace(0, 2 * math.pi, n_a):
                dv = np.array([math.sin(a), 0, math.cos(a)]); yt = ytop_fn(a)
                y = ybot + (yt - ybot) * v_
                row.append((surface_hit(BT, (0, y, 0), dv)[0], dv))
            rows.append(row)
        x.mesh(name, decal_geo(rows, 0, lift=lift), (0, 0, 0), color)
    # 도복 윗선: 옆·뒤는 수평(.62), 앞은 가운데로 내려가는 V (가운데 .45)
    def robe_top(a):
        s_, c_ = math.sin(a), math.cos(a)
        if c_ <= 0: return .62
        u = min(1, abs(s_ / c_) / .62)      # 앞면에서 가운데로부터의 거리 (0=가운데, 1=앞면 모서리쯤)
        return .45 + (.62 - .45) * u
    ring('robe', .17, robe_top, CREAM, .006)
    ring('red_sash', .30, lambda a: .40, RED, .012)
    # 앞섶 가장자리: V 선을 따라 조금 진한 띠 (겹친 옷깃)
    for s_ in (-1, 1):
        rows = []
        for w in (0, 1):
            row = []
            for t in np.linspace(0, 1, 13):
                xx = s_ * (.40 * t); y = .45 + (.62 - .45) * t + (.045 if w else 0) - .01
                hit, _ = surface_hit(BT, (xx, y, 0), (0, 0, 1)); row.append((hit, np.array([0, 0, 1.])))
            rows.append(row)
        x.mesh('robe_lapel', decal_geo(rows, 0, lift=.010), (0, 0, 0), TAN)
    # 리본 매듭: 허리띠 앞 오른쪽
    kx = .30; kz = surface_hit(BT, (kx, .35, 0), (0, 0, 1))[0][2]
    x.ell('sash_knot', (kx, .35, kz + .02), (.055, .055, .035), RED)
    for s_ in (-1, 1):
        x.ell('sash_loop', (kx + s_ * .085, .37, kz + .015), (.075, .045, .03), RED, g.quat((0, 0, 1), s_ * .35))
        L.poly(x, 'sash_tail', [(kx + s_ * .02, .33, kz + .03), (kx + s_ * .10, .17, kz + .02), (kx + s_ * .03, .19, kz + .035)], RED)
    # 작은 삿갓: 머리 위에 얹고, 귀가 챙 옆으로 나오게
    L.cone(x, 'woven_conical_hat', 1.43, .94, .39, STRAW, zc=-.03)   # 크기는 원래 삿갓 그대로 (반지름 .94·높이 .39)
    for t in np.linspace(0, 2 * math.pi, 13)[:-1]:
        x.path('hat_rib', [(.02 * math.cos(t), 1.815, -.03 + .02 * math.sin(t)), (.94 * math.cos(t), 1.434, -.03 + .94 * math.sin(t))], [.009, .012], STRAW_D)
    L.ellipse(x, 'hat_rim', (0, 1.432, -.03), (.94, .94), STRAW_D, .014, plane='xz')
    # 작은 웃는 입 (코 아래)
    x.path('smile', [(-.055, .715, .645), (-.025, .695, .648), (0, .705, .648), (.025, .695, .648), (.055, .715, .645)], [.010] * 5, '282932')
    L.merge_accessories(d, b, x)
    assert d.get('animations', []) == oldanim
    d.setdefault('extras', {}).update(skinApplied=True, skinSpecies='panda', sourceAnimationsPreserved=True, skinBuild='DOROOM skin geometry v2')
    L.save_glb(L.DEST / 'pet-panda.glb', d, b)

def gumiho_skin():
    """흑구미호 스킨: 작업자 원본 GLB(꼬리 9개 애니메이션 포함) 색을 바꾸고, 얼굴은 그림처럼 다시 그린다.
    얼굴: 눈 둘레는 짙은 띠, 그 위로 눈썹처럼 비스듬히 올라가는 밝은 무늬, 눈 아래 주둥이·볼은 밝은 회색,
    가늘고 날카로운 보라 눈(세로 동공). 새 무늬는 얼굴 표면에 딱 붙인 얇은 막."""
    import io, colorsys
    from PIL import Image
    d, b = L.read_glb(L.REPO / 'public' / 'assets' / 'pet' / 'pet-gumiho.glb'); oldanim = __import__('copy').deepcopy(d.get('animations', []))
    image = d['images'][0]; v = d['bufferViews'][image['bufferView']]
    im = np.array(Image.open(io.BytesIO(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')) / 255
    PALE, CHAR, DARK = L.rgb('CFCAD6'), L.rgb('302D39'), L.rgb('211F29')
    done_ = set(); BT = None
    for node in d['nodes'][:]:
        if 'mesh' not in node or node['mesh'] in done_: continue
        done_.add(node['mesh']); name = node.get('name', '')
        for prim in d['meshes'][node['mesh']]['primitives']:
            at = prim['attributes']; pos = L.acc(d, b, at['POSITION']); uv = L.acc(d, b, at['TEXCOORD_0'])
            raw = im[np.clip((uv[:, 1] * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((uv[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]
            cols = []
            for (x_, y_, z_), c in zip(pos, raw):
                h, s_, val = colorsys.rgb_to_hsv(*c); out = c; wy = y_ + .14
                if name.startswith('tail'):
                    t = np.clip((y_ - .28) / .70, 0, 1) * .70; out = L.rgb('302D3A') * (1 - t) + L.rgb('87738E') * t
                elif name == 'body' and z_ > .45 and .76 < wy < 1.02 and abs(x_) < .48 and not (val < .25 and abs(x_) < .1 and wy < .8):
                    out = CHAR                                    # 원래 눈·눈썹 자리 → 짙은 띠 (새 눈은 위에 막으로)
                elif name == 'body' and z_ > .535 and .55 < wy < .80 and abs(x_) < .3:
                    out = DARK if val < .25 else PALE                                # 주둥이 (코는 그대로 검게)
                elif val > .3 and s_ < .25:
                    if name == 'body' and z_ > .45 and wy < .80: out = PALE          # 주둥이·볼
                    elif name == 'body' and abs(x_) > .45 and wy < 1.0: out = PALE  # 양옆 볼털
                    else: out = CHAR
                elif .03 < h < .2 and s_ > .4:
                    out = CHAR if (name == 'body' and z_ > .45 and 1.0 < wy < 1.135 and abs(x_) > .18) else L.rgb('9A98A6')   # 금장식 → 은색 (머리띠 아래 가는 금줄 조각은 지움)
                elif s_ > .25 and (h > .83 or h < .03):
                    if name != 'body': out = L.rgb('57415D')                                  # 귀 안쪽
                    elif z_ > .45 and 1.0 < wy < 1.19 and abs(x_) < .16: out = CHAR          # 이마 붉은 무늬 → 지움(바탕색)
                    elif wy < .40 and abs(x_) < .1: out = L.rgb('3E3A47')                       # 가슴 장식 술 → 짙은 회색 (그림처럼)
                    elif wy < .55 and abs(x_) < .1: out = L.rgb('6A1D33')                       # 가슴 보석 → 검붉은 색
                    else: out = L.rgb('7A2A3E')                                              # 보석·목 장식
                elif val < .3: out = DARK
                cols.append(L.linear(np.clip(out, 0, 1)))
            at['COLOR_0'] = L.put(d, b, np.array(cols, dtype=np.float32), 'VEC3')
            if name == 'body':
                idx = L.acc(d, b, prim['indices']).ravel().reshape(-1, 3)
                # 원래 눈·눈썹·이마 무늬(얼굴 면 위로 살짝 튀어나온 조각들)는 지움 → 새 얼굴 무늬가 얼굴 면에 깔끔하게 붙음
                P3 = pos[idx] + (0, .14, 0); c3 = P3.mean(1)
                nrm = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
                drop_ = (c3[:, 2] > .522) & (c3[:, 2] < .56) & (c3[:, 1] > .78) & (c3[:, 1] < 1.10) & (np.abs(c3[:, 0]) < .5)
                idx = idx[~drop_]; prim['indices'] = L.put(d, b, idx.ravel().astype(np.uint32), 'SCALAR', 34963)
                BT = np.array([[pos[k] + (0, .14, 0) for k in tri] for tri in idx])
    for mat in d['materials']:
        pbr = mat.setdefault('pbrMetallicRoughness', {}); pbr.pop('baseColorTexture', None); pbr['baseColorFactor'] = [1, 1, 1, 1]; pbr['roughnessFactor'] = .82; pbr['metallicFactor'] = 0
    x = g.Pet('gumiho', 'skin accessories', '282932')
    def face_decal(name, outline, color, lift, n=24):
        """얼굴 앞에서 뒤로 쏜 광선이 닿는 곳에 붙인 납작한 다각형 (outline: 시계 반대 방향 (x, y) 점들, 부채꼴로 채움)"""
        cx = sum(p_[0] for p_ in outline) / len(outline); cy = sum(p_[1] for p_ in outline) / len(outline)
        rows = []
        for k in range(len(outline) + 1):
            px, py = outline[k % len(outline)]
            row = []
            for t in np.linspace(0, 1, 6):
                qx, qy = cx + (px - cx) * t, cy + (py - cy) * t
                row.append((surface_hit(BT, (qx, qy, 2), (0, 0, -1))[0], np.array([0, 0, 1.])))
            rows.append(row)
        x.mesh(name, decal_geo(rows, 0, lift=lift), (0, 0, 0), color)
    def almond(cx, cy, w, h, tilt, n=20):
        pts = []
        for k in range(n):
            a = 2 * math.pi * k / n; px = math.cos(a) * w / 2; py = math.sin(a) * h / 2 * (1 - .35 * math.cos(a) ** 2)
            py += tilt * px
            pts.append((cx + px, cy + py))
        return pts
    def flat_hit(xx, yy):
        # 얼굴 앞면에 닿는 점 — 머리띠처럼 튀어나온 장식에 걸리면 막이 비스듬히 꺾여 틈이 보이므로, 그때는 얼굴 면 높이로 둠
        try: h_ = surface_hit(BT, (xx, yy, 2), (0, 0, -1))[0]
        except AssertionError: return np.array([xx, yy, .49])          # 모서리 밖 (깎인 귀퉁이) — 안쪽으로 숨김
        if h_[2] > .526 and yy > .80: h_ = np.array([h_[0], h_[1], .5205])
        return h_
    def rect_decal(name, x0, x1, y0, y1, color, lift, nx=41, ny=31):
        rows = [[(flat_hit(xx, yy), np.array([0, 0, 1.])) for xx in np.linspace(x0, x1, nx)] for yy in np.linspace(y0, y1, ny)]
        x.mesh(name, decal_geo(rows, 0, lift=lift), (0, 0, 0), color)
    # 얼굴 바탕: 눈 아래(주둥이·볼)는 밝은 회색, 눈 둘레부터 이마까지는 짙은 색 — 큰 면에 정점 색이 번져 회색으로 뭉개지던 것 해결
    LIGHT, DK, MAUVE = 'CFCAD6', '2E2B37', '8A5A72'
    def col_decal(name, xs, lo, hi, color, lift, ny=9):
        """세로줄마다 아래(lo)~위(hi) 범위를 채운 얼굴 막 — 들쭉날쭉한 경계도 정확히 그림"""
        rows = []
        for v_ in np.linspace(0, 1, ny):
            row = []
            for xx in xs:
                yy = lo(xx) + (hi(xx) - lo(xx)) * v_
                row.append((surface_hit(BT, (xx, yy, 2), (0, 0, -1))[0], np.array([0, 0, 1.])))
            rows.append(row)
        x.mesh(name, decal_geo(rows, 0, lift=lift), (0, 0, 0), color)
    def pl(pts):   # 꺾은선 함수 y(x)
        X = [p_[0] for p_ in pts]; Y = [p_[1] for p_ in pts]
        return lambda xx: float(np.interp(xx, X, Y))
    # 1) 얼굴 바탕은 밝은 회색 (주둥이는 정점 색으로 밝게, 그 양옆·위는 막)
    for s_ in (-1, 1):
        rect_decal('face_light', min(s_ * .26, s_ * .50), max(s_ * .26, s_ * .50), .64, .815, LIGHT, .003, nx=13, ny=11)  # 위 막과 살짝 겹침
    rect_decal('face_base', -.50, .50, .80, 1.26, DK, .003, ny=47)
    # 머리 옆면 윗부분: 앞쪽 밝은 색이 번져 회색으로 보이던 것을 짙은 막으로 덮음
    for s_ in (-1, 1):
        rows = [[(surface_hit(BT, (s_ * 2, yy, zz), (-s_, 0, 0))[0], np.array([s_, 0, 0.])) for zz in np.linspace(-.30, .47, 21)] for yy in np.linspace(.84, 1.09, 9)]
        x.mesh('head_side', decal_geo(rows, 0, lift=.004), (0, 0, 0), DK)
    # 2) 얼굴 무늬: 스킨 그림 얼굴에서 따낸 윤곽 다각형(gumiho_face.json, trace_gumiho_face.py 로 만듦)을 얼굴 면에 얇은 막으로 붙임
    #    이마의 짙은 부분(뾰족한 밝은 털 사이로 두 눈 사이까지 내려옴)·굵은 아이라인 → 연보라 눈·보랏빛 무늬 → 세로 동공 순서로 겹침
    import json
    shapes = json.loads(Path(__file__).with_name('gumiho_face.json').read_text())
    def poly_strips(polys, dx=.003):
        """다각형들을 가는 세로 띠로 채움: 열마다 다각형 안쪽 구간(짝홀 규칙)을 구해 사각형으로 — 오목하거나 복잡한 모양도 틈 없이"""
        out = []
        allx = [p_[0] for poly in polys for p_ in poly]
        if not allx: return out
        for x0 in np.arange(min(allx), max(allx), dx):
            xc = x0 + dx / 2; ys_ = []
            for poly in polys:
                for i in range(len(poly)):
                    (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
                    if (ax <= xc) != (bx <= xc):
                        ys_.append(ay + (xc - ax) / (bx - ax) * (by - ay))
            ys_.sort()
            for k in range(0, len(ys_) - 1, 2):
                if ys_[k + 1] - ys_[k] > 1e-4: out.append((x0, x0 + dx, ys_[k], ys_[k + 1]))
        return out
    for layer, colr, lift in (('light', LIGHT, .006), ('mauve', MAUVE, .012)):   # 눈은 아래에서 따로 그림
        P_, N_, I_ = [], [], []
        sq = lambda yy: .92 + (yy - .92) * .72 if yy > .92 else yy   # 눈 위 밝은 털·이마 무늬의 위아래 폭을 줄임 (y .92 위를 아래로 누름)
        runs_ = [[x0, x1, [list(sg) for sg in segs]] for x0, x1, segs in shapes[layer + '_runs']]
        if layer == 'light':
            # 그림에서 따낸 영역 위쪽 끝에서 잘려 평평해진 털 끝을 그림처럼 바깥 위로 뾰족하게
            top = max(sg[1] for _, _, segs in runs_ for sg in segs)
            flat = [i for i, (_, _, segs) in enumerate(runs_) if any(abs(sg[1] - top) < 1e-3 for sg in segs)]
            groups = []
            for i in flat:
                if groups and i == groups[-1][-1] + 1: groups[-1].append(i)
                else: groups.append([i])
            for gp in groups:
                xs_g = [(runs_[i][0] + runs_[i][1]) / 2 for i in gp]
                outer = max(xs_g, key=abs); inner = min(xs_g, key=abs); span = abs(outer - inner) + 1e-6
                for i, xc in zip(gp, xs_g):
                    t = 1 - abs(xc - outer) / span                    # 바깥쪽 끝이 1
                    for sg in runs_[i][2]:
                        if abs(sg[1] - top) < 1e-3: sg[1] = top - .075 * (1 - t) ** 1.3
        for x0, x1, segs in runs_:
            for y0, y1 in segs:
                y0, y1 = max(sq(y0), .801), sq(y1)
                if y1 <= y0: continue
                ys_ = np.linspace(y0, y1, max(2, int((y1 - y0) / .06) + 2))   # 긴 띠는 잘게 나눠 얼굴 면을 따라가게
                base_ = len(P_)
                for qy in ys_:
                    for qx in (x0, x1):
                        h_ = flat_hit(qx, qy); P_.append((float(h_[0]), float(h_[1]), float(h_[2]) + lift)); N_.append((0., 0., 1.))
                for k in range(len(ys_) - 1):
                    a_ = base_ + 2 * k; I_ += [a_, a_ + 1, a_ + 3, a_, a_ + 3, a_ + 2]
        if P_: x.mesh('face_' + layer, g.orient(P_, N_, I_), (0, 0, 0), colr)
    # 3) 눈: 그림의 눈 모양 그대로 — 위 테두리가 바깥 위에서 안쪽 아래로 곧게 내려오는 날카로운(성난) 눈.
    #    연보라는 바깥쪽이 높고 둥글며 안쪽으로 갈수록 가늘어져 뾰족하게 끝남, 위는 굵은 검은 눈꺼풀(바깥 끝은 위로 치켜 올라감),
    #    아래는 가는 검은 선, 동공은 위 눈꺼풀에서 아래로 반쯤 매달린 가는 세로 줄, 보라색은 아래쪽이 더 밝음
    # 눈 = 기울어진 아몬드: 안쪽 끝(아래)에서 바깥 끝(위)으로 올라가는 중심선, 바깥 쪽이 더 통통함
    # 눈 = 그림 그대로의 검은 삼각형 테두리 안에 보라색이 들어간 모양
    #   검은 테: 바깥 위 뾰족한 끝 A, 코 쪽 뾰족한 끝 B, 바깥 아래 모서리 C 의 세모 (위 선은 살짝 볼록)
    #   보라색: 아래는 검은 테 바닥보다 조금 위에서 평평, 위는 검은 테 위 선 아래로 두꺼운 눈꺼풀만큼 내려옴,
    #           바깥 끝은 비스듬한 검은 테(A→C)를 따라 잘리고 코 쪽 끝은 뾰족
    # 검은 테두리 = 사용자가 빨간 펜으로 그린 사각형 그대로:
    #   A 바깥 위 뾰족한 끝 → (위 곧은 선) → D 코 쪽 위 모서리 → (가파른 선) → B 코 쪽 뾰족한 끝
    #   B → (아래 거의 평평한 선) → C 바깥 아래 모서리 → (비스듬한 선) → A
    def pw(u, pts): return float(np.interp(u, [p_[0] for p_ in pts], [p_[1] for p_ in pts]))
    PA, PD, PB, PC = (.459, .997), (.173, .919), (.101, .817), (.349, .827)
    LO, LX = PB[0], PA[0]
    IN_Y = PB[1]
    def _round(P0, P1, P2, r):   # P1 모서리를 반지름 r 정도로 둥글게 (2차 베지어) — 꺾은선 점 목록
        def towards(a_, b_, d_):
            L_ = math.hypot(b_[0] - a_[0], b_[1] - a_[1]); return (a_[0] + (b_[0] - a_[0]) * d_ / L_, a_[1] + (b_[1] - a_[1]) * d_ / L_)
        Q0, Q2 = towards(P1, P0, r), towards(P1, P2, r)
        pts = [P0]
        for k in range(17):
            t = k / 16; pts.append(((1 - t) ** 2 * Q0[0] + 2 * t * (1 - t) * P1[0] + t * t * Q2[0], (1 - t) ** 2 * Q0[1] + 2 * t * (1 - t) * P1[1] + t * t * Q2[1]))
        pts.append(P2); return sorted(pts)
    _HI = _round(PB, PD, PA, .045)       # 코 쪽 위 모서리 둥글게
    _LO = _round(PB, PC, PA, .040)       # 바깥 아래 모서리 둥글게
    def l_hi(u): return pw(u, _HI)
    def l_lo(u): return pw(u, _LO)
    # 보라색(공막): 양 끝이 뾰족한 렌즈 — 위 테두리는 거의 곧게, 아래는 둥글게 처짐 (바닥은 검은 아래 선 위에서 멈춤)
    IX0, IX1 = PB[0] + .02, PC[0] + .03
    def et(u): return min(1, max(0, (u - IX0) / (IX1 - IX0)))
    def _sm(a_, b_, kk=.005): return min(a_, b_) - kk * math.log(1 + math.exp(-abs(a_ - b_) / kk))
    def _lc(u): return .832 + .078 * et(u) ** .45
    def _lh(u): return .056 * math.sin(math.pi * et(u) ** 1.15) ** .6
    def e_hi(u): return max(e_lo(u), _sm(_lc(u) + _lh(u) * .35, l_hi(u) - .013))
    def e_lo(u): return -_sm(-(_lc(u) - _lh(u)), -(l_lo(u) + .011))
    def ec(u): return (e_hi(u) + e_lo(u)) / 2
    def eh(u): return (e_hi(u) - e_lo(u)) / 2
    for s_ in (-1, 1):
        def m(f): return (lambda xx: f(s_ * xx))
        def xs_(a_, b_, n): v_ = np.linspace(a_, b_, n); return v_ if s_ > 0 else -v_[::-1]
        col_decal('eye_liner', xs_(LO, LX, 121), m(l_lo), m(l_hi), '141219', .009, ny=7)
        col_decal('eye_iris', xs_(IX0, IX1, 121), m(e_lo), m(e_hi), 'A68ED2', .012, ny=7)
        col_decal('eye_glow', xs_(IX0 + .01, IX1 - .005, 41), m(lambda u: e_lo(u) + .003 * min(1, 6 * et(u) * (1 - et(u)))), m(lambda u: e_lo(u) + (e_hi(u) - e_lo(u)) * .5), 'C8B8EE', .015, ny=5)
        # 동공: 위 눈꺼풀에서 아래로 반쯤 내려오는 가는 줄 (위가 굵고 아래로 뾰족)
        PX = IX0 + .42 * (IX1 - IX0); PW = .0095                 # 그림처럼 가운데보다 조금 코 쪽, 위가 조금 더 굵고 아래로 뾰족
        col_decal('eye_pupil', xs_(PX - PW, PX + PW, 9), m(lambda u: e_hi(PX) - (e_hi(PX) - e_lo(PX)) * .80 * (1 - abs(u - PX) / (PW + .0005)) ** 1.1), m(lambda u: e_hi(u) + .003), '120E18', .018, ny=7)
        face_decal('cheek_mark', [(s_ * .395, .815), (s_ * .455, .845), (s_ * .475, .875), (s_ * .41, .835)], MAUVE, .009)
    # 5) 입: 코 아래 작은 ㅅ자
    face_decal('nose', [(-.045, .755), (.045, .755), (0, .72)], '15131B', .006)
    L.merge_accessories(d, b, x)
    assert d.get('animations', []) == oldanim
    d.setdefault('extras', {}).update(skinApplied=True, skinSpecies='gumiho', sourceAnimationsPreserved=True, skinBuild='DOROOM skin geometry v2')
    L.save_glb(L.DEST / 'pet-gumiho.glb', d, b)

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

    # 병아리 — 불꽃 병아리 (주황 몸·불꽃 볏·노란 턱 깃털) — 그림처럼 다시: 밝은 노란 불꽃 볏(오른쪽으로 휨) + 앞쪽 주황 작은 불꽃,
    #   두 겹 깃털 목도리(주황 위 노랑), 크고 둥근 날개
    p = pets['chick']; recolor(p, {'F9C02E': 'F2731D', 'F07A2E': 'F6BE3A', 'F27C30': 'F6BE3A'}); drop(p, 'crest')
    C_YEL, C_YEL2, C_ORG, C_RED = 'FFD83A', 'FFF2A0', 'F59222', 'EF6A1A'
    def ccat(P, n=6):
        out = []; Q = [P[0]] + P + [P[-1]]
        for i in range(1, len(Q) - 2):
            p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
            for k in range(n):
                t = k / n; t2, t3 = t * t, t * t * t
                out.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(3)))
        out.append(P[-1]); return out
    def flame(name, ctrl, w, color):
        pts = ccat(ctrl); m = len(pts)
        prof = [.75, 1.0, 1.05, .95, .78, .58, .38, .2, .06]
        rad = (np.interp(np.linspace(0, len(prof) - 1, m), range(len(prof)), prof) * w).tolist()
        p.path(name, pts, rad, color)
    # 큰 노란 불꽃 3개 (가운데가 가장 크고 오른쪽으로 휨), 안쪽에 연노랑 심
    for ctrl, w in (([(-.02, 1.30, -.02), (-.02, 1.58, -.02), (.06, 1.84, -.03), (.20, 2.00, -.04)], .19),
                    ([(-.22, 1.30, 0), (-.25, 1.50, 0), (-.20, 1.66, -.01), (-.08, 1.76, -.02)], .13),
                    ([(.20, 1.30, -.04), (.24, 1.48, -.04), (.32, 1.62, -.05), (.44, 1.68, -.05)], .12)):
        flame('flame_crest', ctrl, w, C_YEL)
        core = [(x * .96 + .0, y * .985 + .012, z + .05) for x, y, z in ctrl[:-1]] + [ctrl[-1][:2] + (ctrl[-1][2] + .04,)]
        flame('flame_core', core[:-1] + [(core[-1][0] * .92, core[-1][1] - .06, core[-1][2])], w * .55, C_YEL2)
    # 앞쪽 아래 작은 주황 불꽃 (볏 뿌리를 감쌈)
    for x, tilt, sz in ((-.15, .5, 1.0), (0, 0, 1.45), (.15, -.5, 1.0)):   # 가운데 주황 불꽃은 조금 더 크게
        p.ell('flame_base', (x, 1.38 + (sz - 1) * .05, .16), (.08 * sz, .13 * sz, .05 * min(sz, 1.2)), C_ORG, g.quat((0, 0, 1), tilt))
    # 깃털 목도리: 부리 아래로 두 겹 지그재그 (뒤 주황 길게, 앞 노랑 짧게) — 위쪽은 몸에 묻혀 붙어 보임
    # 깃털 목도리: 같은 높이로 앞면 → 둥근 모서리 → 옆면(날개 앞까지) 몸통을 따라 두름
    def rim(u):
        # u: 앞면 가운데에서 오른쪽으로 잰 둘레 길이 → (x, z, 바깥 방향). 앞면 |x|≤.28, 모서리 반지름 .28, 옆면 x=.56
        sgn = 1 if u >= 0 else -1; u = abs(u); arc = math.pi / 2 * .28
        if u <= .28: x, z, nx, nz = u, .50, 0, 1
        elif u <= .28 + arc:
            t = (u - .28) / .28; x, z, nx, nz = .28 + .28 * math.sin(t), .22 + .28 * math.cos(t), math.sin(t), math.cos(t)
        else: x, z, nx, nz = .56, .22 - (u - .28 - arc), 1, 0
        return sgn * x, z, sgn * nx, nz
    def leaf(name, u, y, w, ln, col, dz):
        # 넓적한 깃털 한 장: 위쪽 두 점은 몸 표면에 붙고, 끝은 아래·바깥으로 뾰족 (양면)
        a_, b_, c_ = rim(u - w / 2), rim(u + w / 2), rim(u)
        pts = [(a_[0] + a_[2] * dz, y, a_[1] + a_[3] * dz), (b_[0] + b_[2] * dz, y, b_[1] + b_[3] * dz),
               (c_[0] + c_[2] * (dz + .035), y - ln, c_[1] + c_[3] * (dz + .035))]
        n_ = g.norm(g.cross(g.sub(pts[1], pts[0]), g.sub(pts[2], pts[0])))
        p.mesh(name, (pts, [n_] * 3, [0, 1, 2, 2, 1, 0]), color=col)
    U = .28 + math.pi / 2 * .28 + .02     # 옆면 시작 바로 뒤까지 (날개 앞쪽 경계)
    for u in np.linspace(-U, U, 11):      # 뒤 주황 (길게)
        leaf('ruff_back', float(u), .60, .17, .20, C_ORG, .006)
    for u in np.linspace(-U + .085, U - .085, 10):   # 앞 노랑 (사이사이, 짧게)
        leaf('ruff_front', float(u), .59, .19, .18, C_YEL, .016)
    # 날개: 크고 둥글게, 끝을 살짝 위로
    for s_ in (-1, 1):
        named(p, 'wing_' + str(s_), C_RED)
    for part in p.parts:
        if part['name'].startswith('wing_'):
            part['scale'] = tuple(a * b for a, b in zip(part['scale'], (1.35, 1.5, 1.2)))

    # 꿀벌 — 여왕벌 (자두색 줄 2개·왕관·털 목도리·보석 목걸이)
    #   기본 검은 줄은 빼고, 자두색 줄 2개를 몸통에 직접 칠함(겹침 없음). 왕관은 크게 앞쪽에, 날개는 살짝 뒤로.
    p = pets['bee']; recolor(p, {'F7B932': 'EDBB37', '3C3446': '513047', 'DCD6F4': 'DED1EE', 'CFC8EE': 'D3C4EA'}); drop(p, 'black_band')
    B_YEL, B_PLUM, B_GOLD, B_CROWN = 'EDBB37', '513047', 'F2C14E', 'B8761A'   # 왕관은 몸통보다 짙은 금색
    def bmix(a, b, t): return ''.join(f'{round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * t):02X}' for i in (0, 2, 4))
    def bsoft(d, w=.012): return min(1, max(0, d / w + .5))
    def bee_paint(q):
        x, y, z = q
        if z < -.47: return B_YEL                                   # 엉덩이 면은 노랑
        t = max(bsoft(min(z + .22, .04 - z)), bsoft(min(z + .48, -.27 - z)))   # 줄1: z -.22~.04, 줄2: z -.48~-.27 (둘 다 넓게)
        return bmix(B_YEL, B_PLUM, t)
    p.parts[0]['geo'] = g.boxmesh((1.12, 1.12, 1.0), .28, 26); p.parts[0]['color'] = 'FFFFFF'; p.parts[0]['paint'] = bee_paint
    # 입: 작은 점 대신 그림처럼 웃으며 벌린 빨간 D자 입 + 혀
    drop(p, 'mouth'); p.mouth(.63, g.Pet.FRONT, .10, .065)
    for part in p.parts:
        if part['name'] == 'mouth': part['color'] = 'C8352B'
        if part['name'] == 'tongue': part['color'] = 'F28C82'
    shift(p, 'wing', dz=-.10)                                       # 날개를 조금 뒤로 (왕관과 안 겹치게)
    for s_ in (-1, 1):                                              # 더듬이: 왕관 양옆 바깥으로 (왕관에 안 가려지게)
        drop(p, 'antenna_' + str(s_))
        p.path('antenna_' + str(s_), [(s_ * .33, 1.30, .10), (s_ * .37, 1.52, .12), (s_ * .47, 1.58, .10)], [.045, .045, .06], B_PLUM)
    # 왕관: 크게, 머리 앞쪽 위에
    cy, cz = 1.40, .16
    p.mesh('crown_band', g.slab((.62, .13, .46), .12, 1), (0, cy - .02, cz), B_CROWN)      # 왕관 띠 (머리에 묻혀 앉음)
    for x, hh in [(-.22, .21), (0, .30), (.22, .21)]:
        tri = [(-.11, 0, 0), (.11, 0, 0), (0, hh, 0)]
        p.mesh('crown_point', g.prism(tri, .02, .05), (x, cy + .03, cz + .21), B_CROWN)       # 두께 있는 뾰족이
        p.ell('crown_bead', (x, cy + .03 + hh, cz + .21), (.035, .035, .035), B_CROWN)
    L.jewel(p, (0, cy + .025, cz + .237), '8D36A7', .045)
    # 털 목도리: 두껍게
    band(p, 'ermine_wrap', .43, .18, IVORY, 1.20, 1.08)                 # 목도리를 위로 올려서 목걸이 양 끝과 이어지게
    for i, (x, yy, z) in enumerate(L.outline(1.19, 1.07, .43, .30, steps=4)):
        p.ell('ermine_fur', (x, yy, z), (.125, .10, .095), IVORY)
        if i % 3 == 0: p.ell('ermine_spot', (x, yy + .01, z + .09 if z > 0 else z - .09), (.022, .036, .01), '322936')
    # 보석 목걸이: 목도리 위 가슴에 잘 보이게
    # 보석 목걸이: 가슴의 금 사슬(이전 위치) — 양 끝이 위로 올린 목도리 윗부분과 이어짐, 보석은 목도리 앞에 걸림
    chain = []
    for t in np.linspace(math.pi, TAU, 21):   # 이전과 같은 높이의 반달 모양, 가운데는 목도리 앞으로 나와서 보이게
        x = .30 * math.cos(t); k = 1 - (x / .30) ** 2
        chain.append((x, .54 + .075 * math.sin(t), .56 + .09 * k))
    p.path('necklace', chain, [.02] * len(chain), B_GOLD)
    L.jewel(p, (0, .455, .69), 'C2203E', .068)   # 사슬보다 앞에 매달림

    # 호랑이 — 백호
    p = pets['tiger']; recolor(p, {'F28A2E': 'F5F2EB', 'F5B388': 'E7BFC2', '3E3445': '34333D', 'EDE4F2': 'F2EDE5'})
    named(p, 'nose', 'C7858D'); L.eye_iris(p)
    T_DARK = '34333D'
    # 볼 무늬: 양쪽 두 줄 → 한 줄로
    drop(p, 'cheek_stripe')
    for s_ in (-1, 1): p.ell('cheek_stripe', (s_ * .44, .88, .42), (.12, .04, .035), T_DARK, g.quat((0, 1, 0), s_ * .75))
    # 눈썹: 눈 위에 짧고 굵게, 안쪽이 살짝 내려간 모양 (그림처럼 야무진 표정)
    for s_ in (-1, 1):
        p.path('eyebrow', [(s_ * .33, 1.13, .505), (s_ * .23, 1.12, .512), (s_ * .14, 1.08, .508)], [.02, .024, .018], T_DARK)
    T_DK, T_WH = (0x34, 0x33, 0x3D), (0xF5, 0xF2, 0xEB)
    # 등·옆구리·이마 줄무늬: 두껍게 얹은 띠 대신 몸통 표면에 딱 붙인 아주 얇은 막으로 (튀어나온 두께가 안 보임)
    drop(p, 'stripe', 'low_stripe', 'forehead_stripe')
    tp, tn, ti = g.boxmesh((1.12, 1.12, 1.0), .28, 24)
    TT = np.array([[np.add(tp[k], (0, .80, 0)) for k in ti[j:j + 3]] for j in range(0, len(ti), 3)])
    def tdecal(name, rays):   # rays: 행마다 (시작점, 방향) 목록
        # 막을 띄우는 방향은 항상 몸 바깥쪽 (위에서 아래로 쏜 광선이면 반대로 뒤집음)
        grid = [[(surface_hit(TT, o, d)[0], np.asarray(d, float) / np.linalg.norm(d) * (-1 if d[1] < 0 else 1)) for o, d in row] for row in rays]
        p.mesh(name, decal_geo(grid, 0, lift=.004), (0, 0, 0), T_DARK)
    for zc in (-.30, .04):                                   # 등 위 굵은 줄 2개 (옆구리 중간까지)
        tdecal('stripe', [[((0, .80, z), (math.sin(a), math.cos(a), 0)) for a in np.linspace(-1.88, 1.88, 73)]
                          for z in np.linspace(zc - .075, zc + .075, 5)])
    for s_ in (-1, 1):                                       # 옆구리 아래 짧은 줄
        tdecal('low_stripe', [[((0, .52 + .07 * v * math.sqrt(max(0, 1 - u * u)), -.13 + .20 * u), (s_, 0, 0))
                               for u in np.linspace(-1, 1, 21)] for v in np.linspace(-1, 1, 7)])
    tdecal('forehead_stripe', [[((.07 * u * math.sqrt(max(0, 1 - v * v)), 2, .38 + .11 * v), (0, -1, 0))
                                for u in np.linspace(-1, 1, 7)] for v in np.linspace(-1, 1, 15)])
    # 다리 줄무늬: 고리 대신 다리 바깥쪽 표면에 짧은 호랑이 줄 두 개를 직접 칠함 (튀어나오지 않고 납작함)
    T_DK, T_WH = (0x34, 0x33, 0x3D), (0xF5, 0xF2, 0xEB)
    def tleg_paint_for(lx, lz, sx):
        def f(q):
            dx = (q[0] - lx) * sx; dz = q[2] - lz
            a = math.atan2(dz, dx)                          # 바깥쪽 정면 = 0
            k = 0.0
            for y0, slope in ((.175, .025), (.105, .025)):
                span = .95                                  # 바깥쪽 둘레의 일부에만
                if abs(a) < span:
                    half = .022 * (1 - (a / span) ** 2) ** .6   # 가운데 굵고 끝은 가늘게
                    d = abs(q[1] - (y0 + slope * a * sx * (1 if lz > 0 else -1)))
                    k = max(k, min(1, max(0, (half - d) / .006 + .5)))
            return '%02X%02X%02X' % tuple(round(w + (b - w) * k) for w, b in zip(T_WH, T_DK))
        return f
    for part in p.parts:
        if part['name'].startswith('foot_') and '__' not in part['name']:
            lx, _, lz = part['pos']; sx = 1 if lx > 0 else -1
            part['geo'] = g.boxmesh((.28, .44, .28), .12, 22); part['color'] = 'FFFFFF'; part['paint'] = tleg_paint_for(lx, lz, sx)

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

    # 앵무새 — 파랑·초록 열대 앵무새 (날개·꼬리만 그림처럼 다시)
    p = pets['parrot']; recolor(p, {'F05A38': '2A6CC4', 'F28C2E': 'DBB63A', '6B63E0': '2BACA0'}); drop(p, 'wing_', 'tail_feather')
    P_BLUE, P_GRN, P_TEAL, P_NAVY = '2A6CC4', '35B067', '2EC4BE', '2350B8'
    # 날개: 그림처럼 초록 깃털 2장 + 청록 끝 깃털 1장이 겹친 날개
    for s_ in (-1, 1):
        for k, (dy, ln, col) in enumerate(((.06, .30, P_GRN), (-.02, .27, P_GRN), (-.10, .22, P_TEAL))):
            p.ell('wing_' + str(s_), (s_ * (.62 + k * .02), .84 + dy, -.02 - k * .05), (.07, .09, ln), col, g.quat((0, 0, 1), s_ * (.45 + k * .12)))
    # 꼬리: 기본 앵무새 꼬리 자리(등 뒤 모서리에서 뒤로 비스듬히 뻗음)에 깃털 4장을 부채처럼 (남색·초록·청록·파랑)
    for dx, h, col, tilt in ((-.17, .30, P_NAVY, -.22), (-.06, .36, P_GRN, -.07), (.06, .35, P_TEAL, .07), (.17, .29, P_BLUE, .22)):
        p.ell('tail_feather', (dx, 1.30, -.50), (.10, h, .10), col, g.quat_mul(g.quat((0, 0, 1), -tilt), g.quat((1, 0, 0), -.75)))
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

    # 돼지 — 저팔계 (올리브 두건·선글라스·조끼) — 그림처럼 다시: 두건·조끼·허리띠·발굽을 몸에 직접 칠함(뜨지 않음),
    #   두건 위 연두 클로버 무늬, 오른쪽 옆 매듭과 끈, 앞에 나온 분홍 귀
    p = pets['pig']; recolor(p, {'EE80B5': 'EE9DB8', 'F294C2': 'F4A9C2'}); shift(p, 'ear_', dy=-.01, dz=.02)   # 귀: 원래 모양 그대로, 밑변을 머리 속으로 살짝 묻어서 붙어 보이게
    P_PINK, P_OLIVE, P_TRIM, P_BELT, P_HOOF, P_CLOVER = 'EE9DB8', '5E6A39', '3A4324', '6A4A34', '5A3A33', '8E9C5A'
    def pmix(a, b, t): return ''.join(f'{round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * t):02X}' for i in (0, 2, 4))
    def psoft(d, w=.012): return min(1, max(0, d / w + .5))
    def pig_paint(q):
        x, y, z = q
        c = P_PINK
        c = pmix(c, P_OLIVE, psoft(y - 1.17))                        # 두건 (머리 윗부분)
        # 조끼: 몸 아래쪽, 앞 가운데는 열려서 분홍 배가 보임
        opening = z > .30 and abs(x) < .15
        vest = psoft(.60 - y) * (0 if opening else 1)
        if not opening and z > .30: vest *= psoft(abs(x) - .15)      # 열린 곳 경계는 부드럽게
        c = pmix(c, P_OLIVE, vest)
        edge = min(abs(.60 - y), abs(abs(x) - .15) if z > .30 and y < .60 else 9)
        if y < .63 and edge < .04 and not opening: c = pmix(c, P_TRIM, psoft(.04 - edge, .012))   # 조끼 테두리
        c = pmix(c, P_BELT, psoft(.43 - y))                          # 허리띠 (아래쪽 둥근 곳 위로 보이게)
        return c
    p.parts[0]['geo'] = g.boxmesh((1.12, 1.12, 1.0), .28, 28); p.parts[0]['color'] = 'FFFFFF'; p.parts[0]['paint'] = pig_paint
    def hoof_paint(q): return pmix(P_HOOF, P_PINK, psoft(q[1] - .08, .02))
    for part in p.parts:
        if part['name'].startswith('foot_'):
            part['geo'] = g.boxmesh((.28, .44, .28), .12, 10); part['color'] = 'FFFFFF'; part['paint'] = hoof_paint
    # 두건 위 클로버: 평평한 윗면에 얇은 원 4개씩 (윗면이 평평해서 딱 붙음)
    for cx, cz, r in ((-.17, -.02, .045), (.13, -.20, .04), (.20, .12, .035)):
        for k in range(4):
            a = k * math.pi / 2 + .4
            p.ell('bandana_clover', (cx + math.cos(a) * r, 1.363, cz + math.sin(a) * r), (r * .95, .006, r * .95), P_CLOVER)
    # 오른쪽 옆 매듭 + 끈 두 가닥 (옆면에 붙여서)
    p.ell('head_wrap_knot', (.575, 1.20, -.14), (.06, .075, .075), P_OLIVE)
    for s_ in (-1, 1):
        p.path('head_wrap_tail', [(.58, 1.19, -.14 + s_ * .03), (.63, 1.10, -.14 + s_ * .10), (.64, 1.02, -.14 + s_ * .14)], [.05, .04, .015], P_OLIVE)
    # 선글라스 (그대로) + 렌즈 반짝임
    for s_ in (-1, 1):
        p.box('sunglasses_rim', (s_ * .22, .92, .575), (.38, .25, .06), '22212A', .045)
        p.box('sunglasses_lens', (s_ * .22, .92, .607), (.31, .18, .015), '2E2D36', .03)
        p.path('lens_glint', [(s_ * .22 - .09, .95, .617), (s_ * .22 - .03, .99, .617)], [.012, .012], '8C8A99')
        p.path('glasses_temple', [(s_ * .41, .94, .56), (s_ * .57, .94, .30), (s_ * .57, .94, -.1)], [.022] * 3, '22212A')
    p.box('glasses_bridge', (0, .94, .59), (.10, .035, .035), '22212A', .01)

    # 소 — 수정 황소 (보라 몸·휜 뿔·수정 갈기·코뚜레·수염·발목 장식)
    p = pets['cow']; drop(p, 'spot', 'horn'); recolor(p, {'E4DCF6': '7343A2', 'F29AA8': 'AC79C0', '7A3A4A': '59345F'})
    for s in (-1, 1): p.path('sweeping_horn', [(s * .30, 1.30, 0), (s * .53, 1.40, .02), (s * .75, 1.53, .01), (s * .77, 1.72, -.015)], [.12, .12, .07, .003], IVORY)
    # 수정 갈기: 원뿔 대신 다이아처럼 각진 수정 (육각 기둥 + 뾰족한 육각뿔, 면마다 평평하게 빛이 꺾임)
    def crystal(name, base, tip, r, color, sides=6, shaft=.62):
        base, tip = np.array(base, float), np.array(tip, float)
        ax = tip - base; Lh = np.linalg.norm(ax); ax /= Lh
        u = np.cross(ax, [0, 0, 1.]) if abs(ax[2]) < .9 else np.cross(ax, [1., 0, 0]); u /= np.linalg.norm(u); v = np.cross(ax, u)
        ring = lambda c, rr: [c + (u * math.cos(k * math.tau / sides + .3) + v * math.sin(k * math.tau / sides + .3)) * rr for k in range(sides)]
        r0 = ring(base - ax * .06, r * .85); r1 = ring(base + ax * Lh * shaft, r)   # 아래는 몸에 묻히게 살짝 좁게
        P, N, I = [], [], []
        def face(pts):   # 평평한 면 하나 (꼭짓점을 따로 둬서 각진 그림자)
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); n /= (np.linalg.norm(n) or 1)
            st = len(P)
            for q in pts: P.append(tuple(map(float, q))); N.append(tuple(map(float, n)))
            for k in range(1, len(pts) - 1): I.extend([st, st + k, st + k + 1])
        for k in range(sides):
            k2 = (k + 1) % sides
            face([r0[k], r0[k2], r1[k2], r1[k]])          # 기둥 옆면
            face([r1[k], r1[k2], tip])                     # 뾰족한 끝
        p.mesh(name, (P, N, I), color=color)
    for j, z in enumerate([.30, .12, -.06, -.24, -.40]):
        crystal('cyan_crystal', (0, 1.30, z), (.03, 1.82 - j * .05, z - .08), .11, '3DC4E4' if j % 2 else '369FD7')
        for s in (-1, 1): crystal('cyan_crystal_side', (s * .11, 1.31, z - .03), (s * .21, 1.58 - j * .04, z - .08), .065, '7FDDF0')
    for s in (-1, 1):
        leg = 'foot_' + ('L' if s < 0 else 'R') + '_front'   # 다리 이름을 따라 붙여서 걸을 때 같이 움직임
        p.box(leg + '__cuff', (s * .31, .14, .27), (.31, .11, .31), '42414D', .03)
        for yy in (.085, .195): L.ellipse(p, leg + '__cuff_gold', (s * .31, yy, .27), (.165, .165), GOLD, .012, plane='xz')
        p.ell(leg + '__rivet', (s * .31, .14, .43), (.025, .025, .012), GOLD)
    pts = [(.09 * math.cos(t), .61 + .10 * math.sin(t), .625) for t in np.linspace(math.pi, TAU, 36)]
    p.path('nostril_attached_gold_ring', pts, [.018] * len(pts), GOLD)
    # 수염: 코(주둥이)를 둥글게 감싸는 털 — 양 볼에서 시작해 주둥이 아래로 U자로 이어짐
    BEARD = '392C55'
    arc = np.linspace(math.radians(165), math.radians(375), 26)
    ring = [(.34 * math.cos(t), .60 + .23 * math.sin(t), .47) for t in arc]   # 코(주둥이)보다 뒤에, 얼굴에 붙게
    p.path('beard_root', ring, [.06] * len(ring), BEARD)                      # 털 뿌리 (얼굴에 붙은 띠)
    for k, t in enumerate(arc):
        ox, oy = math.cos(t), math.sin(t)
        lng = .06 + .05 * max(0, -oy)                                        # 아래쪽 털이 조금 더 길게
        root = (.34 * ox, .60 + .23 * oy, .48)
        tipp = (.34 * ox + ox * lng * .9, .60 + .23 * oy + oy * lng - .03, .50)
        p.path('chin_beard', [root, tuple((a_ + b_) / 2 for a_, b_ in zip(root, tipp)), tipp], [.06, .055, .04], BEARD)
        p.ell('chin_beard', tipp, (.04, .04, .04), BEARD)                    # 끝을 둥글게 (복슬복슬한 털 느낌)

    # 토끼 — 눈토끼 (하얀 몸·파란 눈·귀 눈꽃)
    FR_R = .57 + .045
    p = pets['rabbit']; recolor(p, {'D9774B': 'F1F2F3', 'F2A982': 'EBC5CD', 'F6DCCF': 'F6F2EC', 'F6F2F4': 'F4F3F0'})
    L.eye_iris(p)
    # 큰 눈꽃 장식: 오른쪽 귀 아래쪽에 달기, 6갈래 + 가지 + 가운데 진주
    SF, PEARL = '9CCBEB', 'F4F7FB'
    cx, cy, cz, R = .33, 1.49, .16, .15          # 오른쪽 귀 아래쪽 앞면 (그림처럼 귀에 단 장식)
    def sp(x, y):   # 눈꽃 평면 좌표 → 몸 좌표 (귀 앞면에 붙여서)
        return (cx + x, cy + y, cz)
    for i in range(6):
        t = math.tau * i / 6 + math.pi / 2
        ux, uy = math.cos(t), math.sin(t)
        p.path('snowflake', [sp(0, 0), sp(ux * R, uy * R)], [.036, .03], SF)
        p.ell('snowflake_tip', sp(ux * R, uy * R), (.036, .036, .03), SF)
        for k in (.55,):   # 가지 두 개 (V자)
            bx, by = ux * R * k, uy * R * k
            for sgn in (-1, 1):
                a = t + sgn * .75
                p.path('snowflake', [sp(bx, by), sp(bx + math.cos(a) * R * .38, by + math.sin(a) * R * .38)], [.024, .02], SF)
    p.ell('snowflake_pearl', sp(0, 0), (.055, .055, .045), PEARL)
    # 입: 코 아래 작은 'ω'
    for s_ in (-1, 1):
        p.path('mouth_w', [(0, .665, FR_R), (s_ * .03, .64, FR_R + .006), (s_ * .065, .655, FR_R)], [.012, .012, .012], 'C47A86')

    # 북극곰 — 반달가슴곰
    p = pets['polarbear']; recolor(p, {'D9D0F4': '303039', 'C4B9EC': '71686B', 'EEE9FB': 'B8A99D'})
    # 가슴의 반달: 튀어나온 관 대신 몸통 표면(아래 둥근 곳까지)에 딱 붙인 넓은 초승달 막 (가운데 두껍고 양 끝이 위로 가늘게)
    bp, bn, bi = g.boxmesh((1.12, 1.12, 1.0), .28, 24)
    BT = np.array([[np.add(bp[k], (0, .80, 0)) for k in bi[j:j + 3]] for j in range(0, len(bi), 3)])
    grid = []
    for v in np.linspace(0, 1, 9):
        row = []
        for u in np.linspace(-1, 1, 41):
            low, up = .27 + .32 * u * u, .43 + .17 * u * u     # 가운데 두께 .16, 양 끝은 주둥이 옆까지 올라감
            y = low + (up - low) * v; x = .48 * u
            hit, _ = surface_hit(BT, (x, y, 0), (0, 0, 1))
            row.append((hit, np.array([0, 0, 1.])))
        grid.append(row)
    p.mesh('moon_crescent', decal_geo(grid, 0, lift=.006), (0, 0, 0), 'F2EADB')
    named(p, 'ear_inner', '8C7B72')

    # 사슴 — 루돌프 (빨간 코·초록 목걸이·방울)
    p = pets['deer']; recolor(p, {'D9784E': 'A76C47', '8A4A30': '694735'}); named(p, 'nose', 'D62C32')
    # 초록 목걸이: 몸보다 크게 둘러 떠 보이던 띠 대신 몸통 표면에 딱 붙인 얇은 띠 (한 바퀴)
    p.decal('green_collar', [[((0, y, 0), (math.sin(a), 0, math.cos(a)), (math.sin(a), 0, math.cos(a)))
                              for a in np.linspace(0, 2 * math.pi, 145)] for y in np.linspace(.415, .505, 5)], '315949', lift=.006)
    L.bell(p, (0, .345, .56), .08)

    # 코알라 — 잠꾸러기 (졸린 눈꺼풀·수면 모자·잠옷) — 그림처럼 다시: 몸에 칠한 잠옷 + 동그란 칼라, 남색 잠옷 바지 발,
    #   크림색 두툼한 챙 + 오른쪽으로 축 늘어진 큰 수면 모자, 금색 별
    p = pets['koala']; recolor(p, {'7F7BA0': 'A6A2AB', 'A9A2CC': 'E3DAD6', 'B8B0DA': 'E7DBD3'})
    K_GREY, K_NAVY, K_CREAM, K_STAR = 'A6A2AB', '2F3D5C', 'F3E9D6', 'F2C14E'
    for s_ in (-1, 1): p.ell('sleepy_eyelid', (s_ * .26, .975, .555), (.165, .10, .07), K_GREY)
    # 얼굴 아래쪽(주둥이·입)을 조금 올려서 그림처럼 입 바로 아래로 잠옷 칼라가 보이게
    for part in p.parts:
        if part['name'] in ('muzzle', 'mouth', 'tongue'): part['pos'] = (part['pos'][0], part['pos'][1] + .07, part['pos'][2])
        if part['name'] == 'nose': part['pos'] = (part['pos'][0], part['pos'][1] + .04, part['pos'][2])
        if part['name'] == 'muzzle': part['scale'] = tuple(a * b for a, b in zip(part['scale'], (.92, .86, 1)))
    def khexmix(a, b, t): return ''.join(f'{round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * t):02X}' for i in (0, 2, 4))
    def ksoft(d, w=.012): return min(1, max(0, d / w + .5))
    # 잠옷 윗도리: 몸통 아래쪽(입 바로 아래까지)을 남색으로 칠하고, 위 가장자리에 크림색 테두리
    def pajama_paint(q):
        x, y, z = q
        top = .47
        c = khexmix(K_GREY, K_CREAM, ksoft(top + .035 - y))      # 테두리 (크림)
        return khexmix(c, K_NAVY, ksoft(top - y))             # 그 아래는 남색
    p.parts[0]['geo'] = g.boxmesh((1.12, 1.12, 1.0), .28, 24); p.parts[0]['color'] = 'FFFFFF'; p.parts[0]['paint'] = pajama_paint
    # 동그란 칼라 두 장 (앞 가운데, 몸에 반쯤 묻어 붙어 보이게) + 단추
    for s_ in (-1, 1): p.ell('pajama_collar', (s_ * .10, .45, .49), (.14, .065, .035), K_CREAM, g.quat((0, 0, 1), s_ * .30))
    for yy in (.37, .30): p.ell('pajama_button', (0, yy, .50), (.022, .022, .012), K_CREAM)
    # 잠옷 바지: 발을 남색으로, 발바닥 쪽은 크림색 단
    def pants_paint(q):
        return khexmix(K_CREAM, K_NAVY, ksoft(q[1] - .09, .02))
    for part in p.parts:
        if part['name'].startswith('foot_'):
            part['geo'] = g.boxmesh((.28, .44, .28), .12, 10); part['color'] = 'FFFFFF'; part['paint'] = pants_paint
    # 수면 모자: 크림색 두툼한 챙(머리 윗부분을 감쌈) + 위로 솟았다가 오른쪽으로 축 늘어지는 남색 고깔 + 방울
    band(p, 'hat_brim', 1.32, .14, K_CREAM, 1.04, .94, r=.32)
    ctrl = [(0, 1.36, -.02), (0, 1.58, -.03), (.08, 1.78, -.04), (.28, 1.89, -.05), (.48, 1.82, -.06), (.61, 1.64, -.07), (.64, 1.50, -.07)]
    crad = [.38, .33, .24, .16, .11, .075, .05]
    def catmull(P, n=6):   # 부드러운 곡선 (꺾이는 곳에서 관이 접혀 생기던 줄무늬 방지)
        out = []
        Q = [P[0]] + P + [P[-1]]
        for i in range(1, len(Q) - 2):
            p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
            for k in range(n):
                t = k / n; t2, t3 = t * t, t * t * t
                out.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(3)))
        out.append(P[-1]); return out
    pts = catmull(ctrl); rad = np.interp(np.linspace(0, len(crad) - 1, len(pts)), range(len(crad)), crad).tolist()
    p.path('nightcap', pts, rad, K_NAVY)
    p.ell('hat_pompom', (.64, 1.44, -.07), (.10, .10, .10), K_CREAM)
    # 금색 별: 모자 앞면에 큰 별 하나 + 작은 별 몇 개 (모자 표면에 붙게 앞면 바로 위에)
    def star(name, cx, cy, cz, r, normal_tilt=0):
        pts = [(cx + (r if i % 2 == 0 else r * .45) * math.sin(math.pi * i / 5), cy + (r if i % 2 == 0 else r * .45) * math.cos(math.pi * i / 5), cz) for i in range(10)]
        ring = [(cx, cy, cz + .004)] + pts
        ids = []
        for i in range(10): ids += [0, 1 + i, 1 + (i + 1) % 10, 0, 1 + (i + 1) % 10, 1 + i]
        p.mesh(name, (ring, [(0, 0, 1)] * len(ring), ids), color=K_STAR)
    star('hat_star', 0, 1.54, .34, .085)
    for x, y, z, r in [(-.19, 1.62, .25, .03), (.17, 1.70, .21, .026), (-.05, 1.75, .17, .022), (.32, 1.75, .14, .022)]: star('hat_star', x, y, z, r)

    # 비버 — 분홍 비버: 그림처럼 크림색 배·귀 안쪽, 작은 앞니 두 개, 진한 발끝, 격자무늬 넓적 꼬리
    p = pets['beaver']; recolor(p, {'C97A4E': 'DF99B2', 'F2B48C': 'F1C7D0', '7A4630': 'B06C87'}); named(p, 'nose', '65304E')
    PINK, CREAM, TOE, TAIL, TAIL_LINE = 'DF99B2', 'FCEADB', '7E3F55', 'B9607E', 'D88AA3'
    def hexmix(a, b, t): return ''.join(f'{round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * t):02X}' for i in (0, 2, 4))
    # 배: 몸통 앞면 아래쪽에 크림색 둥근 무늬를 몸통 표면에 직접 칠함 (붙인 판이 아니라 뜨지 않음)
    def beaver_paint(q):
        x, y, z = q
        if z < .30: return PINK
        d = math.sqrt((x / .30) ** 2 + ((y - .43) / .165) ** 2)
        return hexmix(PINK, CREAM, min(1, max(0, (1 - d) / .10 + .5)))
    p.parts[0]['geo'] = g.boxmesh((1.12, 1.12, 1.0), .28, 24); p.parts[0]['color'] = 'FFFFFF'; p.parts[0]['paint'] = beaver_paint
    # 앞니: 작고 동그스름한 흰 이빨 두 개 (주둥이 아래로 살짝)
    drop(p, 'tooth')
    for sx in (-1, 1): p.box('tooth', (sx * .042, .505, g.Pet.FRONT + .075), (.07, .10, .035), 'FFFFFF', .025)
    # 귀 안쪽: 귀와 같은 모양의 작은 크림색 타원을 귀 앞면으로 살짝 내밀어 귀 표면에 딱 붙어 보이게
    for sx in (-1, 1): p.ell('ear_inner_' + str(sx), (sx * .36, 1.355, .14), (.078, .078, .048), CREAM)
    # 발끝: 발 아래쪽 앞부분을 진한 색으로 칠함 (발톱 느낌) — 걸을 때도 발과 함께 움직임
    def toe_paint(q):
        x, y, z = q
        return TOE if y < .075 else hexmix(TOE, PINK, min(1, (y - .075) / .02))
    for part in p.parts:
        if part['name'].startswith('foot_'):
            part['geo'] = g.boxmesh((.28, .44, .28), .12, 10); part['color'] = 'FFFFFF'; part['paint'] = toe_paint
    # 꼬리: 넓적한 노 모양(앞뒤로 얇음) + 격자무늬 선, 몸 뒤에 세워 살짝 뒤로 눕힘
    drop(p, 'paddle_tail')
    tilt = g.quat((1, 0, 0), -.22)
    W, H, T, cy, cz = .36, .46, .10, 1.02, -.62
    oval = [(W * math.cos(t), H * math.sin(t), 0) for t in np.linspace(0, math.tau, 40, endpoint=False)]
    p.mesh('paddle_tail', g.prism(oval, .05, T), (0, cy, cz), TAIL, rot=tilt)
    # 격자무늬: 대각선 두 방향 선을 꼬리 앞뒤 면에 얇게 (타원 안쪽만)
    def rot_pt(v):   # 꼬리 기울기 적용
        c, s_ = math.cos(-.22), math.sin(-.22)
        x, y, z = v; return (x, cy + y * c - z * s_, cz + y * s_ + z * c)
    for face in (1, -1):
        zf = face * (T / 2 + .006)
        for d in (1, -1):
            for k in np.linspace(-.55, .55, 6):
                # 직선 y = d·x + k 이 타원(조금 안쪽)과 만나는 두 점 사이만 선으로
                a_, b_ = W - .06, H - .06
                A = 1 / a_ ** 2 + 1 / b_ ** 2; B = 2 * d * k / b_ ** 2; C = k * k / b_ ** 2 - 1
                disc = B * B - 4 * A * C
                if disc <= 0: continue
                x1, x2 = (-B - math.sqrt(disc)) / (2 * A), (-B + math.sqrt(disc)) / (2 * A)
                p.path('tail_hatch', [rot_pt((x1, d * x1 + k, zf)), rot_pt((x2, d * x2 + k, zf))], [.011, .011], TAIL_LINE)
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

    # 애벌레 — 노란 애벌레 (노란 몸·두꺼운 주황 줄·더듬이 하나·볼터치) — 그림처럼 다시: 주황 줄 하나를 몸에 칠함(띠 상자 없음),
    #   엉덩이 면은 몸통색. 굵은 더듬이·눈썹·볼터치
    p = pets['caterpillar']; drop(p, 'antenna', 'yellow_back'); recolor(p, {'2FA265': 'EEC62E'})
    C_Y, C_O, C_LINE = 'EEC62E', 'EC8E2C', 'F7D55A'
    def cmix(a, b, t): return ''.join(f'{round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * t):02X}' for i in (0, 2, 4))
    def csoft(d, w=.012): return min(1, max(0, d / w + .5))
    def cat_paint(q):
        x, y, z = q
        if z < -.47: return C_Y                                  # 엉덩이 면은 몸통색
        return cmix(C_Y, C_O, csoft(min(z + .36, .04 - z)))      # 꿀벌처럼 몸을 한 바퀴 두르는 두꺼운 주황 줄 하나 (z -.36~.04, 더듬이 쪽으로)
    p.parts[0]['geo'] = g.boxmesh((1.12, 1.12, 1.0), .28, 28); p.parts[0]['color'] = 'FFFFFF'; p.parts[0]['paint'] = cat_paint
    # 더듬이: 굵고 앞으로 휘게, 끝에 주황 구슬
    p.path('single_antenna', [(0, 1.32, .18), (.01, 1.56, .20), (.08, 1.70, .22), (.17, 1.74, .20)], [.05, .04, .032, .026], 'EBC42C')
    p.ell('antenna_bead', (.18, 1.74, .20), (.07, .07, .07), 'E8742B')
    # 눈썹 + 볼터치
    for s_ in (-1, 1):
        p.path('eyebrow', [(s_ * .33, 1.08, .505), (s_ * .24, 1.12, .51), (s_ * .15, 1.10, .505)], [.016, .018, .014], '6B3A22')
        p.ell('cheek_blush', (s_ * .37, .72, .50), (.075, .045, .012), 'F09A6A')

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
    # 판다: 그림처럼 다시 — 작은 삿갓(귀가 옆으로 보임) + 몸에 딱 붙인 크림색 도복(앞섶 V) + 빨간 허리띠와 리본 매듭
    panda_skin()
    gumiho_skin()
    print('done', len(list(OUT.glob('*.glb'))))
