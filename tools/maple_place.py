"""메이플스토리 장비처럼: 장비 그림 한 장(도트 크기 그대로, 1도트=2px)을 프레임마다 머리 위치에 올린다 (2026-11-27 시험).
    python tools/maple_place.py hat <id>     -> resource/player/parts_maple/<id>.png + 미리보기
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LAY = json.loads((ROOT / 'resource/player/player.json').read_text(encoding='utf-8'))
BODY = ROOT / 'resource/player/parts_sg/body.png'
MAPLE = ROOT / 'resource/sprites/player/maple'
OUT = ROOT / 'resource/player/parts_maple'
DOT = 2


def hair_mask(c):
    r, g, b, a = (c[..., i].astype(int) for i in range(4))
    return (a > 0) & (r - b > 45) & (g < 130) & (r < 215)


def head_box(cell):
    """머리카락 덩어리의 위쪽 테두리: (왼, 위, 오른, 아래)"""
    m = hair_mask(cell)
    ys, xs = np.nonzero(m)
    top = ys.min()
    band = m[top:top + 40]
    by, bx = np.nonzero(band)
    return bx.min(), top, bx.max(), ys.max()


def place_hat(item, sink=7):
    """모자 그림의 64칸 격자 = 마네킹 격자. 마네킹 머리 왼쪽 위(HEAD_ORIGIN)를 프레임마다 머리 왼쪽 위에 맞춘다."""
    meta = json.loads((MAPLE / f'{item}.json').read_text(encoding='utf-8'))
    hat = Image.open(MAPLE / f'{item}.png').convert('RGBA')
    hat = hat.resize((hat.width * DOT, hat.height * DOT), Image.NEAREST)
    hox, hoy = meta['head_origin']
    body = np.asarray(Image.open(BODY).convert('RGBA'))
    # 대기 첫 칸: 마네킹을 만든 머리(불투명, 목 위) 왼쪽 위와 머리카락 상자 왼쪽 위의 차이
    c0 = body[0:170, 0:170]
    hd = c0[..., 3] > 0
    hd[94:] = False
    ys, xs = np.nonzero(hd)
    l0, t0, _, _ = head_box(c0)
    off = (xs.min() - l0, ys.min() - t0)
    out = Image.new('RGBA', (LAY['sheet_w'], LAY['sheet_h']))
    for st, v in LAY['states'].items():
        for (x, y, w, h) in v['cells']:
            l, t, r, b = head_box(body[y:y + h, x:x + w])
            px = x + l + off[0] - hox * DOT
            py = y + t + off[1] - hoy * DOT + sink * DOT
            px -= (px - x) % DOT
            py -= (py - y - 1) % DOT              # 시트의 도트 격자 (세로 위상 1)


            tmp = Image.new('RGBA', (LAY['sheet_w'], LAY['sheet_h']))
            tmp.paste(hat, (px, py))
            out.alpha_composite(tmp.crop((x, y, x + w, y + h)), (x, y))
    OUT.mkdir(parents=True, exist_ok=True)
    out.save(OUT / f'{item}.png')
    return out


if __name__ == '__main__':
    place_hat(sys.argv[2])
