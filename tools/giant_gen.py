"""거대 배경 구조물 (2026-12-04, docs/맵_개편_기획.md 0단계·1.1 컨셉): 땅 뒤에 우뚝 선, 화면 여러 개 높이의 구조물.

    python tools/giant_gen.py ref|gen|read <이름>
- 세로 격자 200x300 도트 (Codex 세로 그림 1024x1536 과 같은 비율). 회색 틀 = 대강의 실루엣, 위는 그림 밖으로 이어짐.
- 결과: resource/structures/giant_<이름>.png (1 도트 그대로, 게임이 정수 배로 키움). 작업: resource/concept/structures/giant_<이름>/
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
GW, GH, PX = 200, 300, 5
GRAY = (172, 170, 182)
HAZE = {'spire': ((150, 170, 245), 0.32)}   # 멀리 있는 느낌: 하늘색으로 바래기 (색, 비율)
FADE_TOP = 0.3                              # 위쪽 이만큼은 하늘에 녹아 사라짐 (그림이 끝나는 자리가 안 보이게)

DEFS = {
    'spire': {
        # 실루엣: (아래 y, 위 y, 왼쪽 x, 오른쪽 x) 층층이 (도트, 아래가 0)
        'tiers': [(0, 40, 20, 180), (40, 120, 40, 160), (120, 200, 58, 142), (200, 260, 72, 128), (260, 300, 86, 114)],
        'prompt': """a COLOSSAL ancient dream spire rising out of a sea of clouds, seen from far away, so tall its top
leaves the picture: pale cream and lilac stone, tier upon tier, weathered and overgrown with soft moss and tiny hanging
gardens. To show its enormous scale it has MANY TINY details: rows of tiny arched windows (1-2 pixels), tiny stairways
winding round it, tiny trees on its ledges, tiny waterfalls spilling from terraces. Carved into the middle of the tower
is one HUGE closed eye (cosmic, unsettling, calm), and faint glowing star runes around it. The base is wrapped in big
soft clouds. Soft hazy daylight, muted lo-fi palette (cream, lilac, periwinkle, pale moss green, a little pale gold),
slightly faded by distance.""",
    },
}


def work(name):
    return ROOT / 'resource/concept/structures' / f'giant_{name}'


def ref(name):
    w = work(name)
    w.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:GH, 0:GW]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    for y0, y1, x0, x1 in DEFS[name]['tiers']:
        g[GH - y1:GH - y0, x0:x1] = GRAY
    Image.fromarray(g).resize((GW * PX, GH * PX), Image.NEAREST).save(w / 'ref.png')


def prompt(name):
    return f"""Image 1 is a pixel grid: {GW}x{GH} pixels, every pixel one {PX}x{PX} square, green checkerboard. The light gray
shape is a rough placeholder silhouette, standing on the bottom edge and running off the top edge.
Image 2 shows the game's art style (pixel ground and floating islands): match its pixel style and palette.

Paint over the placeholder: {DEFS[name]['prompt']}

- Side view, straight on. Keep roughly the placeholder's silhouette and width (you may make the outline irregular:
  ledges, buttresses, balconies, crumbling edges, cloud puffs), it still runs off the TOP edge of the picture.
- Colored (not black) outline, soft 3-4 step shading.

Rules: keep the green checkerboard everywhere outside the structure (the sky is NOT painted).
Pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text. Moss is pale yellow-green, never the checker green.
"""


def gen(name):
    out = work(name) / 'gen.png'
    if not out.exists():
        fs.sg(prompt(name), [work(name) / 'ref.png', ROOT / 'resource/concept/structures/gazebo/style_ref.png'], out)


def read(name):
    from sprite_gen.frames import extract as ex
    src = Image.open(work(name) / 'gen.png').convert('RGBA')
    pitch = (src.width / GW, src.height / GH)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGB'))[:GH, :GW]
    c = dots.astype(int)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    green = np.zeros(c.shape[:2], bool)
    for col in (ti.G1, ti.G2):
        green |= np.abs(c - np.array(col)).sum(-1) < 50
    green |= (g > r + 40) & (g > b + 40) & (r < 150)
    gray = np.abs(c - np.array(GRAY)).sum(-1) < 20
    alpha = ~(green | gray)
    rgba = np.dstack([dots, np.where(alpha, 255, 0).astype(np.uint8)])
    rgba[~alpha] = 0
    img = Image.fromarray(rgba)
    img.save(work(name) / 'read.png')
    # 게임용: 하늘색으로 살짝 바래고, 위쪽은 점점 투명하게 (도트마다 한 값이라 도트 격자는 그대로)
    out = rgba.astype(float)
    col, k = HAZE.get(name, ((131, 155, 243), 0.15))
    out[..., :3] = out[..., :3] * (1 - k) + np.array(col) * k
    n = int(GH * FADE_TOP)
    ramp = np.clip(np.arange(GH) / n, 0, 1) ** 1.5             # 맨 위 0 -> n 줄에서 1
    out[..., 3] *= ramp[:, None]
    Image.fromarray(out.round().astype(np.uint8)).save(ROOT / 'resource/structures' / f'giant_{name}.png')
    print('read', name, img.size)


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    {'ref': ref, 'gen': gen, 'read': read}[cmd](name)
