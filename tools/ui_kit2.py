"""UI 두 번째 장: 테두리 상자 없이 그릴 조각 (하트·꿈 조각·악몽 게이지). tools/ui_kit.py 와 같은 격자 방식.
    python tools/ui_kit2.py template | gen | cut
틀: 초록 체크무늬(1칸 = 1도트 = 24px), 조각 자리는 체크무늬를 연한 색으로 칠해 표시(선 없음).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui_kit as k1  # noqa: E402

ROOT, CONCEPT, OUT, SG = k1.ROOT, k1.CONCEPT, k1.OUT, k1.SG
GW, GH, B = 64, 42, 24
GREEN, GREEN2 = k1.GREEN, k1.GREEN2
AREA, AREA2 = (150, 255, 150), (120, 225, 120)      # 조각 자리: 연한 초록 체크무늬

PIECES = {
    'heart_full':  ((3, 3, 13, 12), 'a full heart icon: soft pink-red with a darker red one-pixel outline and a tiny '
                                    'white highlight'),
    'heart_empty': ((19, 3, 13, 12), 'the same heart shape empty: a muted purple one-pixel outline with a dark navy inside'),
    'shard':       ((35, 4, 9, 10), 'a small pale-blue dream shard crystal (a diamond) with a darker blue one-pixel '
                                    'outline and a white glint'),
    'gauge':       ((2, 20, 60, 13), 'a long horizontal gauge frame: dark navy inside, a lavender border exactly one grid '
                                     'pixel thick with rounded ends, and a small cream crescent moon with a dark outline '
                                     'sitting over its left end (the moon is taller than the bar)'),
}


def template():
    yy, xx = np.mgrid[0:GH, 0:GW]
    even = ((yy + xx) % 2 == 0)[..., None]
    img = np.where(even, np.array(GREEN, np.uint8), np.array(GREEN2, np.uint8))
    for (x, y, w, h), _ in PIECES.values():
        sub = even[y:y + h, x:x + w]
        img[y:y + h, x:x + w] = np.where(sub, np.array(AREA, np.uint8), np.array(AREA2, np.uint8))
    im = Image.fromarray(img.astype(np.uint8)).resize((GW * B, GH * B), Image.NEAREST)
    im.save(CONCEPT / 'grid2_template.png')
    print(CONCEPT / 'grid2_template.png', im.size)


def prompt():
    lines = [f'- light area at grid column {x}, row {y}, {w}x{h} grid pixels: {d}' for (x, y, w, h), d in PIECES.values()]
    return ('Edit the FIRST attached image: a layout grid on a green checkerboard background. It is a '
            f'{GW}x{GH} pixel grid; every checkerboard square is ONE grid pixel ({B}x{B} px). Each lighter green '
            'checkerboard area marks where one UI piece goes and its exact size.\n'
            'Draw the UI pieces of the SECOND attached image (a simple pixel art game UI kit) into those areas, one piece '
            'per area, as large as the area allows. NO frame or box around any piece; the rest of each area becomes the '
            'normal green checkerboard:\n'
            + '\n'.join(lines) + '\n'
            'Same simple design and colours as the second image, NOT flashy.\n'
            'TRUE pixel art on that exact grid: every coloured pixel covers exactly one whole checkerboard square, '
            'outlines exactly one square thick, no half squares, no anti-aliasing, no blur, no gradients, no text, no '
            'letters, no numbers.\n')


def gen():
    pf = CONCEPT / 'grid2_prompt.txt'
    pf.write_text(prompt(), encoding='utf-8')
    r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf),
                        '--ref', str(CONCEPT / 'grid2_template.png'), '--ref', str(CONCEPT / 'kit_a.png'),
                        '--out', str(CONCEPT / 'grid2_gen.png'), '--report', str(CONCEPT / 'grid2_gen.report.json')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
    if r.returncode == 75:
        print(r.stderr.strip().splitlines()[-1])
        raise SystemExit(75)
    print('ok' if (CONCEPT / 'grid2_gen.png').exists() else r.stderr[-800:])


BG_KEYS = np.array([k1.GREEN, k1.GREEN2, AREA, AREA2], int)


def is_bg(a):
    """틀에 쓴 초록 네 가지(체크무늬·조각 자리)와 거의 같은 색만 배경. 풀처럼 초록이 섞인 그림 색은 배경이 아니다"""
    a = a[..., :3].astype(np.int16)                         # 메모리를 아끼려고 색마다 따로 비교
    d = None
    for key in BG_KEYS:
        dk = np.abs(a - key.astype(np.int16)).sum(-1)
        d = dk if d is None else np.minimum(d, dk)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (d < 40) | ((g > 190) & (r < 60) & (b < 60))      # 순수 초록 쪽으로 번진 것도 배경 (풀색은 틀 연초록과 65~75 차이)


def cut():
    src = np.asarray(Image.open(CONCEPT / 'grid2_gen.png').convert('RGB'))
    grid = k1.checker_grid(src, GW, GH, is_bg)               # 배경 체크무늬로 실제 격자
    x0, px, y0, py = grid
    dots = k1.read_cells(src, GW, GH, is_bg, grid)
    Image.fromarray(dots).save(CONCEPT / 'grid2_dots.png')
    meta = json.loads((OUT / 'kit.json').read_text(encoding='utf-8')) if (OUT / 'kit.json').exists() else {}
    for name, ((x, y, w, h), _) in PIECES.items():
        m = 2
        im = Image.fromarray(dots[max(y - m, 0):y + h + m, max(x - m, 0):x + w + m])
        if im.getbbox():
            im = im.crop(im.getbbox())
        im.resize((im.width * k1.DOT, im.height * k1.DOT), Image.NEAREST).save(OUT / f'{name}.png')
        meta[name] = [im.width, im.height]
    (OUT / 'kit.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print('1도트 =', round(px, 2), round(py, 2), 'px, 시작', round(x0, 1), round(y0, 1), {n: meta[n] for n in PIECES})


if __name__ == '__main__':
    {'template': template, 'gen': gen, 'cut': cut}[sys.argv[1]]()
