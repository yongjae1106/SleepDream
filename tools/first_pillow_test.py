"""베개(무기)는 세트와 따로: 처음 그림 달리기 6 프레임에서 흰 베개만 새 베개로 다시 그려(Codex) 베개 층을 뽑고,
아무 세트 프레임 위에 바꿔 끼우는 시험 (2026-12-02).

    PILLOW=cloud python tools/first_pillow_test.py ref gen read [세트...]

- ref : 밤하늘 세트 달리기 6 프레임 한 장 격자 (first_set_test 와 같은 격자, 1도트=8px; BASE=세트 로 바꿀 수 있음)
- gen : Codex 로 흰 베개만 새 베개로 (아이콘 resource/ui/icons/pillow_<베개>.png 를 디자인 참고로)
- read: 칸대로 읽기 -> 베개 층(처음 그림과 달라진 베개 둘레 도트) -> 세트 프레임의 흰 베개를 지우고 베개 층을 얹음 -> GIF
게임에는 적용하지 않는다 (결과는 resource/concept/first_pillow_test/<베개>/).
"""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402  (격자 크기: 위쪽 여유 넓힌 것)

ROOT = fo.ROOT
PILLOW = os.environ.get('PILLOW', 'cloud')
WORK = ROOT / 'resource/concept/first_pillow_test' / PILLOW
fo.WORK = WORK
ICON = ROOT / f'resource/ui/icons/pillow_{PILLOW}.png'
DESIGN = WORK / 'design.png'
# 베개를 그릴 바탕: 처음 그림의 하늘색 잠옷은 구름 베개와 색이 거의 같아 소매·베개가 안 갈렸다 -> 보라색 밤하늘 세트 위에 그린다
BASE = os.environ.get('BASE', 'night')
BASE_DIR = ROOT / 'resource/concept/first_set_test' / BASE
# WHOLE=1: 세트와 똑같이 — 세트 프레임 위에 베개를 그리게 하고 프레임 전체를 Codex 그림으로 (조합마다 따로)
WHOLE = os.environ.get('WHOLE') == '1'
if WHOLE:
    WORK = WORK / f'whole_{BASE}'
    fo.WORK = WORK
BASE_LOOK = {
    'basic': 'a yellow nightcap with a white pompom, light blue striped pajamas',
    'night': 'a navy-violet sleeping cap with a crescent moon, deep violet night-sky pajamas',
    'mint': 'a mint green knit beanie with a little sprout, mint green pajamas with a cream collar',
    'wool': 'a fluffy cream woolly sheep cap with sheep ears, fluffy cream woolly pajamas',
    'fruit': 'a red strawberry cap with a green leaf crown, peach-pink pajamas with a white collar',
}


def base_frames():
    return [np.asarray(Image.open(BASE_DIR / f'run{i}.png').convert('RGBA')).copy() for i in range(6)]


def base_ref():
    g = np.zeros((fo.N, fo.N, 4), np.uint8)
    for i, f in enumerate(base_frames()):
        sx, sy = fo.slot(i)
        g[sy:sy + fo.FH, sx:sx + fo.FW] = f
    rgb = np.where(g[..., 3:] > 0, g[..., :3], fo.checker())
    Image.fromarray(rgb.astype(np.uint8)).resize((fo.N * fo.FB, fo.N * fo.FB), Image.NEAREST).save(WORK / 'ref.png')
DESC = {
    'buckwheat': 'a tan buckwheat-husk pillow: warm beige-brown fabric, a darker brown outline and a dotted stitched seam along the edges',
    'cloud': 'a fluffy cloud pillow: a puffy cloud shape with round bumps, white and pale sky-blue shading, a blue outline',
    'monster': 'a squishy lilac blob-shaped plush monster pillow: soft lilac fabric with a purple outline, two mismatched button eyes (one yellow, one pink, each with an X stitch), a zig-zag stitched mouth, a stitched seam on the top corner and a cream fabric patch on the bottom corner',
    'nightmare': 'a deep indigo nightmare pillow: a dark indigo-violet pillow with a dark outline, a wide stitched crescent-moon grin in light violet, one glowing red eye, and frayed shadowy torn-looking corners that curl like wisps',
    'feather': 'a white feather pillow: a plain cream-white pillow with a blue-gray outline and a small feather',
}


def design():
    """아이콘(56px)을 흰 바탕에 크게 — Codex 디자인 참고"""
    WORK.mkdir(parents=True, exist_ok=True)
    ic = Image.open(ICON).convert('RGBA')
    big = ic.resize((ic.width * 12, ic.height * 12), Image.NEAREST)
    bg = Image.new('RGBA', (big.width + 160, big.height + 160), (255, 255, 255, 255))
    bg.alpha_composite(big, (80, 80))
    bg.convert('RGB').save(DESIGN)


