"""ai-image-creator 로 생성한 배경 원본(resource/concept/backgrounds)을 게임용으로 다듬는다.

sprite-gen 가상환경 파이썬으로 실행 (PIL, numpy 필요, sprite-gen background-tile 호출):
    %SPRITE_GEN_ROOT%/.venv/Scripts/python.exe tools/build_backgrounds.py

처리 내용
- 먼 배경(<room>_far_fine): '작은 도트(원본 2px)'로 다시 생성한 원본. 반투명 알파를 255 로 고정,
  sprite-gen background-tile 로 좌우 반복 타일, 2px 격자에 맞춤(축소 없음) → resource/backgrounds/<room>_far.png
- 중간 장식(<room>_mid): 투명 영역 기준으로 소품을 잘라 가장 큰 소품 MID_MAX_H, 2px 도트로 축소
  → resource/backgrounds/props/<room>_<n>.png
- 현실 방(reality_bg_fine): 벽 전체가 한 장면인 작은 도트 원본을 1280x720, 2px 도트로 맞춤.
  침대·상점은 주인공 비율에 맞춰 축소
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
FAR_TOP_CROP = {}                   # 위쪽 노이즈 띠가 있으면 잘라낼 행 수 (작은 도트 버전은 없음)
TILE_OVERLAP = 48
ALPHA_CUT = 128
# 주인공 키 88px 기준 실제 비율로 맞춘 크기 (게임 px)
MID_MAX_H = 210                     # 중간 장식 중 가장 큰 소품의 높이 (도트는 항상 2px)
BED_W = 190
SHOP_W = 170


def far_layer(room):
    """작은 도트(원본 2px)로 다시 생성한 <room>_far_fine.png:
    알파 고정 -> sprite-gen background-tile 로 반복 타일 -> 2px 격자에 맞춤(축소 없음)"""
    a = np.asarray(Image.open(SRC / f'{room}_far_fine.png').convert('RGBA')).copy()
    a[..., 3] = 255
    a = a[FAR_TOP_CROP.get(room, 0):]
    tmp = OUT / f'_{room}_far_opaque.png'
    tiled = OUT / f'_{room}_far_tiled.png'
    Image.fromarray(a).save(tmp)
    period = (a.shape[1] - TILE_OVERLAP) // 2 * 2                  # 2px 격자와 맞도록 짝수
    subprocess.run([str(SPRITE_GEN), 'background-tile', '--source', str(tmp), '--out', str(tiled),
                    '--axis', 'x', '--period', str(period), '--overlap', str(TILE_OVERLAP),
                    '--report', str(OUT / f'{room}_far.report.json')], check=True, capture_output=True)
    out = OUT / f'{room}_far.png'
    pixel_down(Image.open(tiled), 1.0).save(out)
    for f in (tmp, tiled):
        f.unlink()
    rep = json.loads((OUT / f'{room}_far.report.json').read_text(encoding='utf-8'))
    print(f'{room}_far', Image.open(out).size, 'join:', rep.get('status', '?'))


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


def reality():
    """작은 도트로 다시 생성한 현실 방(원본 도트 약 2.6px)을 1280x720, 2px 도트로 맞춘다.
    벽 전체(천장 몰딩~바닥)가 한 장면이고 창문·액자·선반이 주인공 크기에 맞게 작다."""
    im = pixel_to_width(Image.open(SRC / 'reality_bg_fine.png'), 1280).convert('RGB')
    im = im.crop((0, im.height - 720, 1280, im.height)) if im.height >= 720 else im.resize((1280, 720), Image.NEAREST)
    im.save(OUT / 'reality_bg.png')
    a = np.asarray(im).astype(float)
    lum = a.mean(axis=(1, 2))
    jumps = np.abs(np.diff(lum))
    lower = range(int(720 * 0.6), 719)
    edge = max(lower, key=lambda y: jumps[y])
    print('reality_bg', im.size, 'strongest edge in lower part at', 720 - 1 - edge, 'px from bottom (걸레받이 윗선 후보)')
    for name, w in (('reality_bed', BED_W), ('reality_shop', SHOP_W)):
        out = pixel_to_width(Image.open(SRC / f'{name}.png'), w)
        out.save(OUT / f'{name}.png')
        print(name, out.size)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for r in ROOMS:
        far_layer(r)
        cut_props(r)
    reality()
