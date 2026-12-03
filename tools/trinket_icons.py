"""장신구 14종 + 보상 상자(닫힘·열림) 아이콘을 한 장 격자에 Codex 로 그려 칸대로 읽는다 (2026-12-03).

    python tools/trinket_icons.py ref|gen|read

격자: 4x4 칸, 칸 하나 32 도트 (1 도트 = 8px 초록 체크무늬 한 칸) -> 게임에서 1 도트 = 2px (아이콘 64px)
그림체 참고: 지금 장비·스킬 아이콘 (resource/ui/icons) 몇 개를 붙인 한 장
결과: resource/ui/icons/trinket_<id>.png, resource/ui/chest_closed.png, chest_open.png
     작업 파일: resource/concept/trinkets/ (ref.png, style.png, gen.png, read.png)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import trinkets  # noqa: E402

WORK = ROOT / 'resource/concept/trinkets'
N, CELL, PX = 4, 32, 8                 # 4x4 칸, 칸당 32 도트, 도트당 8px
G1, G2 = (120, 200, 120), (150, 225, 150)

# 칸 순서 (왼쪽 위부터 줄마다) 와 그릴 것
CELLS = [
    ('candy_necklace', 'a necklace on a thin string with three colorful star-shaped candies (yellow, pink, mint)'),
    ('cotton_brooch', 'a round fluffy white cotton-ball brooch with a small pink heart pin in the middle'),
    ('feather_anklet', 'an anklet: a thin pale gold chain loop with a small white feather hanging from it'),
    ('wind_clock', 'a small brass wind-up pocket clock with a key on top and a pale face'),
    ('dream_candy', 'a round wrapped candy, swirly lilac and cream wrapper twisted at both ends, with a tiny star'),
    ('sleep_mask', 'a lilac sleep mask with two closed sleepy eyes embroidered on it and a strap'),
    ('shard_pouch', 'a small drawstring cloth pouch spilling glowing pale blue star shards'),
    ('warm_milk', 'a cream mug of warm milk with a little steam curl and a blue heart on the mug'),
    ('moon_ring', 'a silver ring set with a pale glowing crescent moon gem'),
    ('firefly_jar', 'a small glass jar with a cork, three glowing yellow-green fireflies inside'),
    ('thorn_doll', 'a small stitched rag doll with button eyes and dark purple thorns poking out of it'),
    ('nightmare_charm', 'a dark navy paper talisman charm with a red eye symbol and a frayed tassel'),
    ('cloud_shoes', 'a pair of small fluffy white cloud-shaped shoes with tiny wings'),
    ('sheep_fluff', 'a big puffy tuft of cream sheep wool with a tiny golden sparkle'),
    ('chest_closed', 'a closed treasure chest: dark wood with lilac-violet metal bands, a golden star lock, fills the cell'),
    ('chest_open', 'the SAME chest opened: lid up, soft golden light and tiny stars coming out, fills the cell'),
]
STYLE_ICONS = ['pillow_cloud', 'hat_moon', 'skill_starfall', 'pillow_nightmare', 'skill_bubble', 'pj_starry']


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    D = N * CELL
    y, x = np.mgrid[0:D, 0:D]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(G1, np.uint8), np.array(G2, np.uint8))
    # 칸 경계: 한 도트 굵기 진한 초록 선 (그림은 그 안에)
    for k in range(1, N):
        g[k * CELL - 1:k * CELL + 1, :] = (60, 130, 60)
        g[:, k * CELL - 1:k * CELL + 1] = (60, 130, 60)
    Image.fromarray(g).resize((D * PX, D * PX), Image.NEAREST).save(WORK / 'ref.png')
    # 그림체 참고: 지금 아이콘 6 개를 3x2 로
    ims = [Image.open(ROOT / 'resource/ui/icons' / f'{n}.png').convert('RGBA') for n in STYLE_ICONS]
    st = Image.new('RGBA', (56 * 3 + 40, 56 * 2 + 30), (40, 34, 60, 255))
    for i, im in enumerate(ims):
        st.alpha_composite(im, (10 + (i % 3) * 66, 10 + (i // 3) * 66))
    st.resize((st.width * 4, st.height * 4), Image.NEAREST).save(WORK / 'style.png')
    print('ref', WORK / 'ref.png')


def prompt():
    rows = []
    for r in range(N):
        items = [f'{c + 1}) {CELLS[r * N + c][1]}' for c in range(N)]
        rows.append(f'Row {r + 1} (top to bottom), left to right: ' + '; '.join(items) + '.')
    return f"""Image 1 is an empty pixel grid: {N * CELL}x{N * CELL} pixels, every pixel one {PX}x{PX} green checker square,
divided by thin dark green lines into a {N}x{N} table of cells, each cell {CELL}x{CELL} pixels.
Image 2 shows the art style to match: small game item icons, chunky pixel art, clear dark outline around every icon,
few colors per icon, soft lilac / cream / pale blue dreamy palette with a few warm accents, simple 2-3 step shading.

Draw ONE item icon centred in each cell, each icon about 26-28 pixels across, never touching the cell lines:
{chr(10).join(rows)}

Rules: pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard,
hard edges, no anti-aliasing, no blur, no text, no numbers. Every icon has a clear dark outline.
Keep the green checkerboard and the dark green cell lines in every empty pixel.
"""


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        fs.sg(prompt(), [WORK / 'ref.png', WORK / 'style.png'], out)


def read():
    from sprite_gen.frames import extract as ex
    src = Image.open(WORK / 'gen.png').convert('RGBA')
    D = N * CELL
    pitch = (src.width / D, src.height / D)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGBA')).copy()
    dots = dots[:D, :D]
    # 체크무늬·칸 선: 바탕 초록 세 가지와 가까운 색만 (반딧불 같은 연두색은 남긴다)
    px = dots[..., :3].astype(int)
    green = np.zeros(px.shape[:2], bool)
    for c in (G1, G2, (60, 130, 60), (90, 170, 90)):
        green |= np.abs(px - np.array(c)).sum(-1) < 60
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    green |= (g > r + 40) & (g > b + 40) & (r < 140)               # 진한 초록 선
    dots[green] = 0
    Image.fromarray(dots).resize((D * 4, D * 4), Image.NEAREST).save(WORK / 'read.png')
    out_icons = ROOT / 'resource/ui/icons'
    for i, (name, _) in enumerate(CELLS):
        cy, cx = divmod(i, N)
        c = dots[cy * CELL + 1:(cy + 1) * CELL - 1, cx * CELL + 1:(cx + 1) * CELL - 1].copy()
        on = c[..., 3] > 0
        c[fo.islands_of(c)] = 0                                         # 떨어진 부스러기
        ys, xs = np.nonzero(c[..., 3] > 0)
        if len(ys) == 0:
            print('빈 칸', name)
            continue
        crop = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        S = CELL
        canvas = np.zeros((S, S, 4), np.uint8)
        h, w = crop.shape[:2]
        canvas[(S - h) // 2:(S - h) // 2 + h, (S - w) // 2:(S - w) // 2 + w] = crop
        im = Image.fromarray(canvas).resize((S * 2, S * 2), Image.NEAREST)        # 1 도트 = 2px
        if name.startswith('chest'):                                 # 상자는 바닥에 붙게 여백 없이
            Image.fromarray(crop).resize((w * 2, h * 2), Image.NEAREST).save(ROOT / 'resource/ui' / f'{name}.png')
        else:
            im.save(out_icons / f'trinket_{name}.png')
        print(name, w, h, int(on.sum()))


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
