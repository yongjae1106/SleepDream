"""마지막 층 연출의 하늘 전체를 덮는 거대한 눈 (2026-12-04): 가로 격자 512x340 (도트 3px) 위에 Codex, 칸대로 읽기.
게임(층 연출)에서는 1 도트 = 3px 로 화면 전체를 덮게 그린다.

    python tools/final_eye.py ref|gen|read
결과: resource/ui/climb/final_eye.png. 작업: resource/concept/final_eye/
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
WORK = ROOT / 'resource/concept/final_eye'
GW, GH, PX = 512, 340, 3

PROMPT = f"""Image 1 is an empty pixel grid: {GW}x{GH} pixels, every pixel one {PX}x{PX} green checker square.
Image 2 shows the top of the dream tower and its small rift with eyes: match its pixel style, palette and mood.

Paint, filling almost the whole grid, an INCOMPREHENSIBLY VAST cosmic rift torn across the night sky, seen from below:
its ragged edges made of broken sky shards and drifting stone fragments, inside a deep indigo-violet void with faint
nebulae and countless tiny stars. In its centre ONE COLOSSAL EYE, half-open and calm, looking down: a huge pale lid with
long lashes, a pale gold iris made of concentric rings of tiny star runes, a dark pupil. Along the rim of the rift MANY
smaller eyes, some closed, some watching. From the lower lip of the rift long pale root-like tentacles hang down and fade.
Cosmic horror, silent and enormous, but in the soft muted lo-fi palette of image 2 (lilac, cream, cold grey-violet, deep
indigo, pale gold). Fine detail.

Rules: keep the green checkerboard outside the rift (the night sky around it is NOT painted). Pixel art on EXACTLY this
grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges, no anti-aliasing, no blur, no text.
No green in the painting.
"""


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:GH, 0:GW]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    Image.fromarray(g).resize((GW * PX, GH * PX), Image.NEAREST).save(WORK / 'ref.png')


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        fs.sg(PROMPT, [WORK / 'ref.png', ROOT / 'resource/concept/structures/giant_ct10/gen.png'], out)


def read():
    from sprite_gen.frames import extract as ex
    src = Image.open(WORK / 'gen.png').convert('RGBA')
    pitch = (src.width / GW, src.height / GH)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGBA')).copy()[:GH, :GW]
    px = dots[..., :3].astype(int)
    green = np.zeros(px.shape[:2], bool)
    for c in (ti.G1, ti.G2):
        green |= np.abs(px - np.array(c)).sum(-1) < 60
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    green |= (g > r + 30) & (g > b + 20)
    dots[green] = 0
    Image.fromarray(dots).save(ROOT / 'resource/ui/climb/final_eye.png')
    Image.fromarray(dots).resize((GW * 2, GH * 2), Image.NEAREST).save(WORK / 'read.png')
    print('read', dots.shape)


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
