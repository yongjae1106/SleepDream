"""ai-image-creator 로 생성한 배경 원본(resource/concept/backgrounds)을 게임용으로 다듬는다.

sprite-gen 가상환경 파이썬으로 실행 (PIL, numpy 필요, sprite-gen background-tile 호출):
    %SPRITE_GEN_ROOT%/.venv/Scripts/python.exe tools/build_backgrounds.py

처리 내용
- 먼 배경(<room>_far): 모델이 전체에 섞어 넣은 반투명 알파를 255 로 고정, 위쪽 노이즈 띠를 잘라냄,
  sprite-gen background-tile 로 좌우가 이어지는 반복 타일 생성 → resource/backgrounds/<room>_far.png
- 중간 장식(<room>_mid): 투명 영역 기준으로 소품을 하나씩 잘라냄 (크기 변경 없음, 가장자리 반투명 정리)
  → resource/backgrounds/props/<room>_<n>.png
- 현실 방: 배경은 1:1 로 1280x720 을 잘라냄(바닥 기준), 침대·상점은 캐릭터와 같은 2px 도트로 축소
"""
import json
import os
import subprocess
from pathlib import Path

import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_tools import pixel_down, pixel_to_width  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'resource' / 'concept' / 'backgrounds'
OUT = ROOT / 'resource' / 'backgrounds'
SPRITE_GEN = Path(os.environ.get('SPRITE_GEN_ROOT', r'C:\Users\82108\sprite-gen')) / '.venv' / 'Scripts' / 'sprite-gen.exe'

ROOMS = ['cloud', 'star', 'clock', 'water']
FAR_TOP_CROP = {'cloud': 44}        # 위쪽 노이즈 띠 (원본 픽셀 행)
# 규칙적인 건축물은 이어 붙이기(quilt)가 기둥을 지그재그로 자른다 → 같은 모양 기둥 중심~중심 구간을 그대로 반복
FAR_SPAN = {'clock': (718, 1695)}   # 랜턴 달린 기둥 두 개의 중심 x
TILE_OVERLAP = 48
ALPHA_CUT = 128
# 현실 방: 원본을 1/3 로 줄인 그림(558x314) 기준 측정값
R_TRIM = 12                         # 천장 몰딩 아래 끝 행
R_BASEBOARD = 226                   # 걸레받이 윗선 행
R_WALL_PATCH = (0, 30, 118, 220)    # 장식 없는 벽지 구간 (x0, y0, x1, y1)
R_DECOR = (110, 516)                # 액자~창문~선반 구간 x
REALITY_DECOR_LIFT = 70             # 장식을 걸레받이에서 위로 올리는 거리 (창문 아래가 아이 머리 위쯤)
REALITY_CEILING = 430               # 천장 몰딩 높이 (화면 아래에서). 실제 아이 방 비율 = 아이 키의 약 2.5배 위
REALITY_UPPER_DIM = (0.34, 0.33, 0.48)   # 몰딩 위 윗벽 RGB 배율: 불빛이 닿지 않는 밤의 푸른 어둠
# 주인공 키 88px 기준 실제 비율로 맞춘 크기 (게임 px)
MID_MAX_H = 210                     # 중간 장식 중 가장 큰 소품의 높이 (도트는 항상 2px)
BED_W = 190
SHOP_W = 170


def far_layer(room):
    a = np.asarray(Image.open(SRC / f'{room}_far.png').convert('RGBA')).copy()
    a[..., 3] = 255
    a = a[FAR_TOP_CROP.get(room, 0):]
    out = OUT / f'{room}_far.png'
    if room in FAR_SPAN:
        x0, x1 = FAR_SPAN[room]
        Image.fromarray(a[:, x0:x1]).save(out)
        (OUT / f'{room}_far.report.json').unlink(missing_ok=True)
        print(f'{room}_far', Image.open(out).size, 'span', FAR_SPAN[room])
        return
    tmp = OUT / f'_{room}_far_opaque.png'
    Image.fromarray(a).save(tmp)
    period = a.shape[1] - TILE_OVERLAP
    subprocess.run([str(SPRITE_GEN), 'background-tile', '--source', str(tmp), '--out', str(out),
                    '--axis', 'x', '--period', str(period), '--overlap', str(TILE_OVERLAP)],
                   check=True, capture_output=True)
    tmp.unlink()
    rep = json.loads((OUT / f'{room}_far.report.json').read_text(encoding='utf-8'))
    print(f'{room}_far', Image.open(out).size, 'join:', rep.get('verdict', rep.get('status', '?')))


