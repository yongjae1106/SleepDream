"""처음 뽑은 스프라이트 위에 모자+잠옷 세트를 통째로 다시 그리는 시험 — 세트별 달리기 6 프레임 (2026-12-02).
    세트는 환경 변수 SET (mint/wool/fruit/night, 기본 mint).

    python tools/first_set_test.py ref       # 달리기 6 프레임 -> 3x2 한 장 격자 참고 그림 (위쪽 여유 넓힘)
    python tools/first_set_test.py concept   # 세트 디자인 한 장 (박하 모자 그림에서 잠옷만 박하 잠옷으로)
    python tools/first_set_test.py gen       # 달리기 6 프레임 한 장 격자(ref.png)를 세트 차림으로
    python tools/first_set_test.py read      # 칸대로 읽기 -> 모자·잠옷 자리만 새 도트, 얼굴·손발·베개는 처음 그림 -> GIF

베개는 세트와 따로 (흰 깃털 베개 그대로). 게임에는 적용하지 않는다 (결과는 resource/concept/first_set_test/<세트>/).
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402

ROOT = fo.ROOT
SET = os.environ.get('SET', 'mint')     # mint / wool / fruit / night  (예: SET=wool python tools/first_set_test.py ...)
WORK = ROOT / 'resource/concept/first_set_test' / SET
# 모자가 수면 모자보다 높을 수 있다 (딸기 시험에서 꼭지가 잘림): 위쪽 여유를 넓힌 격자
fo.Y0, fo.FH = 4, 76
fo.GH = fo.M * 2 + fo.ROWS * fo.FH + (fo.ROWS - 1) * fo.GAP
fo.N = max(fo.GW, fo.GH)
fo.WORK = WORK
OC = ROOT / 'resource/concept/outfit_codex'
CONCEPT = WORK / 'concept.png'
FULL = True     # True: 프레임 전체를 Codex 그림으로 (색만 처음 그림 팔레트에), False: 세트 자리만 바꿔 끼움

_STYLE = "Same pixel art style, same pixel size, crisp pixels, no anti-aliasing, plain white background.\n"

# 세트마다: 디자인 참고 그림(모자 그림 [+ 잠옷 그림]), 디자인 프롬프트, 동작 프롬프트에 넣는 차림 설명
SETS = {
    'mint': dict(
        refs=[OC / 'hat_mint.png'],
        concept="""Edit this pixel art character: keep the boy, his face, hair, pose, the green mint knit beanie with the
little sprout on top, the white pillow, hands and feet exactly the same. Change ONLY his pajamas into MINT PAJAMAS that
match the beanie: a soft pastel mint green button-up pajama shirt and long pajama pants, a darker mint green outline and
shading (no black outline), a cream white collar, cream piping on the sleeve cuffs and pant cuffs, and small cream round
buttons. Plain fabric, no stripes, no busy pattern, no gold or yellow decorations, not flashy - cozy and simple.
""" + _STYLE,
        name='MINT OUTFIT',
        hat='the mint green knit beanie with the small sprout on top',
        pj='the mint green pajamas (cream collar, cream cuff piping, cream buttons, plain fabric, no stripes)',
        hair='the beanie sits on the head where the nightcap sat, hair under the brim stays visible'),
    'wool': dict(
        refs=[OC / 'hat_wool_cap.png', OC / 'pj_wool.png'],
        concept="""Image 1 and image 2 show the same pixel art boy. Make ONE picture of him: keep the boy, his face, hair,
