"""UI 세 번째 장: 악몽 게이지만 (테두리 자리에 한 칸 두께 흰 선 + 달 자리는 연한 칸). 1칸 = 1도트 = 16px.
    python tools/ui_kit3.py template | gen | cut
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui_kit as k1  # noqa: E402
import ui_kit2 as k2  # noqa: E402

ROOT, CONCEPT, OUT, SG = k1.ROOT, k1.CONCEPT, k1.OUT, k1.SG
GW, GH, B = 96, 64, 16
BAR = (14, 28, 78, 11)          # 게이지 테두리 상자 (x, y, w, h) 도트
MOON = (4, 23, 16, 20)          # 왼쪽 끝 달 자리


def template():
    yy, xx = np.mgrid[0:GH, 0:GW]
    even = ((yy + xx) % 2 == 0)[..., None]
    img = np.where(even, np.array(k1.GREEN, np.uint8), np.array(k1.GREEN2, np.uint8))
    x, y, w, h = MOON
    img[y:y + h, x:x + w] = np.where(even[y:y + h, x:x + w], np.array(k2.AREA, np.uint8), np.array(k2.AREA2, np.uint8))
    im = Image.fromarray(img.astype(np.uint8)).resize((GW * B, GH * B), Image.NEAREST)
    x, y, w, h = BAR
    ImageDraw.Draw(im).rectangle([x * B, y * B, (x + w) * B - 1, (y + h) * B - 1], outline=(255, 255, 255), width=B)
    im.save(CONCEPT / 'grid3_template.png')
    print(CONCEPT / 'grid3_template.png', im.size)


def prompt():
    return ('Edit the FIRST attached image: a layout grid on a green checkerboard background. It is a '
            f'{GW}x{GH} pixel grid; every checkerboard square is ONE grid pixel ({B}x{B} px).\n'
            'Draw the long horizontal nightmare GAUGE of the SECOND attached image (the bar with a crescent moon at its '
            'left end):\n'
            '- the white box line is the gauge border: recolour it lavender, keeping EXACTLY its position and thickness '
            '(one whole square). Round its two right corners by one square. The inside of the box becomes flat dark '
            'navy.\n'
            '- in the lighter green area at the left, draw a small cream crescent moon with a one-square dark plum '
            'outline, sitting over the left end of the bar (it covers the bar\'s left end).\n'
            'Same simple design and colours as the second image, NOT flashy. TRUE pixel art on that exact grid: every '
            'coloured pixel covers exactly one whole checkerboard square, no half squares, no anti-aliasing, no blur, no '
            'gradients, no text. Everything else stays the green checkerboard.\n')


def gen():
    pf = CONCEPT / 'grid3_prompt.txt'
    pf.write_text(prompt(), encoding='utf-8')
    r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf),
                        '--ref', str(CONCEPT / 'grid3_template.png'), '--ref', str(CONCEPT / 'kit_a.png'),
                        '--out', str(CONCEPT / 'grid3_gen.png'), '--report', str(CONCEPT / 'grid3_gen.report.json')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
    if r.returncode == 75:
        print(r.stderr.strip().splitlines()[-1])
        raise SystemExit(75)
    print('ok' if (CONCEPT / 'grid3_gen.png').exists() else r.stderr[-800:])


def cut():
    src = np.asarray(Image.open(CONCEPT / 'grid3_gen.png').convert('RGB'))
    grid = k1.checker_grid(src, GW, GH, k2.is_bg)
    dots = k1.read_cells(src, GW, GH, k2.is_bg, grid)
    Image.fromarray(dots).save(CONCEPT / 'grid3_dots.png')
    im = Image.fromarray(dots)
    im = im.crop(im.getbbox())
    im.resize((im.width * k1.DOT, im.height * k1.DOT), Image.NEAREST).save(OUT / 'gauge.png')
    meta = json.loads((OUT / 'kit.json').read_text(encoding='utf-8'))
    meta['gauge'] = [im.width, im.height]
    (OUT / 'kit.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print('1도트 =', round(grid[1], 2), round(grid[3], 2), 'px, gauge', meta['gauge'])


if __name__ == '__main__':
    {'template': template, 'gen': gen, 'cut': cut}[sys.argv[1]]()
