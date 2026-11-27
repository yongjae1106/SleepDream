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
   단, 잠옷·베개(SWAP 에 있는 장비)는 원본 픽셀의 색 단계만 바꾸고(팔레트 교체) 별·눈 같은 무늬를 조금 얹는다
   -> 모양·음영·외곽선이 원본과 똑같아서 몸·손과 어긋나지 않는다.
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
        label[y:y + h, x:x + w] = navy_to_outfit(o, force_skin(o, lab))
    del layers
    return label


MIN_PIECE = 150          # 이보다 작은 부위 조각(px)은 둘레에서 가장 많은 부위로 바꾼다 (잠옷 속 흰 줄무늬가 베개로 잡히는 등)


SKIN = [(245, 188, 158), (235, 199, 178), (240, 174, 147), (228, 142, 121), (237, 211, 195)]
SKIN_LINE = [(106, 54, 51), (125, 63, 55), (88, 41, 28), (33, 15, 10)]    # 손·얼굴의 갈색 외곽선 (머리카락도 같은 색)


NAVY = [(19, 29, 47), (29, 30, 42), (30, 36, 50)]     # 잠옷·베개 외곽선 색 (몸·머리는 갈색 외곽선이라 안 씀)


def navy_to_outfit(o, lab):
    """몸으로 잡힌 남색 외곽선은 가장 가까운 잠옷(2)·베개(3) 쪽으로 (몸 레이어에 남아 장비 아래로 비치지 않게)"""
    navy = np.zeros(lab.shape, bool)
    for c in NAVY:
        navy |= np.all(o[..., :3] == c, axis=-1)
    todo = navy & (lab == 0)
    lab = lab.copy()
    for _ in range(12):
        if not todo.any():
            break
        for k in (3, 2):
            near = dilate(lab == k, 2) & todo
            lab[near] = k
            todo &= ~near
    # 베개·줄무늬의 흰색이 몸으로 잡힌 것도 (바로 옆 6px 안만: 눈 흰자 등은 멀어서 그대로)
    white = np.zeros(lab.shape, bool)
    for c in OUTFIT_WHITE:
        white |= np.all(o[..., :3] == c, axis=-1)
    todo = white & (lab == 0)
    for _ in range(3):
        for k in (3, 2):
            near = dilate(lab == k, 2) & todo
            lab[near] = k
            todo &= ~near
    return lab


OUTFIT_WHITE = [(215, 211, 209), (226, 227, 229), (243, 232, 221)]    # 베개 바탕·잠옷 줄무늬 흰색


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


RECOLOR_SLOTS = {'pj'}             # 원본 픽셀을 그대로 두고 색만 바꾸는 부위 (안쪽 선·주름·경계가 원본 그대로)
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


# ---------------- 베개 새로 그리기 ----------------
# 팔레트: 외곽선, 어두움, 바탕, 밝음, 하이라이트
PILLOW_STYLE = {
    'pillow_buckwheat': {'pal': [(92, 58, 38), (168, 118, 72), (204, 160, 106), (226, 190, 140), (243, 216, 172)],
                         'deco': 'stitch', 'deco_col': (120, 80, 50)},
    'pillow_cloud': {'pal': [(58, 98, 168), (138, 182, 234), (174, 210, 245), (206, 230, 252), (246, 251, 255)],
                     'deco': 'bumps', 'deco_col': (255, 255, 255)},
    'pillow_nightmare': {'pal': [(28, 16, 44), (56, 33, 80), (80, 49, 112), (108, 70, 142), (140, 100, 176)],
                         'deco': 'eye', 'deco_col': (222, 62, 84)},
}
PHASE = (1, 0)           # 원본 시트의 2px 도트 위상 (y, x)


def _d1(m):
    out = m.copy()
    out[1:] |= m[:-1]; out[:-1] |= m[1:]; out[:, 1:] |= m[:, :-1]; out[:, :-1] |= m[:, 1:]
    return out


def _e1(m):
    return ~_d1(~m)


