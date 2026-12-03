"""능력치 트리 특수 능력 아이콘 20개 (2026-12-03): 장신구 아이콘과 같은 방식 (정한 격자 위에 Codex, 칸대로 읽기).

    python tools/ability_icons.py ref|gen|read
격자 5x5 (칸 32 도트, 도트 8px), 줄 = 트리(공격·민첩·신속·마법·방어), 칸 = 5·10·20·30점 (다섯째 칸은 비움)
결과: resource/ui/icons/ability_<id>.png (64px). 작업: resource/concept/ability_icons/
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
WORK = ROOT / 'resource/concept/ability_icons'
N, CELL, PX = 5, 32, 8
SAT = float(__import__('os').environ.get('SAT', 0.6))   # 읽을 때 채도 배율 (카드와 맞춰 낮게)
ROWS = [
    ('atk', 'red crimson theme', ['a heavy pillow smashing down with an impact star (finishing blow)',
                                  'a cracked red heart with a sword-like glint (fight harder when low on health)',
                                  'a forward-rushing crescent shockwave on the ground',
                                  'a red fang / claw mark with a small skull (hunting instinct after a kill)']),
    ('agi', 'gold yellow theme', ['a quick hand with speed lines (fast attacks)',
                                  'a target bullseye with a small star burst (critical hit stuns)',
                                  'two crossed pillows with motion blur (rapid combo)',
                                  'a glowing golden exclamation spark burst (guaranteed critical)']),
    ('spd', 'mint teal theme', ['a dashing wind gust slicing through (dash damage)',
                                'a small cloud under a jumping shoe (double jump)',
                                'a long arrow-shaped wind trail (longer dash)',
                                'two stacked wind gusts / double chevrons (two dashes)']),
    ('mag', 'violet lilac theme', ['a glowing violet light arrow',
                                   'music notes over a crescent moon (lullaby)',
                                   'a big falling golden star with a comet tail',
                                   'three small rune slots with the third one glowing (extra skill slot)']),
    ('def', 'steel blue theme', ['a soft round dream bubble shield',
                                 'a small shield blocking a hit with a spark (block the first hit)',
                                 'a heart with a bandage holding on (endure once)',
                                 'a shield pushing back with outward shock arrows (knock enemies back)']),
]


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    D = N * CELL
    y, x = np.mgrid[0:D, 0:D]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    for k in range(1, N):
        g[k * CELL - 1:k * CELL + 1, :] = (60, 130, 60)
        g[:, k * CELL - 1:k * CELL + 1] = (60, 130, 60)
    Image.fromarray(g).resize((D * PX, D * PX), Image.NEAREST).save(WORK / 'ref.png')


def prompt():
    lines = []
    for r, (_, theme, descs) in enumerate(ROWS):
        for c, d in enumerate(descs):
            lines.append(f'row {r + 1}, column {c + 1} ({theme}): {d}')
    return f"""Image 1 is an empty pixel grid: {N * CELL}x{N * CELL} pixels, every pixel one {PX}x{PX} green checker square,
divided by thin dark green lines into a {N}x{N} table of cells, each cell {CELL}x{CELL} pixels.
Image 2 shows the icon art style to match exactly: chunky pixel art game icons, clear dark outline, few colors, 2-3 step shading.

Draw ONE ability icon centred in each of the first 4 columns of every row, about 24-26 pixels across, never touching the
cell lines. Each row has one color theme. Column 5 of every row stays EMPTY (only the checkerboard).
{chr(10).join(lines)}

Rules: pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text, no letters, no numbers. Keep the green checkerboard and the dark green cell lines in every empty pixel.
"""


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        fs.sg(prompt(), [WORK / 'ref.png', ROOT / 'resource/concept/trinkets/read.png'], out)


def read():
    from sprite_gen.frames import extract as ex
    src = Image.open(WORK / 'gen.png').convert('RGBA')
    D = N * CELL
    pitch = (src.width / D, src.height / D)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGBA')).copy()[:D, :D]
    px = dots[..., :3].astype(int)
    green = np.zeros(px.shape[:2], bool)
    for c in (ti.G1, ti.G2, (60, 130, 60), (90, 170, 90)):
        green |= np.abs(px - np.array(c)).sum(-1) < 60
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    green |= (g > r + 40) & (g > b + 40) & (r < 140)
    dots[green] = 0
    import colorsys
    rgb = dots[..., :3]
    for (yy, xx) in zip(*np.nonzero(dots[..., 3] > 0)):
        h, l, s_ = colorsys.rgb_to_hls(*(rgb[yy, xx] / 255))
        rgb[yy, xx] = [round(v * 255) for v in colorsys.hls_to_rgb(h, l, s_ * SAT)]
    Image.fromarray(dots).resize((D * 4, D * 4), Image.NEAREST).save(WORK / 'read.png')
    for r_i, (tid, _, descs) in enumerate(ROWS):
        for c_i, need in enumerate((5, 10, 20, 30)):
            c = dots[r_i * CELL + 1:(r_i + 1) * CELL - 1, c_i * CELL + 1:(c_i + 1) * CELL - 1].copy()
            c[fo.islands_of(c)] = 0
            ys, xs = np.nonzero(c[..., 3] > 0)
            if len(ys) == 0:
                print('빈 칸', tid, need)
                continue
            crop = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            canvas = np.zeros((CELL, CELL, 4), np.uint8)
            h, w = crop.shape[:2]
            canvas[(CELL - h) // 2:(CELL - h) // 2 + h, (CELL - w) // 2:(CELL - w) // 2 + w] = crop
            Image.fromarray(canvas).resize((CELL * 2, CELL * 2), Image.NEAREST).save(ROOT / 'resource/ui/icons' / f'ability_{tid}_{need}.png')
            print(tid, need, w, h)


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
