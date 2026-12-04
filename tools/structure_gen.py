"""큰 구조물 (2026-12-04, docs/맵_개편_기획.md 0단계): 정한 틀(밟는 면 높이 고정)을 격자에 깔고 Codex 가 칠함, 칸대로 읽기.

    python tools/structure_gen.py ref|gen|read <이름>
- 틀의 회색 = 구조물을 칠할 곳, 진한 띠 = 밟는 면 (그 줄 높이를 Codex 가 지킨다). 1 도트 = 2px.
- 결과: resource/structures/<이름>.png + <이름>.json (밟는 면 walks·앞에 그릴 줄 front: 틀 상자 왼쪽 아래 기준 px)
- 작업: resource/concept/structures/<이름>/
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
S, PX = 220, 6                     # 격자 220x220 도트, 그림 1320px
GRAY, DARK, LIGHT = (172, 170, 182), (120, 116, 136), (215, 212, 222)

# 구조물 정의 (도트, 아래가 0): box = (폭, 높이), parts = 회색 사각형 (x0, y0, x1, y1), walks = 밟는 면 (x0, x1, y)
DEFS = {
    'gazebo': {
        'box': (160, 215),
        'parts': [(0, 0, 160, 6),                                  # 돌 바닥
                  (14, 6, 22, 100), (54, 6, 62, 100), (98, 6, 106, 100), (138, 6, 146, 100),   # 1층 기둥
                  (4, 100, 156, 108),                              # 2층 바닥
                  (4, 108, 156, 124),                              # 난간
                  (26, 124, 36, 160), (124, 124, 134, 160),        # 2층 기둥
                  ],
        'roof': (0, 160, 160, 50, 110, 200),                       # 지붕 사다리꼴: 아래 x0..x1 at y0, 위 x2..x3 at y1
        'finial': (74, 200, 86, 215),
        'walks': [(4, 156, 108), (50, 110, 200)],
        'front': [(108, 128), (200, 222)],                         # 주인공 앞에 한 번 더 그리는 줄 (난간): 난간 뒤 바닥에 선 것처럼
        'prompt': """a two-storey "cloud garden" gazebo pavilion for a dreamy sky garden: cream white marble stone with soft
lavender-blue roof tiles, pale moss and a few hanging vines, little cloud puffs around the stone base, round arches between
the ground-floor pillars, a balcony on the first floor with a carved lattice railing, a tiered roof with a flat lookout
terrace on top and a small golden star finial. Muted, soft lo-fi colors matching image 2 (cream stone, pale green moss).""",
    },
}


def work(name):
    return ROOT / 'resource/concept/structures' / name


def layout(name):
    d = DEFS[name]
    bw, bh = d['box']
    ox, oy = (S - bw) // 2, S - 3 - bh              # 그림 속 상자 왼쪽, 위 (도트, 위가 0)
    return d, bw, bh, ox, oy


def template(name):
    """(bh, bw) 틀: 0 = 빈 곳, 1 = 칠할 곳, 2 = 밟는 면"""
    d, bw, bh, _, _ = layout(name)
    m = np.zeros((bh, bw), np.uint8)

    def rect(x0, y0, x1, y1, v=1):
        m[bh - y1:bh - y0, x0:x1] = v
    for p in d['parts']:
        rect(*p)
    x0, y0, x1, y1, x2, x3 = d['roof'][0], d['roof'][1], d['roof'][2], d['roof'][4], d['roof'][3], d['roof'][4]
    rx0, ry0, rx1, tx0, tx1, ry1 = d['roof']
    for y in range(ry0, ry1):
        k = (y - ry0) / (ry1 - ry0)
        a, b = round(rx0 + (tx0 - rx0) * k), round(rx1 + (tx1 - rx1) * k)
        m[bh - 1 - y, a:b] = 1
    rect(*d['finial'])
    for wx0, wx1, wy in d['walks']:
        m[bh - wy, wx0:wx1] = 2                     # 밟는 면 바로 아래 한 줄
    return m


def ref(name):
    w = work(name)
    w.mkdir(parents=True, exist_ok=True)
    d, bw, bh, ox, oy = layout(name)
    y, x = np.mgrid[0:S, 0:S]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    m = template(name)
    sub = g[oy:oy + bh, ox:ox + bw]
    sub[m == 1] = GRAY
    sub[m == 2] = DARK
    Image.fromarray(g).resize((S * PX, S * PX), Image.NEAREST).save(w / 'ref.png')


def prompt(name):
    d, bw, bh, _, _ = layout(name)
    return f"""Image 1 is a pixel grid: {S}x{S} pixels, every pixel one {PX}x{PX} square. On a green checkerboard sits a flat gray
