"""장비 아이콘 10개 (잠옷 세트 5 + 베개 5) 를 지금 디자인으로 다시 (2026-12-03). 장신구 아이콘과 같은 방식.

    python tools/equip_icons.py ref|gen|read

격자 4x4 칸 (칸 32 도트, 도트 8px 초록 체크무늬) 중 앞 10 칸만 쓴다.
참고: 각 칸 자리에 그 장비가 실제로 보이는 그림 (세트 = 그 세트를 입은 주인공, 베개 = 베개 디자인) + 장신구 아이콘(그림체)
결과: resource/ui/icons/set_<세트>.png, pillow_<베개>.png (64px). 작업 파일: resource/concept/equip_icons/
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
WORK = ROOT / 'resource/concept/equip_icons'
N, CELL, PX = 4, 32, 8
SETS = ROOT / 'resource/concept/first_set_test'
PILLOWS = ROOT / 'resource/concept/first_pillow_test'

# (파일 이름, 참고 그림, 그릴 것)
CELLS = [
    ('set_basic', SETS / 'basic/idle/idle0.png',
     'the STRIPED SET: a yellow nightcap with a white pompom lying on neatly folded light-blue striped pajamas'),
    ('set_mint', SETS / 'mint/idle/idle0.png',
     'the MINT SET: a mint green knit beanie with a little sprout lying on folded mint green pajamas with a cream collar'),
    ('set_wool', SETS / 'wool/idle/idle0.png',
     'the WOOL SET: a fluffy cream sheep-ear cap lying on folded fluffy cream woolly pajamas'),
    ('set_fruit', SETS / 'fruit/idle/idle0.png',
     'the FRUIT SET: a red strawberry cap with a green leaf crown lying on folded peach-pink pajamas with a white collar'),
    ('set_night', SETS / 'night/idle/idle0.png',
     'the NIGHT SKY SET: a navy-violet sleeping cap with a crescent moon lying on folded deep violet pajamas with little stars'),
    ('pillow_feather', SETS / 'basic/run0.png',
     'a plain fluffy WHITE pillow with soft pale shading (the one the boy holds in the reference)'),
    ('pillow_buckwheat', PILLOWS / 'buckwheat/design.png',
     'the BUCKWHEAT pillow: tan beige-brown pillow with a darker brown outline and dotted stitched seams'),
    ('pillow_cloud', PILLOWS / 'cloud/design.png',
     'the CLOUD pillow: puffy cloud-shaped pillow, white and pale sky-blue, blue outline'),
    ('pillow_monster', PILLOWS / 'monster/design.png',
     'the MONSTER pillow: lilac blob plush with two mismatched button eyes (yellow and pink with X stitches) and a zig-zag stitched mouth'),
    ('pillow_nightmare', PILLOWS / 'nightmare/design.png',
     'the NIGHTMARE pillow: very dark navy-indigo pillow with frayed wispy corners, one glowing red eye and a light violet stitched crescent grin'),
]


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    D = N * CELL
    y, x = np.mgrid[0:D, 0:D]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    for k in range(1, N):
        g[k * CELL - 1:k * CELL + 1, :] = (60, 130, 60)
        g[:, k * CELL - 1:k * CELL + 1] = (60, 130, 60)
    Image.fromarray(g).resize((D * PX, D * PX), Image.NEAREST).save(WORK / 'ref.png')
    # 참고 그림: 같은 4x4 자리에 실제 장비 그림 (칸 256px), 왼쪽 위 번호
    S = 256
    col = Image.new('RGBA', (S * N, S * N), (46, 40, 70, 255))
    d = ImageDraw.Draw(col)
    for i, (_, src, _) in enumerate(CELLS):
        im = Image.open(src).convert('RGBA')
        k = min((S - 30) / im.width, (S - 30) / im.height)
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.NEAREST)
        cy, cx = divmod(i, N)
        col.alpha_composite(im, (cx * S + (S - im.width) // 2, cy * S + (S - im.height) // 2))
        d.text((cx * S + 8, cy * S + 6), str(i + 1), fill=(255, 255, 255, 255))
    col.save(WORK / 'designs.png')
    print('ref', WORK)


def prompt():
    lines = '\n'.join(f'{i + 1}) cell {i + 1} (row {i // N + 1}, column {i % N + 1}): {desc}' for i, (_, _, desc) in enumerate(CELLS))
    return f"""Image 1 is an empty pixel grid: {N * CELL}x{N * CELL} pixels, every pixel one {PX}x{PX} green checker square,
divided by thin dark green lines into a {N}x{N} table of cells, each cell {CELL}x{CELL} pixels (cells numbered left to right,
top to bottom). Image 2 shows, at the same cell positions, what each equipment item really looks like in my game (cells 1-5:
the boy wearing that pajama set; cells 6-10: the pillow). Copy their colors and designs. Image 3 shows the icon art style
to match exactly: chunky pixel art item icons, clear dark outline, few colors, simple 2-3 step shading.

Draw ONE item icon centred in each of the first 10 cells, about 26-28 pixels across, never touching the cell lines:
{lines}
Cells 11 to 16 stay EMPTY (only the green checkerboard).
For the pajama sets draw only the cap and the folded pajamas (no boy, no face). For pillows draw only the pillow.

Rules: pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text, no numbers. Keep the green checkerboard and the dark green cell lines in every empty pixel.
"""


def gen():
    out = WORK / 'gen.png'
    if not out.exists():
        fs.sg(prompt(), [WORK / 'ref.png', WORK / 'designs.png', ROOT / 'resource/concept/trinkets/read.png'], out)


def read():
    from sprite_gen.frames import extract as ex
    src = Image.open(WORK / 'gen.png').convert('RGBA')
    D = N * CELL
    pitch = (src.width / D, src.height / D)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGBA')).copy()[:D, :D]
    px = dots[..., :3].astype(int)
    green = np.zeros(px.shape[:2], bool)
    for c in (ti.G1, ti.G2, (60, 130, 60), (90, 170, 90)):
        green |= np.abs(px - np.array(c)).sum(-1) < 60
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    green |= (g > r + 40) & (g > b + 40) & (r < 140)
    dots[green] = 0
    Image.fromarray(dots).resize((D * 4, D * 4), Image.NEAREST).save(WORK / 'read.png')
    for i, (name, _, _) in enumerate(CELLS):
        cy, cx = divmod(i, N)
        c = dots[cy * CELL + 1:(cy + 1) * CELL - 1, cx * CELL + 1:(cx + 1) * CELL - 1].copy()
        c[fo.islands_of(c)] = 0
        ys, xs = np.nonzero(c[..., 3] > 0)
        if len(ys) == 0:
            print('빈 칸', name)
            continue
        crop = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        canvas = np.zeros((CELL, CELL, 4), np.uint8)
        h, w = crop.shape[:2]
        canvas[(CELL - h) // 2:(CELL - h) // 2 + h, (CELL - w) // 2:(CELL - w) // 2 + w] = crop
        Image.fromarray(canvas).resize((CELL * 2, CELL * 2), Image.NEAREST).save(ROOT / 'resource/ui/icons' / f'{name}.png')
        print(name, w, h)


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
