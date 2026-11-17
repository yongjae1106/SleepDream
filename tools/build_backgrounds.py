"""ai-image-creator 로 생성한 배경 원본(resource/concept/backgrounds)을 게임용으로 다듬는다.

sprite-gen 가상환경 파이썬으로 실행 (PIL, numpy 필요, sprite-gen background-tile 호출):
    %SPRITE_GEN_ROOT%/.venv/Scripts/python.exe tools/build_backgrounds.py

처리 내용
- 먼 배경(<room>_far_v2): 16:9 캔버스에 640x360 격자를 선언해 생성한 원본(도트 약 2.6px).
  실측 격자(FAR_GRID)로 1:1 복원 -> 논리 해상도에서 sprite-gen background-tile 로 좌우 반복 타일
  -> 2배 nearest(2px 도트) → resource/backgrounds/<room>_far.png
  (이전 _far_fine 은 2172px 캔버스에 2px 도트를 요구해 모델이 큰 블록으로 그렸음)
- 중간 장식(native/props_<room>): 격자 선언 원본을 1:1 복원(sprite-gen grid snap) 후 소품 단위로 자름
  → resource/backgrounds/props/<room>_<n>.png
- 현실 방(reality_bg_fine): 벽 전체가 한 장면인 작은 도트 원본을 1280x720, 2px 도트로 맞춤.
  침대·상점은 격자 선언 원본(native/bed, shop)을 1:1 복원
"""
import json
import os
import subprocess
from pathlib import Path

import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_tools import snap_declared  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'resource' / 'concept' / 'backgrounds'
OUT = ROOT / 'resource' / 'backgrounds'
SPRITE_GEN = Path(os.environ.get('SPRITE_GEN_ROOT', r'C:\Users\82108\sprite-gen')) / '.venv' / 'Scripts' / 'sprite-gen.exe'

ROOMS = ['cloud', 'star', 'clock', 'water']
# 먼 배경 원본(<room>_far_v2.png, 1672x941)의 실측 격자: 640x360 선언 근처에서 복원 오차가 가장 작은 값
FAR_GRID = {'cloud': (620, 349), 'star': (664, 374), 'clock': (660, 371), 'water': (730, 411)}
FAR_OVERLAP = 24                    # 좌우 반복 이음새를 섞는 폭 (논리 px, 화면 48px)
TILE_OVERLAP = 48
ALPHA_CUT = 128
# 격자를 선언해 생성한 원본 (resource/concept/native): 크기는 선언한 격자 x 2px 로 정해진다
NATIVE = ROOT / 'resource' / 'concept' / 'native'
# 중간 장식 v2: 먼 배경 속 오브젝트(떠 있는 섬·책·시계탑 섬·물 위 침대)와 같은 종류·크기로 다시 생성.
# 330x110 을 선언했지만 원본마다 실측 격자로 복원 (prompts/props_<room>_v2.txt)
PROPS_GRID = {'cloud': (330, 110), 'star': (330, 110), 'clock': (426, 142), 'water': (306, 102)}
BED_GRID = (96, 56)                 # 침대 약 176x96px
# 상점: 차양·뒤 선반이 있는 큰 부스(shop_v3_1, 프롬프트 prompts/shop_v3.txt).
# 128x112 선언을 모델이 지켰다 (복원 오차 실측: 128x112 = 38, 주변 격자 84 이상)
# 이전: shop.png(88x76, 도트 들쭉날쭉) -> shop_v2_1(실측 97x78)
SHOP_SRC = 'shop_v3_1'
SHOP_GRID = (128, 112)              # 상점 약 248x214px

# 현실 방 창문을 주인공 키에 맞게 내린다. 벽지 무늬의 세로 반복 간격(68px)의 배수만큼 옮겨서 무늬가 이어진다
WALL_PERIOD_Y = 68
WINDOW_BOX = (494, 132, 790, 400)   # 창문 + 커튼 + 그림자 (x0, y0, x1, y1)
WINDOW_DROP = 2 * WALL_PERIOD_Y     # 136px: 창문 아랫단이 바닥 위 약 60px


