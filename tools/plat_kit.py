"""방 테마 발판 그림: Codex 가 초록 체크무늬 격자(1칸 = 1도트) 위에 그 방 먼 배경을 참고로 그린다 (2026-12-01 맵 개편 3단계).
    python tools/plat_kit.py template              # 격자 틀 (모든 방 공통) -> resource/concept/tiles/plat_template.png
    python tools/plat_kit.py gen <방: cloud|star|clock|water>
    python tools/plat_kit.py cut <방>               # 격자대로 읽어 조각별 PNG (1도트 = 2px) -> resource/tiles/<방>_kit/
조각: plat(발판, 가운데가 반복되는 무늬), mover(움직이는 발판), crumble(꺼지는 발판), bounce(튕김 발판).
발판·움직이는·꺼지는 발판은 양 끝을 그대로 두고 가운데를 반복해 길이를 맞춘다 (objects/room.py).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui_kit as k1  # noqa: E402
import ui_kit2 as k2  # noqa: E402

ROOT, SG = k1.ROOT, k1.SG
CONCEPT = ROOT / 'resource/concept/tiles'
TILES = ROOT / 'resource/tiles'
GW, GH, B = 153, 102, 10
DOT = 2
PERIOD = 20                     # 발판 가운데 무늬가 반복되는 길이 (도트) = 한 칸 40px

# 조각 자리 (x, y, w, h) 도트
AREAS = {
    'ground':  (4, 4, 60, 60),      # 땅 덩어리: 20도트(=40px 한 칸) 타일 3x3 -> 모서리·변·안쪽 9칸
    'strip':   (4, 72, 60, 20),     # 한 칸 두께 땅 (위층 바닥 등): 가운데가 반복되는 띠
    'plat':    (72, 4, 76, 24),     # 발판 (두툼하게)
    'mover':   (72, 34, 60, 22),
    'crumble': (72, 62, 60, 18),
    'bounce':  (72, 84, 40, 16),
    'island':  (0, 0, 76, 40),
    'ground_s': (4, 4, 60, 60),     # 돌 땅 3x3 타일 (고정 방의 돌 재질)
    'ground_c': (4, 4, 60, 60),     # 구름 땅 3x3 타일      # 두 칸 두께로 떠 있는 땅 (단단함): 가운데가 반복되는 떠 있는 섬 덩어리 (tools/plat_piece.py 만)
}
TILE_D = 20                     # 땅 타일 한 칸 (도트)

THEMES = {
    'cloud': {
        'room': 'a dreamy sky garden of floating islands above a sea of clouds',
        'ground': 'a ground tile set of floating sky island earth with BIG CHUNKY shapes sized for a game character '
                  'about 60 pixels tall: a thick bright green grass top band 5 pixels deep with a few big grass tufts '
                  'hanging over the edge, then mostly PLAIN warm lavender-brown earth with only one or two big rounded '
                  'grey-lilac stones (each about 8x6 pixels) per tile, a dark plum outline, at most 4 colours for the '
                  'earth, no tiny speckles, no small repeated pattern',
        'strip': 'a thin floating grassy island ledge exactly one tile thick: grass on top, a little earth below',
        'plat': 'a thick floating sky-island ledge with BIG CHUNKY shapes sized for a game character about 60 pixels '
                'tall: a bright green grass top band 5 pixels deep with a few big tufts, plain warm lavender-brown earth '
                'underneath with one big rounded grey-lilac stone, a rounded lumpy bottom, dark plum outline, at most 4 '
                'colours for the earth, no tiny flowers, no small details',
        'mover': 'a small floating island chunk: flat grassy top, a rocky rounded underside',
        'crumble': 'a fluffy white cotton-candy cloud puff, flat soft top, looks fragile',
        'ground_s': 'a ground tile set of pale cream-white stone ruins blocks with BIG CHUNKY shapes sized for a game '
                    'character about 60 pixels tall: big smooth stone bricks (each about 10x6 pixels) with soft green moss '
                    'draped along the top edge, dark plum outline, at most 4 colours for the stone, like the RIGHT option '
                    'of the design reference',
        'ground_c': 'a ground tile set of soft fluffy cloud with BIG CHUNKY shapes sized for a game character about 60 '
                    'pixels tall: white and pale lavender cloud cotton with big round puffs along the top edge, plain '
                    'soft inside, dark plum-lavender outline, at most 4 colours, like the LEFT option of the design '
                    'reference',
        'island': 'a thick floating sky-island chunk with BIG CHUNKY shapes sized for a game character about 60 pixels '
                  'tall: flat bright green grass top band 5 pixels deep with a few big tufts, plain warm lavender-brown '
                  'earth with one or two big rounded grey-lilac stones, the bottom is a rounded lumpy rocky underside '
                  'that narrows downward like the floating islands in the background (NOT a rectangle), dark plum '
                  'outline, at most 4 colours for the earth, no small details',
        'bounce': 'a plump bouncy pastel pink-and-white cloud pillow, puffy top',
    },
    'star': {
        'room': 'a starlit floating library at night with old books and lanterns',
        'ground': 'a big solid block of dark wooden bookshelf packed with old books (spines in muted plum, teal and '
                  'maroon), a carved wooden board along the top edge and wooden side panels',
        'strip': 'a single wooden shelf board one tile thick with small books lying on it',
        'plat': 'a chunky stack of old hardcover books lying flat, three high, spines in muted plum, teal and maroon with '
                'thin cream lines, flat walkable top',
        'mover': 'a large flying open book, pages fanned, flat walkable top',
        'crumble': 'a messy stack of loose cream paper sheets, slightly curled, flat top',
        'bounce': 'a plump deep-purple velvet armchair cushion with one button in the middle',
    },
    'clock': {
        'room': 'a dusky clockwork tower corridor with gears, clock faces and spires',
        'ground': 'a big solid block of grey-lilac stone bricks with a dark bronze trim with rivets along the top edge',
        'strip': 'a stone ledge one tile thick with a bronze trim on top',
        'plat': 'a chunky dark bronze clockwork beam with a row of gear teeth and rivets along its side and a small '
                'hanging gear underneath, flat walkable top',
        'mover': 'a bronze pendulum weight platform: a flat-topped disc hanging from a short rod',
        'crumble': 'an old cracked grey-lilac stone ledge with crumbling chipped edges, flat top',
        'bounce': 'a soft lavender pillow sitting on a coiled bronze wind-up spring',
    },
    'water': {
        'room': 'a moonlit sea with little beds and lamps floating on calm water',
        'ground': 'a big solid block of wooden dock: weathered planks on top, thick dark wooden posts and cross beams below',
        'strip': 'a wooden plank walkway one tile thick',
        'plat': 'a chunky wooden pier section: weathered planks on a flat walkable top with short thick posts and a '
                'beam underneath',
        'mover': 'a small floating bed with a blue quilt and a white pillow, flat walkable top',
        'crumble': 'a big round green lily pad floating on the water',
        'bounce': 'a thick striped blue-and-white mattress',
    },
}


def template():
    yy, xx = np.mgrid[0:GH, 0:GW]
    even = ((yy + xx) % 2 == 0)[..., None]
    img = np.where(even, np.array(k1.GREEN, np.uint8), np.array(k1.GREEN2, np.uint8))
    for x, y, w, h in AREAS.values():
        img[y:y + h, x:x + w] = np.where(even[y:y + h, x:x + w], np.array(k2.AREA, np.uint8),
                                         np.array(k2.AREA2, np.uint8))
    CONCEPT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img.astype(np.uint8)).resize((GW * B, GH * B), Image.NEAREST).save(CONCEPT / 'plat_template.png')
    print(CONCEPT / 'plat_template.png')


def prompt(theme):
    t = THEMES[theme]
    lines = []
    for name, (x, y, w, h) in AREAS.items():
        extra = ''
        if name in ('plat', 'mover', 'crumble', 'strip'):
            extra = (f' Its middle part is a pattern that repeats exactly every {PERIOD} grid pixels so it can be stretched '
                     'to any length; both ends are rounded caps.')
        if name == 'ground':
            extra = (f' It is a tile set made of 3x3 tiles of {TILE_D}x{TILE_D} grid pixels: the middle tile is a texture '
                     'that repeats seamlessly in both directions, the top/bottom middle tiles repeat sideways, the left/'
                     'right middle tiles repeat up and down, the four corner tiles are the corners of the block.')
        lines.append(f'- light area at grid column {x}, row {y}, {w}x{h} grid pixels: {t[name]}.{extra}')
    return ('Edit the FIRST attached image: a layout grid on a green checkerboard background. It is a '
            f'{GW}x{GH} pixel grid; every checkerboard square is ONE grid pixel ({B}x{B} px). Each lighter green '
            'checkerboard area marks where one game platform piece goes and its exact size.\n'
            f'These are side-view platforms for a cozy 2D platformer set in {t["room"]}; the SECOND attached image is '
            'that room\'s background. Draw each platform so it belongs in that background: same pixel art style, same '
            'lo-fi soft palette and lighting, colored outlines (darker shades, never pure black), 2-3 shades per colour.\n'
            'Each piece fills the width of its area; its top edge is a flat walkable surface along the top of the area:\n'
            + '\n'.join(lines) + '\n'
            'NOT flashy, no gold, no text. TRUE pixel art on that exact grid: every coloured pixel covers exactly one '
            'whole checkerboard square, outlines exactly one square thick, no half squares, no anti-aliasing, no blur, '
            'no gradients. Everything outside the pieces stays the green checkerboard.\n')


def gen(theme):
    d = CONCEPT / theme
    d.mkdir(parents=True, exist_ok=True)
    pf = d / 'plat_prompt.txt'
    pf.write_text(prompt(theme), encoding='utf-8')
    r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf),
                        '--ref', str(CONCEPT / 'plat_template.png'),
                        '--ref', str(ROOT / 'resource/backgrounds' / f'{theme}_far.png'),
                        '--out', str(d / 'plat_gen.png'), '--report', str(d / 'plat_gen.report.json')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
    if r.returncode == 75 or 'usage limit' in (r.stdout + r.stderr):
        print('CODEX UNAVAILABLE', [ln for ln in (r.stdout + r.stderr).splitlines() if 'limit' in ln][-1:])
        raise SystemExit(75)
    print('ok' if (d / 'plat_gen.png').exists() else r.stderr[-800:])


def cut(theme):
    d = CONCEPT / theme
    src = np.asarray(Image.open(d / 'plat_gen.png').convert('RGB'))
    grid = k1.checker_grid(src, GW, GH, k2.is_bg)
    dots = k1.read_cells(src, GW, GH, k2.is_bg, grid)
    Image.fromarray(dots).save(d / 'plat_dots.png')
    out = TILES / f'{theme}_kit'
    out.mkdir(parents=True, exist_ok=True)
    meta = {}
    for name, (x, y, w, h) in AREAS.items():
        m = 3
        im = Image.fromarray(dots[max(y - m, 0):y + h + m, max(x - m, 0):x + w + m])
        bb = im.getbbox()
        im = im.crop(bb) if bb else im
        im.resize((im.width * DOT, im.height * DOT), Image.NEAREST).save(out / f'{name}.png')
        info = {'w': im.width, 'h': im.height}
        # 밟는 윗면: 위에서부터 처음으로 폭의 60% 이상이 칠해진 줄 (꽃·풀처럼 튀어나온 장식은 그 위)
        cover = (np.asarray(im)[..., 3] > 0).mean(1)
        info['top'] = int(np.argmax(cover >= 0.6)) if (cover >= 0.6).any() else 0
        if name != 'bounce':                        # 양 끝(가운데 무늬 한 주기 밖)과 반복할 가운데 한 주기
            mid = im.width // 2 - PERIOD // 2
            info.update({'cap_l': mid, 'mid': PERIOD, 'cap_r': im.width - mid - PERIOD})
        meta[name] = info
    (out / 'kit.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print('1도트 =', round(grid[1], 2), round(grid[3], 2), 'px', meta)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'template':
        template()
    else:
        {'gen': gen, 'cut': cut}[cmd](sys.argv[2])
