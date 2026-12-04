"""층 연출(탑 오르기) 배경의 큰 구름 덩어리 3개 (2026-12-04, 밝은 뭉게구름. 작은 구름 판 small_v1, 연보라 판 lilac_v2): 정한 격자 위에 Codex, 칸대로 읽기. 1 도트 = 1px (연출용 탑과 같음).

    python tools/climb_clouds.py ref|gen|read [a|b|c]
격자 1열 x 3줄 (칸 512x113 도트, 도트 3px, 가로 그림). 결과: resource/ui/climb/cloud_<n>.png. 작업: resource/concept/climb_clouds/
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
WORK = ROOT / 'resource/concept/climb_clouds'
OUT = ROOT / 'resource/ui/climb'
# 구름 묶음: a 큰 덩어리 3 (1열 x 3줄), b 다른 모양 큰 덩어리 3, c 중간 구름 6 (2열 x 3줄)
SETS = {
    'a': (1, 3, 512, 113, 'big'),
    'b': (1, 3, 512, 113, 'big2'),
    'c': (2, 3, 256, 113, 'mid'),
}
SET = sys.argv[2] if len(sys.argv) > 2 else 'a'
COLS, ROWS, CW, CH, KIND = SETS[SET]
PX = 3
D = (COLS * CW, ROWS * CH)          # 512 x 339 도트
WORK = WORK if SET == 'a' else WORK / SET


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    w, h = D
    y, x = np.mgrid[0:h, 0:w]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    for k in range(1, COLS):
        g[:, k * CW - 1:k * CW + 1] = (60, 130, 60)
    for k in range(1, ROWS):
        g[k * CH - 1:k * CH + 1, :] = (60, 130, 60)
    Image.fromarray(g).resize((w * PX, h * PX), Image.NEAREST).save(WORK / 'ref.png')


SHAPES = {
    'big': '''Draw ONE BIG bright cumulus cloud MASS in each row, each filling almost the whole width and height of its cell but never
touching the cell lines, all three different: row 1 a huge towering billowing cumulus with big round heads stacked high,
row 2 a long cloud bank with a flat underside and several tall billowing heads, row 3 a sprawling cloud mass with big
puffs and a few smaller puffs drifting off its side.''',
    'big2': '''Draw ONE BIG bright cumulus cloud MASS in each row, each filling almost the whole width and height of its cell but never
touching the cell lines, all three different and different from ordinary banks: row 1 a lopsided cloud that rises steeply
on the left and trails off long to the right, row 2 two big cloud heads joined by a low saddle, row 3 a low wide cloud
shelf with one huge dome rising from its middle.''',
    'mid': '''Draw ONE medium bright cumulus cloud in each cell, each filling most of its cell but never touching the cell lines,
all six different: a round puffy cloud, a cloud with three heads, a flat drifting cloud, a small tall billow, a cloud
leaning to one side, a cloud with a little puff breaking off.''',
}

PROMPT = f"""Image 1 is an empty pixel grid: {D[0]}x{D[1]} pixels, every pixel one {PX}x{PX} green checker square, divided
by thin dark green lines into {COLS} columns x {ROWS} rows of cells, each cell {CW}x{CH} pixels.
Image 2 shows the dream tower these clouds float beside: match its fine pixel size.

{SHAPES[KIND]}
Style: classic bright sunny anime/cartoon-game sky clouds rendered as pixel art: the sunlit tops PURE WHITE and very
bright, crisp clean edges, the undersides and the folds between puffs in cool blue-grey and soft slate shadow, a clear
strong contrast between light and shadow so every round puff reads as a 3D volume, a touch of pale warm light on the
brightest edges. No outline on the sunlit side, a soft darker grey-blue edge only on the shadow side. 4-5 shading steps,
big clean shapes, no noise.

Rules: pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text. Keep the green checkerboard and the dark green cell lines in every empty pixel.
No green in the clouds.
"""


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        refs = [WORK / 'ref.png', ROOT / 'resource/concept/structures/giant_ct1/gen.png']
        if SET != 'a':
            refs.append(ROOT / 'resource/concept/climb_clouds/gen.png')     # 같은 구름 그림체
        fs.sg(PROMPT + ('Image 3 shows clouds of the same set: match their style, colors and pixel size exactly.' if SET != 'a' else ''), refs, out)


def read():
    from sprite_gen.frames import extract as ex
    src = Image.open(WORK / 'gen.png').convert('RGBA')
    pitch = (src.width / D[0], src.height / D[1])
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGBA')).copy()[:D[1], :D[0]]
    px = dots[..., :3].astype(int)
    green = np.zeros(px.shape[:2], bool)
    for c in (ti.G1, ti.G2, (60, 130, 60), (90, 170, 90)):
        green |= np.abs(px - np.array(c)).sum(-1) < 60
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    green |= (g > r + 30) & (g > b + 20)
    dots[green] = 0
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(dots).resize((D[0] * 2, D[1] * 2), Image.NEAREST).save(WORK / 'read.png')
    n = 0
    for r_i in range(ROWS):
        for c_i in range(COLS):
            c = dots[r_i * CH + 1:(r_i + 1) * CH - 1, c_i * CW + 1:(c_i + 1) * CW - 1].copy()
            c[fo.islands_of(c)] = 0
            ys, xs = np.nonzero(c[..., 3] > 0)
            if len(ys) == 0:
                continue
            Image.fromarray(c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).save(OUT / f'cloud_{SET}{n}.png')
            n += 1
    print('clouds', n)


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