def far_layer(room):
    """<room>_far_v2.png: 실측 격자로 1:1 복원 -> 논리 해상도에서 좌우 반복 타일 -> 2배 nearest"""
    big = snap_declared(Image.open(SRC / f'{room}_far_v2.png'), *FAR_GRID[room])   # 2px 도트
    a = np.asarray(big.resize((big.width // 2, big.height // 2), Image.NEAREST)).copy()   # 논리 1px
    a[..., 3] = 255
    tmp = OUT / f'_{room}_far_opaque.png'
    tiled = OUT / f'_{room}_far_tiled.png'
    Image.fromarray(a).save(tmp)
    period = a.shape[1] - FAR_OVERLAP
    subprocess.run([str(SPRITE_GEN), 'background-tile', '--source', str(tmp), '--out', str(tiled),
                    '--axis', 'x', '--period', str(period), '--overlap', str(FAR_OVERLAP),
                    '--report', str(OUT / f'{room}_far.report.json')], check=True, capture_output=True)
    out = OUT / f'{room}_far.png'
    t = Image.open(tiled).convert('RGBA')
    t.resize((t.width * 2, t.height * 2), Image.NEAREST).save(out)
    for f in (tmp, tiled):
        f.unlink()
    rep = json.loads((OUT / f'{room}_far.report.json').read_text(encoding='utf-8'))
    print(f'{room}_far', Image.open(out).size, 'join:', rep.get('status', '?'))


def cut_props(room):
    """격자를 선언해 생성한 소품 띠(native/props_<room>_v2.png)를 실측 격자로 1:1 복원한 뒤 소품 단위로 자른다.
    축소가 없으므로 도트(2px)가 깨지지 않는다."""
    im = snap_declared(Image.open(NATIVE / f'props_{room}_v2.png'), *PROPS_GRID[room])
    a = np.asarray(im).copy()
    a[..., 3] = np.where(a[..., 3] >= ALPHA_CUT, 255, 0)
    solid = a[..., 3] > 0
    cols = solid.any(axis=0)
    # 투명한 열이 6px 이상 이어지는 곳을 소품 사이 간격으로 본다
    runs, start, gap = [], None, 0
    for x, c in enumerate(cols):
        if c:
            if start is None:
                start = x
            gap = 0
            end = x
        elif start is not None:
            gap += 1
            if gap >= 6:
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
        if x1 - x0 < 12 or len(rows) < 12:      # 부스러기
            continue
        crops.append(Image.fromarray(a[rows[0]:rows[-1] + 1, x0:x1]))
    for n, c in enumerate(crops):
        c.save(OUT / 'props' / f'{room}_{n}.png')
    print(f'{room} -> {len(crops)} props, tallest {max(c.height for c in crops)}px')


def lower_window(im):
    """창문 영역을 WINDOW_DROP 만큼 내리고, 비는 위쪽 띠는 창문 바로 위 한 주기의 벽지를 반복해 채운다."""
    src = np.asarray(im)
    a = src.copy()
    x0, y0, x1, y1 = WINDOW_BOX
    d, p = WINDOW_DROP, WALL_PERIOD_Y
    a[y0 + d:y1 + d, x0:x1] = src[y0:y1, x0:x1]
    clean = src[y0 - p:y0, x0:x1]                 # 창문 위 빈 벽지 한 주기
    for k in range(0, d, p):
        a[y0 + k:y0 + k + p, x0:x1] = clean
    return Image.fromarray(a)


def reality():
    """작은 도트로 다시 생성한 현실 방(원본 도트 약 2.6px)을 1280x720, 2px 도트로 맞춘다.
    벽 전체(천장 몰딩~바닥)가 한 장면이고 창문·액자·선반이 주인공 크기에 맞게 작다."""
    im = snap_declared(Image.open(SRC / 'reality_bg_fine.png').convert('RGB').convert('RGBA'), 640, 360).convert('RGB')  # 선언 격자 640x360
    im = im.crop((0, im.height - 720, 1280, im.height)) if im.height >= 720 else im.resize((1280, 720), Image.NEAREST)
    im = lower_window(im)
    im.save(OUT / 'reality_bg.png')
    a = np.asarray(im).astype(float)
    lum = a.mean(axis=(1, 2))
    jumps = np.abs(np.diff(lum))
    lower = range(int(720 * 0.6), 719)
    edge = max(lower, key=lambda y: jumps[y])
    print('reality_bg', im.size, 'strongest edge in lower part at', 720 - 1 - edge, 'px from bottom (걸레받이 윗선 후보)')
    for name, src, g in (('reality_bed', 'bed', BED_GRID), ('reality_shop', SHOP_SRC, SHOP_GRID)):
        out = snap_declared(Image.open(NATIVE / f'{src}.png'), *g)
        out.save(OUT / f'{name}.png')
        print(name, out.size)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for r in ROOMS:
        far_layer(r)
        cut_props(r)
    reality()
