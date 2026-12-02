"""제자리 동작에서 장비가 들썩이지 않게 첫 프레임 장비를 몸·머리 따라 옮겨 쓰기 (2026-12-02, outfit_motion_check 결과).

    python tools/outfit_steady.py            # parts_gen 의 베개·모자 레이어를 그 자리에서 고친다

- 베개: 깨어나기(waking) 동작. 대기(idle)는 outfit_pixellab build 때 이미 한다 (op.STEADY).
- 모자: 대기·깨어나기. 프레임마다 새로 그린 모자가 3~7 도트씩 커졌다 작아졌다 했다.
  머리(맨몸 위쪽 30 도트)가 움직인 만큼(±4 도트 안에서 가장 잘 겹치는 위치)만 첫 프레임 모자를 옮기고,
  맨몸 가리개(_cut)도 같이 옮긴다. 피격·쓰러짐은 머리가 기울어 옮겨 쓰면 어긋나므로 그대로 둔다.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_pixellab as op  # noqa: E402

PILLOW_STATES = ('waking',)
HAT_STATES = ('idle', 'waking')


def shift(a, dy, dx):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def head_mask(b):
    m = b[..., 3] > 0
    top = np.nonzero(m.any(1))[0][0]
    m = m.copy()
    m[top + 30:] = False
    return m


def head_offset(b0, bk, r=4):
    """머리가 b0 -> bk 로 움직인 (dy, dx): 겹치는 도트가 가장 많은 위치"""
    h0, hk = head_mask(b0), head_mask(bk)
    best = max(((int((shift(h0, dy, dx) & hk).sum()), -abs(dy) - abs(dx), dy, dx)
                for dy in range(-r, r + 1) for dx in range(-r, r + 1)))
    return best[2], best[3]


def steady_hat(item, body):
    lay = op.load(op.GEN / f'{item}.png').copy()
    cp = op.GEN / f'{item}_cut.png'
    cut = op.load(cp).copy()
    for st in HAT_STATES:
        n = len(op.LAY['states'][st]['cells'])
        b0 = op.sheet_cell(body, st, 0)
        h0, c0 = op.sheet_cell(lay, st, 0), op.sheet_cell(cut, st, 0)
        for k in range(1, n):
            bk = op.sheet_cell(body, st, k)
            dy, dx = head_offset(b0, bk)
            hk, ck = shift(h0, dy, dx), shift(c0, dy, dx)
            under = (hk[..., 3] > 0) & (bk[..., 3] > 0)          # 옮긴 모자 밑 맨몸도 가린다
            ck[under] = 255
            for sheet, d in ((lay, hk), (cut, ck)):
                op.clear_cell(sheet, st, k)
                op.put_cell(sheet, d, st, k)
            print(f'  {item} {st}{k}: 머리 이동 ({dy},{dx})')
    Image.fromarray(lay).save(op.GEN / f'{item}.png')
    Image.fromarray(cut).save(cp)


def steady_pillow(item, body):
    lay = op.load(op.GEN / f'{item}.png').copy()
    front = op.load(op.GEN / f'{item}_front.png').copy()
    for st in PILLOW_STATES:
        op.steady_pillow(lay, front, body, st)
    Image.fromarray(lay).save(op.GEN / f'{item}.png')
    Image.fromarray(front).save(op.GEN / f'{item}_front.png')
    print(f'  {item}: {", ".join(PILLOW_STATES)}')


if __name__ == '__main__':
    body = op.load(op.BODY)
    for p in sorted(op.GEN.glob('*.png')):
        if p.stem.endswith(('_cut', '_front')):
            continue
        if p.stem.startswith('hat_'):
            steady_hat(p.stem, body)
        elif p.stem.startswith('pillow_') and (op.GEN / f'{p.stem}_front.png').exists():
            steady_pillow(p.stem, body)
