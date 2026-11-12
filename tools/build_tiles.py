"""격자를 선언해 생성한 지형 타일셋·문(resource/concept/native)을 게임용 타일로 다듬는다.

sprite-gen 가상환경 파이썬으로 실행:
    %SPRITE_GEN_ROOT%/.venv/Scripts/python.exe tools/build_tiles.py

원본은 'TRUE 330x110 pixel grid' 처럼 격자를 선언해 생성했다. 그 격자대로 1:1 복원(sprite-gen grid snap)한 뒤
2배로 키우므로 비정수 축소가 없고 도트(2px)가 깨지지 않는다. 이후 처리는 전부 게임 px 단위.

결과 (resource/tiles):
    <room>_ground.png      지면 기둥: 윗면 + 세로 반복 몸통, 높이 GROUND_COLUMN_H. 바닥/블록은 위에서부터 잘라 그린다
    <room>_plat_l/m/r.png  발판 왼쪽 끝 / 가운데(장식 없는 구간, 반복) / 오른쪽 끝
    door_closed/open/sealed.png
    tiles.json
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_tools import snap_declared  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'resource' / 'concept' / 'native'
OUT = ROOT / 'resource' / 'tiles'
SPRITE_GEN = Path(os.environ.get('SPRITE_GEN_ROOT', r'C:\Users\82108\sprite-gen')) / '.venv' / 'Scripts' / 'sprite-gen.exe'

TILE_GRID = (330, 110)       # 생성 때 선언한 격자
DOOR_GRID = (64, 88)          # 문 약 128x176px = 주인공(124px)의 약 1.4배
GROUND_COLUMN_H = 640        # 게임 px. 가장 높은 블록(바닥+140+140)보다 충분히 크게
ALPHA_CUT = 128
SIDE_TRIM = 6                # 지면 덩어리 좌우 테두리 (게임 px)
# 지면 덩어리 위에서부터 (게임 px): 윗면 끝(=몸통 시작), 몸통을 찾을 범위 끝. 몸통 세로 주기는 자동으로 잰다
GROUND_ROWS = {
    'cloud': (44, 100),      # 아래 테두리 줄(점선)은 빼고
    'star': (28, 100),
    'clock': (32, 100),
    'water': (28, 96),
}
QUILT_X = {'cloud'}          # 가로 무늬가 불규칙 -> sprite-gen background-tile. 나머지는 무늬 주기에 맞춰 자름
QUILT_Y = {'cloud'}          # 몸통 세로 무늬가 불규칙 -> 몸통도 세로로 background-tile
PLAT_CAP = 0.16              # 발판 양 끝 비율
PLAT_MID_W = 16              # 발판 가운데 반복 조각 폭


def components(a, min_gap=4):
    solid = a[..., 3] >= ALPHA_CUT
    xs = np.nonzero(solid.any(axis=0))[0]
    runs, start = [], xs[0]
    for i in range(1, len(xs)):
        if xs[i] - xs[i - 1] > min_gap:
            runs.append((start, xs[i - 1] + 1))
            start = xs[i]
    runs.append((start, xs[-1] + 1))
    res = []
    for x0, x1 in runs:
        rows = np.nonzero(solid[:, x0:x1].any(axis=1))[0]
        if x1 - x0 > 10 and len(rows) > 6:
            res.append((x0, x1, rows[0], rows[-1] + 1))
    return res


def best_period(block, axis, lo, hi):
    """2차원 자기상관으로 반복 주기 (axis=1 가로, 0 세로)"""
    b = block[..., :3].astype(float).mean(axis=2)
    b = b - b.mean()
    n = b.shape[axis]
    best, best_p = -1, None
    for p in range(lo, min(hi, n // 2) + 1):
        if axis == 1:
            x, y = b[:, :-p], b[:, p:]
        else:
            x, y = b[:-p], b[p:]
        c = np.corrcoef(x.ravel(), y.ravel())[0, 1]
        if c > best:
            best, best_p = c, p
    return best_p, best


def quilt(arr, axis='x', overlap=16):
    tmp, out = OUT / '_q_in.png', OUT / '_q_out.png'
    Image.fromarray(arr).save(tmp)
    length = arr.shape[1] if axis == 'x' else arr.shape[0]
    subprocess.run([str(SPRITE_GEN), 'background-tile', '--source', str(tmp), '--out', str(out), '--axis', axis,
                    '--period', str((length - overlap) // 2 * 2), '--overlap', str(overlap),
                    '--report', str(OUT / '_q.report.json')], check=True, capture_output=True)
    res = np.asarray(Image.open(out).convert('RGBA')).copy()
    for f in (tmp, out, OUT / '_q.report.json'):
        f.unlink(missing_ok=True)
    return res


def ground(room, a, comp):
    x0, x1, y0, y1 = comp
    cap_end, search_end = GROUND_ROWS[room]
    chunk = a[y0:y1, x0 + SIDE_TRIM:x1 - SIDE_TRIM].copy()
    chunk[cap_end:, 3] = 255                       # 몸통만 불투명 (윗면은 울퉁불퉁한 투명도 유지)
    # 세로: 윗면 바로 아래부터 몸통의 반복 주기
    py, cy = best_period(chunk[cap_end:search_end], 0, 20, 80)   # 너무 짧은 주기(줄무늬)는 제외
    body_end = cap_end + py if cy > 0.5 else search_end
    # 가로
    if room in QUILT_X:
        chunk = quilt(chunk, 'x')
        how = 'sprite-gen background-tile'
    else:
        px, cx = best_period(chunk[cap_end:body_end], 1, 16, 200)
        start = (chunk.shape[1] - px) // 2           # 한가운데에서 딱 한 주기만: 양 끝 장식·테두리가 섞이지 않음
        chunk = chunk[:, start:start + px]
        k = 1
        how = f'period x {px}px x{k} (corr {cx:.2f})'
    cap, body = chunk[:cap_end], chunk[cap_end:body_end]
    if room in QUILT_Y:
        body = quilt(np.ascontiguousarray(body), 'y', overlap=12)
    reps = (GROUND_COLUMN_H - cap.shape[0]) // body.shape[0] + 1
    column = np.concatenate([cap] + [body] * reps, axis=0)[:GROUND_COLUMN_H]
    Image.fromarray(column).save(OUT / f'{room}_ground.png')
    print(f'{room}_ground {column.shape[1]}x{column.shape[0]} cap {cap_end}px, body {body_end - cap_end}px '
          f'(y corr {cy:.2f}), {how}')
    return cap_end


def platform(room, a, comp):
    x0, x1, y0, y1 = comp
    im = Image.fromarray(a[y0:y1, x0:x1])
    w = im.width
    cw = max(4, round(w * PLAT_CAP / 2) * 2)
    im.crop((0, 0, cw, im.height)).save(OUT / f'{room}_plat_l.png')
    im.crop((w - cw, 0, w, im.height)).save(OUT / f'{room}_plat_r.png')
    arr = np.asarray(im).astype(float)
    diff = np.abs(np.diff(arr, axis=1)).sum(axis=(0, 2))
    best, bx = None, cw
    for x in range(cw, w - cw - PLAT_MID_W, 2):
        score = diff[x:x + PLAT_MID_W].sum() + np.abs(arr[:, x] - arr[:, x + PLAT_MID_W]).sum()
        if best is None or score < best:
            best, bx = score, x
    im.crop((bx, 0, bx + PLAT_MID_W, im.height)).save(OUT / f'{room}_plat_m.png')
    print(f'{room}_plat {im.size} caps {cw}px, plain middle at {bx}')
    return im.height


def doors():
    for name in ('closed', 'open', 'sealed'):
        im = snap_declared(Image.open(SRC / f'door_{name}_big.png'), *DOOR_GRID)
        im.save(OUT / f'door_{name}.png')
        print(f'door_{name}', im.size)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    for room in GROUND_ROWS:
        snapped = snap_declared(Image.open(SRC / f'tiles_{room}.png'), *TILE_GRID)
        a = np.asarray(snapped).copy()
        a[..., 3] = np.where(a[..., 3] >= ALPHA_CUT, 255, 0)
        comps = sorted(components(a), key=lambda c: c[0])
        meta[room] = {'cap_h': ground(room, a, comps[0]), 'plat_h': platform(room, a, comps[-1])}
    doors()
    (OUT / 'tiles.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
