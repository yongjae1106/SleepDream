"""잠옷 세트 x 베개 조합 그림을 게임 시트로 내보낸다 (2026-12-03).

    python tools/export_combo_sheets.py

player.png 와 같은 칸 배치(resource/player/player.json)에 프레임을 원래 잘라낸 자리 그대로 되돌려 놓는다 (1 도트 = 2px).
- 깃털 베개(흰 베개) = 세트 그림 그대로: resource/concept/first_set_test/<세트>/ (기본 세트 = 처음 그림)
- 그 밖의 베개 = resource/concept/first_pillow_test/<베개>/whole_<세트>/
결과: resource/player/sets/<세트>_<베개>.png  (게임: objects/sprite_sheet.load_outfit)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402,F401  (달리기 자르는 자리: Y0, FH 를 바꿔 둔다)
import first_set_all as fa      # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'resource/player/sets'
SETS = ['basic', 'mint', 'wool', 'fruit', 'night']
PILLOWS = ['feather', 'buckwheat', 'cloud', 'monster', 'nightmare']
STATES = ['idle', 'run', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']


def source(st, pl):
    if pl == 'feather':
        return ROOT / 'resource/concept/first_set_test' / st
    return ROOT / 'resource/concept/first_pillow_test' / pl / f'whole_{st}'


def frame_files(d, state):
    n = len(fo.LAYOUT['states'][state]['cells'])
    if state == 'run':
        return [d / f'run{k}.png' for k in range(n)]
    return [d / state / f'{state}{k}.png' for k in range(n)]


def offset(state):
    """프레임을 잘라낸 자리 (칸 안 px)"""
    if state == 'run':
        x0, y0 = fo.X0, fo.Y0
    else:
        g = fa.geom(state)
        x0, y0 = int(g['x0']), int(g['y0'])
    # 처음 그림의 도트 격자는 홀수 줄에서 시작한다: 잘라 읽은 [y0::2] 는 도트의 아랫줄 -> 1px 위로 놓아야 그대로 겹친다
    return x0, y0 - 1


def build(st, pl):
    L = fo.LAYOUT
    sheet = Image.new('RGBA', (L['sheet_w'], L['sheet_h']))
    d = source(st, pl)
    for state in STATES:
        ox, oy = offset(state)
        for (x, y, w, h), f in zip(L['states'][state]['cells'], frame_files(d, state)):
            im = Image.open(f).convert('RGBA')
            im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
            top = max(0, -oy)                                                   # 칸 밖으로 나가지 않게
            im = im.crop((0, top, min(im.width, w - ox), min(im.height, h - oy)))
            sheet.alpha_composite(im, (x + ox, y + oy + top))
    return sheet


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for st in SETS:
        for pl in PILLOWS:
            if st == 'basic' and pl == 'feather':
                im = Image.open(fo.SHEET).convert('RGBA')      # 처음 그림 그대로
            else:
                im = build(st, pl)
            im.save(OUT / f'{st}_{pl}.png')
            print(st, pl)


if __name__ == '__main__':
    main()