pose, the white pillow, hands and feet exactly as in image 1, and keep the fluffy cream woolly sheep cap with the two
small pink-lined sheep ears from image 1. Change ONLY his pajamas into the fluffy cream-white woolly sheep pajamas of
image 2: a puffy curly-fleece button-up top and long fleece pants, warm beige shading and a soft brown outline (no black
outline), small brown buttons. The cap and pajamas are one matching sheep set. Cozy and simple, not flashy, no gold.
""" + _STYLE,
        name='SHEEP WOOL OUTFIT',
        hat='the fluffy cream woolly sheep cap with two small sheep ears',
        pj='the fluffy cream-white woolly sheep pajamas (puffy curly fleece top and long fleece pants, small brown buttons, no stripes)',
        hair='the wool cap sits on the head where the nightcap sat, hair under its edge stays visible'),
    'fruit': dict(
        refs=[OC / 'hat_berry.png', OC / 'pj_peach.png'],
        concept="""Image 1 and image 2 show the same pixel art boy. Make ONE picture of him: keep the boy, his face, hair,
pose, the white pillow, hands and feet exactly as in image 1, and keep the soft rounded red strawberry cap with pale seed
dots and the small green leaf crown from image 1. Change ONLY his pajamas into the soft peach-pink pajamas of image 2:
a peach button-up shirt with a little white collar and long peach pants (NOT a dress), a darker peach outline and
shading (no black outline), small white buttons, plain fabric, no stripes. Cozy and simple, not flashy, no gold.
""" + _STYLE,
        name='FRUIT OUTFIT',
        hat='the rounded red strawberry cap with pale seed dots and the small green leaf crown on top',
        pj='the peach-pink pajamas (little white collar, small white buttons, long peach pants, plain fabric, no stripes)',
        hair='the strawberry cap sits on the head where the nightcap sat, hair under its edge stays visible'),
    'night': dict(
        refs=[OC / 'hat_moon.png', OC / 'pj_starry.png'],
        concept="""Image 1 and image 2 show the same pixel art boy. Make ONE picture of him: keep the boy, his face, hair,
pose, the white pillow, hands and feet exactly as in image 1, and keep the navy-blue sleeping cap with the pale-cream
crescent moon on its side and the tiny pale star at its tip from image 1. Change ONLY his pajamas into the deep
indigo-violet night-sky pajamas of image 2: a button-up top and long pants with a few small pale star dots and a short
little cape over the shoulders, a darker violet outline (no black outline). A rare, special set but still cozy and
simple: no glow, no sparkles, no gold.
""" + _STYLE,
        name='NIGHT SKY OUTFIT',
        hat='the navy-blue sleeping cap with the pale crescent moon on its side and the tiny pale star at its tip',
        pj='the deep indigo-violet night-sky pajamas (a few small pale star dots, a short little cape over the shoulders, long pants)',
        hair='the moon cap sits on the head where the nightcap sat, hair under its edge stays visible',
        # 모자(남색)를 잠옷(남보라) 색으로 맞춘다: 색상 195~245 도의 큰 덩어리(모자) -> 잠옷 색상, 채도 올림
        unify=dict(hue=(195, 250), to=266, sat=1.5), k=14),
}
# 기본 세트 = 처음 그림 그대로 (베개 조합용 바탕, tools/pillow_combos.py 가 프레임을 만든다)
SETS['basic'] = dict(refs=[], concept='', name='BASIC OUTFIT', hat='the yellow nightcap with a white pompom',
                     pj='the light blue striped pajamas', hair='')
SPEC = SETS[SET]
CONCEPT_PROMPT = SPEC['concept']

PROMPT = f"""Image 1 is a pixel art sprite sheet: six frames of a running animation of a sleepy chibi boy (messy brown hair,
a yellow nightcap with a white pompom, light blue striped pajamas, a white pillow under his arm). It is drawn on a
{fo.N}x{fo.N} pixel grid where every pixel is one {fo.FB}x{fo.FB} square block; the empty background is a green
checkerboard, one green square per pixel.

Task: dress him in the {SPEC['name']} from image 2 in all six frames: replace the yellow nightcap and pompom with
{SPEC['hat']}, and replace the blue striped pajamas with {SPEC['pj']}. The hat and pajamas must look the same in every
frame and follow each frame's pose exactly; {SPEC['hair']}.

