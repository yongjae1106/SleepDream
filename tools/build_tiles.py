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

import numpy as np
from PIL import Image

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
    'cloud': (180, 418),     # 150~165행의 어두운 줄을 몸통 경계에서 피함
    'star': (81, 300),
    'clock': (108, 230),     # 엇갈린 벽돌 두 줄 = 한 주기
    'water': (79, 300),
}
PERIODIC = {'star', 'clock', 'water'}   # 가로 무늬가 규칙적 -> 주기에 맞춰 자름. 나머지는 background-tile
PLAT_CAP = 0.16              # 발판 양 끝 비율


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


def pixel_down(im, scale):
    """도트 유지 축소 (kCentroid 와 같은 원리):
    원본을 64색으로 정리 -> 논리 해상도의 칸마다 '가장 많이 쓰인 색'을 고름 -> 2배 nearest.
    평균 축소는 작은 꽃·눈 같은 디테일을 주변색과 섞어 회색으로 만든다."""
    im = im.convert('RGBA')
    lw, lh = max(1, round(im.width * scale / 2)), max(1, round(im.height * scale / 2))
    a = np.asarray(im)
    pal_img = Image.fromarray(a[..., :3]).quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    idx = np.asarray(pal_img).astype(np.int32)
    palette = np.array(pal_img.getpalette()[:64 * 3], dtype=np.uint8).reshape(-1, 3)
    solid = a[..., 3] >= ALPHA_CUT
    xs = np.linspace(0, im.width, lw + 1).astype(int)
    ys = np.linspace(0, im.height, lh + 1).astype(int)
    out = np.zeros((lh, lw, 4), dtype=np.uint8)
    for j in range(lh):
        for i in range(lw):
            cell_solid = solid[ys[j]:ys[j + 1], xs[i]:xs[i + 1]]
            if cell_solid.mean() < 0.5:
                continue                                     # 투명 칸
            cell = idx[ys[j]:ys[j + 1], xs[i]:xs[i + 1]][cell_solid]
            out[j, i, :3] = palette[np.bincount(cell, minlength=64).argmax()]
            out[j, i, 3] = 255
    return Image.fromarray(out).resize((lw * 2, lh * 2), Image.NEAREST)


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
    im.crop((cw, 0, w - cw, im.height)).save(OUT / f'{room}_plat_m.png')
    im.crop((w - cw, 0, w, im.height)).save(OUT / f'{room}_plat_r.png')
    print(f'{room}_plat {im.size} caps {cw}px')
    return im.height


def doors():
    a = np.asarray(Image.open(SRC / 'doors.png').convert('RGBA')).copy()
    a[..., 3] = np.where(a[..., 3] >= ALPHA_CUT, 255, 0)
    comps = components(a, min_gap=20)
    assert len(comps) == 3, comps
    for name, (x0, x1, y0, y1) in zip(['closed', 'open', 'sealed'], comps):
        im = pixel_down(Image.fromarray(a[y0:y1, x0:x1]), SCALE)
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
