"""장비 외형을 원본 주인공 그림에 '정확히' 맞춘다.

    python tools/outfit_fit.py          (먼저 tools/outfit_parts.py build)

AI 가 따로 그린 레이어(resource/player/parts_ai/<이름>.png, outfit_parts.py build 결과)는 프레임마다 손·옷 모양이
원본과 몇 px 씩 달라서, 그대로 겹치면 손 위치가 어긋나고 옷이 밀려 보인다. 그래서:

1. 원본 시트의 픽셀마다 모자 / 잠옷 / 베개 / 몸 중 어디인지 정한다(segment).
   기본 장비 AI 레이어(hat_nightcap, pj_stripe, pillow_feather)와 맨몸(body)을 위치 기준으로 쓴다:
   원본 픽셀 색과 비슷한 색이 가까이(최대 SEARCH px) 있는 레이어일수록 그 부위 (색 차 + 거리 x DIST_W).
2. 몸 레이어 = 원본에서 세 부위를 지운 것 (얼굴·손·발·머리카락은 원본 그대로)
3. 기본 장비 레이어 = 원본의 그 부위 그대로
4. 새 장비 레이어 = 원본 부위 모양에 AI 장비 레이어의 색을 입힌다 (그 자리에 장비 픽셀이 없으면 가장 가까운 장비 색).
   원본 밖으로 나간 장비 그림(딸기 잎, 구름 가장자리, 금색 방울 등)은 원본에서 비어 있던 곳이고 부위에서
   EXTRA px 안일 때만 덧붙인다 -> 손·얼굴은 절대 덮지 않는다.
결과: resource/player/parts/<이름>.png (게임이 쓰는 레이어), 확인용 resource/player/parts_ai/segment.png
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import items  # noqa: E402

ORIG = ROOT / 'resource' / 'player' / 'player.png'
LAYOUT = ROOT / 'resource' / 'player' / 'player.json'
SRC = ROOT / 'resource' / 'player' / 'parts_ai'
OUT = ROOT / 'resource' / 'player' / 'parts'
SLOTS = ['hat', 'pj', 'pillow']
DEFAULT = {'hat': 'hat_nightcap', 'pj': 'pj_stripe', 'pillow': 'pillow_feather'}
SEARCH = 6               # 원본 픽셀과 비슷한 색을 찾는 거리 (px)
DIST_W = 10              # 거리 1px 당 색 차 가산
EXTRA = 8                # 장비가 원본 밖으로 나간 부분을 덧붙이는 최대 거리 (px)


def load(p):
    return np.asarray(Image.open(p).convert('RGBA'))


def save(a, p):
    import time
    for i in range(5):
        try:
            Image.fromarray(a).save(p)
            return
        except OSError:
            time.sleep(0.3)
    Image.fromarray(a).save(p)


def nearest_cost(orig, layer):
    """원본 픽셀마다: layer 에서 SEARCH 안의 가장 비슷한 픽셀까지 비용 (색 차 + 거리 x DIST_W)"""
    oc = orig[..., :3].astype(np.int16)
    best = np.full(orig.shape[:2], 10 ** 6, np.int32)
    for dy in range(-SEARCH, SEARCH + 1, 2):
        for dx in range(-SEARCH, SEARCH + 1, 2):
            s = np.roll(np.roll(layer, dy, 0), dx, 1)
            ok = s[..., 3] > 0
            d = np.abs(oc - s[..., :3].astype(np.int16)).sum(-1).astype(np.int32)
            cost = d + DIST_W * (abs(dx) + abs(dy))
            cost[~ok] = 10 ** 6
            np.minimum(best, cost, out=best)
    return best


def cells():
    lay = json.loads(LAYOUT.read_text(encoding='utf-8'))['states']
    return [tuple(c) for st in lay.values() for c in st['cells']]


def segment(orig):
    """칸마다 따로 계산한다 (메모리를 적게 쓰려고)"""
    opaque = orig[..., 3] > 0
    names = ['body'] + [DEFAULT[s] for s in SLOTS]
    layers = [load(SRC / f'{n}.png') for n in names]
    label = np.full(orig.shape[:2], -1, np.int8)
    for (x, y, w, h) in cells():
        o = orig[y:y + h, x:x + w]
        costs = np.stack([nearest_cost(o, L[y:y + h, x:x + w]) for L in layers])
        lab = costs.argmin(0).astype(np.int8)          # 0 몸, 1 모자, 2 잠옷, 3 베개
        lab[~opaque[y:y + h, x:x + w]] = -1
        lab = clean_labels(lab)
        label[y:y + h, x:x + w] = force_skin(o, lab)
    del layers
    return label


MIN_PIECE = 150          # 이보다 작은 부위 조각(px)은 둘레에서 가장 많은 부위로 바꾼다 (잠옷 속 흰 줄무늬가 베개로 잡히는 등)


SKIN = [(245, 188, 158), (235, 199, 178), (240, 174, 147), (228, 142, 121), (237, 211, 195)]
SKIN_LINE = [(106, 54, 51), (125, 63, 55), (88, 41, 28), (33, 15, 10)]    # 손·얼굴의 갈색 외곽선 (머리카락도 같은 색)


def force_skin(o, lab):
    """피부색 픽셀과 그 바로 옆(2px)의 갈색 외곽선은 언제나 몸 (손이 베개·잠옷 위에 있어도 지워지지 않게)"""
    rgb = o[..., :3]
    skin = np.zeros(lab.shape, bool)
    for c in SKIN:
        skin |= np.all(rgb == c, axis=-1)
    line = np.zeros(lab.shape, bool)
    for c in SKIN_LINE:
        line |= np.all(rgb == c, axis=-1)
    near = skin.copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            near |= np.roll(np.roll(skin, dy, 0), dx, 1)
    body = (skin | (line & near)) & (lab >= 0)
    lab = lab.copy()
    lab[body] = 0
    return lab


def clean_labels(label):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from scipy_free import components
    for _ in range(3):
        changed = False
        for k in range(4):
            for comp in components(label == k):
                if len(comp) >= MIN_PIECE:
                    continue
                ys, xs = comp[:, 0], comp[:, 1]
                nb = []
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
                    yy = np.clip(ys + dy, 0, label.shape[0] - 1)
                    xx = np.clip(xs + dx, 0, label.shape[1] - 1)
                    v = label[yy, xx]
                    nb += [int(t) for t in v if t >= 0 and t != k]
                if nb:
                    label[ys, xs] = max(set(nb), key=nb.count)
                    changed = True
        if not changed:
            break
    return label


def fill_nearest(colors, valid, target):
    """target 픽셀마다 valid 중 가장 가까운 픽셀의 색 (2px 단위로 번져 나간다)"""
    out = colors.copy()
    have = valid.copy()
    for _ in range(40):
        need = target & ~have
        if not need.any():
            break
        for dy, dx in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            src_have = np.roll(np.roll(have, dy, 0), dx, 1)
            src_col = np.roll(np.roll(out, dy, 0), dx, 1)
            take = need & src_have
            out[take] = src_col[take]
            have |= take
            need &= ~take
    return out, have


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1, 2):
        for dx in range(-r, r + 1, 2):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


RECOLOR_SLOTS = {'pj', 'pillow'}   # 원본 픽셀을 그대로 두고 색만 바꾸는 부위 (안쪽 선·주름·경계가 원본 그대로)
DECOR_DIST = 140                 # 장비 바탕색들과 이만큼 다른 색은 무늬(별·눈 등)로 보고 얹는다


def lum(c):
    c = np.asarray(c, np.float32)
    return c[..., 0] * 0.3 + c[..., 1] * 0.59 + c[..., 2] * 0.11


def recolor_part(orig, m, opaque, v):
    """원본 부위 픽셀의 색을 밝기 순서(백분위)대로 장비 색으로 바꾼다 + 무늬·바깥 모양은 AI 그림에서"""
    layer = np.zeros_like(orig)
    oc = orig[m][:, :3]
    # 장비 바탕색: AI 레이어에서 이 부위 근처의 불투명 픽셀
    near = dilate(m, 4) & (v[..., 3] > 0)
    vc = v[near][:, :3]
    if len(vc) == 0:
        return layer
    vl = lum(vc)
    order = np.argsort(vl)
    vc_sorted = vc[order]
    # 무늬 후보: 장비 색들 중 드문 색 (상위 몇 개 색에서 멀리 떨어진 것)
    keys, counts = np.unique(vc_sorted // 8, axis=0, return_counts=True)
    common = keys[np.argsort(counts)[::-1][:6]] * 8 + 4
    # 원본 색 -> 백분위 -> 장비 색 (무늬 색은 빼고 고른다)
    dist_common = np.abs(vc_sorted[:, None, :].astype(np.int16) - common[None].astype(np.int16)).sum(-1).min(1)
    base = vc_sorted[dist_common < DECOR_DIST]
    if len(base) == 0:
        base = vc_sorted
    ol = lum(oc)
    uniq, inv = np.unique(oc, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    pct = {}
    allsorted = np.sort(ol)
    for k, c in enumerate(uniq):
        l = lum(c)
        lo, hi = np.searchsorted(allsorted, l, 'left'), np.searchsorted(allsorted, l, 'right')
        pct[k] = ((lo + hi) / 2) / max(1, len(allsorted))
    new = np.array([base[min(len(base) - 1, int(pct[k] * len(base)))] for k in range(len(uniq))], np.uint8)
    ys, xs = np.nonzero(m)
    layer[ys, xs, :3] = new[inv]
    layer[ys, xs, 3] = 255
    # 무늬: 부위 안쪽(가장자리 2px 제외)에서 AI 그림이 바탕색과 확연히 다른 색인 곳
    inner = m & ~dilate(~m, 2)
    vv = v[..., :3].astype(np.int16)
    dc = np.abs(vv[..., None, :] - common.astype(np.int16)[None, None]).sum(-1).min(-1)
    decor = inner & (v[..., 3] > 0) & (dc >= DECOR_DIST)
    layer[decor] = v[decor]
    # 원본 밖으로 나간 장비 그림 (구름 가장자리 등): 원래 빈 곳에만
    extra = (v[..., 3] > 0) & ~opaque & dilate(m, EXTRA)
    layer[extra] = v[extra]
    return layer


def main():
    orig = load(ORIG)
    opaque = orig[..., 3] > 0
    label = segment(orig)
    vis = np.zeros_like(orig)
    pal = [(240, 200, 170, 255), (255, 210, 60, 255), (90, 140, 230, 255), (250, 250, 250, 255)]
    for k, c in enumerate(pal):
        vis[label == k] = c
    save(vis, SRC / 'segment.png')

    masks = {s: label == k + 1 for k, s in enumerate(SLOTS)}
    body = orig.copy()
    for m in masks.values():
        body[m] = 0
    OUT.mkdir(parents=True, exist_ok=True)
    save(body, OUT / 'body.png')
    for item_id, it in items.ITEMS.items():
        m = masks[it['slot']]
        layer = np.zeros_like(orig)
        if it['rarity'] == 'basic':
            layer[m] = orig[m]
        else:
            v = load(SRC / f'{item_id}.png')
            if it['slot'] in RECOLOR_SLOTS:
                layer = recolor_part(orig, m, opaque, v)
                save(layer, OUT / f'{item_id}.png')
                del v
                continue
            for (x, y, w, h) in cells():                # 칸마다 (메모리를 적게 쓰려고)
                vc, mc, oc = v[y:y + h, x:x + w], m[y:y + h, x:x + w], opaque[y:y + h, x:x + w]
                vok = vc[..., 3] > 0
                col, have = fill_nearest(vc, vok, mc)
                L = layer[y:y + h, x:x + w]
                L[mc & have] = col[mc & have]
                L[mc & have, 3] = 255
                extra = vok & ~oc & dilate(mc, EXTRA)    # 원본에서 비어 있던 곳으로 나간 장비 그림
                L[extra] = vc[extra]
            del v
        save(layer, OUT / f'{item_id}.png')
    print('fit:', {s: int(m.sum()) for s, m in masks.items()}, 'body', int((label == 0).sum()))


if __name__ == '__main__':
    main()
