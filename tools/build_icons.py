"""장비·스킬 아이콘 시트(native/icons_1.png, ai-image-creator)를 2px 도트로 복원해 16개로 자른다.

sprite-gen 패키지가 import 되는 파이썬으로 실행:  python tools/build_icons.py
원본은 96x96 격자를 선언했지만 실측 격자 112x112 (복원 오차가 가장 낮음) -> 칸 하나 28 논리 px = 화면 56px
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_tools import DOT, snap_declared  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'resource' / 'concept' / 'native' / 'icons_1.png'
OUT = ROOT / 'resource' / 'ui' / 'icons'
GRID = 112
# 시트의 줄 순서대로 (prompts/icons.txt)
NAMES = [
    'hat_nightcap', 'hat_berry', 'hat_mint', 'hat_moon',
    'pj_stripe', 'pj_wool', 'pj_peach', 'pj_starry',
    'pillow_feather', 'pillow_buckwheat', 'pillow_cloud', 'pillow_nightmare',
    'skill_lance', 'skill_lullaby', 'skill_bubble', 'skill_starfall',
]


def main():
    src = Image.open(SRC).convert('RGBA')
    from sprite_gen.frames import extract as ex
    pitch = (src.width / GRID, src.height / GRID)
    logical = ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGBA')
    a = np.asarray(logical).copy()
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    cell = logical.width // 4
    # 아이콘이 칸에 정확히 맞춰져 있지 않아서, 칸으로 자르지 않고 이어진 덩어리(작은 반짝이도 포함)로 나눈다
    groups = clusters(a[..., 3] > 0, gap=2)
    groups = [g for g in groups if len(g) >= 6]
    # 무게중심이 속한 칸으로 아이콘을 모은다
    icons = {i: [] for i in range(16)}
    for g in groups:
        ys, xs = zip(*g)
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        icons[min(3, int(cy // cell)) * 4 + min(3, int(cx // cell))].extend(g)
    OUT.mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(NAMES):
        pts = icons[i]
        ys, xs = zip(*pts)
        x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1
        part = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        for y, x in pts:
            part[y - y0, x - x0] = a[y, x]
        part = Image.fromarray(part)
        out = Image.new('RGBA', (cell, cell), (0, 0, 0, 0))     # 같은 크기 칸 가운데에
        out.paste(part, ((cell - part.width) // 2, (cell - part.height) // 2))
        out.resize((cell * DOT, cell * DOT), Image.NEAREST).save(OUT / f'{name}.png')
    print('icons', len(NAMES), 'cell', cell * DOT, 'px')


def clusters(mask, gap):
    """gap 칸 이내로 붙어 있는 픽셀끼리 한 덩어리 (BFS)"""
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    out = []
    for y in range(h):
        for x in range(w):
            if not mask[y, x] or seen[y, x]:
                continue
            stack, g = [(y, x)], []
            seen[y, x] = True
            while stack:
                cy, cx = stack.pop()
                g.append((cy, cx))
                for ny in range(max(0, cy - gap), min(h, cy + gap + 1)):
                    for nx in range(max(0, cx - gap), min(w, cx + gap + 1)):
                        if mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
            out.append(g)
    return out


if __name__ == '__main__':
    main()