Everything else stays pixel-for-pixel identical: face, hair, hands, feet, the white pillow, pose and position of every
frame. Redraw on EXACTLY THE SAME PIXEL GRID: every pixel one solid {fo.FB}x{fo.FB} block aligned with the checkerboard,
no anti-aliasing, no blur, no text. Keep the green checkerboard in every empty pixel.
"""


def sg(prompt, refs, out):
    pf = out.with_suffix('.prompt.txt')
    pf.write_text(prompt, encoding='utf-8')
    cmd = [str(fo.SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf)]
    for r in refs:
        cmd += ['--ref', str(r)]
    cmd += ['--out', str(out), '--report', str(out.with_suffix('.report.json'))]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
    print('ok' if out.exists() else 'fail', out.name, r.returncode, (r.stderr or '')[-400:], flush=True)
    if r.returncode == 75 or not out.exists():
        raise SystemExit(1)


def concept():
    WORK.mkdir(parents=True, exist_ok=True)
    if not CONCEPT.exists():
        sg(CONCEPT_PROMPT, SPEC['refs'], CONCEPT)


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        sg(PROMPT, [fo.WORK / 'ref.png', CONCEPT], out)


def outfit_mask(f):
    """처음 그림에서 세트가 덮는 자리 = 지킬 것(머리 높이: 모자 아닌 얼굴·머리카락 / 그 아래: 피부·갈색 윤곽, 흰 베개)을 뺀 나머지.
    (파란 도트만 고르면 줄무늬의 아주 연한 줄이 빠져 처음 잠옷 줄무늬가 남았다)"""
    r, g, b = (f[..., i].astype(int) for i in range(3))
    on = f[..., 3] > 0
    ys = np.nonzero(on.any(1))[0]
    head = np.zeros_like(on)
    head[:ys.min() + 26] = True
    warm = r > b + 20                                       # 피부·손발·갈색 윤곽
    pillow = (r + g + b > 600) & (b <= r + 5)               # 흰 베개 (잠옷 연한 줄은 푸른 기)
    keep = (head & ~fo.hat_mask(f)) | (~head & (warm | pillow))
    return on & ~keep


def unify_hat(n):
    """세트 색 맞추기 (SETS[..]['unify']): 모자 색상(hue 범위)의 큰 덩어리만 잠옷 색상으로 돌린다.
    눈동자처럼 같은 색상의 작은 조각은 그대로 (40 도트 이상 덩어리만)."""
    u = SPEC.get('unify')
    if not u:
        return
    import colorsys
    on = n[..., 3] > 0
    rgb = n[..., :3].astype(float) / 255
    mx, mn = rgb.max(-1), rgb.min(-1)
    hsv = np.array([colorsys.rgb_to_hsv(*c) for c in rgb.reshape(-1, 3)]).reshape(rgb.shape)
    hue = hsv[..., 0] * 360
    blue = on & (hue >= u['hue'][0]) & (hue <= u['hue'][1]) & (mx - mn > 0.04)
    tmp = n.copy()
    tmp[..., 3] = np.where(blue, 255, 0)
    small = fo.islands_of(tmp, 40)
    hat = blue & ~small
    for y, x in zip(*np.nonzero(hat)):
        h, sa, v = hsv[y, x]
        r, g, b = colorsys.hsv_to_rgb(u['to'] / 360, min(1, sa * u['sat']), v)
        n[y, x, :3] = (np.array([r, g, b]) * 255).round().astype(np.uint8)


def despeckle(n, zone, rounds=2):
    """격자에 덜 맞은 니트 무늬가 남긴 한 칸짜리 얼룩: 주변 8 칸에 같은 색이 하나도 없고, 주변 다수(5 칸 이상)가 한 색이면 그 색으로"""
    h, w = n.shape[:2]
    for _ in range(rounds):
        src = n.copy()
        key = src[..., 0].astype(np.int64) << 16 | src[..., 1].astype(np.int64) << 8 | src[..., 2]
        for y, x in zip(*np.nonzero(zone & (src[..., 3] > 0))):
            if not (0 < y < h - 1 and 0 < x < w - 1):
                continue
            nb = [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
            if any(src[p][3] == 0 for p in nb):
                continue                                    # 윤곽 칸은 건드리지 않는다
            ks = [key[p] for p in nb]
            if key[y, x] in ks:
                continue
            vals, cnt = np.unique(ks, return_counts=True)
            if cnt.max() >= 5:
                p = nb[ks.index(vals[cnt.argmax()])]
                n[y, x] = src[p]


def read():
    dots, shape = fo.read_dots(WORK / 'gen.png')
    Image.fromarray(dots).save(WORK / 'dots_raw.png')
    origs = fo.frames()
    news, zones = [], []
    for i, f in enumerate(origs):
        sx, sy = fo.slot(i)
        d = dots[sy:sy + fo.FH, sx:sx + fo.FW]
        cover = outfit_mask(f)
        on = f[..., 3] > 0
        ys = np.nonzero(on.any(1))[0]
        band = np.zeros_like(on)
        band[:ys.min() + 30] = True
        # 새 도트를 받는 곳: 세트 자리 + 모자 둘레(새 모자 모양) — 얼굴·손발·베개(원래 그림에서 세트 자리가 아닌 도트)는 그대로
        zone = cover | (band & ~on)                         # 머리 높이의 빈 칸은 모두 (새 모자가 더 높거나 넓어도)
        if FULL:                                            # Codex 그림 전체 (섞으면 줄무늬·방울 테두리가 남는다)
            zone = np.ones_like(on)
        n = f.copy()
        n[zone] = d[zone]
        if FULL:
            unify_hat(n)
        news.append(n)
        zones.append(zone)
    pal = np.unique(np.concatenate([f[f[..., 3] > 0][:, :3] for f in origs]), axis=0).astype(int)
    changed = np.concatenate([n[z & (n[..., 3] > 0)][:, :3] for n, z in zip(news, zones)]).astype(int)
    near = np.abs(changed[:, None] - pal[None]).sum(-1).min(1) < 30
    newpal = fo.quantize(changed[~near], SPEC.get('k', 10)).astype(int)
    for n, z in zip(news, zones):
        m = z & (n[..., 3] > 0)
        px_ = n[m][:, :3].astype(int)
        dist = np.abs(px_[:, None] - pal[None]).sum(-1)
        dn = np.abs(px_[:, None] - newpal[None]).sum(-1)
        n[m, :3] = np.where((dist.min(1) < 30)[:, None], pal[dist.argmin(1)], newpal[dn.argmin(1)]).astype(np.uint8)
    for n, z in zip(news, zones):
        despeckle(n, z)
        n[fo.islands_of(n)] = 0                             # 몸에 안 붙은 부스러기
    print(f'생성 크기 {shape[1]}x{shape[0]}, 새 색 {len(newpal)}')
    S, bg = 6, (150, 160, 200, 255)
    gif = []
    for i, (f, n) in enumerate(zip(origs, news)):
        Image.fromarray(n).save(WORK / f'run{i}.png')
        fr = Image.new('RGBA', (fo.FW * 2 + 6, fo.FH), bg)
        fr.alpha_composite(Image.fromarray(f), (0, 0))
        fr.alpha_composite(Image.fromarray(n), (fo.FW + 6, 0))
        gif.append(fr.resize((fr.width * S, fr.height * S), Image.NEAREST).convert('RGB'))
    gif[0].save(WORK / f'run_{SET}.gif', save_all=True, append_images=gif[1:], duration=100, loop=0)
    strip = Image.new('RGBA', (fo.FW * 6, fo.FH * 2 + 4), bg)
    for i, (f, n) in enumerate(zip(origs, news)):
        strip.alpha_composite(Image.fromarray(f), (i * fo.FW, 0))
        strip.alpha_composite(Image.fromarray(n), (i * fo.FW, fo.FH + 4))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(WORK / 'compare.png')
    print(WORK / f'run_{SET}.gif')


if __name__ == '__main__':
    for step in sys.argv[1:]:
        {'ref': fo.ref, 'concept': concept, 'gen': gen, 'read': read}[step]()
