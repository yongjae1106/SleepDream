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

import numpy as np
from PIL import Image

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
REALITY_BASEBOARD_TOP = 679         # 원본에서 걸레받이 윗선 행 (측정값)
REALITY_BASEBOARD_SCREEN_Y = 200    # 게임 화면에서 걸레받이 윗선 높이 (아래에서)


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
    n = 0
    for x0, x1 in runs:
        rows = solid[:, x0:x1].any(axis=1).nonzero()[0]
        if x1 - x0 < 20 or len(rows) < 20:      # 부스러기
            continue
        crop = Image.fromarray(a[rows[0]:rows[-1] + 1, x0:x1])
        crop.save(OUT / 'props' / f'{room}_{n}.png')
        n += 1
    print(f'{room}_mid -> {n} props')


def pixel_fit(src, target_w, out):
    """도트를 유지한 축소: 논리 해상도(목표/2)로 평균 축소 → 팔레트 정리 → 2배 nearest"""
    im = Image.open(src).convert('RGBA')
    im = im.crop(im.getchannel('A').point(lambda v: 255 if v >= ALPHA_CUT else 0).getbbox())
    lw = target_w // 2
    lh = round(im.height * lw / im.width)
    small = im.resize((lw, lh), Image.BOX)
    a = np.asarray(small).copy()
    alpha = np.where(a[..., 3] >= ALPHA_CUT, 255, 0).astype(np.uint8)
    rgb = Image.fromarray(a[..., :3]).quantize(colors=32, method=Image.Quantize.MEDIANCUT).convert('RGB')
    out_im = Image.fromarray(np.dstack([np.asarray(rgb), alpha]))
    out_im = out_im.resize((lw * 2, lh * 2), Image.NEAREST)
    out_im.save(out)
    print(out.name, out_im.size)


def reality():
    bg = Image.open(SRC / 'reality_bg.png').convert('RGB')
    w, h = bg.size
    x0 = (w - 1280) // 2
    y1 = REALITY_BASEBOARD_TOP + REALITY_BASEBOARD_SCREEN_Y     # 걸레받이 윗선이 화면 아래에서 200px
    bg.crop((x0, y1 - 720, x0 + 1280, y1)).save(OUT / 'reality_bg.png')
    print('reality_bg', (1280, 720), 'from', (w, h))
    pixel_fit(SRC / 'reality_bed.png', 300, OUT / 'reality_bed.png')
    pixel_fit(SRC / 'reality_shop.png', 240, OUT / 'reality_shop.png')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for r in ROOMS:
        far_layer(r)
        cut_props(r)
    reality()
