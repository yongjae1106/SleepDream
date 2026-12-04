# 땅 그림 (2026-12-04): 풀·흙 땅을 맵 모양 그대로 한 장으로 그린다. 맵 제작 툴과 게임이 함께 쓴다.
#
# 이음새: 무늬는 모두 월드 도트 좌표의 정확한 주기 함수 (흙 64 도트, 풀 64 도트 주기)라 어디서 잇든 끊기지 않고,
#         땅 모양(평지·벽·천장·비탈·떠 있는 땅)을 먼저 만든 뒤 무늬를 입혀 모서리·비탈에서도 띠가 한 줄로 이어진다.
# 컨셉: 두툼한 밝은 풀 (위로 삐죽한 풀잎 다발, 아래 가장자리는 들쭉날쭉), 그 아래 어두운 남색 흙,
#       흙 속에는 더 어두운 잎사귀·덩굴 실루엣 무늬. 1 도트 = 2px (캐릭터와 같은 도트), 칸 = 16 도트 = 32px.
import math

import numpy as np

D = 16                        # 칸 하나의 도트 수

THEMES = {
    'grass': {
        # 풀 (밝은 것부터)
        'grass': [(196, 240, 104), (150, 222, 82), (104, 196, 70), (70, 160, 66), (46, 120, 66), (30, 86, 64)],
        'grass_tip': (222, 248, 150),
        'flower': [(250, 236, 160), (240, 170, 190)],
        # 흙
        'dirt': (36, 44, 74),         # 흙 바탕
        'dirt_dark': (26, 32, 56),    # 잎사귀 실루엣
        'dirt_deep': (18, 22, 40),    # 아주 깊은 곳 (띠보다 안쪽)
        'dirt_light': (48, 58, 92),   # 작은 점·결
        'edge': (14, 16, 30),         # 벽·천장 외곽선
        'shadow': (22, 28, 50),       # 풀 바로 아래 그늘
    },
}
GRASS_DEPTH = 11              # 풀 띠 두께 (도트, 들쭉날쭉 ±3)
ROUND = 2                     # 모서리 둥글게
P = 64                        # 무늬 주기 (도트): 이 값의 배수로 되풀이 -> 이음새 없음


def _h(x, y, k=0):
    """정수 좌표 -> 0~1 고정 난수. 주기 P 로 감싸서 되풀이 (이음새 없음)"""
    x, y = np.mod(x, P), np.mod(y, P)
    v = np.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453
    return v - np.floor(v)


def _wave(x, k, amp):
    """주기 P 인 부드러운 물결 (정수 진동수만 써서 정확히 되풀이)"""
    t = 2 * math.pi * x / P
    return amp * (0.55 * np.sin(t * 1 + k) + 0.3 * np.sin(t * 3 + 2 * k) + 0.15 * np.sin(t * 5 + 3 * k))


def _box_blur(m, r):
    p = np.pad(m.astype(np.float32), r, mode='edge')
    c = np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    k = 2 * r + 1
    h, w = m.shape
    return (c[k:k + h, k:k + w] - c[0:h, k:k + w] - c[k:k + h, 0:w] + c[0:h, 0:w]) / (k * k)


def shape(rows):
    """칸 지도 (위 줄부터 글자) -> 땅 모양 (도트, 위가 0). 땅 e·떠 있는 땅 E·비탈 / \\"""
    nr, nc = len(rows), len(rows[0])
    m = np.zeros((nr * D, nc * D), bool)
    yy, xx = np.mgrid[0:D, 0:D]
    up, down = yy >= D - 1 - xx, yy >= xx
    for r, ln in enumerate(rows):
        for i, ch in enumerate(ln):
            sl = (slice(r * D, (r + 1) * D), slice(i * D, (i + 1) * D))
            if ch in 'eE':
                m[sl] = True
            elif ch == '/':
                m[sl] = up
            elif ch == chr(92):
                m[sl] = down
    return m


