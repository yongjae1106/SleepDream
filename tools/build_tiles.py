"""ai-image-creator 로 생성한 지형 타일셋(resource/concept/tiles)을 게임용 타일로 다듬는다.

sprite-gen 가상환경 파이썬으로 실행 (PIL, numpy 필요, 불규칙 무늬는 sprite-gen background-tile 사용):
    %SPRITE_GEN_ROOT%/.venv/Scripts/python.exe tools/build_tiles.py

결과 (resource/tiles):
    <room>_ground.png   지면 기둥: 윗면 + 반복 몸통, 높이 GROUND_COLUMN_H. 바닥/블록은 위에서부터 잘라 그린다.
                        가로로 이어 붙여도 끊김 없음 (무늬 주기에 맞춰 자르거나 background-tile 로 이어 붙임)
    <room>_plat_l/m/r.png  발판 왼쪽 끝 / 가운데(반복) / 오른쪽 끝
    door_closed/open/sealed.png
    tiles.json          윗면 높이 등
"""
import json
import os
import subprocess
from pathlib import Path

import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_tools import pixel_down, pixel_to_height  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'resource' / 'concept' / 'tiles'
OUT = ROOT / 'resource' / 'tiles'
SPRITE_GEN = Path(os.environ.get('SPRITE_GEN_ROOT', r'C:\Users\82108\sprite-gen')) / '.venv' / 'Scripts' / 'sprite-gen.exe'

SCALE = 0.29                 # 원본 도트(약 7px) -> 게임 2px 도트
GROUND_COLUMN_H = 640        # 게임 px. 가장 높은 블록(바닥+140+140)보다 충분히 크게
ALPHA_CUT = 128
SIDE_TRIM = 14               # 지면 덩어리 좌우 테두리 (원본 px)
# 지면 덩어리 위쪽 기준 (원본 px): 윗면 끝 = 몸통 시작, 몸통 끝
GROUND_ROWS = {
    'cloud': (160, 404),     # 꽃 없이 다시 생성한 버전 (136~152행 그림자 띠까지 윗면)
    'star': (81, 300),
    'clock': (108, 230),     # 엇갈린 벽돌 두 줄 = 한 주기
    'water': (79, 300),
}
PERIODIC = {'star', 'clock', 'water'}   # 가로 무늬가 규칙적 -> 주기에 맞춰 자름. 나머지는 background-tile
PLAT_CAP = 0.16              # 발판 양 끝 비율
PLAT_MID_W = 16             # 발판 가운데 반복 조각 폭 (게임 px): 장식 없는 가장 균일한 구간에서 고름
DOOR_H = 120                # 문 높이 (게임 px) = 주인공(88px)의 약 1.35배


def components(a, min_gap=8):
    """투명 열 간격으로 나눈 조각들의 (x0, x1, y0, y1)"""
    solid = a[..., 3] >= ALPHA_CUT
    cols = solid.any(axis=0)
    xs = np.nonzero(cols)[0]
    out, start = [], xs[0]
    for i in range(1, len(xs)):
        if xs[i] - xs[i - 1] > min_gap:
            out.append((start, xs[i - 1] + 1))
            start = xs[i]
    out.append((start, xs[-1] + 1))
    res = []
    for x0, x1 in out:
        rows = np.nonzero(solid[:, x0:x1].any(axis=1))[0]
        if x1 - x0 > 30 and len(rows) > 30:
            res.append((x0, x1, rows[0], rows[-1] + 1))
    return res