def cut_props(room):
    im = Image.open(SRC / f'{room}_mid.png').convert('RGBA')
    a = np.asarray(im).copy()
    a[..., 3] = np.where(a[..., 3] >= ALPHA_CUT, 255, 0)
    solid = a[..., 3] > 0
    cols = solid.any(axis=0)
    # 투명한 열이 8px 이상 이어지는 곳을 소품 사이 간격으로 본다
    runs, start, gap = [], None, 0
    for x, c in enumerate(cols):
        if c:
            if start is None:
                start = x
            gap = 0
            end = x
        elif start is not None:
            gap += 1
            if gap >= 8:
                runs.append((start, end + 1))
                start = None
    if start is not None:
        runs.append((start, end + 1))
    (OUT / 'props').mkdir(parents=True, exist_ok=True)
    for old in (OUT / 'props').glob(f'{room}_*.png'):
        old.unlink()
    crops = []
    for x0, x1 in runs:
        rows = solid[:, x0:x1].any(axis=1).nonzero()[0]
        if x1 - x0 < 20 or len(rows) < 20:      # 부스러기
            continue
        crops.append(Image.fromarray(a[rows[0]:rows[-1] + 1, x0:x1]))
    # 방 안에서 같은 배율: 가장 큰 소품이 MID_MAX_H, 도트는 캐릭터와 같은 2px
    scale = MID_MAX_H / max(c.height for c in crops)
    for n, c in enumerate(crops):
        pixel_down(c, scale).save(OUT / 'props' / f'{room}_{n}.png')
    print(f'{room}_mid -> {len(crops)} props, scale {scale:.3f}')


def quilt(img, axis, overlap=16):
    """sprite-gen background-tile 로 한 축을 반복 가능하게"""
    tmp_in, tmp_out = OUT / '_q_in.png', OUT / '_q_out.png'
    img.save(tmp_in)
    length = img.width if axis == 'x' else img.height
    subprocess.run([str(SPRITE_GEN), 'background-tile', '--source', str(tmp_in), '--out', str(tmp_out),
                    '--axis', axis, '--period', str(length - overlap), '--overlap', str(overlap),
                    '--report', str(OUT / '_q.report.json')], check=True, capture_output=True)
    res = Image.open(tmp_out).convert('RGBA')
    res.load()
    for f in (tmp_in, tmp_out, OUT / '_q.report.json'):
        f.unlink(missing_ok=True)
    return res


def fill(canvas, tile, box):
    """box=(x0, y0, x1, y1) 를 tile 로 반복해 채움 (위쪽 기준 좌표)"""
    x0, y0, x1, y1 = box
    for y in range(y0, y1, tile.height):
        for x in range(x0, x1, tile.width):
            piece = tile.crop((0, 0, min(tile.width, x1 - x), min(tile.height, y1 - y)))
            canvas.alpha_composite(piece, (x, y))


def reality():
    """원본 배경을 1/3 로 줄이면(6px 도트 -> 2px) 창문·가구가 주인공(88px)과 맞는 크기가 된다.
    줄어든 그림을 가운데 두고, 같은 그림에서 떼어낸 벽지·천장 몰딩·마루를 반복해 1280x720 을 채운다."""
    small = pixel_down(Image.open(SRC / 'reality_bg.png'), 1 / 3)       # 558x314
    sw, sh = small.size
    floor_h = sh - R_BASEBOARD                                          # 걸레받이+마루 높이
    wall_tile = quilt(quilt(small.crop(R_WALL_PATCH), 'x'), 'y')
    trim_tile = quilt(small.crop((0, 0, R_WALL_PATCH[2], R_TRIM)), 'x')
    floor_tile = quilt(small.crop((0, R_BASEBOARD, sw, sh)), 'x')
    decor = small.crop((R_DECOR[0], R_TRIM + 6, R_DECOR[1], R_BASEBOARD - 6))   # 몰딩 끝선이 걸리지 않게

    W_, H_ = 1280, 720
    canvas = Image.new('RGBA', (W_, H_))
    ceil_top = H_ - REALITY_CEILING                      # 위쪽 기준 좌표
    arr = np.asarray(wall_tile).copy()
    arr[..., :3] = (arr[..., :3].astype(float) * np.array(REALITY_UPPER_DIM)).astype(np.uint8)
    dark = Image.fromarray(arr)
    fill(canvas, dark, (0, 0, W_, ceil_top - R_TRIM))
    fill(canvas, trim_tile, (0, ceil_top - R_TRIM, W_, ceil_top))
    fill(canvas, wall_tile, (0, ceil_top, W_, H_ - floor_h))
    fill(canvas, floor_tile, (0, H_ - floor_h, W_, H_))
    dx = (W_ - decor.width) // 2
    dy = H_ - floor_h - REALITY_DECOR_LIFT - decor.height
    canvas.alpha_composite(decor, (dx, dy))
    canvas.convert('RGB').save(OUT / 'reality_bg.png')
    print('reality_bg', canvas.size, 'floor (baseboard top) at', floor_h, 'px from bottom')
    for name, w in (('reality_bed', BED_W), ('reality_shop', SHOP_W)):
        im = pixel_to_width(Image.open(SRC / f'{name}.png'), w)
        im.save(OUT / f'{name}.png')
        print(name, im.size)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for r in ROOMS:
        far_layer(r)
        cut_props(r)
    reality()
