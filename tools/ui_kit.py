"""UI 조각(시안 A 단순 디자인)을 Codex 로 도트 격자 위에 그려 게임 UI 이미지로 만든다 (2026-12-01).
    python tools/ui_kit.py template   # 격자 틀(칸마다 조각 자리) -> resource/concept/ui/grid_template.png
    python tools/ui_kit.py gen        # Codex: 틀 + 시안 A 를 참고로 조각을 그림 -> resource/concept/ui/grid_gen.png
    python tools/ui_kit.py cut        # 격자대로 읽어 조각별 PNG (1도트 = 2px) -> resource/ui/kit/<이름>.png
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
CONCEPT = ROOT / 'resource/concept/ui'
OUT = ROOT / 'resource/ui/kit'
SG = Path.home() / '.claude' / 'skills' / 'sprite-gen' / '.venv' / 'Scripts' / 'sprite-gen.exe'
GW, GH = 128, 85            # 격자 도트 수
B = 12                      # 틀 그림에서 1도트 = 12px
DOT = 2                     # 게임 화면에서 1도트 = 2px
GREEN = (0, 255, 0)
GREEN2 = (0, 205, 0)
FILL = 0.4                  # 칸이 이만큼 칠해져 있으면 그 칸을 채운다

SHEET2 = {'heart_full', 'heart_empty', 'shard', 'gauge'}

# 이름: (x, y, w, h) 도트, 설명
PIECES = {
    'heart_full':   ((4, 4, 13, 12), 'a full heart icon, soft pink-red with a tiny highlight'),
    'heart_empty':  ((20, 4, 13, 12), 'the same heart empty: only its dark outline and a dark inside'),
    'shard':        ((37, 5, 9, 10), 'a small pale-blue dream shard crystal icon (a diamond)'),
    'gauge':        ((50, 3, 74, 14), 'a long horizontal gauge frame, empty dark inside, thin lavender border with rounded '
                                      'ends, a small cream crescent moon sitting on its left end'),
    'boss_bar':     ((4, 22, 120, 8), 'a thin long boss health bar frame, empty dark inside, thin lavender border'),
    'slot':         ((4, 35, 33, 33), 'a square skill slot frame, dark inside, thin lavender border, a small filled '
                                      'lavender square badge at its top-left corner'),
    'tab_on':       ((42, 35, 40, 12), 'a selected tab button: a flat light-lavender bar'),
    'tab_off':      ((42, 51, 40, 12), 'a normal tab button: a flat darker muted-purple bar'),
    'row':          ((42, 67, 40, 12), 'a list row highlight bar: a flat medium purple bar'),
    'panel':        ((88, 35, 36, 30), 'a large window panel: dark purple inside, thin lavender border, a tiny pale '
                                      'four-point star at each inner corner'),
    'info':         ((4, 72, 36, 10), 'a small info box: dark slate-purple inside, thin lavender border with rounded '
                                      'corners'),
}


def template():
    # 칸마다 두 가지 초록을 번갈아 칠한 체크무늬: Codex 가 격자 칸을 볼 수 있게 (둘 다 배경으로 지워진다)
    yy, xx = np.mgrid[0:GH, 0:GW]
    cells = np.where(((yy + xx) % 2 == 0)[..., None], np.array(GREEN, np.uint8), np.array(GREEN2, np.uint8))
    im = Image.fromarray(cells.astype(np.uint8)).resize((GW * B, GH * B), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    for (x, y, w, h), _ in PIECES.values():
        # 상자 선 = 정확히 한 칸 두께 (조각의 테두리가 이 선 자리에 같은 두께로 그려지게)
        dr.rectangle([x * B, y * B, (x + w) * B - 1, (y + h) * B - 1], outline=(255, 255, 255), width=B)
    CONCEPT.mkdir(parents=True, exist_ok=True)
    im.save(CONCEPT / 'grid_template.png')
    print(CONCEPT / 'grid_template.png', im.size)


def prompt():
    lines = [f'- white box at grid column {x}, row {y}, {w}x{h} grid pixels: {d}' for (x, y, w, h), d in PIECES.values()]
    return ('Edit the FIRST attached image: a layout grid on a green checkerboard background. It is a '
            f'{GW}x{GH} pixel grid; every checkerboard square is ONE grid pixel ({B}x{B} px). Each white box marks where '
            'one UI piece goes and its exact size; the white box line is exactly one grid pixel thick.\n'
            'Draw the UI pieces of the SECOND attached image (a simple pixel art game UI kit) into the boxes, one piece per '
            'box, each piece filling its box exactly. Where a piece has a border, recolour the white box line itself as '
            'that border: the border keeps EXACTLY the white line\'s position and thickness (one whole grid pixel, never '
            'thinner):\n'
            + '\n'.join(lines) + '\n'
            'Same simple design and colours as the second image: lavender borders, dark purple and dark navy insides, flat '
            'colours, NOT flashy.\n'
            'TRUE pixel art on that exact grid: every coloured pixel covers exactly one whole checkerboard square, no '
            'half squares, no anti-aliasing, no blur, no gradients, no text, no letters, no numbers. Everything outside the '
            'pieces stays green.\n')


def gen():
    pf = CONCEPT / 'grid_prompt.txt'
    pf.write_text(prompt(), encoding='utf-8')
    r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf),
                        '--ref', str(CONCEPT / 'grid_template.png'), '--ref', str(CONCEPT / 'kit_a.png'),
                        '--out', str(CONCEPT / 'grid_gen.png'), '--report', str(CONCEPT / 'grid_gen.report.json')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
    if r.returncode == 75:
        print(r.stderr.strip().splitlines()[-1])
        raise SystemExit(75)
    print('ok' if (CONCEPT / 'grid_gen.png').exists() else r.stderr[-800:])


def is_green(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (g > 150) & (r < 120) & (b < 120)


def read_grid(path):
    src = np.asarray(Image.open(path).convert('RGB'))
    py, px = src.shape[0] / GH, src.shape[1] / GW
    out = np.zeros((GH, GW, 4), np.uint8)
    for j in range(GH):
        for i in range(GW):
            blk = src[int(j * py + py * .25):int(j * py + py * .75) + 1,
                      int(i * px + px * .25):int(i * px + px * .75) + 1].reshape(-1, 3)
            g = is_green(blk[None])[0]
            if g.mean() > .5:
                continue
            q = blk[~g] // 8
            cols, cnt = np.unique(q, axis=0, return_counts=True)
            out[j, i, :3] = blk[~g][np.all(q == cols[cnt.argmax()], 1)].mean(0).astype(np.uint8)
            out[j, i, 3] = 255
    return out, px, py


def cut():
    src = np.asarray(Image.open(CONCEPT / 'grid_gen.png').convert('RGB'))
    grid = checker_grid(src, GW, GH, is_green)                # 배경 체크무늬로 실제 격자
    _, px, _, py = grid
    dots = read_cells(src, GW, GH, is_green, grid)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(dots).save(CONCEPT / 'grid_dots.png')
    meta = {}
    for name, ((x, y, w, h), _) in PIECES.items():
        if name in SHEET2:                          # 하트·꿈 조각·게이지는 두 번째 장(tools/ui_kit2.py)에서
            continue
        m = 2                                       # 상자 밖으로 조금 넘친 것도 가져온다
        piece = dots[max(y - m, 0):y + h + m, max(x - m, 0):x + w + m]
        im = Image.fromarray(piece)
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        im.resize((im.width * DOT, im.height * DOT), Image.NEAREST).save(OUT / f'{name}.png')
        meta[name] = [im.width, im.height]
    (OUT / 'kit.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print('1도트 =', round(px, 2), round(py, 2), 'px', meta)


def checker_grid(src, n_x, n_y, bg_fn):
    """배경 체크무늬의 칸 경계(두 초록이 바뀌는 곳)로 실제 격자 크기와 시작 위치를 잰다 -> (x0, px, y0, py)"""
    g = src[..., 1].astype(int)
    bg = bg_fn(src)

    def fit(axis, n):
        d = np.abs(np.diff(g, axis=axis))
        both = bg[:, 1:] & bg[:, :-1] if axis == 1 else bg[1:] & bg[:-1]
        ys, xs = np.nonzero((d > 25) & both)
        pos = (xs if axis == 1 else ys) + 1.0                  # 경계 = 바뀐 픽셀의 왼쪽(위쪽) 끝
        p0 = src.shape[1 - (axis == 0)] / n if axis == 1 else src.shape[0] / n
        best = None
        for p in np.linspace(p0 * 0.97, p0 * 1.03, 601):
            z = np.exp(2j * np.pi * pos / p).mean()
            if best is None or abs(z) > best[0]:
                best = (abs(z), p, (np.angle(z) / (2 * np.pi)) * p % p)
        return best[2], best[1]

    x0, px = fit(1, n_x)
    y0, py = fit(0, n_y)
    return x0, px, y0, py


def read_cells(src, n_x, n_y, bg_fn, grid):
    x0, px, y0, py = grid
    x0 -= px * round(x0 / px)                                  # 0 근처의 첫 경계
    y0 -= py * round(y0 / py)
    out = np.zeros((n_y, n_x, 4), np.uint8)
    for j in range(n_y):
        for i in range(n_x):
            # 칸 전체(가장자리 10% 제외)를 보고 40% 이상 칠해졌으면 채운다: Codex 가 선을 한 칸보다 얇게 그린 곳도 살린다
            ya, yb = int(y0 + j * py + py * .1), int(y0 + j * py + py * .9) + 1
            xa, xb = int(x0 + i * px + px * .1), int(x0 + i * px + px * .9) + 1
            if ya < 0 or xa < 0 or yb > src.shape[0] or xb > src.shape[1]:
                continue
            blk = src[ya:yb, xa:xb].reshape(-1, 3)
            b = bg_fn(blk[None])[0]
            if (~b).mean() < FILL:
                continue
            q = blk[~b] // 8
            cols, cnt = np.unique(q, axis=0, return_counts=True)
            out[j, i, :3] = blk[~b][np.all(q == cols[cnt.argmax()], 1)].mean(0).astype(np.uint8)
            out[j, i, 3] = 255
    return out


if __name__ == '__main__':
    {'template': template, 'gen': gen, 'cut': cut}[sys.argv[1]]()
