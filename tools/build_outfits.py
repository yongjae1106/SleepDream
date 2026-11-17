"""장비 외형 레이어: AI 로 다시 그린 장비별 시트(resource/player/variants/<item>.png)와 원본 시트를 비교해 만든다.

    python tools/build_outfits.py          (먼저 tools/build_outfit_sheets.py)

나오는 파일 (resource/player/outfit/, 모두 player.png 와 같은 크기·같은 칸 배치):
  base.png        원본에서 장비 부위(모자·잠옷·베개 영역)를 지운 것
  <item>.png      그 슬롯 영역 안의 그 장비 그림 (기본 장비는 원본 그림)
게임은 base 위에 장착한 세 장비 레이어를 겹쳐 그린다 (objects/sprite_sheet.LayeredSheet).
기본 장비 셋을 겹치면 원본과 픽셀 하나까지 같다.

부위 영역 정하기
- 장비 시트는 원본 줄을 참조로 그 부위만 바꿔 그린 것이라 자세가 같다. 칸마다 ±4px 안에서 원본과 가장 잘 겹치게 맞춘 뒤
  달라진 픽셀(투명도 차이, 또는 색 차이 > COLOR_DIFF)을 찾는다.
- 달라진 픽셀 덩어리 중 그 부위 근처(색으로 대강 잡은 부위 영역을 PRIOR_NEAR 만큼 넓힌 곳)에 걸친 것만 그 장비의 부위로 본다.
  AI 가 다른 곳(눈 등)을 살짝 바꿨어도 그건 버린다. 모자 방울은 모자 쪽이라 베개 영역에서 뺀다.
- 슬롯 영역 = 그 슬롯 장비들의 부위 합 (+ 테두리 1px).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import items  # noqa: E402

SRC = ROOT / 'resource' / 'player' / 'player.png'
LAYOUT = ROOT / 'resource' / 'player' / 'player.json'
VARIANTS = ROOT / 'resource' / 'player' / 'variants'
OUT = ROOT / 'resource' / 'player' / 'outfit'

COLOR_DIFF = 70          # RGB 거리 합이 이보다 크면 바뀐 픽셀
MAX_SHIFT = 4
PRIOR_NEAR = 3
MIN_BLOB = 6
HAT_SHARED = [(170, 103, 50), (134, 72, 37)]
PJ_MIN_BLOB = 40

# 원본 41색 팔레트로 대강 잡은 부위 (덩어리를 고를 때 '근처'의 기준으로만 쓴다)
PART_COLORS = {
    'hat': [(252, 206, 93), (248, 200, 86), (205, 140, 56), (252, 207, 99), (252, 206, 97), (170, 103, 50),
            (134, 72, 37), (249, 199, 126), (50, 27, 14), (77, 53, 21)],
    'pj': [(170, 195, 224), (146, 179, 214), (52, 78, 125), (117, 155, 197), (131, 166, 205), (83, 121, 170),
           (80, 95, 132), (77, 80, 112), (19, 29, 47), (169, 180, 198), (144, 165, 193), (157, 167, 186),
           (44, 58, 74), (30, 36, 50)],
    'pillow': [(243, 232, 221), (215, 211, 209), (226, 227, 229), (29, 30, 42)],
}


def save(img, path, tries=5):
    """윈도우에서 백신·파일 감시가 잠깐 파일을 잡으면 저장이 실패할 때가 있어 몇 번 다시 시도한다"""
    for i in range(tries):
        try:
            img.save(path)
            return
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(0.3)


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, axis=0), dx, axis=1)
    return out


def blobs(m):
    """8방향으로 이어진 덩어리들 (좌표 배열 목록)"""
    h, w = m.shape
    seen = np.zeros_like(m)
    out = []
    for y, x in zip(*np.nonzero(m)):
        if seen[y, x]:
            continue
        stack, b = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            b.append((cy, cx))
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        out.append(np.array(b))
    return out


def drop_small_blobs(m, min_size):
    out = m.copy()
    for b in blobs(m):
        if len(b) < min_size:
            out[b[:, 0], b[:, 1]] = False
    return out


def box_count(m, r):
    c = np.zeros(m.shape, np.int32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            c += np.roll(np.roll(m, dy, axis=0), dx, axis=1)
    return c


def priors(cell):
    """원본 칸에서 부위별 영역 (원본은 41색뿐이라 색 + 위치 규칙으로 나눈다)
    - 모자 그늘 색 두 개는 머리카락에도 쓰여서, 노란 모자 근처(2px)에 있을 때만 모자
    - 눈동자가 잠옷과 같은 파란 계열 -> 잠옷 색의 작은 덩어리(눈)는 잠옷이 아님
    - 잠옷 흰 줄무늬는 베개와 같은 흰색 -> 주변에 잠옷 색이 흰색보다 많으면 잠옷
    - 모자 방울은 베개와 같은 흰색 -> 모자 근처 흰색은 모자"""
    rgb, opaque = cell[..., :3], cell[..., 3] > 0
    m = {}
    for part, cols in PART_COLORS.items():
        k = np.zeros(opaque.shape, bool)
        for c in cols:
            k |= np.all(rgb == c, axis=-1)
        m[part] = k & opaque
    shared = np.zeros(opaque.shape, bool)
    for c in HAT_SHARED:
        shared |= np.all(rgb == c, axis=-1)
    sure = m['hat'] & ~shared
    m['hat'] = sure | (shared & dilate(sure, 2))
    m['pj'] = drop_small_blobs(m['pj'], PJ_MIN_BLOB)
    white = m['pillow'] & ~np.all(rgb == (29, 30, 42), axis=-1)
    stripe = white & (box_count(m['pj'], 3) > box_count(white, 3))
    m['pj'] |= stripe
    m['pillow'] &= ~stripe
    pompom = m['pillow'] & dilate(m['hat'], 3)
    pompom = dilate(pompom, 1) & m['pillow']
    # 방울과 이어진 흰 덩어리 전체를 모자로 (방울 외곽선 포함)
    keep = np.zeros_like(pompom)
    for b in blobs(m['pillow']):
        if pompom[b[:, 0], b[:, 1]].any() and len(b) < 120:
            keep[b[:, 0], b[:, 1]] = True
    m['hat'] |= keep
    m['pillow'] &= ~keep
    return m


def align(orig, var):
    """var 칸을 ±MAX_SHIFT 안에서 orig 와 투명도가 가장 잘 겹치게 민다"""
    best = None
    oa = orig[..., 3] > 0
    for dy in range(-MAX_SHIFT, MAX_SHIFT + 1):
        for dx in range(-MAX_SHIFT, MAX_SHIFT + 1):
            s = np.roll(np.roll(var, dy, 0), dx, 1)
            miss = int((oa != (s[..., 3] > 0)).sum())
            if best is None or miss < best[0]:
                best = (miss, s)
    return best[1]


def changed_part(orig, var, prior):
    """바뀐 픽셀 중 그 부위 근처(PRIOR_NEAR)이거나 원래 비어 있던 곳(새로 생긴 모양, 예: 딸기 잎)만"""
    oa, va = orig[..., 3] > 0, var[..., 3] > 0
    dist = np.abs(orig[..., :3].astype(int) - var[..., :3].astype(int)).sum(-1)
    ch = (oa != va) | (oa & va & (dist > COLOR_DIFF))
    ch &= dilate(prior, PRIOR_NEAR) | ~oa
    keep = np.zeros_like(ch)
    for b in blobs(ch):
        if len(b) >= MIN_BLOB and prior[b[:, 0], b[:, 1]].any():
            keep[b[:, 0], b[:, 1]] = True
    return keep


def main(out=None):
    global OUT
    OUT = Path(out) if out else OUT
    src = np.asarray(Image.open(SRC).convert('RGBA'))
    cells = [tuple(c) for st in json.loads(LAYOUT.read_text(encoding='utf-8'))['states'].values() for c in st['cells']]
    variant_ids = [i for i, it in items.ITEMS.items() if it['rarity'] != 'basic']
    missing = [i for i in variant_ids if not (VARIANTS / f'{i}.png').exists()]
    if missing:
        print('! 장비 시트가 아직 없음 (레이어를 만들지 않음):', missing)
        variant_ids = [i for i in variant_ids if i not in missing]
    var_full = {i: np.asarray(Image.open(VARIANTS / f'{i}.png').convert('RGBA')) for i in variant_ids}

    # 레이어 = 장비마다 '그 부위 전체 모양'
    #   장비 부위 = 바뀐 픽셀(원본 부위 근처, 또는 원래 비어 있던 곳) + 원본 부위 중 안 바뀐 픽셀
    #   장비 레이어 = 장비 시트에서 (장비 부위 + 원본 부위) 자리의 픽셀 (원본 부위가 줄어든 곳은 장비 시트의 뒤쪽 그림)
    #   기본 장비 레이어 = 원본 부위,  base = 원본에서 세 부위를 지운 것
    layers = {i: np.zeros_like(src) for i in items.ITEMS if i not in missing}
    base = src.copy()
    for (x, y, w, h) in cells:
        orig = src[y:y + h, x:x + w]
        pri = priors(orig)
        for s_ in items.SLOTS:
            base[y:y + h, x:x + w][pri[s_]] = 0
        for i in layers:
            slot = items.ITEMS[i]['slot']
            L = layers[i][y:y + h, x:x + w]
            if items.ITEMS[i]['rarity'] == 'basic':
                L[pri[slot]] = orig[pri[slot]]
                continue
            v = align(orig, var_full[i][y:y + h, x:x + w])
            oa, va = orig[..., 3] > 0, v[..., 3] > 0
            dist = np.abs(orig[..., :3].astype(int) - v[..., :3].astype(int)).sum(-1)
            ch_all = (oa != va) | (oa & va & (dist > COLOR_DIFF))
            part = changed_part(orig, v, pri[slot]) | (pri[slot] & ~ch_all)
            m = part | pri[slot]
            L[m] = v[m]
    region = {s_: np.zeros(src.shape[:2], bool) for s_ in items.SLOTS}
    for i, L in layers.items():
        region[items.ITEMS[i]['slot']] |= L[..., 3] > 0

    OUT.mkdir(parents=True, exist_ok=True)
    save(Image.fromarray(base), OUT / 'base.png')
    for item_id, L in layers.items():
        save(Image.fromarray(L), OUT / f'{item_id}.png')
    print('outfit layers:', len(items.ITEMS), '| slot pixels', {s: int(region[s].sum()) for s in items.SLOTS})


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)     # 인자: 미리보기용 출력 폴더