def fill_holes(m):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from scipy_free import components
    out = m.copy()
    h, w = m.shape
    for comp in components(~m):
        ys, xs = comp[:, 0], comp[:, 1]
        if ys.min() > 0 and xs.min() > 0 and ys.max() < h - 1 and xs.max() < w - 1:
            out[ys, xs] = True
    return out


def skin_mask(o):
    rgb = o[..., :3]
    skin = np.zeros(o.shape[:2], bool)
    for c in SKIN:
        skin |= np.all(rgb == c, axis=-1)
    line = np.zeros(o.shape[:2], bool)
    for c in SKIN_LINE:
        line |= np.all(rgb == c, axis=-1)
    near = skin.copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            near |= np.roll(np.roll(skin, dy, 0), dx, 1)
    return (skin | (line & near)) & (o[..., 3] > 0)


def draw_pillow(orig, label, item_id):
    """원본 베개 자리(손에 가려진 곳 포함)를 기준으로 그 장비 베개를 새로 그리고, 손은 원본 그대로 위에 얹는다"""
    st = PILLOW_STYLE[item_id]
    pal = [np.array(c, np.uint8) for c in st['pal']]
    layer = np.zeros_like(orig)
    hand_all = skin_mask(orig)
    py, px = PHASE
    for (x, y, w, h) in cells():
        o = orig[y:y + h, x:x + w]
        lab = label[y:y + h, x:x + w]
        pil = lab == 3
        if pil.sum() < 40:
            continue
        hand = hand_all[y:y + h, x:x + w]
        region = fill_holes(pil | (hand & dilate(pil, 6)))            # 손에 가려진 베개 자리까지
        # 2px 도트 논리 격자로
        L = region[py::2, px::2].copy()
        oc = (o[..., 3] > 0)[py::2, px::2]
        L = _e1(_d1(L)) | L                                          # 작은 틈 메우기
        L = _d1(_e1(L)) if L.sum() > 30 else L                        # 삐죽한 1도트 정리
        if st['deco'] == 'bumps':                                    # 구름: 가장자리에 둥근 돌기 (원래 빈 곳으로만)
            edge = L & ~_e1(L)
            ys, xs = np.nonzero(edge)
            for k in range(0, len(ys), 5):
                cy, cx = ys[k], xs[k]
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = cy + dy, cx + dx
                        if 0 <= yy < L.shape[0] and 0 <= xx < L.shape[1] and not oc[yy, xx]:
                            L[yy, xx] = True
        if not L.any():
            continue
        # 음영: 외곽선 / 가장자리 안쪽 어두움 / 바탕 / 위·왼쪽 테두리 밝음 / 하이라이트
        img = np.zeros(L.shape + (4,), np.uint8)
        outline = L & ~_e1(L)
        inner = L & ~outline
        img[L, :3] = pal[2]
        rim_dark = inner & ~_e1(inner)
        lower_right = np.zeros_like(L)
        lower_right[:-1, :-1] = ~inner[1:, 1:]
        img[rim_dark & lower_right] = np.append(pal[1], 0)[:4] if False else img[rim_dark & lower_right]
        img[rim_dark & lower_right, :3] = pal[1]
        upper_left = np.zeros_like(L)
        upper_left[1:, 1:] = ~inner[:-1, :-1]
        img[rim_dark & upper_left & ~lower_right, :3] = pal[3]
        core = _e1(_e1(inner))
        if core.any():
            ys, xs = np.nonzero(core)
            cy0, cx0 = ys.min(), xs.min()
            hl = core & (np.add.outer(np.arange(L.shape[0]) - cy0, np.arange(L.shape[1]) - cx0) <= 2)
            img[hl, :3] = pal[4]
        img[outline, :3] = pal[0]
        img[L, 3] = 255
        # 무늬
        ys, xs = np.nonzero(inner)
        if len(ys):
            cy, cx = int(round(ys.mean())), int(round(xs.mean()))
            dc = np.array(st['deco_col'], np.uint8)
            if st['deco'] == 'eye' and inner.sum() > 20:
                for dy, dx, c in [(0, -2, 0), (0, -1, 1), (0, 0, 2), (0, 1, 1), (0, 2, 0), (-1, -1, 0), (-1, 0, 0), (-1, 1, 0),
                                  (1, -1, 0), (1, 0, 0), (1, 1, 0)]:
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < L.shape[0] and 0 <= xx < L.shape[1] and inner[yy, xx]:
                        img[yy, xx, :3] = [dc, np.array((250, 150, 160), np.uint8), np.array((30, 8, 16), np.uint8)][c]
            elif st['deco'] == 'stitch':
                ring = _e1(inner) & ~_e1(_e1(inner))
                ys2, xs2 = np.nonzero(ring)
                for k in range(len(ys2)):
                    if (ys2[k] + xs2[k]) % 2 == 0:
                        img[ys2[k], xs2[k], :3] = dc
            elif st['deco'] == 'bumps' and core.any():
                ys2, xs2 = np.nonzero(core)
                for k in range(0, len(ys2), 9):
                    img[ys2[k], xs2[k], :3] = dc
        # 2배로 키워 칸에 놓는다
        big = np.repeat(np.repeat(img, 2, 0), 2, 1)
        cell = layer[y:y + h, x:x + w]
        bh, bw = min(big.shape[0], h - py), min(big.shape[1], w - px)
        dst = cell[py:py + bh, px:px + bw]
        src = big[:bh, :bw]
        sel = src[..., 3] > 0
        dst[sel] = src[sel]
        # 손은 원본 그대로 베개 위에
        hm = hand & dilate(region, 4)
        cell[hm] = o[hm]
    return layer


