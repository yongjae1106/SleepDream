"""심플 UI 키트 (2026-12-03): PixelLab 시안 F (resource/concept/ui_pixellab/F_simple_hud.png) 의 색·테두리로
지금 UI 조각(resource/ui/kit)을 같은 크기·같은 9칸 늘리기 값으로 다시 그린다. 코드는 그대로, 그림만 바뀐다.

    python tools/ui_kit_simple.py          # resource/ui/kit/*.png 덮어씀 (하트·조각 아이콘은 그대로)

테두리 단면 (바깥에서 안으로, 도트): 어두운 남색 1 · 연보라 1 · 어두운 남색 1(패널만) · 바탕
모서리는 둥글게 (반지름 r 도트). 1 도트 = 2px.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / 'resource/ui/kit'

hexc = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # noqa: E731
DARK = hexc('#0a0c2b')       # 바깥 테두리·안쪽 홈
LILAC = hexc('#ba94ca')      # 테두리 선
LILAC_D = hexc('#9074a5')    # 테두리 아랫변 (그늘) · 꺼진 탭
FILL = hexc('#191d3b')       # 바탕
FILL_L = hexc('#232850')     # 칸·켜진 줄 바탕 (조금 밝게)
CREAM = hexc('#f5f0d7')


def inset_map(w, h, r):
    """각 도트가 둥근 사각형 바깥 테두리에서 몇 도트 안쪽인지 (바깥이면 -1)"""
    out = np.full((h, w), -1, int)
    for y in range(h):
        for x in range(w):
            cx = min(max(x, r), w - 1 - r)
            cy = min(max(y, r), h - 1 - r)
            if x != cx and y != cy:                              # 모서리 둥근 곳
                d = r + 0.5 - np.hypot(x - cx, y - cy)
                out[y, x] = int(np.floor(d)) if d >= 0 else -1
            else:
                out[y, x] = min(x, w - 1 - x, y, h - 1 - y)
    return out


def box(w, h, r, rings, fill, shade_bottom=None):
    """rings: 바깥부터 테두리 색들, fill: 바탕. shade_bottom: 아랫변 테두리(두 번째 줄)를 이 색으로"""
    ins = inset_map(w, h, r)
    a = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            k = ins[y, x]
            if k < 0:
                continue
            c = rings[k] if k < len(rings) else fill
            if shade_bottom and k == 1 and y >= h - 1 - r and y > h // 2:
                c = shade_bottom
            a[y, x] = (*c, 255)
    return a


def save(name, a):
    Image.fromarray(a).resize((a.shape[1] * 2, a.shape[0] * 2), Image.NEAREST).save(KIT / f'{name}.png')
    print(name, a.shape[1], a.shape[0])


def moon(a, x0, y0, color):
    """작은 초승달 (5x5 도트)"""
    shape = ['.###.', '##...', '#....', '##...', '.###.']
    for j, row in enumerate(shape):
        for i, ch in enumerate(row):
            if ch == '#':
                a[y0 + j, x0 + i] = (*color, 255)


def update_meta():
    import json
    p = KIT / 'kit.json'
    meta = json.loads(p.read_text(encoding='utf-8'))
    meta['_slice']['gauge'] = {'left': 9, 'right': 3, 'inner': [9, 3, 77, 9]}
    meta['_slice']['panel'] = {'corner': 4}
    meta['_slice']['slot'] = {'corner': 4}
    meta['_slice']['info'] = {'corner': 3}
    meta['_slice']['tab_on'] = meta['_slice']['tab_off'] = meta['_slice']['row'] = {'corner': 2}
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')


def main():
    save('panel', box(36, 30, 3, [DARK, LILAC, DARK], FILL, LILAC_D))
    save('info', box(36, 10, 2, [DARK, LILAC], FILL, LILAC_D))
    save('slot', box(33, 33, 3, [DARK, LILAC, DARK], FILL_L, LILAC_D))
    save('tab_on', box(40, 12, 1, [DARK, LILAC], FILL_L))
    save('tab_off', box(40, 12, 1, [DARK, LILAC_D], FILL))
    save('row', box(40, 12, 1, [DARK, LILAC_D], FILL_L))
    # 게이지: 왼쪽 9 도트는 달 머리 (칸막이 8열), 채움 칸은 inner [9, 3, 77, 9] (kit.json 도 같이 바꾼다)
    g = box(81, 13, 3, [DARK, LILAC, DARK], DARK, LILAC_D)
    g[3:10, 8] = (*LILAC_D, 255)
    moon(g, 3, 4, CREAM)
    save('gauge', g)
    # 보스 체력 바: inner [1, 1, 118, 6]
    save('boss_bar', box(120, 8, 1, [DARK], DARK))
    update_meta()


if __name__ == '__main__':
    main()
