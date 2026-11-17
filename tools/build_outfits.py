"""주인공 시트(resource/player/player.png)를 부위별 레이어로 나누고, 장비마다 그 부위 색을 바꾼 레이어를 만든다.

    python tools/build_outfits.py

나오는 파일 (resource/player/outfit/, 모두 player.png 와 같은 크기·같은 칸 배치):
  base.png              머리카락·피부·눈 (장비와 상관없는 부분)
  <장비 id>.png          그 장비의 부위만 (모자 / 잠옷 / 베개+모자 방울), items.ITEMS 의 tint 로 색을 바꾼 것
게임은 base 위에 장착한 세 장비 레이어를 겹쳐 그린다 (objects/sprite_sheet.LayeredSheet).

부위 나누기: 시트가 41색뿐이라 색으로 나눈다 (색마다 마스크를 그려서 확인한 결과).
모자 방울은 베개와 같은 흰색이라 베개 레이어에 들어간다 (베개를 바꾸면 방울도 같이 바뀜).
"""
import colorsys
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import items  # noqa: E402

SRC = ROOT / 'resource' / 'player' / 'player.png'
OUT = ROOT / 'resource' / 'player' / 'outfit'

PART_COLORS = {
    'hat': [(252, 206, 93), (248, 200, 86), (205, 140, 56), (252, 207, 99), (252, 206, 97), (170, 103, 50),
            (134, 72, 37), (249, 199, 126), (50, 27, 14), (77, 53, 21)],
    'pj': [(170, 195, 224), (146, 179, 214), (52, 78, 125), (117, 155, 197), (131, 166, 205), (83, 121, 170),
           (80, 95, 132), (77, 80, 112), (19, 29, 47), (169, 180, 198), (144, 165, 193), (157, 167, 186),
           (44, 58, 74), (30, 36, 50)],
    'pillow': [(243, 232, 221), (215, 211, 209), (226, 227, 229), (29, 30, 42)],
}
# 모자 그늘 색 두 개는 머리카락 하이라이트에도 쓰인다 -> 모자 픽셀 근처(HAT_NEAR px)에 있을 때만 모자로 본다
HAT_SHARED = [(170, 103, 50), (134, 72, 37)]
HAT_NEAR = 2
# 눈동자가 잠옷과 같은 파란 계열 -> 잠옷 색이 작게 떨어져 있는 덩어리(눈)는 잠옷이 아니다
PJ_MIN_BLOB = 80
WHITE_WIN = 3          # 흰 픽셀 주변 (2*3+1)^2 칸을 본다


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, axis=0), dx, axis=1)
    return out


def save(img, path, tries=5):
    """윈도우에서 백신·파일 감시가 잠깐 파일을 잡으면 저장이 실패할 때가 있어 몇 번 다시 시도한다"""
    import time
    for i in range(tries):
        try:
            img.save(path)
            return
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(0.3)


def box_count(m, r):
    """각 픽셀 주변 (2r+1)^2 칸 안의 True 개수"""
    c = np.zeros(m.shape, np.int32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            c += np.roll(np.roll(m, dy, axis=0), dx, axis=1)
    return c


def drop_small_blobs(m, min_size):
    """4방향으로 이어진 덩어리 중 min_size 픽셀보다 작은 것을 뺀다"""
    h, w = m.shape
    seen = np.zeros_like(m)
    out = m.copy()
    for y, x in zip(*np.nonzero(m)):
        if seen[y, x]:
            continue
        stack, blob = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            blob.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(blob) < min_size:
            for cy, cx in blob:
                out[cy, cx] = False
    return out


def tint_color(rgb, t):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    if 'hue' in t:
        h = t['hue'] / 360
    s = min(1.0, max(0.0, s * t.get('sat_mul', 1.0) + t.get('sat_add', 0.0)))
    v = min(1.0, max(0.0, v * t.get('val_mul', 1.0)))
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))


def main():
    src = np.asarray(Image.open(SRC).convert('RGBA'))
    rgb = src[..., :3]
    opaque = src[..., 3] > 0
    masks = {}
    for part, cols in PART_COLORS.items():
        m = np.zeros(opaque.shape, bool)
        for c in cols:
            m |= np.all(rgb == c, axis=-1)
        masks[part] = m & opaque
    shared = np.zeros(opaque.shape, bool)
    for c in HAT_SHARED:
        shared |= np.all(rgb == c, axis=-1)
    sure = masks['hat'] & ~shared
    masks['hat'] = sure | (shared & dilate(sure, HAT_NEAR))
    masks['pj'] = drop_small_blobs(masks['pj'], PJ_MIN_BLOB)
    # 잠옷의 흰 줄무늬도 베개와 같은 흰색 -> 주변(WHITE_WIN)에 잠옷 색이 흰색보다 많으면 잠옷 줄무늬로 본다
    white = masks['pillow'] & ~np.all(rgb == (29, 30, 42), axis=-1)
    n_pj, n_white = box_count(masks['pj'], WHITE_WIN), box_count(white, WHITE_WIN)
    stripe = white & (n_pj > n_white)
    masks['pj'] |= stripe
    masks['pillow'] &= ~stripe
    OUT.mkdir(parents=True, exist_ok=True)

    base = src.copy()
    for m in masks.values():
        base[m] = 0
    save(Image.fromarray(base), OUT / 'base.png')

    for item_id, it in items.ITEMS.items():
        m = masks[it['slot']]
        layer = np.zeros_like(src)
        layer[m] = src[m]
        t = it['tint']
        if t:
            for c in PART_COLORS[it['slot']]:
                sel = m & np.all(rgb == c, axis=-1)
                layer[sel, :3] = tint_color(c, t)
        save(Image.fromarray(layer), OUT / f'{item_id}.png')
    covered = sum(int(m.sum()) for m in masks.values())
    print('outfit layers:', len(items.ITEMS), '| part pixels', covered, '/ opaque', int(opaque.sum()))


if __name__ == '__main__':
    main()
