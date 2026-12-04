"""LDtk 맵용 타일 시트 (2026-12-04, docs/맵_개편_기획.md v4 2단계): PixelLab 사이드스크롤 타일셋(16px wang 16칸)을
게임이 쓰기 좋게 정리한다.

    python tools/ldtk_tiles.py <폴더> <재질>...      예) python tools/ldtk_tiles.py ldtk_cloud earth stone

- 입력: resource/tiles/<폴더>/<재질>.png + <재질>.json (PixelLab get_sidescroller_tileset 의 image·metadata)
- 출력: resource/tiles/<폴더>/<재질>_wang.png  64x64, wang 번호 순서 (번호 = 칸 col + row*4)
        번호 비트 (1 = 하늘): SE 1, SW 2, NE 4, NW 8.  0 = 다 땅, 15 = 다 하늘
        resource/tiles/<폴더>/<재질>_slope.png  32x16: 왼쪽 '/' (오른쪽으로 오르는) 비탈, 오른쪽 '\\' 비탈
          (PixelLab 타일셋에는 비탈이 없어 다 땅 타일을 대각선으로 자르고 윗면 풀 줄을 얹어 만든다)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
T = 16
CORNER_BIT = {'SE': 1, 'SW': 2, 'NE': 4, 'NW': 8}


def by_index(folder, mat):
    d = ROOT / 'resource/tiles' / folder
    meta = json.load(open(d / f'{mat}.json', encoding='utf-8'))
    src = Image.open(d / f'{mat}.png').convert('RGBA')
    out = Image.new('RGBA', (4 * T, 4 * T), (0, 0, 0, 0))
    tiles = {}
    for t in meta['tileset_data']['tiles']:
        idx = sum(bit for k, bit in CORNER_BIT.items() if t['corners'][k] == 'upper')
        b = t['bounding_box']
        tile = src.crop((b['x'], b['y'], b['x'] + b['width'], b['y'] + b['height']))
        tiles[idx] = tile
        out.paste(tile, ((idx % 4) * T, (idx // 4) * T))
    out.save(d / f'{mat}_wang.png')
    return tiles


INNER = {'earth': ((14, 11, 22), (34, 24, 50)), 'stone': ((14, 11, 22), (40, 34, 58))}   # 속 색(거의 검정), 속 테두리 선 색
BAND = 4                                     # 지표면을 따라 남기는 테두리 띠 두께 (도트)


def slopes(folder, mat, tiles):
    """다 땅 타일(0)을 대각선으로 잘라 비탈 몸, 위가 하늘인 타일(12)의 윗면 줄(풀)을 대각선을 따라 얹는다"""
    d = ROOT / 'resource/tiles' / folder
    full = np.asarray(tiles[0])
    top = np.asarray(tiles[12])                       # NW·NE 하늘: 위 반이 하늘, 아래 반이 땅 (윗면 줄이 있음)
    out = np.zeros((T, 2 * T, 4), np.uint8)
    for k, rising in enumerate((True, False)):        # '/' 오른쪽으로 오름, '\' 왼쪽으로 오름
        tile = np.zeros((T, T, 4), np.uint8)
        for x in range(T):
            h = (x + 1) if rising else (T - x)         # 이 열에서 땅 높이 (아래에서)
            y0 = T - h
            tile[y0:, x] = full[y0:, x]
            col = top[:, x]
            ys = np.nonzero(col[:, 3] > 0)[0]
            if len(ys):                                # 윗면 줄: 위 타일에서 땅이 시작하는 곳부터 6줄
                band = col[ys[0]:ys[0] + 6]
                for j, px in enumerate(band):
                    yy = y0 - 2 + j
                    if 0 <= yy < T and px[3] > 0:
                        tile[yy, x] = px
        for x in range(T):                             # 지표면 아래 BAND 도트 띠만 남기고 속은 거의 검은색 (평지와 같게)
            h = (x + 1) if rising else (T - x)
            y0 = T - h
            for yy in range(y0 + BAND, T):
                tile[yy, x] = INNER.get(mat, INNER['earth'])[0] + (255,)
        out[:, k * T:(k + 1) * T] = tile
    Image.fromarray(out).save(d / f'{mat}_slope.png')


def inner(folder, mat):
    """땅 속(거의 검은색) wang 타일: 재질 wang 타일의 모양(알파)을 BAND 도트 안으로 깎아 속 색으로 채움 (가장자리 1 도트는 테두리 선).
    재질 타일 위에 겹치면 지표면을 따라 BAND 도트 띠만 남고 나머지는 속 색 (던그리드·참고 그림처럼, objects/room.py draw_ldtk)"""
    d = ROOT / 'resource/tiles' / folder
    src = np.asarray(Image.open(d / f'{mat}_wang.png').convert('RGBA'))
    fill, rim = INNER.get(mat, INNER['earth'])
    out = np.zeros_like(src)
    for idx in range(16):
        tx, ty = (idx % 4) * T, (idx // 4) * T
        a = src[ty:ty + T, tx:tx + T, 3] > 0
        if idx == 0:
            a[:] = True
        for _ in range(BAND):                    # 하늘 쪽에서 한 도트씩 깎는다 (타일 바깥은 땅으로 본다)
            pad = np.pad(a, 1, constant_values=True)
            a = a & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
        pad = np.pad(a, 1, constant_values=True)
        edge = a & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        tile = np.zeros((T, T, 4), np.uint8)
        tile[a] = fill + (255,)
        tile[edge] = rim + (255,)
        out[ty:ty + T, tx:tx + T] = tile
    Image.fromarray(out).save(d / f'{mat}_inner_wang.png')


if __name__ == '__main__':
    folder = sys.argv[1]
    for mat in sys.argv[2:]:
        tiles = by_index(folder, mat)
        slopes(folder, mat, tiles)
        inner(folder, mat)
        print(mat, sorted(tiles))