def prompt():
    return f"""Image 1 is a pixel art sprite sheet: six frames of a running animation of a sleepy chibi boy (messy brown hair,
{BASE_LOOK[BASE]}, a white pillow under his arm). It is drawn on a
{fo.N}x{fo.N} pixel grid where every pixel is one {fo.FB}x{fo.FB} square block; the empty background is a green
checkerboard, one green square per pixel.

Task: replace ONLY the white pillow under his arm with the pillow from image 2: {DESC[PILLOW]}.{os.environ.get("EXTRA", "")} Same size as the white
pillow (it may be a little bigger), held under the arm in exactly the same place and the same way in every frame; the
hand and arm that hold it stay in front of it like before. Draw the SAME pillow in all six frames.

Everything else must stay pixel-for-pixel identical: cap, face, hair, pajamas, hands, feet, pose and position of
every frame; the sleeve and the hand that hold the pillow stay in front of it. Redraw on EXACTLY THE SAME PIXEL GRID: every pixel one solid {fo.FB}x{fo.FB} block aligned with the
checkerboard, no anti-aliasing, no blur, no text. Keep the green checkerboard in every empty pixel.
"""


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        fs.sg(prompt(), [WORK / 'ref.png', DESIGN if DESIGN.exists() else WORK.parent / 'design.png'] + ([Path(os.environ['REF3'])] if os.environ.get('REF3') else []), out)


def white_pillow(f):
    """흰 베개 자리: 머리 높이 아래의 흰·크림 도트 + 그 바로 둘레 어두운 윤곽"""
    r, g, b = (f[..., i].astype(int) for i in range(3))
    on = f[..., 3] > 0
    ys = np.nonzero(on.any(1))[0]
    low = np.zeros_like(on)
    low[ys.min() + 30:] = True
    white = on & low & (r + g + b > 560) & (np.abs(r - b) < 45)
    dark = on & (r + g + b < 200)
    return white | (fo.grow(white, 1) & dark)


def icon_pal():
    ic = np.asarray(Image.open(ICON).convert('RGBA'))
    return np.unique(ic[ic[..., 3] > 0][:, :3], axis=0).astype(int)


def fill_holes(m):
    """바깥에서 닿지 않는 빈 곳을 채운다"""
    h, w = m.shape
    out = np.zeros((h + 2, w + 2), bool)
    mm = np.zeros((h + 2, w + 2), bool)
    mm[1:-1, 1:-1] = m
    stack = [(0, 0)]
    out[0, 0] = True
    while stack:
        y, x = stack.pop()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h + 2 and 0 <= nx < w + 2 and not out[ny, nx] and not mm[ny, nx]:
                out[ny, nx] = True
                stack.append((ny, nx))
    return ~out[1:-1, 1:-1]


