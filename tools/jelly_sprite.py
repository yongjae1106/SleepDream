"""별 해파리 (2026-12-04): 2층(물 위의 침실)부터 나오는 공중 탄막 몬스터. 정한 격자 위에 Codex, 칸대로 읽기.

    python tools/jelly_sprite.py ref|gen|read
격자 4x4 (칸 64 도트, 도트 5px). 줄 = 동작: 1 float(4) 2 shoot(4) 3 hurt(2) 4 비움.
결과: resource/enemies/jelly.png + jelly.json (1 도트 = 2px, 칸 128px). 작업: resource/concept/jelly/
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
WORK = ROOT / 'resource/concept/jelly'
N, CELL, PX = 4, 64, 5
STATES = [('float', 4, 6, True), ('shoot', 4, 8, False), ('hurt', 2, 8, False)]   # (이름, 프레임, fps, loop)


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    D = N * CELL
    y, x = np.mgrid[0:D, 0:D]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    for k in range(1, N):
        g[k * CELL - 1:k * CELL + 1, :] = (60, 130, 60)
        g[:, k * CELL - 1:k * CELL + 1] = (60, 130, 60)
    Image.fromarray(g).resize((D * PX, D * PX), Image.NEAREST).save(WORK / 'ref.png')


PROMPT = f"""Image 1 is an empty pixel grid: {N * CELL}x{N * CELL} pixels, every pixel one {PX}x{PX} green checker square,
divided by thin dark green lines into a {N}x{N} table of cells, each cell {CELL}x{CELL} pixels.
Image 2 and image 3 show the game's art style to match: chunky cute pixel art, colored (not black) outlines, soft lo-fi
night palette, few colors, 2-3 step shading.

Draw a monster sprite sheet, side view facing RIGHT, the SAME character in every frame, same size and same place in each cell:
a "star jellyfish" dream monster: a round translucent bell (soft periwinkle blue to lilac, lighter rim, a few tiny pale
star speckles inside), two sleepy-but-mischievous eyes on the bell, a small glowing yellow star at the top of the bell,
and 5-6 short wavy ribbon tentacles hanging below with tiny star tips. About 44 pixels wide and 52 pixels tall,
the bell's centre about 22 pixels from the top of the cell, tentacles never touching the cell lines.

Row 1, columns 1-4: floating idle loop: the bell gently squashes and stretches, tentacles wave (4 frames).
Row 2, columns 1-4: shooting: frame 1 bell squeezes down and the top star glows brighter, frame 2 star glows big,
  frame 3 bell puffs open wide (the moment it shoots), frame 4 settling back. Do NOT draw the bullets.
Row 3, columns 1-2: hurt: bell squashed and tilted back, eyes squeezed shut (2 frames).
Row 3 columns 3-4 and all of row 4 stay EMPTY (only the checkerboard).

Rules: pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text. Keep the green checkerboard and the dark green cell lines in every empty pixel.
No green in the character.
"""


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        fs.sg(PROMPT, [WORK / 'ref.png', ROOT / 'resource/concept/player/player_c.png', ROOT / 'resource/enemies/shadow.png'], out)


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
    green |= (g > r + 8) & (g > b + 30)                   # 별 둘레·촉수 사이에 남은 연두 테
    dots[green] = 0
    Image.fromarray(dots).resize((D * 4, D * 4), Image.NEAREST).save(WORK / 'read.png')
    # 시트: 줄마다 한 동작, 칸 = 64 도트 -> 128px
    C2 = CELL * 2
    rows = len(STATES)
    sheet = np.zeros((rows * C2, N * C2, 4), np.uint8)
    states, bottoms = {}, []
    for r_i, (name, n, fps, loop) in enumerate(STATES):
        cells = []
        for c_i in range(n):
            c = dots[r_i * CELL + 1:(r_i + 1) * CELL - 1, c_i * CELL + 1:(c_i + 1) * CELL - 1].copy()
            c[fo.islands_of(c)] = 0
            full = np.zeros((CELL, CELL, 4), np.uint8)
            full[1:-1, 1:-1] = c
            ys, xs = np.nonzero(full[..., 3] > 0)
            if len(ys):
                bottoms.append(CELL - 1 - ys.max())
            big = np.asarray(Image.fromarray(full).resize((C2, C2), Image.NEAREST))
            sheet[r_i * C2:(r_i + 1) * C2, c_i * C2:(c_i + 1) * C2] = big
            cells.append([c_i * C2, r_i * C2, C2, C2])
        states[name] = {'cells': cells, 'fps': fps, 'loop': loop}
    out = ROOT / 'resource/enemies'
    Image.fromarray(sheet).save(out / 'jelly.png')
    meta = {'sheet': 'jelly.png', 'sheet_w': N * C2, 'sheet_h': rows * C2, 'cell_w': C2, 'cell_h': C2,
            'baseline': int(min(bottoms)) * 2 if bottoms else 0, 'facing': 'right', 'states': states}
    (out / 'jelly.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    print('sheet', sheet.shape, 'baseline', meta['baseline'])


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
