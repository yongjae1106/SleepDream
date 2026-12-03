"""세트+베개 한 조합의 나머지 7 동작 — 세트 동작 프레임 위에 Codex 로 흰 베개만 새 베개로, 프레임 통째로 씀 (2026-12-02).

    SET=mint PILLOW=cloud python tools/first_pillow_all.py ref|gen|read [동작...]

바탕: resource/concept/first_set_test/<세트>/<동작>/<동작><k>.png (first_set_all.py 결과)
색: 같은 조합의 달리기 결과(first_pillow_test.py WHOLE=1, whole_<세트>/run0~5.png) 색에 맞춘다.
결과: resource/concept/first_pillow_test/<베개>/whole_<세트>/<동작>/ (ref.png, gen.png, <동작><k>.png, compare.png, <동작>.gif)
게임에는 적용하지 않는다.
"""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402
import first_set_all as fa      # noqa: E402

ROOT = fo.ROOT
SET = fs.SET
PILLOW = os.environ.get('PILLOW', 'cloud')
SET_DIR = ROOT / 'resource/concept/first_set_test' / SET
PDIR = ROOT / 'resource/concept/first_pillow_test' / PILLOW
WORK = PDIR / f'whole_{SET}'
DESIGN = PDIR / 'design.png'
LOOK = {
    'basic': 'a yellow nightcap with a white pompom, light blue striped pajamas',
    'night': 'a navy-violet sleeping cap with a crescent moon, deep violet night-sky pajamas',
    'mint': 'a mint green knit beanie with a little sprout, mint green pajamas with a cream collar',
    'wool': 'a fluffy cream woolly sheep cap with sheep ears, fluffy cream woolly pajamas',
    'fruit': 'a red strawberry cap with a green leaf crown, peach-pink pajamas with a white collar',
}
DESC = {
    'buckwheat': 'a tan buckwheat-husk pillow: warm beige-brown fabric, a darker brown outline and a dotted stitched seam along the edges',
    'cloud': 'a fluffy cloud pillow: a puffy cloud shape with round bumps, white and pale sky-blue shading, a blue outline',
    'monster': 'a squishy lilac blob-shaped plush monster pillow: soft lilac fabric with a purple outline, two mismatched button eyes (one yellow, one pink, each with an X stitch), a zig-zag stitched mouth, a stitched seam on the top corner and a cream fabric patch on the bottom corner',
    'nightmare': 'a deep indigo nightmare pillow: a dark indigo-violet pillow with a dark outline, a wide stitched crescent-moon grin in light violet, one glowing red eye, and frayed shadowy torn-looking corners that curl like wisps',
}


def base(st, g):
    return [np.asarray(Image.open(SET_DIR / st / f'{st}{k}.png').convert('RGBA')).copy() for k in range(g['n'])]


def ref(st):
    g = fa.geom(st)
    d = WORK / st
    d.mkdir(parents=True, exist_ok=True)
    grid = np.zeros((g['N'], g['N'], 4), np.uint8)
    for i, f in enumerate(base(st, g)):
        sx, sy = fa.slot(i, g)
        grid[sy:sy + g['fh'], sx:sx + g['fw']] = f
    rgb = np.where(grid[..., 3:] > 0, grid[..., :3], fa.checker(g['N']))
    Image.fromarray(rgb.astype(np.uint8)).resize((g['N'] * g['fb'], g['N'] * g['fb']), Image.NEAREST).save(d / 'ref.png')
    print(st, g, flush=True)


def prompt(st, g):
    n = g['n']
    return f"""Image 1 is a pixel art sprite sheet: {n} frames of a {fa.MOTION[st]} animation of a sleepy chibi boy (messy
brown hair, {LOOK[SET]}, a white pillow). It is drawn on a {g['N']}x{g['N']} pixel grid where every pixel is one
{g['fb']}x{g['fb']} square block; the empty background is a green checkerboard, one green square per pixel.

Task: replace ONLY the white pillow with the pillow from image 2: {DESC[PILLOW]}.{os.environ.get("EXTRA", "")} In every frame the new pillow takes
the white pillow's place, size (it may be a little bigger) and angle, and he holds or swings it exactly the same way;
hands and sleeves that are in front of the white pillow stay in front of the new pillow. Draw the SAME pillow in all {n}
frames.

Everything else must stay pixel-for-pixel identical: cap, face, hair, pajamas, hands, feet, pose and position of every
frame. Redraw on EXACTLY THE SAME PIXEL GRID: every pixel one solid {g['fb']}x{g['fb']} block aligned with the
checkerboard, no anti-aliasing, no blur, no text. Keep the green checkerboard in every empty pixel.
"""


def gen(st):
    g = fa.geom(st)
    out = WORK / st / 'gen.png'
    if not out.exists():
        fs.sg(prompt(st, g), [WORK / st / 'ref.png', DESIGN] + ([Path(os.environ['REF3'])] if os.environ.get('REF3') else []), out)


def palette():
    """같은 조합 달리기 결과의 색 = 이 조합 팔레트"""
    cols = np.concatenate([np.asarray(Image.open(WORK / f'run{k}.png').convert('RGBA')).reshape(-1, 4) for k in range(6)])
    return np.unique(cols[cols[:, 3] > 0][:, :3], axis=0).astype(int)


def read(st):
    g = fa.geom(st)
    d = WORK / st
    dots, shape = fa.read_dots(d / 'gen.png', g['N'])
    pal = palette()
    origs = base(st, g)
    news = []
    for i in range(g['n']):
        sx, sy = fa.slot(i, g)
        n = dots[sy:sy + g['fh'], sx:sx + g['fw']].copy()
        m = n[..., 3] > 0
        px_ = n[m][:, :3].astype(int)
        n[m, :3] = pal[np.abs(px_[:, None] - pal[None]).sum(-1).argmin(1)].astype(np.uint8)
        fs.despeckle(n, np.ones(m.shape, bool))
        n[fo.islands_of(n)] = 0
        news.append(n)
        Image.fromarray(n).save(d / f'{st}{i}.png')
    S, bg = 5, (150, 160, 200, 255)
    fw, fh = g['fw'], g['fh']
    fps = fa.LAYOUT['states'][st]['fps']
    gif = []
    for f, n in zip(origs, news):
        fr = Image.new('RGBA', (fw * 2 + 6, fh), bg)
        fr.alpha_composite(Image.fromarray(f), (0, 0))
        fr.alpha_composite(Image.fromarray(n), (fw + 6, 0))
        gif.append(fr.resize((fr.width * S, fr.height * S), Image.NEAREST).convert('RGB'))
    gif[0].save(d / f'{st}.gif', save_all=True, append_images=gif[1:], duration=int(1000 / fps), loop=0)
    strip = Image.new('RGBA', (fw * len(news), fh * 2 + 4), bg)
    for i, (f, n) in enumerate(zip(origs, news)):
        strip.alpha_composite(Image.fromarray(f), (i * fw, 0))
        strip.alpha_composite(Image.fromarray(n), (i * fw, fh + 4))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(d / 'compare.png')
    print(st, f'생성 {shape[1]}x{shape[0]}', d / f'{st}.gif', flush=True)


if __name__ == '__main__':
    step = sys.argv[1]
    for st in sys.argv[2:] or fa.STATES:
        {'ref': ref, 'gen': gen, 'read': read}[step](st)