def _dirt(xx, yy, th):
    """흙 무늬 (주기 P): 바탕 + 어두운 잎사귀·덩굴 실루엣 + 작은 밝은 점"""
    out = np.empty(xx.shape + (3,), np.uint8)
    out[:] = th['dirt']
    # 잎사귀: 주기 안에 고정된 몇 군데의 타원 잎 (각도 다르게), 줄기로 이어짐
    leaf = np.zeros(xx.shape, bool)
    X, Y = np.mod(xx, P).astype(np.float32), np.mod(yy, P).astype(np.float32)
    for k, (cx, cy, rx, ry, a) in enumerate(((10, 14, 6, 3, 0.6), (34, 8, 5, 2.5, -0.5), (52, 26, 7, 3, 0.9),
                                              (22, 40, 6, 3, -0.8), (46, 52, 5, 2.5, 0.3), (6, 56, 4, 2, -0.2),
                                              (58, 4, 4, 2, 1.2), (30, 26, 3, 1.5, 0.0))):
        for ox in (-P, 0, P):                   # 주기 경계를 넘는 잎도 이어지게
            for oy in (-P, 0, P):
                dx, dy = X - (cx + ox), Y - (cy + oy)
                u = dx * math.cos(a) + dy * math.sin(a)
                v = -dx * math.sin(a) + dy * math.cos(a)
                leaf |= (u / rx) ** 2 + (v / ry) ** 2 <= 1
    # 덩굴 줄기: 주기 P 의 사인 곡선 두 줄
    stem1 = np.abs(Y - (32 + 10 * np.sin(2 * math.pi * X / P))) < 0.8
    stem2 = np.abs(X - (40 + 8 * np.sin(2 * math.pi * Y / P * 2 + 1))) < 0.7
    out[leaf | stem1 | stem2] = th['dirt_dark']
    specks = _h(xx, yy, 7) > 0.975
    out[specks & ~leaf] = th['dirt_light']
    return out


