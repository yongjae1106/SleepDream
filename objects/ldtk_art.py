# LDtk 맵 땅 그림 (2026-12-04): 칸마다 타일을 붙이지 않고, 맵을 불러올 때 땅 전체 모양을 한 장으로 미리 그린다.
#   1. 칠한 칸과 비탈을 합쳐 땅 모양 하나 (도트 단위, 1 칸 = 16 도트), 모서리를 둥글게 다듬는다
#   2. 땅 속은 거의 검은색 한 가지 (던그리드·참고 그림처럼)
#   3. 가장자리를 따라 끊김 없는 띠: 위를 향한 면은 풀(작은 풀잎이 위로 삐죽), 옆·아래는 흙 테두리
#      색과 흙 질감은 그 층 타일셋(resource/tiles/<folder>/<재질>_wang.png)에서 가져온다
#   4. 2배(2px 도트)로 키워 조각(512px)으로 나눠 pico2d 그림으로
# 비탈도 같은 모양 안에 들어가 평지와 매끄럽게 이어진다.
import os
import tempfile

import numpy as np

D = 16                       # 칸 하나의 도트 수 (게임에서 2배 = 32px 칸)
CHUNK = 512                  # 미리 그린 그림 조각 크기 (px)

# 재질별 색 (구름 정원). 다른 층은 그 층 재질로 따로 정한다
PALETTES = {
    'ldtk_cloud': {
        'inner': (14, 11, 22),            # 땅 속
        'inner_rim': (34, 24, 50),        # 흙 띠와 속 사이 선
        'outline': (79, 58, 133),         # 바깥 외곽선
        'grass': [(176, 229, 121), (134, 206, 129), (134, 212, 122)],   # 풀 윗줄 (밝게)
        'grass_mid': [(116, 170, 118), (111, 152, 119)],
        'grass_dark': (87, 114, 122),
        'flower': (249, 237, 156),
        'dirt_tile': 'earth_wang',        # 흙 질감: 이 그림의 다 땅 타일(0번)
    },
}
GRASS_ROWS = 3               # 위를 향한 면: 풀 줄 수
DIRT_TOP = 3                 # 풀 아래 흙 띠
DIRT_SIDE = 3                # 옆·아래 면의 흙 띠
ROUND = 2                    # 모서리 둥글게 (상자 흐림 반지름, 도트)


def _hash(a, b, k=0):
    """정수 배열 두 개 -> 0~1 고정 난수 (같은 맵은 늘 같은 무늬)"""
    v = np.sin(a * 12.9898 + b * 78.233 + k * 37.719) * 43758.5453
    return v - np.floor(v)


def _box_blur(m, r):
    """numpy 만으로 상자 흐림 (반지름 r): 누적합"""
    p = np.pad(m.astype(np.float32), r, mode='edge')
    c = p.cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    k = 2 * r + 1
    h, w = m.shape
    s = c[k:k + h, k:k + w] - c[0:h, k:k + w] - c[k:k + h, 0:w] + c[0:h, 0:w]
    return s / (k * k)


def shape(rows):
    """칸 지도 (위 줄부터) -> 땅 모양 (도트, 위가 0). 땅 e·떠 있는 땅 E·비탈 / \\ 을 합친다"""
    nr, nc = len(rows), len(rows[0])
    m = np.zeros((nr * D, nc * D), bool)
    yy, xx = np.mgrid[0:D, 0:D]
    up = yy >= D - 1 - xx                     # '/' 오른쪽으로 오르는 비탈: 왼쪽 아래 삼각형
    down = yy >= xx                           # '\' 왼쪽으로 오르는 비탈
    for r, ln in enumerate(rows):
        for i, ch in enumerate(ln):
            if ch in 'eE':
                m[r * D:(r + 1) * D, i * D:(i + 1) * D] = True
            elif ch == '/':
                m[r * D:(r + 1) * D, i * D:(i + 1) * D] = up
            elif ch == chr(92):
                m[r * D:(r + 1) * D, i * D:(i + 1) * D] = down
    return m


