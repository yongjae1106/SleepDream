"""대시(X) 아이콘 하나를 Codex 로 (장신구 아이콘과 같은 방식: 정한 격자 위에 그리고 칸대로 읽기, 2026-12-03).

    python tools/dash_icon.py ref|gen|read
결과: resource/ui/icons/skill_dash.png (32 도트 -> 64px). 작업 파일: resource/concept/trinkets/dash_*
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

WORK = ti.WORK
D = 32


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:D, 0:D]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    Image.fromarray(g).resize((D * 16, D * 16), Image.NEAREST).save(WORK / 'dash_ref.png')
    if not (WORK / 'style.png').exists():
        ti.ref()


PROMPT = f"""Image 1 is an empty pixel grid: {D}x{D} pixels, every pixel one 16x16 green checker square.
Image 2 shows the art style to match: small game skill icons, chunky pixel art, clear dark outline, few colors,
dreamy lilac / cream / pale blue palette.

Draw ONE skill icon centred on the grid, about 26-28 pixels across: a DASH icon — a fast sleepy pillow (or a white
puffy pillow) shooting to the right with three lilac speed lines streaming behind it and a few tiny sparkles.
Clear silhouette that reads at small size, facing right.

Rules: pixel art on EXACTLY this grid, every pixel one solid 16x16 block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text. Clear dark outline. Keep the green checkerboard in every empty pixel.
"""


def gen():
    out = WORK / 'dash_gen.png'
    if not out.exists():
        fs.sg(PROMPT, [WORK / 'dash_ref.png', WORK / 'style.png'], out)


def read():
    from sprite_gen.frames import extract as ex
    src = Image.open(WORK / 'dash_gen.png').convert('RGBA')
    # Codex 는 32 칸 격자보다 잘게(약 29.5px 도트) 그렸다: 그림을 보고 고른 도트 크기로 읽는다
    pitch = (29.5, 29.5)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGBA')).copy()
    px = dots[..., :3].astype(int)
    green = np.zeros(px.shape[:2], bool)
    for c in (ti.G1, ti.G2):
        green |= np.abs(px - np.array(c)).sum(-1) < 60
    dots[green] = 0
    dots[fo.islands_of(dots)] = 0
    ys, xs = np.nonzero(dots[..., 3] > 0)
    crop = dots[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = crop.shape[:2]
    S = max(D, h, w)
    canvas = np.zeros((S, S, 4), np.uint8)
    canvas[(S - h) // 2:(S - h) // 2 + h, (S - w) // 2:(S - w) // 2 + w] = crop
    Image.fromarray(canvas).resize((S * 2, S * 2), Image.NEAREST).save(ti.ROOT / 'resource/ui/icons/skill_dash.png')
    Image.fromarray(canvas).resize((S * 8, S * 8), Image.NEAREST).save(WORK / 'dash_read.png')
    print('dash', w, h)


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