placeholder silhouette of a large side-view game structure, {bw}x{bh} pixels, standing on the bottom. The darker gray
lines mark the WALKABLE floors (the player stands on top of them): keep each walkable top surface exactly on that row
and as wide as marked.
Image 2 shows the game's ground art: match its pixel style, outline and colors. Image 3 shows the character art style.

Repaint the placeholder as {d['prompt']}

- Side view, flat front, the walkable floors clearly readable as flat ledges.
- Keep the overall silhouette, size and position of the placeholder; details may round off corners and add small
  ornaments, vines and cloud puffs, but stay within about 4 pixels of the gray shape.
- Colored (not black) outline, 3-4 step shading, few colors.

Rules: keep the green checkerboard everywhere outside the structure (including between pillars and under arches).
Pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text. No green in the structure except pale moss (pale yellow-green, not checker green).
"""


def gen(name):
    out = work(name) / 'gen.png'
    if not out.exists():
        fs.sg(prompt(name), [work(name) / 'ref.png', work(name) / 'style_ref.png',
                             ROOT / 'resource/concept/player/player_c.png'], out)


def read(name):
    from sprite_gen.frames import extract as ex
    d, bw, bh, ox, oy = layout(name)
    src = Image.open(work(name) / 'gen.png').convert('RGBA')
    pitch = (src.width / S, src.height / S)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGB'))[:S, :S]
    M = 6                                            # 틀 밖으로 나간 장식 여유
    x0, y0 = ox - M, max(0, oy - M)
    crop = dots[y0:oy + bh + 2, x0:ox + bw + M].astype(int)
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    green = np.zeros(crop.shape[:2], bool)
    for c in (ti.G1, ti.G2):
        green |= np.abs(crop - np.array(c)).sum(-1) < 50
    green |= (g > r + 40) & (g > b + 40) & (r < 150)
    gray = (np.abs(crop - np.array(GRAY)).sum(-1) < 20) | (np.abs(crop - np.array(DARK)).sum(-1) < 20)
    alpha = ~(green | gray)
    rgba = np.dstack([crop.astype(np.uint8), np.where(alpha, 255, 0).astype(np.uint8)])
    rgba[~alpha] = 0
    img = Image.fromarray(rgba)
    img.save(work(name) / 'read.png')
    out = ROOT / 'resource/structures'
    out.mkdir(parents=True, exist_ok=True)
    img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(out / f'{name}.png')
    # 그림 왼쪽 아래 기준 px: 틀 상자의 왼쪽 = 그림 왼쪽 + M 도트, 틀 바닥 = 그림 바닥 - 2 도트
    meta = {'image': f'{name}.png', 'box_left': M * 2, 'box_bottom': 2 * 2, 'box_w': bw * 2, 'box_h': bh * 2,
            'walks': [[wx0 * 2, wx1 * 2, wy * 2] for wx0, wx1, wy in d['walks']],
            'front': [[a * 2, b * 2] for a, b in d.get('front', [])]}
    (out / f'{name}.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print('read', name, img.size, meta['walks'])


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    {'ref': ref, 'gen': gen, 'read': read}[cmd](name)