def biggest(m):
    t = np.zeros(m.shape + (4,), np.uint8)
    t[..., 3] = m * 255
    best, comps = None, []
    vis = m.copy()
    seen = np.zeros_like(m)
    for y0, x0 in zip(*np.nonzero(vis)):
        if seen[y0, x0]:
            continue
        comp, st = [], [(y0, x0)]
        seen[y0, x0] = True
        while st:
            y, x = st.pop()
            comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < m.shape[0] and 0 <= nx < m.shape[1] and vis[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        st.append((ny, nx))
        if best is None or len(comp) > len(best):
            best = comp
    out = np.zeros_like(m)
    if best:
        out[tuple(np.array(best).T)] = True
    return out


OUTLINE = {   # 베개 윤곽 색 고르기 (r, g, b -> bool): 아이콘 윤곽색. 잠옷 윤곽(회청색)과 헷갈리지 않게 채도로
    'cloud': lambda r, g, b: (b > 80) & (b - r >= 75) & (r + g + b < 360),
    'buckwheat': lambda r, g, b: (r > g + 15) & (g > b) & (r + g + b < 330),
    'monster': lambda r, g, b: (r + g + b < 180) & (b >= g),
    'nightmare': lambda r, g, b: (r + g + b < 180) & (r >= g),
    'feather': lambda r, g, b: (b > r + 20) & (r + g + b < 360),
}


def layer(f, d):
    """베개 층 -> (층, 베개 자리, 앞에 있는 팔·손 자리)
    - 베개 자리: 새 베개 윤곽으로 둘러싸인 곳 (가장 큰 덩어리, 구멍 메움)
    - 앞(팔·손): 베개 자리 안에서 처음 그림의 몸 도트인데 Codex 가 바꾸지 않은 곳 -> 세트 프레임 것을 그대로 둔다"""
    old = white_pillow(f)
    on_f, on_d = f[..., 3] > 0, d[..., 3] > 0
    ys = np.nonzero(on_f.any(1))[0]
    low = np.zeros_like(on_f)
    low[ys.min() + 28:] = True
    zone = fo.grow(old, 8) & low & on_d
    r, g, b = (d[..., i].astype(int) for i in range(3))
    ol = zone & OUTLINE[PILLOW](r, g, b)
    outline = biggest(fo.grow(ol, 2)) & ol                  # 끊긴 윤곽 조각도 한 덩어리로
    # 팔이 지나가는 곳은 윤곽이 크게 끊긴다: 줄마다·칸마다 윤곽 양 끝 사이를 채워 겹치는 곳 = 베개 자리
    rows_, cols_ = np.zeros_like(outline), np.zeros_like(outline)
    for y in np.nonzero(outline.any(1))[0]:
        xs = np.nonzero(outline[y])[0]
        rows_[y, xs.min():xs.max() + 1] = True
    for x in np.nonzero(outline.any(0))[0]:
        ys_ = np.nonzero(outline[:, x])[0]
        cols_[ys_.min():ys_.max() + 1, x] = True
    region = ((rows_ & cols_) | outline) & on_d
    diff = np.abs(f[..., :3].astype(int) - d[..., :3].astype(int)).sum(-1)
    front = region & on_f & ~old & (diff < 70) & ~outline
    lay = np.zeros_like(d)
    keep = region & ~front
    lay[keep] = d[keep]
    return lay, region, front, old


def make_lut(bases, sets_, olds):
    """바탕(밤하늘) 색 -> 세트 색: 같은 자리 도트끼리 짝지어 가장 많이 나온 색 (베개 둘레는 뺌)"""
    from collections import Counter, defaultdict
    votes = defaultdict(Counter)
    for f, s, old in zip(bases, sets_, olds):
        m = (f[..., 3] > 0) & (s[..., 3] > 0) & ~fo.grow(old, 2)
        for a_, b_ in zip(f[m][:, :3], s[m][:, :3]):
            votes[tuple(int(v) for v in a_)][tuple(int(v) for v in b_)] += 1
    keys = np.array(list(votes), int)
    vals = np.array([votes[k].most_common(1)[0][0] for k in votes], int)
    return keys, vals


def put(s, d, region, front, old, lut, bpal):
    """세트 프레임 s 에 베개 자리를 통째로 얹는다:
    - 베개 자리 안: Codex 그림 그대로 (베개 + 앞에 있는 손·소매). 앞의 소매·손은 밤하늘 색 -> 세트 색 (lut)
    - 베개 자리 밖의 흰 베개 남은 것(바탕 베개 둘레)은 지우고, 세트 옷 이웃 색으로 메운다"""
    n = s.copy()
    erase = white_pillow(s) & fo.grow(old, 3) & ~region
    n[erase] = 0
    n[region] = d[region]
    if front.any():
        px_ = d[front][:, :3].astype(int)
        snap = bpal[np.abs(px_[:, None] - bpal[None]).sum(-1).argmin(1)]                 # 밤하늘 팔레트로
        keys, vals = lut
        n[front, :3] = vals[np.abs(snap[:, None] - keys[None]).sum(-1).argmin(1)].astype(np.uint8)
    for _ in range(3):
        for y, x in zip(*np.nonzero(erase & (n[..., 3] == 0))):
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < n.shape[0] and 0 <= xx < n.shape[1] and n[yy, xx, 3] and not erase[yy, xx]:
                    n[y, x] = n[yy, xx]
                    break
    n[fo.islands_of(n)] = 0
    return n


def pillow_palette(other):
    """세트 <other> 조합에서 쓴 이 베개의 색 = 그 조합 달리기 색 - 그 세트 색"""
    def cols(d):
        c = np.concatenate([np.asarray(Image.open(d / f'run{k}.png').convert('RGBA')).reshape(-1, 4) for k in range(6)])
        return np.unique(c[c[:, 3] > 0][:, :3], axis=0).astype(int)
    combo = cols(ROOT / 'resource/concept/first_pillow_test' / PILLOW / f'whole_{other}')
    setp = cols(ROOT / 'resource/concept/first_set_test' / other)
    return combo[np.abs(combo[:, None] - setp[None]).sum(-1).min(1) > 0]


def read_whole():
    """세트와 같은 읽기: 프레임 전체 Codex 그림, 색은 세트 달리기 색 + 새 베개 색(아이콘 쪽에 가까운 색 8)"""
    dots, shape = fo.read_dots(WORK / 'gen.png')
    origs = base_frames()
    spal = np.unique(np.concatenate([f[f[..., 3] > 0][:, :3] for f in origs]), axis=0).astype(int)
    news = []
    for i in range(6):
        sx, sy = fo.slot(i)
        news.append(dots[sy:sy + fo.FH, sx:sx + fo.FW].copy())
    if os.environ.get('PAL_FROM'):                      # 베개 색을 다른 세트 조합과 똑같이 (예: 밤하늘+악몽 = 기본+악몽 베개 색)
        spal = np.concatenate([spal, pillow_palette(os.environ['PAL_FROM'])])
    allpx = np.concatenate([n[n[..., 3] > 0][:, :3] for n in news]).astype(int)
    near = np.abs(allpx[:, None] - spal[None]).sum(-1).min(1) < 30
    newpal = fo.quantize(allpx[~near], 8).astype(int)
    for n in news:
        m = n[..., 3] > 0
        px_ = n[m][:, :3].astype(int)
        ds = np.abs(px_[:, None] - spal[None]).sum(-1)
        dn = np.abs(px_[:, None] - newpal[None]).sum(-1)
        n[m, :3] = np.where((ds.min(1) < 30)[:, None], spal[ds.argmin(1)], newpal[dn.argmin(1)]).astype(np.uint8)
        fs.despeckle(n, np.ones(m.shape, bool))
        n[fo.islands_of(n)] = 0
    S, bg = 6, (150, 160, 200, 255)
    gif = []
    for i, (f, n) in enumerate(zip(origs, news)):
        Image.fromarray(n).save(WORK / f'run{i}.png')
        fr = Image.new('RGBA', (fo.FW * 2 + 6, fo.FH), bg)
        fr.alpha_composite(Image.fromarray(f), (0, 0))
        fr.alpha_composite(Image.fromarray(n), (fo.FW + 6, 0))
        gif.append(fr.resize((fr.width * S, fr.height * S), Image.NEAREST).convert('RGB'))
    gif[0].save(WORK / f'run_{BASE}_{PILLOW}.gif', save_all=True, append_images=gif[1:], duration=100, loop=0)
    strip = Image.new('RGBA', (fo.FW * 6, fo.FH * 2 + 4), bg)
    for i, (f, n) in enumerate(zip(origs, news)):
        strip.alpha_composite(Image.fromarray(f), (i * fo.FW, 0))
        strip.alpha_composite(Image.fromarray(n), (i * fo.FW, fo.FH + 4))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(WORK / 'compare.png')
    print(f'생성 {shape[1]}x{shape[0]}, 새 색 {len(newpal)}', WORK / f'run_{BASE}_{PILLOW}.gif', flush=True)


def read(sets):
    dots, shape = fo.read_dots(WORK / 'gen.png')
    origs = base_frames()
    bpal = np.unique(np.concatenate([f[f[..., 3] > 0][:, :3] for f in origs]), axis=0).astype(int)
    lays = []
    for i, f in enumerate(origs):
        sx, sy = fo.slot(i)
        d = dots[sy:sy + fo.FH, sx:sx + fo.FW].copy()
        lay, reg, front, old = layer(f, d)
        Image.fromarray(lay).save(WORK / f'layer{i}.png')
        lays.append((d, reg, front, old))
    rows = [('처음 그림', fo.frames())]
    for st in sets:
        sd = ROOT / 'resource/concept/first_set_test' / st
        rows.append((st, [np.asarray(Image.open(sd / f'run{i}.png').convert('RGBA')) for i in range(6)]))
    olds = [l[3] for l in lays]
    out = []
    for name, fr in rows:
        lut = make_lut(origs, fr, olds)
        out.append((name, [put(s, *l, lut, bpal) for s, l in zip(fr, lays)]))
    rows = out
    S, bg = 6, (150, 160, 200, 255)
    gif = []
    for k in range(6):
        fr = Image.new('RGBA', ((fo.FW + 4) * len(rows), fo.FH), bg)
        for j, (_, frs) in enumerate(rows):
            fr.alpha_composite(Image.fromarray(frs[k]), (j * (fo.FW + 4), 0))
        gif.append(fr.resize((fr.width * S, fr.height * S), Image.NEAREST).convert('RGB'))
    gif[0].save(WORK / f'run_{PILLOW}.gif', save_all=True, append_images=gif[1:], duration=100, loop=0)
    strip = Image.new('RGBA', (fo.FW * 6, (fo.FH + 4) * len(rows)), bg)
    for j, (_, frs) in enumerate(rows):
        for i, n in enumerate(frs):
            strip.alpha_composite(Image.fromarray(n), (i * fo.FW, j * (fo.FH + 4)))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(WORK / 'compare.png')
    print(f'생성 {shape[1]}x{shape[0]}', WORK / f'run_{PILLOW}.gif', flush=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    steps = [a for a in args if a in ('ref', 'gen', 'read')]
    sets = [a for a in args if a not in steps] or ['mint', 'night']
    for step in steps:
        if step == 'ref':
            WORK.mkdir(parents=True, exist_ok=True)
            if not WHOLE:
                design()
            base_ref()
        elif step == 'gen':
            gen()
        else:
            read_whole() if WHOLE else read(sets)