# ---------------- 팔레트 교체 (잠옷·베개) ----------------
# 원본 부위 픽셀의 모양·음영·외곽선을 그대로 두고 색 단계만 바꾼다 -> 몸·손과 어긋날 일이 없다.
# 원본 색 역할: 잠옷 = 파랑 바탕/중간/그늘/외곽선 + 흰 줄무늬, 베개 = 흰 바탕/그늘 + 회청 외곽선
PJ_ROLES = {
    'base': [(170, 195, 224)], 'mid': [(146, 179, 214), (131, 166, 205)], 'shade': [(117, 155, 197)],
    'dark': [(83, 121, 170)], 'line': [(52, 78, 125), (80, 95, 132), (77, 80, 112)],
    'ink': [(19, 29, 47), (29, 30, 42), (30, 36, 50)],
    'stripe': [(243, 232, 221), (226, 227, 229), (215, 211, 209)],
    'stripe_shade': [(169, 180, 198), (144, 165, 193), (157, 167, 186)],
}
PILLOW_ROLES = {
    'hi': [(243, 232, 221)], 'base': [(226, 227, 229)], 'shade': [(215, 211, 209)],
    'dark': [(169, 180, 198), (157, 167, 186), (144, 165, 193)],
    'line': [(77, 80, 112), (80, 95, 132), (52, 78, 125)], 'ink': [(29, 30, 42), (30, 36, 50), (19, 29, 47)],
}
SWAP = {
    'pj_peach': {'base': (250, 196, 176), 'mid': (242, 180, 162), 'shade': (230, 160, 146), 'dark': (204, 124, 118),
                 'line': (148, 72, 80), 'ink': (72, 30, 40), 'stripe': (255, 230, 216), 'stripe_shade': (236, 192, 178)},
    'pj_wool': {'base': (246, 236, 212), 'mid': (238, 224, 196), 'shade': (226, 208, 176), 'dark': (206, 184, 150),
                'line': (172, 142, 106), 'ink': (96, 70, 50), 'stripe': (250, 242, 222), 'stripe_shade': (232, 216, 186)},
    'pj_starry': {'base': (100, 74, 164), 'mid': (88, 64, 150), 'shade': (76, 54, 134), 'dark': (60, 42, 114),
                  'line': (38, 24, 76), 'ink': (18, 12, 40), 'stripe': (100, 74, 164), 'stripe_shade': (88, 64, 150)},
    'pillow_buckwheat': {'hi': (226, 190, 138), 'base': (214, 174, 120), 'shade': (190, 146, 94), 'dark': (160, 114, 70),
                         'line': (106, 68, 42), 'ink': (58, 34, 20)},
    'pillow_cloud': {'hi': (214, 236, 254), 'base': (190, 222, 250), 'shade': (160, 200, 242), 'dark': (120, 164, 224),
                     'line': (66, 102, 170), 'ink': (34, 54, 104)},
    'pillow_monster': {'hi': (110, 74, 150), 'base': (96, 62, 134), 'shade': (78, 48, 114), 'dark': (60, 36, 92),
                       'line': (38, 20, 60), 'ink': (16, 8, 28)},     # 실제 그림은 AI (AI_SHAPE), 이건 틀만
    'pillow_nightmare': {'hi': (110, 74, 150), 'base': (96, 62, 134), 'shade': (78, 48, 114), 'dark': (60, 36, 92),
                         'line': (38, 20, 60), 'ink': (16, 8, 28)},
}
# 무늬: 2px 도트 격자에서 이 간격으로 듬성듬성 (색, 놓을 수 있는 원본 역할)
DOTS = {
    'pj_wool': ((255, 250, 238), ('base', 'mid'), 9),
    'pillow_buckwheat': ((150, 104, 62), ('hi', 'base'), 7),
    'pillow_cloud': ((255, 255, 255), ('hi', 'base'), 8),
}


