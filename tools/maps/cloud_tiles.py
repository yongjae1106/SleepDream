"""구름 정원 땅 그림을 PixelLab 타일셋(흙·돌, 32 도트 타일)으로 깐다 (2026-12-02, 사용자: "PixelLab 으로 처음부터").

    python tools/maps/cloud_tiles.py [방]     # 방: cloud(기본) star clock water -> resource/tiles/<폴더>/land_<줄>_<칸>.png + land.json

- 1 도트 = 게임 2px. 지도 한 칸 = 20 도트, 타일 = 32 도트라 칸 격자에 타일을 맞추지 않고,
  땅 경계(윗면·옆면·아랫면)마다 경계선이 타일 한가운데(16 도트)에 오게 가장자리 타일을 놓는다.
  가로로 잇는 윗면 띠는 덩어리 왼쪽 끝을 기준으로 32 도트마다 반복 (그림을 늘이거나 줄이지 않는다).
- 흙 속은 기본 타일과 변형 3개(PixelLab inpaint 로 가장자리를 원본과 같게 만든 것)를 섞는다.
- 비탈(/, \\) 은 흙으로만 채워 두고 자리를 slopes.json 에 남긴다: PixelLab inpaint 로 그 자리만 새로 그린다.
"""
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CELL, T = 20, 32                   # 지도 한 칸, 타일 (도트)
CHUNK = 800                        # 게임에 넣는 땅 그림 조각 크기 (px)

# 방마다: 칸 지도, PixelLab 원본 폴더, 게임 그림 폴더, 재질 1·2 타일셋 이름, 재질 1 흙 속 변형
ROOMS = {
    'cloud': dict(map='cloud_b', src='cloud', out='cloud_garden', tiles=('dirt', 'stone'),
                  vars=('dirt_var1', 'dirt_var2', 'dirt_var3'), h=1140),
    'star': dict(map='star_b', src='star', out='star_b', tiles=('wood', 'stone'), vars=()),
    'clock': dict(map='clock_b', src='clock', out='clock_b', tiles=('floor', 'brass'), vars=()),
    'water': dict(map='water_b', src='water', out='water_b', tiles=('water', 'furniture'), vars=()),
}
ROOM = SRC = OUT = MAP = H = None


def configure(name):
    """이 모듈의 대상 방을 바꾼다 (cloud_inpaint.py 도 이 값을 쓴다)"""
    global ROOM, SRC, OUT, MAP, H
    ROOM = ROOMS[name]
    SRC = ROOT / 'resource/concept/levels' / ROOM['src'] / 'pixellab'
    OUT = ROOT / 'resource/tiles' / ROOM['out']
    MAP = ROOT / 'resource/levels' / (ROOM['map'] + '.txt')
    n_rows = len(MAP.read_text(encoding='utf-8').splitlines())
    H = ROOM.get('h') or n_rows * CELL + 60        # 땅 그림 높이 (도트): 그림 맨 위 = 방 맨 위, 맨 아래 바닥 밑으로 60 도트


configure('cloud')
HALF = T // 2
SLOPE = '/' + chr(92)
MATERIAL = {'e': 1, 'E': 1, 's': 2, 'S': 2}        # 1 흙, 2 돌 (구름 C 와 장치는 따로 그린다)


def load_tileset(name):
    """{(NW, NE, SW, SE 가 땅인가): 32x32 타일}"""
    meta = json.loads((SRC / f'{name}_tileset.json').read_text(encoding='utf-8'))
    sheet = Image.open(SRC / f'{name}_tileset.png').convert('RGBA')
    tiles = {}
    for t in meta['tileset_data']['tiles']:
        c, bb = t['corners'], t['bounding_box']
        key = tuple(c[k] == 'lower' for k in ('NW', 'NE', 'SW', 'SE'))
        tiles[key] = np.array(sheet.crop((bb['x'], bb['y'], bb['x'] + T, bb['y'] + T)))
    return tiles


def read_map():
    rows = MAP.read_text(encoding='utf-8').splitlines()
    return rows, len(rows), len(rows[0])


