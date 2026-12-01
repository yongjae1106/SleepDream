"""방 테마 발판·땅 그림을 조각 하나씩, 큰 칸 격자 위에 처음부터 그리게 한다 (2026-12-01, 사용자: "처음부터 격자에 맞게").
    python tools/plat_piece.py piece <방> <조각>     # 조각: ground strip plat mover crumble bounce
    python tools/plat_piece.py pieces <방> [조각...]
    python tools/plat_piece.py cut <방>              # -> resource/tiles/<방>_kit/<조각>.png + kit.json (1도트 = 2px)

한 장에 여러 조각을 작은 칸(10px)으로 그리면 Codex 가 칸보다 작은 자기 픽셀로 그려 격자가 깨졌다 (격자 맞음 49%).
그래서 조각 하나를 칸 15~20px 틀(초록 체크무늬, 1칸 = 1도트)에 그리고,
tools/plat_kit.py 가 한 장에 그린 그림(resource/concept/tiles/<방>/plat_gen.png)은 디자인 참고로만 쓴다.
생성할 때마다 격자 맞음(칸 안이 한 가지 색인 비율)을 재서 FIT_MIN 보다 낮으면 버리고 다시 생성한다.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plat_kit as pk  # noqa: E402
import ui_kit as k1  # noqa: E402
import ui_kit2 as k2  # noqa: E402

ROOT, SG, CONCEPT, TILES = pk.ROOT, pk.SG, pk.CONCEPT, pk.TILES
AREAS, THEMES, PERIOD, TILE_D, DOT = pk.AREAS, pk.THEMES, pk.PERIOD, pk.TILE_D, pk.DOT
FRAMED = {'plat', 'crumble', 'island'}    # 흰 선 틀로 그린 조각 (나머지는 선 없이: 선을 꽉 채워 그려 액자 지울 때 윤곽까지 지워졌다)
FIT_MIN = 0.0                   # 격자 맞음은 기록만 (질감 그림은 Codex 가 격자를 못 지켜 수치로 가려지지 않는다)


def piece_grid(name):
    """(격자 가로, 세로, 칸 px, 조각 자리 왼쪽 위)"""
    w, h = AREAS[name][2:]
    gw, gh = w + 8, h + 8
    if w / h < 1.3:                                  # 네모난 조각: 정사각 캔버스
        cw, ch = 1024, 1024
    else:                                            # 긴 조각: 3:2 캔버스, 위아래는 체크무늬로 채운다
        cw, ch = 1536, 1024
        gh = max(gh, round(gw / 1.5))
    b = min(cw // gw, ch // gh, 24)
    return gw, gh, b, ((gw - w) // 2, (gh - h) // 2)


def template(name):
    w, h = AREAS[name][2:]
    gw, gh, b, (ox, oy) = piece_grid(name)
    yy, xx = np.mgrid[0:gh, 0:gw]
    even = ((yy + xx) % 2 == 0)[..., None]
    img = np.where(even, np.array(k1.GREEN, np.uint8), np.array(k1.GREEN2, np.uint8))
    img[oy:oy + h, ox:ox + w] = np.where(even[oy:oy + h, ox:ox + w], np.array(k2.AREA, np.uint8),
                                         np.array(k2.AREA2, np.uint8))
    if name in FRAMED:                               # 조각 테두리 자리: 한 칸 두께 흰 선 (Codex 는 둘레 액자로 그린다)
        img[oy, ox:ox + w] = img[oy + h - 1, ox:ox + w] = 255
        img[oy:oy + h, ox] = img[oy:oy + h, ox + w - 1] = 255
    elif name.startswith('ground'):                  # 땅 타일: 바깥 테두리 + 3x3 칸 경계선
        for k in range(4):
            yy0 = min(oy + k * TILE_D, oy + h - 1)
            xx0 = min(ox + k * TILE_D, ox + w - 1)
            img[yy0, ox:ox + w] = 255
            img[oy:oy + h, xx0] = 255
    p = CONCEPT / f'piece_{name}_template.png'
    Image.fromarray(img.astype(np.uint8)).resize((gw * b, gh * b), Image.NEAREST).save(p)
    return p


def prompt(theme, name):
    w, h = AREAS[name][2:]
    gw, gh, b, (ox, oy) = piece_grid(name)
    desc = THEMES[theme][name]
    extra = ''
    if name in ('plat', 'mover', 'crumble', 'strip', 'island'):
        extra = (f' Its middle part repeats exactly every {PERIOD} grid pixels so it can be stretched; both ends are '
                 'rounded caps.')
    if name.startswith('ground'):
        extra = (f' It is a 3x3 tile set of {TILE_D}x{TILE_D} grid-pixel tiles: the middle tile repeats seamlessly in '
                 'both directions, the top and bottom middle tiles repeat sideways, the left and right middle tiles '
                 'repeat up and down, the corner tiles are the block corners.')
    if name not in FRAMED and not name.startswith('ground'):
        guide = (f'There is no line: the piece fills the lighter area, exactly {w} squares wide and {h} squares tall, '
                 'with its own dark outline one square thick just inside the area edge.')
    elif not name.startswith('ground'):
        guide = ('The white line marks the piece outline: recolour it as the piece\'s dark outline, keeping EXACTLY '
                 'its position and thickness (one square).')
    else:
        guide = ('The white lines mark the 3x3 tiles: the outer white line is the block outline (recolour it as the '
                 'dark outline, same position and thickness); the inner white lines are only tile borders (paint over '
                 'them with the tile texture, they must not show).')
    return ('Edit the FIRST attached image: a pixel grid on a green checkerboard. It is a '
            f'{gw}x{gh} pixel grid; every checkerboard square is ONE pixel ({b}x{b} px). The lighter green area '
            f'(grid column {ox}, row {oy}, {w}x{h} pixels) is where the piece goes. {guide}\n'
            f'Draw a SIMPLE flat version of the "{name}" game piece from the SECOND attached image (design reference: '
            f'{desc}) inside it, its top edge a flat walkable surface. SIMPLE style like a clean retro game: 2-3 flat '
            'colour bands, a few large shapes, every detail at least 2x2 squares, no tiny speckles, no texture '
            f'noise.{extra}\n'
            'TRUE pixel art ON THIS GRID: every coloured pixel is exactly one whole checkerboard square, aligned to the '
            'squares, no anti-aliasing, no blur, no gradients, no text. Everything outside the piece stays the green '
            'checkerboard.\n')


def grid_score(src, gw, gh, win=0.15):
    """격자 맞음: 조각 안에서 색이 바뀌는 경계가 격자선(배경 체크무늬로 잰) 위에 있는 비율. 가로·세로 중 낮은 쪽.
    격자를 지킨 도트 그림은 1 에 가깝고, 격자와 상관없는 그림은 약 0.3 (무작위)"""
    grid = k1.checker_grid(src, gw, gh, k2.is_bg)
    x0, px, y0, py = grid
    s = src.astype(int)
    bg = k2.is_bg(src)
    out = []
    for axis, p0, p in ((1, x0, px), (0, y0, py)):
        d = np.abs(np.diff(s, axis=axis)).sum(-1)
        both = (~bg[:, 1:] & ~bg[:, :-1]) if axis == 1 else (~bg[1:] & ~bg[:-1])
        ys, xs = np.nonzero((d > 60) & both)
        pos = (xs if axis == 1 else ys) + 1.0
        ph = ((pos - p0) / p) % 1.0
        out.append(((ph < win) | (ph > 1 - win)).mean() if len(pos) else 0.0)
    return min(out), grid


def design_ref(theme, name):
    """디자인 참고 그림: 돌·구름 땅은 바닥 후보 그림(세 가지 나란히), 나머지는 한 장에 그린 조각 그림"""
    if name in ('ground_s', 'ground_c'):
        return CONCEPT / theme / 'ground_options' / 'options.png'
    return CONCEPT / theme / 'plat_gen.png'


def gen(theme, name, tries=3):
    d = CONCEPT / theme
    tpl = template(name)
    pf = d / f'piece_{name}_prompt.txt'
    pf.write_text(prompt(theme, name), encoding='utf-8')
    gw, gh, b, _ = piece_grid(name)
    for k in range(tries):
        out = d / f'piece_{name}.png'
        r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf), '--ref', str(tpl),
                            '--ref', str(design_ref(theme, name)), '--out', str(out),
                            '--report', str(d / f'piece_{name}.report.json')],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
        if r.returncode == 75 or 'usage limit' in (r.stdout + r.stderr):
            print('CODEX UNAVAILABLE', [ln for ln in (r.stdout + r.stderr).splitlines() if 'limit' in ln][-1:])
            raise SystemExit(75)
        if not out.exists():
            print('fail', name, r.stderr[-300:])
            continue
        fit, grid = grid_score(np.asarray(Image.open(out).convert('RGB')), gw, gh)
        print(f'{theme} {name} {k + 1}번째: 격자 맞음 {fit:.0%}, 1칸 {grid[1]:.1f}x{grid[3]:.1f}px (틀 {b}px)', flush=True)
        if fit >= FIT_MIN:
            return True
        out.rename(d / f'piece_{name}_reject{k + 1}.png')
    return False


def remove_frame(dots, ox, oy, w, h, reach=2):
    """Codex 가 흰 선을 조각 둘레 액자로 그린다: 조각 자리 가장자리(±reach 칸)에서
    거의 끝까지(90%) 이어진 어두운 직선을 지운다"""
    a = dots[..., 3] > 0
    dark = a & (dots[..., :3].astype(int).sum(-1) < 270)
    # 액자 선은 조각 자리 끝에서 끝까지(85% 이상) 이어진 어두운 직선. 조각 자기 외곽선은 둥근 끝이라 그보다 짧다
    for c in list(range(ox - reach, ox + reach + 1)) + list(range(ox + w - 1 - reach, ox + w + reach)):
        if 0 <= c < dots.shape[1] and dark[oy:oy + h, c].mean() >= 0.85:
            dots[max(oy - reach, 0):oy + h + reach, c] = 0
    for r in list(range(oy - reach, oy + reach + 1)) + list(range(oy + h - 1 - reach, oy + h + reach)):
        if 0 <= r < dots.shape[0] and dark[r, ox:ox + w].mean() >= 0.85:
            dots[r, max(ox - reach, 0):ox + w + reach] = 0


def remove_specks(dots):
    """배경 초록이 번져 묻은 점: 주변(8칸)에 칠해진 칸이 2개 이하인 초록빛 칸을 지운다"""
    a = dots[..., 3] > 0
    r, g, b = (dots[..., i].astype(int) for i in range(3))
    greenish = a & (g > r + 40) & (g > b + 40)
    n = sum(np.roll(np.roll(a, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - a
    dots[greenish & (n <= 2)] = 0


def ground_tiles(g):
    """땅 3x3 타일 다듬기: 맨 위의 빈 줄·어두운 외곽선 줄을 빼고, 풀이 시작하는 줄이 칸 윗면(=캐릭터 발)에 오게
    맨 윗줄 타일만 그만큼 아래에서 잘라 온다 (가운데·아래 줄 타일은 그대로)"""
    g = g.copy()
    a = g[..., 3] > 0
    lum = g[..., :3].astype(int).sum(-1)
    k = 0
    while k < TILE_D // 2 and (a[k].mean() < 0.6 or ((lum[k] < 270) & a[k]).mean() >= 0.8):
        k += 1                                     # 거의 빈 줄, 또는 거의 다 어두운 외곽선 줄
    top = g[k:k + TILE_D]
    if len(top) < TILE_D:
        return g
    g[:TILE_D] = top
    return g


def cut(theme):
    d = CONCEPT / theme
    out = TILES / f'{theme}_kit'
    out.mkdir(parents=True, exist_ok=True)
    meta = {}
    for name in AREAS:
        p = d / f'piece_{name}.png'
        if not p.exists():
            continue
        w, h = AREAS[name][2:]
        gw, gh, b, (ox, oy) = piece_grid(name)
        src = np.asarray(Image.open(p).convert('RGB'))
        grid = k1.checker_grid(src, gw, gh, k2.is_bg)
        dots = k1.read_cells(src, gw, gh, k2.is_bg, grid)
        if name in FRAMED:
            remove_frame(dots, ox, oy, w, h, reach=3)
        remove_specks(dots)
        Image.fromarray(dots).save(d / f'piece_{name}_dots.png')
        if name.startswith('ground'):               # 땅 타일: 조각 자리 그대로 (3x3 칸 경계가 맞게)
            im = Image.fromarray(ground_tiles(dots[oy:oy + h, ox:ox + w]))
        else:
            m = 3
            im = Image.fromarray(dots[max(oy - m, 0):oy + h + m, max(ox - m, 0):ox + w + m])
            bb = im.getbbox()
            im = im.crop(bb) if bb else im
        im.resize((im.width * DOT, im.height * DOT), Image.NEAREST).save(out / f'{name}.png')
        info = {'w': im.width, 'h': im.height}
        cover = (np.asarray(im)[..., 3] > 0).mean(1)
        info['top'] = int(np.argmax(cover >= 0.6)) if (cover >= 0.6).any() else 0
        if name != 'bounce' and not name.startswith('ground'):  # 발판류: 양 끝 + 반복할 가운데 한 주기
            mid = im.width // 2 - PERIOD // 2
            info.update({'cap_l': mid, 'mid': PERIOD, 'cap_r': im.width - mid - PERIOD})
        meta[name] = info
    (out / 'kit.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print(theme, meta)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'piece':
        gen(sys.argv[2], sys.argv[3])
    elif cmd == 'pieces':
        for nm in (sys.argv[3:] or list(AREAS)):
            gen(sys.argv[2], nm)
    elif cmd == 'cut':
        cut(sys.argv[2])