def swap_part(orig, m, item_id, roles, body):
    pal = SWAP[item_id]
    layer = np.zeros_like(orig)
    rgb = orig[..., :3]
    # 부위 바로 바깥의 남색 외곽선은 몸으로 분류돼 있다 -> 그대로 두면 테두리가 두 겹(남색 + 새 색)으로 보여서 같이 바꾼다
    ink = np.zeros(orig.shape[:2], bool)
    for c in roles['ink']:
        ink |= np.all(rgb == c, axis=-1)
    m = m | (ink & body & dilate(m, 2))
    role_of = np.full(orig.shape[:2], '', object)
    for role, cols in roles.items():
        hit = np.zeros(orig.shape[:2], bool)
        for c in cols:
            hit |= np.all(rgb == c, axis=-1)
        hit &= m
        layer[hit, :3] = pal[role]
        layer[hit, 3] = 255
        role_of[hit] = role
    rest = m & (layer[..., 3] == 0)             # 역할이 없는 색(손 외곽선 등 몇 px)은 원본 그대로
    layer[rest] = orig[rest]
    if item_id in DOTS:
        col, ok_roles, step = DOTS[item_id]
        ok = np.isin(role_of, ok_roles) & ~dilate(~m, 4)          # 가장자리에서 떨어진 안쪽만
        ys, xs = np.nonzero(ok)
        py, px = PHASE
        ly, lx = (ys - py) // 2, (xs - px) // 2
        pick = ((lx * 5 + ly * 3) % step == 0) & ((ly * 2 + lx) % 3 == 0)
        layer[ys[pick], xs[pick], :3] = col
    ai_stars = SRC / f'{item_id}_stars.png'               # tools/outfit_full.py stars: AI 가 그린 별 (옷에 붙어 다님)
    if ai_stars.exists():
        s = load(ai_stars)
        sel = (s[..., 3] > 0) & m
        layer[sel] = s[sel]
    elif item_id == 'pj_starry':
        starry_stars(layer, m, np.isin(role_of, ('base', 'mid', 'stripe', 'stripe_shade', 'shade')),
                     np.isin(role_of, ('stripe', 'stripe_shade')))
    return layer


STAR_BIG = [(255, 236, 150), (238, 190, 84)]     # 큰 별: 가운데, 십자 팔
STAR_SMALL = (246, 208, 96)
STAR_GAP = 5            # 줄무늬를 따라 별 간격 (2px 도트)