def masks(rows, n_rows, n_cols):
    """재질 지도(도트 단위)와 비탈 자리"""
    W = n_cols * CELL
    mat = np.zeros((H, W), np.uint8)
    slope = np.zeros((H, W), bool)
    slopes = []
    for j in range(H // CELL + 1):
        src_j = min(j, n_rows - 1)                     # 지도 아래로는 맨 아래 줄 땅이 이어진다
        for i in range(n_cols):
            ch = rows[src_j][i]
            y0, x0 = j * CELL, i * CELL
            if y0 >= H:
                continue
            if ch in MATERIAL:
                mat[y0:y0 + CELL, x0:x0 + CELL] = MATERIAL[ch]
            elif ch in SLOPE and j < n_rows:
                below = rows[min(j + 1, n_rows - 1)][i]
                m = MATERIAL.get(below, 1)
                for dx in range(CELL):
                    top = CELL - 1 - dx if ch == '/' else dx
                    mat[y0 + top:y0 + CELL, x0 + dx] = m
                    slope[y0 + top:y0 + CELL, x0 + dx] = True
                slopes.append((i, j, ch))
    return mat, slope, slopes


def interior(W, variants, seed=7):
    """흙 속: 32 도트 칸마다 기본 또는 변형 (기본이 절반)"""
    rnd = random.Random(seed)
    out = np.zeros((H, W, 4), np.uint8)
    for by in range(0, H, T):
        for bx in range(0, W, T):
            t = variants[0] if rnd.random() < 0.5 else rnd.choice(variants[1:])
            h, w = min(T, H - by), min(T, W - bx)
            out[by:by + h, bx:bx + w] = t[:h, :w]
    return out


def paste(canvas, tile, x, y):
    """타일을 (x, y) 왼쪽 위에 얹는다 (투명한 곳은 그대로)"""
    h, w = tile.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, canvas.shape[1]), min(y + h, canvas.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    t = tile[y0 - y:y1 - y, x0 - x:x1 - x]
    a = t[..., 3:4] > 0
    canvas[y0:y1, x0:x1] = np.where(a, t, canvas[y0:y1, x0:x1])


def runs(line):
    """True 가 이어지는 구간 [(시작, 끝)]"""
    out, start = [], None
    for k, v in enumerate(list(line) + [False]):
        if v and start is None:
            start = k
        elif not v and start is not None:
            out.append((start, k))
            start = None
    return out


def edge_strip(canvas, tiles, horizontal, line_pos, a, b, key_mid, key_start, key_end):
    """경계 한 줄: a~b 구간에 경계선이 line_pos 에 오게 가장자리 타일을 잇는다.
    시작·끝은 모서리 타일, 가운데는 key_mid 타일을 a 기준 32 도트마다 (마지막은 잘라서)"""
    def put(key, p, cut=None):
        t = tiles[key]
        if cut is not None:
            t = t[:, :cut] if horizontal else t[:cut]
        if horizontal:
            paste(canvas, t, p, line_pos - HALF)
        else:
            paste(canvas, t, line_pos - HALF, p)
    p = a + HALF
    while p < b - HALF:
        put(key_mid, p, min(T, b - HALF - p))
        p += T
    if key_start is not None:
        put(key_start, a - HALF)
    if key_end is not None:
        put(key_end, b - HALF)


def build_material(canvas, tiles, solid, slope):
    """한 재질의 가장자리: 옆면 -> 아랫면 -> 윗면 순서 (풀이 맨 위)"""
    Hh, W = solid.shape
    up = np.vstack([np.zeros((1, W), bool), solid[:-1]])
    down = np.vstack([solid[1:], np.zeros((1, W), bool)])
    left = np.hstack([np.zeros((Hh, 1), bool), solid[:, :-1]])
    right = np.hstack([solid[:, 1:], np.zeros((Hh, 1), bool)])
    flat = ~slope
    # 옆면 (세로 경계): 왼쪽 면 = 땅이 오른쪽에 있는 경계
    for x in range(W):
        for a, b in runs(solid[:, x] & ~left[:, x] & flat[:, x]):
            edge_strip(canvas, tiles, False, x, a, b, (False, True, False, True), None, None)
        for a, b in runs(solid[:, x] & ~right[:, x] & flat[:, x]):
            edge_strip(canvas, tiles, False, x + 1, a, b, (True, False, True, False), None, None)
    # 아랫면
    for y in range(Hh):
        for a, b in runs(solid[y] & ~down[y] & flat[y]):
            edge_strip(canvas, tiles, True, y + 1, a, b, (True, True, False, False),
                       None if left[y, a] or (a > 0 and down[y, a - 1]) else (False, True, False, False),
                       None if right[y, b - 1] or (b < W and down[y, b]) else (True, False, False, False))
    # 윗면 (풀). 모서리: 옆이 비었으면 바깥 모서리, 옆에 더 높은 땅(벽)이 있으면 안쪽 모서리
    for y in range(Hh):
        for a, b in runs(solid[y] & ~up[y] & flat[y]):
            if a > 0 and solid[y - 1, a - 1] if y > 0 else False:
                start = (False, True, True, True)          # 왼쪽에 벽: 안쪽 모서리
            elif a > 0 and solid[y, a - 1]:
                start = None                               # 비탈 등으로 이어짐
            else:
                start = (False, False, False, True)
            if b < W and y > 0 and solid[y - 1, b]:
                end = (True, False, True, True)
            elif b < W and solid[y, b]:
                end = None
            else:
                end = (False, False, True, False)
            edge_strip(canvas, tiles, True, y, a, b, (False, False, True, True), start, end)
    # 아래쪽 안쪽 모서리 (위로 솟은 덩어리 밑 등)는 드물어 생략


def build():
    rows, n_rows, n_cols = read_map()
    mat, slope, slopes = masks(rows, n_rows, n_cols)
    W = n_cols * CELL
    first, second = (load_tileset(n) for n in ROOM['tiles'])
    full = (True, True, True, True)
    vars1 = [first[full]] + [np.array(Image.open(SRC / f'{v}.png').convert('RGBA')) for v in ROOM['vars']]
    canvas = np.zeros((H, W, 4), np.uint8)
    fill = {1: interior(W, vars1 if len(vars1) > 1 else vars1 * 2), 2: interior(W, [second[full]] * 2)}
    for m in (1, 2):
        canvas[mat == m] = fill[m][mat == m]
    for m, tiles in ((1, first), (2, second)):
        build_material(canvas, tiles, mat == m, slope)
    img = Image.fromarray(canvas)
    export(img)
    img.save(SRC / 'land_dots.png')
    (SRC / 'slopes.json').write_text(json.dumps(slopes), encoding='utf-8')
    print('땅 그림', img.size, '비탈 칸', len(slopes))


def export(img):
    """도트 그림(1 도트) -> 게임 그림(2px) 을 CHUNK px 조각으로 잘라 OUT/land_<줄>_<칸>.png + land.json.
    조각 (줄 r, 칸 c) 는 방 맨 위에서 r 번째 줄: 게임 좌표로 왼쪽 x = c*CHUNK, 위 y = 방 높이 - r*CHUNK"""
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob('land_*.png'):
        old.unlink()
    big = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
    cols, rows = -(-big.width // CHUNK), -(-big.height // CHUNK)
    for r in range(rows):
        for c in range(cols):
            piece = big.crop((c * CHUNK, r * CHUNK, min((c + 1) * CHUNK, big.width), min((r + 1) * CHUNK, big.height)))
            if piece.getbbox():
                piece.save(OUT / f'land_{r}_{c}.png')
    (OUT / 'land.json').write_text(json.dumps({'chunk': CHUNK, 'cols': cols, 'rows': rows}), encoding='utf-8')


if __name__ == '__main__':
    import sys
    configure(sys.argv[1] if len(sys.argv) > 1 else 'cloud')
    build()
