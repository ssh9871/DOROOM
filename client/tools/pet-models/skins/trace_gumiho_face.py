"""흑구미호 스킨 얼굴 무늬 따기: 스킨 그림(pet-gumiho.png)의 얼굴을 펫 얼굴 좌표로 옮겨 색 영역 윤곽(다각형)을 뽑아
gumiho_face.json 으로 저장한다. build_v2.py 의 gumiho_skin() 이 이 다각형들을 얼굴 면에 얇은 막으로 붙인다.
사용: python3 trace_gumiho_face.py <스킨그림 png>"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from PIL import Image

SX, SY, X0, NY = 640, 516, 627, 845          # 그림 픽셀 → 얼굴 좌표 (코 y .74 기준)
R = .0015                                    # 얼굴 좌표 한 칸 크기
XR, YR = (-.50, .50), (.70, 1.15)
# 펫 얼굴은 그림보다 이마가 길어서, 눈 위쪽은 세로로 늘려 맞춤 (펫 y .90~1.20 ↔ 그림 y .90~1.12)
def concept_y(y): return np.where(y > .90, .90 + (y - .90) * (.22 / .30), y)

def main(src):
    c = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
    xs = np.arange(XR[0], XR[1] + 1e-9, R); ys = np.arange(YR[1], YR[0] - 1e-9, -R)   # 위→아래
    PX = (X0 + xs * SX); PY = (NY - (concept_y(ys) - .74) * SY)
    mapx, mapy = np.meshgrid(PX.astype(np.float32), PY.astype(np.float32))
    img = cv2.remap(c, mapx, mapy, cv2.INTER_LINEAR)
    img = cv2.GaussianBlur(img, (0, 0), 1.2)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]; lum = (r + g + b) / 3
    lav = (b > r + 8) & (b > 140)
    mauve = (r > g + 22) & (lum < 170) & ~lav
    X, Y = np.meshgrid(xs, ys)
    dark = (lum <= 95) & ~lav & ~mauve
    keep = (np.abs(X) < .50) & ~((np.abs(X) < .27) & (Y < .80)) & (Y > .78)    # 얼굴 가장자리·주둥이·턱 아래는 빼고
    out = {}
    def runs(m):
        # 열(가로 .003 간격)마다 칠할 세로 구간 [y아래, y위] 목록 — 그대로 가는 띠로 붙이면 모양이 정확함
        m = m & keep; res = []
        for j in range(0, m.shape[1] - 1, 2):
            col = m[:, j] | m[:, j + 1]; segs = []; i = 0
            while i < len(col):
                if not col[i]: i += 1; continue
                i0 = i
                while i + 1 < len(col) and col[i + 1]: i += 1
                segs.append([round(float(ys[i] - R / 2), 4), round(float(ys[i0] + R / 2), 4)]); i += 1
            if segs: res.append([round(float(xs[j] - R / 2), 4), round(float(xs[j] + 1.5 * R), 4), segs])
        return res
    def polys(m, minarea=6):
        m = (m & keep).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        res = []
        for cc in cs:
            if cv2.contourArea(cc) < minarea: continue
            cc = cv2.approxPolyDP(cc, 1.0, True)[:, 0, :]
            res.append([[round(float(xs[0] + p[0] * R), 4), round(float(ys[0] - p[1] * R), 4)] for p in cc])
        return res
    lav_fill = cv2.morphologyEx(lav.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool)
    from scipy.ndimage import binary_fill_holes
    light = ~dark & ~lav & ~mauve & (b >= r - 3)        # 밝은 털은 푸르스름한 회색 (머리띠 은색은 빼고)
    light_c = cv2.morphologyEx((light & keep).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)).astype(bool)   # 가는 띠 조각은 없앰
    from scipy.ndimage import label
    lab, nlab = label(light_c); sizes = np.bincount(lab.ravel()); big = np.zeros_like(light_c)
    for k in range(1, nlab + 1):
        if sizes[k] > 400: big |= lab == k
    big = cv2.morphologyEx(big.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)   # 그림의 면 경계선(가는 어두운 줄)은 메움
    big = binary_fill_holes(big)                                          # 눈·볼 무늬 자리 구멍은 메움 (눈은 build 에서 따로 그림)
    out['light_runs'] = runs(big)                                        # 밝은 털 (이마 바탕은 짙은 색)
    out['light'] = polys(light_c, 400)
    inside = binary_fill_holes(light_c | lav_fill | mauve)
    out['dark'] = polys(dark & inside, 150)                               # 밝은 털 안의 짙은 부분 (아이라인 등)
    out['lavender'] = polys(lav_fill)
    out['mauve'] = polys(mauve)
    out['mauve_runs'] = runs(cv2.morphologyEx(mauve.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool) & (Y > .95) & (Y < 1.2))
    out['pupil'] = polys(dark & lav_fill, 2)
    Path(__file__).with_name('gumiho_face.json').write_text(json.dumps(out))
    print({k: len(v) for k, v in out.items()})

if __name__ == '__main__':
    main(sys.argv[1])