def period_x(rgb):
    """몸통 영역 전체(2차원)의 자기상관으로 가로 주기 추정.
    열 평균만 쓰면 엇갈린 벽돌처럼 행마다 어긋난 무늬의 주기를 놓친다."""
    b = rgb.mean(axis=2)
    b = b - b.mean()
    n = b.shape[1]
    best, best_p = -1, None
    for p in range(40, n // 2):
        c = np.corrcoef(b[:, :-p].ravel(), b[:, p:].ravel())[0, 1]
        if c > best:
            best, best_p = c, p
    return best_p, best


def ground(room, a, comp):
    x0, x1, y0, y1 = comp
    cap_end, body_end = GROUND_ROWS[room]
    chunk = a[y0:y1, x0 + SIDE_TRIM:x1 - SIDE_TRIM].copy()
    chunk[cap_end:, 3] = 255         # 몸통만 불투명. 윗면은 원래 투명도 유지 (구름처럼 울퉁불퉁한 윗면)
    body = chunk[cap_end:body_end]
    if room in PERIODIC:
        p, c = period_x(body[..., :3].astype(float))
        k = chunk.shape[1] // p
        chunk = chunk[:, :k * p]
        how = f'period {p}px x{k} (corr {c:.2f})'
    else:
        tmp = OUT / f'_{room}_chunk.png'
        tiled = OUT / f'_{room}_chunk_tiled.png'
        Image.fromarray(chunk).save(tmp)
        overlap = 40
        subprocess.run([str(SPRITE_GEN), 'background-tile', '--source', str(tmp), '--out', str(tiled),
                        '--axis', 'x', '--period', str(chunk.shape[1] - overlap), '--overlap', str(overlap),
                        '--report', str(OUT / f'_{room}_tile.report.json')], check=True, capture_output=True)
        chunk = np.asarray(Image.open(tiled).convert('RGBA')).copy()
        for f in (tmp, tiled, OUT / f'_{room}_tile.report.json'):
            f.unlink(missing_ok=True)
        how = 'sprite-gen background-tile'
    cap, body = chunk[:cap_end], chunk[cap_end:body_end]
    need = int(GROUND_COLUMN_H / SCALE) + body.shape[0]
    reps = max(1, (need - cap.shape[0]) // body.shape[0] + 1)
    column = np.concatenate([cap] + [body] * reps, axis=0)
    img = pixel_down(Image.fromarray(column), SCALE)
    img = img.crop((0, 0, img.width, min(img.height, GROUND_COLUMN_H)))
    img.save(OUT / f'{room}_ground.png')
    cap_h = round(cap_end * SCALE / 2) * 2
    print(f'{room}_ground {img.size} cap {cap_h}px, {how}')
    return cap_h


def platform(room, a, comp):
    x0, x1, y0, y1 = comp
    im = pixel_down(Image.fromarray(a[y0:y1, x0:x1]), SCALE)
    w = im.width
    cw = max(4, round(w * PLAT_CAP / 2) * 2)
    im.crop((0, 0, cw, im.height)).save(OUT / f'{room}_plat_l.png')
    im.crop((w - cw, 0, w, im.height)).save(OUT / f'{room}_plat_r.png')
    # 가운데: 양 끝 사이에서, 옆 열과 가장 비슷한(장식 없는) PLAT_MID_W 구간을 골라 반복 조각으로
    arr = np.asarray(im).astype(float)
    diff = np.abs(np.diff(arr, axis=1)).sum(axis=(0, 2))          # 열 사이 변화량
    best, bx = None, cw
    for x in range(cw, w - cw - PLAT_MID_W, 2):
        score = diff[x:x + PLAT_MID_W].sum() + np.abs(arr[:, x] - arr[:, x + PLAT_MID_W]).sum()
        if best is None or score < best:
            best, bx = score, x
    im.crop((bx, 0, bx + PLAT_MID_W, im.height)).save(OUT / f'{room}_plat_m.png')
    print(f'{room}_plat {im.size} caps {cw}px, plain middle at {bx}')
    return im.height


def doors():
    a = np.asarray(Image.open(SRC / 'doors.png').convert('RGBA')).copy()
    a[..., 3] = np.where(a[..., 3] >= ALPHA_CUT, 255, 0)
    comps = components(a, min_gap=20)
    assert len(comps) == 3, comps
    for name, (x0, x1, y0, y1) in zip(['closed', 'open', 'sealed'], comps):
        im = pixel_to_height(Image.fromarray(a[y0:y1, x0:x1]), DOOR_H)
        im.save(OUT / f'door_{name}.png')
        print(f'door_{name}', im.size)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    for room in GROUND_ROWS:
        a = np.asarray(Image.open(SRC / f'tiles_{room}.png').convert('RGBA')).copy()
        a[..., 3] = np.where(a[..., 3] >= ALPHA_CUT, 255, 0)
        comps = sorted(components(a), key=lambda c: c[0])
        g, p = comps[0], comps[-1]
        meta[room] = {'cap_h': ground(room, a, g), 'plat_h': platform(room, a, p)}
    doors()
    (OUT / 'tiles.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