def starry_stars(layer, m, ok_role, stripe):
    """별밤 잠옷 별 무늬: 원본 잠옷의 줄무늬 위에, 줄무늬 위쪽 끝에서부터 STAR_GAP 도트마다 놓는다.
    줄무늬는 원본 그림에서 옷 주름을 따라 그려져 있어 팔다리와 함께 움직인다 -> 별도 옷에 붙어 다닌다
    (화면 위치로 찍으면 1도트만 움직여도 별이 생겼다 사라진다). 이웃 줄무늬는 시작을 엇갈리게, 큰 별(십자)과 작은 별(점)을 번갈아."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from scipy_free import components
    py, px = PHASE
    for (x, y, w, h) in cells():
        mc = m[y:y + h, x:x + w][py::2, px::2]
        okc = (ok_role[y:y + h, x:x + w] & m[y:y + h, x:x + w])[py::2, px::2]
        st = stripe[y:y + h, x:x + w][py::2, px::2] & _e1(mc)
        comps = [c for c in components(st) if len(c) >= 3]
        comps.sort(key=lambda c: (c[:, 1].mean(), c[:, 0].min()))
        n = 0
        for k, comp in enumerate(comps):
            order = comp[np.lexsort((comp[:, 1], comp[:, 0]))]    # 위에서 아래로
            for i in range(1 + (k % 2) * 2, len(order), STAR_GAP):
                ly, lx = order[i]
                big = n % 2 == 0
                pts = [(0, 0, STAR_BIG[0])] + [(dy, dx, STAR_BIG[1]) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if not big or not all(0 <= ly + dy < mc.shape[0] and 0 <= lx + dx < mc.shape[1] and okc[ly + dy, lx + dx]
                                      for dy, dx, _ in pts):
                    pts = [(0, 0, STAR_SMALL)]
                for dy, dx, c in pts:
                    Y, X = y + py + (ly + dy) * 2, x + px + (lx + dx) * 2
                    layer[Y:Y + 2, X:X + 2, :3] = c
                n += 1


AS_IS = {'pillow_nightmare', 'pillow_monster'}   # tools/outfit_codex.py 로 다시 만든 장비 (2026-11-27)
AI_SHAPE = {'pillow_cloud', 'pillow_nightmare', 'pillow_monster'}   # 모양까지 AI 가 그린 장비
AI_REACH = {'pillow_cloud': 12, 'pillow_nightmare': 40, 'pillow_monster': 18}   # 원본 부위 밖 빈 곳으로 나가도 되는 거리 (px)


def open_outside(solid):
    """칸 테두리에서 넓은 길(4px 넘는 폭)로 닿을 수 있는 빈 곳"""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from scipy_free import components
    out = np.zeros_like(solid)
    for (x, y, w, h) in cells():
        s = solid[y:y + h, x:x + w]
        free = ~dilate(s, 2)                         # 좁은 통로는 막힌다
        reach = np.zeros_like(free)
        for comp in components(free):
            ys, xs = comp[:, 0], comp[:, 1]
            if ys.min() == 0 or xs.min() == 0 or ys.max() == h - 1 or xs.max() == w - 1:
                reach[ys, xs] = True
        out[y:y + h, x:x + w] = dilate(reach, 2) & ~s
    return out


OVER_PJ = set()         # 원래보다 조금 큰 베개: 잠옷(몸통) 앞에도 그린다 (얼굴·머리·손 위는 지움)
BEHIND = set()        # 아주 큰 베개: 캐릭터 뒤에 그린다 (objects/sprite_sheet.OUTFIT_BEHIND) -> 어디든 남겨도 몸·팔·손이 앞에 온다


def ai_shape(orig, m, opaque, swapped, v, hat, item_id, pj=None):
    """AI 가 그린 장비(parts_ai)를 쓰되: 원본 부위 자리 + 그 근처 빈 배경에만 남긴다 (몸·손·얼굴 위는 지움).
    원본 부위 자리인데 AI 그림이 비어 있는 안쪽 구멍만 팔레트 교체 색으로 메운다."""
    if item_id in BEHIND or item_id in AS_IS:          # 다 만든 그림을 그대로 (AS_IS: Codex 로 손 자리를 비워 그린 장비, 손 레이어가 위를 덮는다)
        layer = np.zeros_like(orig)
        sel = v[..., 3] > 0
        layer[sel] = v[sel]
        return layer
    ai = v[..., 3] > 0
    r, b = v[..., 0].astype(np.int16), v[..., 2].astype(np.int16)
    if item_id == 'pillow_cloud':
        ai &= b >= r - 8                              # 구름은 흰색·파랑뿐: AI 가 같이 그린 분홍 손·마젠타 잔여는 뺀다
    # 원본 베개 자리 + 근처 빈 배경 + 원본 모자 자리(모자 레이어가 위에 그려져서 가려진다 -> 구름 윗테두리가 잘리지 않게)
    allow = ~opaque | hat
    if item_id in BEHIND:
        allow = np.ones_like(opaque)
    elif item_id in OVER_PJ and pj is not None:
        allow = allow | (pj & ~dilate(skin_mask(orig), 2))
    keep = ai & (m | (allow & dilate(m, AI_REACH[item_id])))
    layer = np.zeros_like(orig)
    layer[keep] = v[keep]
    # 원래 베개 자리인데 비어 있고, 구름이나 팔·몸에 둘러싸인 곳 -> 가장 가까운 AI 구름 색으로
    #   (좁은 통로(4px 이하)로만 바깥과 이어진 틈도 구멍으로 본다: 팔 안쪽 삼각형 틈 등)
    solid = keep | (opaque & ~m)
    hole = m & ~keep & (fill_holes(solid) | ~open_outside(solid))
    lv = lum(v[..., :3])
    cut = min(150, np.percentile(lv[keep], 40)) if keep.any() else 150
    bright = keep & (lv > cut)                         # 진한 테두리 색이 아니라 몸통 색으로 (어두운 베개는 비율로)
    col, have = fill_nearest(layer, bright, hole)
    fix = hole & have
    layer[fix] = col[fix]
    layer[fix, 3] = 255
    # 도트 정리: AI 그림에서 다른 것(모자 방울 등)에 가려져 테두리 없이 잘린 곳이 게임에서 배경에 드러나면,
    #   그 가장자리 1도트를 구름 테두리 색으로 (모양은 그대로, 색만)
    cl = layer[..., 3] > 0
    dark = cl & (lum(layer[..., :3]) < 120)
    if dark.any():
        cols, cnt = np.unique(layer[dark][:, :3], axis=0, return_counts=True)
        line = cols[cnt.argmax()]
        empty = ~(cl | (opaque & ~m))
        exposed = np.zeros_like(cl)
        for dy, dx in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            exposed |= cl & np.roll(np.roll(empty, dy, 0), dx, 1)
        near_dark = np.zeros_like(cl)
        for dy, dx in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            near_dark |= np.roll(np.roll(dark, dy, 0), dx, 1)
        fix = exposed & ~dark & ~near_dark            # 바로 안쪽에 테두리가 있으면 이미 테두리가 있는 것
        layer[fix, :3] = line
    return layer


def nightmare_eye(layer, m):
    """악몽 베개: 칸마다 베개가 넓게 보이는 곳 한가운데에 빨간 눈"""
    py, px = PHASE
    eye = [(0, -2, 0), (0, -1, 1), (0, 0, 2), (0, 1, 1), (0, 2, 0), (-1, -1, 0), (-1, 0, 0), (-1, 1, 0),
           (1, -1, 0), (1, 0, 0), (1, 1, 0)]
    cols = [(222, 62, 84), (250, 150, 160), (30, 8, 16)]
    for (x, y, w, h) in cells():
        mc = m[y:y + h, x:x + w][py::2, px::2]
        inner = _e1(_e1(_e1(mc)))
        if inner.sum() < 6:
            continue
        ys, xs = np.nonzero(inner)
        k = np.argmin((ys - ys.mean()) ** 2 + (xs - xs.mean()) ** 2)
        cy, cx = ys[k], xs[k]
        for dy, dx, c in eye:
            yy, xx = cy + dy, cx + dx
            if 0 <= yy < mc.shape[0] and 0 <= xx < mc.shape[1] and mc[yy, xx]:
                Y, X = y + py + yy * 2, x + px + xx * 2
                layer[Y:Y + 2, X:X + 2, :3] = cols[c]
                layer[Y:Y + 2, X:X + 2, 3] = 255


BACK_STATES = ('idle', 'run')    # 악몽 베개를 등 뒤에 매다는 동작 (tools/nightmare_pxl.BACK_STATES)
PJ_BASE = {'pj_stripe': (170, 195, 224)}
CLOSE_R = 8                      # 몸 실루엣의 오목한 틈을 메울 반지름 (px)   # 기본 잠옷 바탕색 (나머지는 SWAP[id]['base'])


def patch_back_holes(orig, label):
    """원래 흰 베개가 몸 앞(팔 밑)에 있던 자리는 몸·잠옷 레이어에 구멍으로 남는다. 다른 베개는 그 위를 덮지만,
    악몽 베개는 대기·달리기에서 등 뒤에 매달아서 구멍이 보인다 -> 몸 실루엣 안쪽 구멍을 잠옷마다 바탕색으로 채운다."""
    lay = json.loads(LAYOUT.read_text(encoding='utf-8'))['states']
    hole = np.zeros(label.shape, bool)
    for st in BACK_STATES:
        for (x, y, w, h) in lay[st]['cells']:
            lab = label[y:y + h, x:x + w]
            person = (lab == 0) | (lab == 1) | (lab == 2)
            closed = ~dilate(~dilate(person, CLOSE_R), CLOSE_R)   # 실루엣을 부풀렸다 줄여 오목한 틈(팔과 몸 사이)까지
            inside = (fill_holes(person) | closed) & ~person & (lab == 3)
            hole[y:y + h, x:x + w] = inside
    for item_id, it in items.ITEMS.items():
        if it['slot'] != 'pj':
            continue
        path = OUT / f'{item_id}.png'
        a = np.array(Image.open(path).convert('RGBA'))
        col = PJ_BASE.get(item_id) or SWAP[item_id]['base']
        a[hole, :3] = col
        a[hole, 3] = 255
        save(a, path)


def hands_layer(sheet):
    """앞쪽 손 레이어: 피부 덩어리 중 얼굴(칸마다 가장 큰 덩어리)을 뺀 것 = 손·발. 베개 위에 다시 그려서
    손이 늘 베개를 잡고 있게 한다 (objects/sprite_sheet.OUTFIT_ORDER: 몸 -> 잠옷 -> 베개 -> 손 -> 모자).
    몸 레이어와 같은 픽셀이라 베개가 없는 곳은 겉모습이 그대로다."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from scipy_free import components
    skin = skin_mask(sheet)
    out = np.zeros_like(sheet)
    for (x, y, w, h) in cells():
        comps = sorted(components(skin[y:y + h, x:x + w]), key=len)
        for c in comps[:-1]:                          # 가장 큰 덩어리 = 얼굴
            out[y + c[:, 0], x + c[:, 1]] = sheet[y + c[:, 0], x + c[:, 1]]
    return out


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
            if item_id in SWAP:
                layer = swap_part(orig, m, item_id, PJ_ROLES if it['slot'] == 'pj' else PILLOW_ROLES, label == 0)
                if item_id == 'pillow_nightmare':
                    nightmare_eye(layer, m)
                if item_id in AI_SHAPE:
                    dot = SRC / f'{item_id}_dot.png'          # tools/dotify.py 로 진짜 도트(몇 색)로 정리한 AI 그림
                    layer = ai_shape(orig, m, opaque, layer, load(dot if dot.exists() else SRC / f'{item_id}.png'), masks['hat'], item_id, masks['pj'])
                save(layer, OUT / f'{item_id}.png')
                continue
            v = load(SRC / f'{item_id}.png')
            if it['slot'] == 'pillow':
                layer = draw_pillow(orig, label, item_id)
                save(layer, OUT / f'{item_id}.png')
                del v
                continue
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
    patch_back_holes(orig, label)
    save(hands_layer(orig), OUT / 'hands.png')
    print('fit:', {s: int(m.sum()) for s, m in masks.items()}, 'body', int((label == 0).sum()))


if __name__ == '__main__':
    main()