def render(rows, theme='grass'):
    """칸 지도 -> 땅 그림 (도트 RGBA, 위가 0). 아래쪽 맵 바깥은 땅으로 이어진다고 본다"""
    th = THEMES[theme]
    m0 = shape(rows)
    H, W = m0.shape
    pad = ROUND + 2
    ext = np.concatenate([m0, np.repeat(m0[-1:], pad, 0)], 0)
    ext = np.pad(ext, ((0, 0), (pad, pad)), mode='edge')
    m = (_box_blur(ext, ROUND) >= 0.5)[:H, pad:pad + W]
    air = ~m
    yy, xx = np.mgrid[0:H, 0:W]
    out = np.zeros((H, W, 4), np.uint8)
    # 흙 (주기 무늬)
    dirt = _dirt(xx, yy, th)
    out[m, :3] = dirt[m]
    out[m, 3] = 255
    # 하늘까지 거리 (4방향): 벽·천장 외곽선과 깊은 곳
    LIM = 14
    dist = np.where(m, LIM + 1, 0).astype(np.int16)
    cur = m.copy()
    for k in range(1, LIM + 1):
        p = np.pad(cur, 1, constant_values=False)
        p[-1, :] = True
        nb = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        dist[cur & ~nb] = k
        cur &= nb
    out[m & (dist == 1)] = th['edge'] + (255,)
    # 위로 몇 도트 올라가면 하늘인가 (윗면 = 풀)
    top_k = np.full(m.shape, 999, np.int16)
    for k in range(GRASS_DEPTH + 6, 0, -1):
        above = np.zeros_like(air)
        above[k:] = air[:-k]
        top_k[m & above] = k
    # 풀 띠: 두께가 주기 물결로 들쭉날쭉 (아래 가장자리), 위에서부터 밝은 -> 어두운 풀
    thick = GRASS_DEPTH + np.round(_wave(xx, 1.3, 3.0) + (_h(xx, 0, 2) - 0.5) * 2.0).astype(int)
    grass = m & (top_k <= thick)
    g = th['grass']
    rel = np.clip((top_k - 1) / np.maximum(thick, 1), 0, 0.999)
    shade = (rel * (len(g) - 1)).astype(int)
    # 세로 결: 열마다 풀잎 줄기처럼 한 단계 밝거나 어둡게 (주기 무늬), 군데군데 밝은 점
    streak = np.round((_h(xx, 0, 4) - 0.5) * 2.2).astype(int)
    shade = np.clip(shade + streak - ((_h(xx, yy, 4) > 0.9) & (shade > 0)), 0, len(g) - 1)
    for k in range(len(g)):
        sel = grass & (shade == k)
        out[sel] = g[k] + (255,)
    under = m & (top_k > thick) & (top_k <= thick + 2)            # 풀 바로 아래 그늘
    out[under] = th['shadow'] + (255,)
    # 풀잎 다발: 윗면 위 하늘에 (주기 무늬), 다발마다 2~5 도트, 끝은 밝게
    surf = m & (top_k == 1)
    ys, xs = np.nonzero(surf)
    tuft = (np.sin(2 * math.pi * xs / P * 7 + 0.7) + np.sin(2 * math.pi * xs / P * 11) * 0.6 + 1.6) / 3.2   # 0~1
    hgt = np.round(tuft * 6 + _h(xs, 0, 6) * 2.5).astype(int)          # 풀잎 다발 높이 0~8 도트
    for k in range(1, 10):
        sel = hgt >= k
        yk, xk = ys[sel] - k, xs[sel]
        ok = (yk >= 0) & (out[np.maximum(yk, 0), xk, 3] == 0)
        yk, xk = yk[ok], xk[ok]
        col = np.where((hgt[sel][ok] == k)[:, None], th['grass_tip'], g[1 + (k % 2)])
        out[yk, xk, :3] = col
        out[yk, xk, 3] = 255
    # 가끔 작은 꽃 (주기 무늬)
    fl = (_h(xs, 1, 9) > 0.965)
    fy = ys[fl] - hgt[fl] - 1
    ok = fy >= 0
    cols = np.array(th['flower'], np.uint8)[(_h(xs[fl], 2, 3) * 2).astype(int) % 2]
    out[fy[ok], xs[fl][ok], :3] = cols[ok]
    out[fy[ok], xs[fl][ok], 3] = 255
    # 풀이 벽 쪽으로 살짝 흘러내림: 풀 띠 바로 옆이 하늘인 벽 위쪽 몇 도트에 풀 (주기 무늬로 길이 다르게)
    wall = m & (dist <= 2) & (top_k > thick) & (top_k <= thick + 5)
    drip = wall & (_h(xx, 0, 11) * 5 + thick >= top_k)
    out[drip] = g[3] + (255,)
    return out


def tile_previews(theme='grass'):
    """맵 툴 팔레트용 대표 그림 몇 장 (도트): 평지, 떠 있는 땅, 비탈"""
    B = chr(92)
    shapes = {
        'ground': ['....', '....', 'eeee', 'eeee'],
        'float': ['....', '....', 'EEEE', '....'],
        'slope_up': ['....', '.../', '../e', 'eeee'],
        'slope_down': ['....', B + '...', 'e' + B + '..', 'eeee'],
    }
    return {k: render(v, theme) for k, v in shapes.items()}


CHUNK = 512                   # 게임에서 미리 그린 그림 조각 크기 (px)
_n = [0]


def chunks(rows, theme='grass'):
    """칸 지도 -> 2배로 키운 땅 그림 조각들 [(월드 x 왼쪽, 월드 y 아래, pico2d 그림)] (게임용)"""
    import os
    import tempfile
    from PIL import Image
    from pico2d import load_image
    art = render(rows, theme)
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
