r"""고정 방 칸 지도를 짜는 공용 도구 (2026-12-02, 구름 정원 방식을 다른 방에도: 길부터 정하고 땅을 얹는다).

글자: .  빈 곳
      e s c   땅 재질 1·2·3 (사방이 막힘)            E S C   떠 있는 땅 (한 방향: 위에만 선다)
      / \     45도 비탈 (재질은 바로 아래 칸)        P 튕김   ~ 꺼지는 발판   H h 좌우로 움직이는 발판과 그 길
      @ 입구   D 출구 문   w 양   g 그림자
좌표: (열 i, 줄 j), j = 0 이 맨 아래 줄. 칸 (i, j) 를 채우면 그 윗면 높이 = j + 1 (칸 단위).
점프 한계 (tools/level_check.py): 오르기 215px(5.4칸), 가로 200px(5칸), 튕김 440px(11칸).
설계 여유: 오르기 4칸·틈 4칸·튕김 10칸 이하. 층 사이를 장치 없이 건너뛰지 못하게 10칸 넘게 띄운다.
"""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BS = chr(92)


class Grid:
    def __init__(self, w, h):
        self.W, self.H = w, h
        self.g = [['.'] * w for _ in range(h)]

    def put(self, i, j, ch):
        if 0 <= i < self.W and 0 <= j < self.H:
            self.g[j][i] = ch

    def rect(self, i1, i2, j1, j2, ch):
        """열 i1~i2, 줄 j1~j2 (양 끝 포함)"""
        for j in range(j1, j2 + 1):
            for i in range(i1, i2 + 1):
                self.put(i, j, ch)

    def ledge(self, i1, i2, top, ch, depth=1):
        """윗면이 top 인 납작한 발판·턱 (두께 depth)"""
        self.rect(i1, i2, top - depth, top - 1, ch)

    def slope_up(self, i, j, n, ch, fill_to):
        """(i, j) 부터 오른쪽으로 n 칸 오르는 비탈 '/' + 그 아래를 fill_to 줄까지 채움"""
        for k in range(n):
            self.put(i + k, j + k, '/')
            self.rect(i + k, i + k, fill_to, j + k - 1, ch)

    def slope_down(self, i, j, n, ch, fill_to):
        """(i, j) 부터 오른쪽으로 n 칸 내려가는 비탈 '\\' (j 가 가장 높은 칸) + 아래 채움"""
        for k in range(n):
            self.put(i + k, j - k, BS)
            self.rect(i + k, i + k, fill_to, j - k - 1, ch)

    def lump(self, i1, i2, top, depth, ch, seed=0, left_wall=False, right_wall=False):
        """떠 있는 덩어리: 윗면(top)은 평평하고 아래는 양 끝으로 갈수록 얕아짐 (아랫면 그림은 나중에 둥글게 다시 그린다)"""
        rnd = random.Random(seed)
        bump = {}
        for i in range(i1, i2 + 1):
            dl = 99 if left_wall else i - i1
            dr = 99 if right_wall else i2 - i
            k = (i - i1) // 3
            if k not in bump:
                bump[k] = rnd.choice((0, 0, -1, 1))
            d = max(1, min(depth + 1, min(depth + bump[k], 1 + min(dl, dr))))
            self.rect(i, i, top - d, top - 1, ch)

    def mover(self, i1, i2, top, width=4, start=None):
        """i1~i2 를 오가는 움직이는 발판 (윗면 top, 폭 width 칸)"""
        self.rect(i1, i2, top - 1, top - 1, 'h')
        s = i1 if start is None else start
        self.rect(s, s + width - 1, top - 1, top - 1, 'H')

    def save(self, name):
        out = ROOT / 'resource' / 'levels' / f'{name}.txt'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text('\n'.join(''.join(row) for row in reversed(self.g)) + '\n', encoding='utf-8')
        return out


def check(name):
    """입구에서 출구·모든 면에 갈 수 있나 -> (출구 OK, 못 가는 면 [(x1, x2, y)])"""
    sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
    from objects import level
    import level_check as lc
    ok, lost = lc.check(level.load_map(name))
    return ok, [(round(a), round(b), round(c)) for a, b, c, _ in lost]


def plan(name, route, labels, out, cell=14):
    """빈 칸 지도 그림: 재질별 색, 장치, 몬스터, 의도한 길(빨간 선)과 이름표. route/labels 는 (열, 윗면 칸)"""
    from PIL import Image, ImageDraw, ImageFont
    rows = (ROOT / 'resource' / 'levels' / f'{name}.txt').read_text(encoding='utf-8').splitlines()
    C, H, W = cell, len(rows), len(rows[0])
    col = {'e': (176, 112, 104), 'E': (205, 150, 125), 's': (175, 165, 150), 'S': (228, 214, 188),
           'c': (235, 235, 245), 'C': (250, 250, 255), '~': (190, 180, 215), 'P': (255, 150, 190),
           'H': (120, 170, 90), 'h': (175, 205, 155), 'D': (120, 90, 170), '@': (255, 220, 80),
           'w': (255, 255, 255), 'g': (70, 50, 110)}
    img = Image.new('RGB', (W * C, H * C), (178, 190, 240))
    d = ImageDraw.Draw(img)
    for i in range(0, W * C, C * 5):
        d.line([(i, 0), (i, H * C)], fill=(165, 175, 228))
    for j in range(0, H * C, C * 5):
        d.line([(0, j), (W * C, j)], fill=(165, 175, 228))
    for r, ln in enumerate(rows):
        for i, ch in enumerate(ln):
            if ch == '.':
                continue
            x, y = i * C, r * C
            if ch in ('/', BS):
                tri = [(x, y + C), (x + C, y), (x + C, y + C)] if ch == '/' else [(x, y), (x + C, y + C), (x, y + C)]
                d.polygon(tri, fill=(176, 112, 104))
                d.line(tri[:2], fill=(90, 150, 60), width=3)
            elif ch in 'wg@D':
                d.ellipse([x + 1, y + 1, x + C - 1, y + C - 1], fill=col[ch], outline=(40, 30, 60))
            else:
                d.rectangle([x, y, x + C - 1, y + C - 1], fill=col.get(ch, (255, 0, 0)))
    pts = [(i * C + C // 2, (H - t) * C - C // 2) for i, t in route]
    d.line(pts, fill=(255, 70, 70), width=3)
    for p in pts:
        d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=(255, 70, 70))
    try:
        f = ImageFont.truetype('malgun.ttf', 18)
    except OSError:
        f = None
    for txt, (i, t) in labels:
        d.text((i * C, (H - t) * C), txt, fill=(30, 20, 60), font=f)
    img.save(out)
    return img.size