def render(rows, folder):
    """칸 지도 -> 땅 그림 (도트 RGBA 배열, 위가 0)"""
    from PIL import Image
    pal = PALETTES.get(folder, PALETTES['ldtk_cloud'])
    m0 = shape(rows)
    H, W = m0.shape
    # 아래쪽 맵 바깥은 땅으로 이어지게 (바닥이 둥글게 깎이지 않게): 흐리기 전에 아래로 늘렸다가 자른다
    pad = ROUND + 2
    ext = np.concatenate([m0, np.repeat(m0[-1:], pad, 0)], 0)
    ext = np.pad(ext, ((0, 0), (pad, pad)), mode='edge')
    m = _box_blur(ext, ROUND) >= 0.5
    m = m[:H, pad:pad + W]
    # 하늘까지 거리 (4방향, 최대 몇 도트까지만)
    LIM = GRASS_ROWS + DIRT_TOP + 2
    dist = np.where(m, LIM + 1, 0).astype(np.int16)
    cur = m.copy()
    for k in range(1, LIM + 1):
        p = np.pad(cur, 1, constant_values=False)
        p[-1, :] = True                       # 맵 아래 바깥은 땅
        nb = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        edge = cur & ~nb
        dist[edge] = k
        cur = cur & nb
    # 위가 하늘인 정도: 이 점 위로 1~(GRASS_ROWS+DIRT_TOP) 도트 안에 하늘이 있으면 '윗면'
    air = ~m
    top_k = np.full(m.shape, 99, np.int16)    # 위로 몇 도트 올라가면 하늘인가
    for k in range(GRASS_ROWS + DIRT_TOP, 0, -1):
        above = np.zeros_like(air)
        above[k:] = air[:-k]
        top_k[m & above] = k
    out = np.zeros((H, W, 4), np.uint8)
    out[m] = pal['inner'] + (255,)
    yy, xx = np.mgrid[0:H, 0:W]
    # 흙 질감: 타일셋의 다 땅 타일을 깔아서
    tile = np.asarray(Image.open(os.path.join(TILE_DIR(), folder, pal['dirt_tile'] + '.png')).convert('RGBA'))[0:16, 0:16, :3]
    dirt = tile[yy % 16, xx % 16]
    noise = _hash(xx, yy)
    # 옆·아래 띠: 외곽선 + 흙 + 속과 사이 선
    side_band = m & (dist <= DIRT_SIDE + 1)
    out[side_band & (dist >= 2)] = np.concatenate([dirt[side_band & (dist >= 2)],
                                                   np.full(((side_band & (dist >= 2)).sum(), 1), 255, np.uint8)], 1)
    out[m & (dist == DIRT_SIDE + 2)] = pal['inner_rim'] + (255,)
    out[m & (dist == 1)] = pal['outline'] + (255,)
    # 윗면 띠: 풀 3줄 + 흙 + 속과 사이 선 (옆 띠 위에 덮음)
    topband = m & (top_k <= GRASS_ROWS + DIRT_TOP)
    g1 = topband & (top_k == 1)
    gm = topband & (top_k == 2)
    gd = topband & (top_k == 3)
    dt = topband & (top_k > GRASS_ROWS)
    out[dt] = np.concatenate([dirt[dt], np.full((dt.sum(), 1), 255, np.uint8)], 1)
    for sel, cols in ((g1, pal['grass']), (gm, pal['grass_mid'])):
        idx = (noise[sel] * len(cols)).astype(int) % len(cols)
        out[sel, :3] = np.array(cols, np.uint8)[idx]
        out[sel, 3] = 255
    out[gd] = pal['grass_dark'] + (255,)
    below_top = m & (top_k == 99) & (dist == DIRT_SIDE + 2)
    out[below_top] = pal['inner_rim'] + (255,)
    rim_under_dirt = m & (top_k == 99) & np.roll(dt, 1, 0)
    out[rim_under_dirt] = pal['inner_rim'] + (255,)
    # 풀잎: 윗면 위 하늘에 1~3 도트 (열마다 고정 난수), 가끔 작은 꽃
    surf = m & (top_k == 1)
    ys, xs = np.nonzero(surf)
    h = (_hash(xs, ys, 3) * 4).astype(int) - 1          # -1~2 : 0 이하는 풀잎 없음
    for k in range(1, 4):
        sel = h >= k
        yk = ys[sel] - k
        ok = yk >= 0
        yk, xk = yk[ok], xs[sel][ok]
        free = out[yk, xk, 3] == 0
        cols = np.array(pal['grass'], np.uint8)[(_hash(xk, yk, 5) * 3).astype(int) % 3]
        out[yk[free], xk[free], :3] = cols[free]
        out[yk[free], xk[free], 3] = 255
    fl = (_hash(xs, ys, 9) > 0.985) & (ys >= 2)
    out[ys[fl] - 2, xs[fl], :3] = pal['flower']
    out[ys[fl] - 2, xs[fl], 3] = 255
    return out


def TILE_DIR():
    import config
    return os.path.join(config.RESOURCE_DIR, 'tiles')


_n = [0]


def chunks(rows, folder):
    """미리 그린 땅 그림을 2배로 키워 조각으로: [(월드 x 왼쪽, 월드 y 아래, pico2d 그림)]"""
    from PIL import Image
    from pico2d import load_image
    art = render(rows, folder)
    big = Image.fromarray(art).resize((art.shape[1] * 2, art.shape[0] * 2), Image.NEAREST)
    Wp, Hp = big.size
    out = []
    _n[0] += 1
    for top in range(0, Hp, CHUNK):
        for left in range(0, Wp, CHUNK):
            piece = big.crop((left, top, min(Wp, left + CHUNK), min(Hp, top + CHUNK)))
            if piece.getbbox() is None:
                continue
            path = os.path.join(tempfile.gettempdir(), f'sleepdream_land_{_n[0] % 4}_{top}_{left}.png')
            piece.save(path, compress_level=1)
            out.append((left, Hp - (top + piece.size[1]), load_image(path)))
    return out
