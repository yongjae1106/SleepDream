"""제자리 동작에서 장비가 들썩이지 않게 첫 프레임 장비를 몸·머리 따라 옮겨 쓰기 (2026-12-02, outfit_motion_check 결과).

    python tools/outfit_steady.py            # parts_gen 의 베개·모자 레이어를 그 자리에서 고친다

- 베개: 깨어나기(waking) 동작. 대기(idle)는 outfit_pixellab build 때 이미 한다 (op.STEADY).
- 모자: 대기·깨어나기·달리기. 프레임마다 새로 그린 모자가 3~7 도트씩 커졌다 작아졌다 했다.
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
HAT_STATES = ('idle', 'waking', 'run')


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


def grow(m):
    o = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            o |= shift(m, dy, dx)
    return o


def stray_hair(b0, bk, h0, c0, hk, ck, dy, dx):
    """첫 프레임 모자를 옮겨 쓰면 그 프레임 머리카락 끝이 모자 밖으로 1~2 도트 삐져나온다.
    첫 프레임에는 안 보이던 머리 도트 중 모자에 붙어 있고 바깥 빈 칸에 닿은 것만 가린다 (얼굴 쪽 구멍 방지)."""
    v0 = (b0[..., 3] > 0) & (c0[..., 3] == 0) & (h0[..., 3] == 0) & head_mask(b0)
    out = np.zeros(bk.shape[:2], bool)
    for _ in range(2):                                   # 두 도트짜리 끝까지
        hat = (hk[..., 3] > 0) | out
        vk = (bk[..., 3] > 0) & (ck[..., 3] == 0) & ~hat & head_mask(bk) & ~out
        empty = ~((bk[..., 3] > 0) & (ck[..., 3] == 0) & ~out) & ~(hk[..., 3] > 0)
        out |= vk & ~shift(v0, dy, dx) & grow(hat) & grow(empty)
    return out


def islands(vis, max_n=8):
    """몸과 이어지지 않고 떠 있는 작은 조각 (8방향 연결, max_n 도트 이하): 가리개가 머리카락을 지우고 남긴 부스러기"""
    seen = np.zeros_like(vis)
    out = np.zeros_like(vis)
    h, w = vis.shape
    for y0, x0 in zip(*np.nonzero(vis)):
        if seen[y0, x0]:
            continue
        comp, stack = [], [(y0, x0)]
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and vis[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) <= max_n:
            for y, x in comp:
                out[y, x] = True
    return out


def crumbs(bk, hk, ck):
    """모자 레이어와 맨몸이 겹친 뒤에 남는, 몸·모자 어디에도 안 붙은 머리 부스러기"""
    shown = ((bk[..., 3] > 0) & (ck[..., 3] == 0)) | (hk[..., 3] > 0)
    return islands(shown) & (hk[..., 3] == 0) & head_mask(bk)


# 모자를 머리에 딱 붙여 옮기기만 하면 굳어 보인다 (달리기 몸 그림은 거의 오르내리지 않음).
# 프레임마다 (모자 전체가 눌리는 도트, 뒤쪽 꼬리가 더 처지는 도트). 첫 프레임은 0 이어야 다시 돌려도 같다.
# 달리기: 발 닿는 1·4 프레임에 모자가 1 도트 눌리고, 꼬리는 한 프레임 늦게(2·5) 따라 처진다.
WOBBLE = {'run': [(0, 0), (1, 0), (0, 1), (0, 0), (1, 0), (0, 1)]}


def wobble(h, c, sink, tail):
    """모자 레이어 h 와 맨몸 가리개 c 를 세로로만 민다: 전체 sink 도트 + 뒤쪽(왼쪽) 절반은 tail 도트 더.
    가리개는 옮기기 전 자리도 계속 가려(합집합) 모자가 내려간 위쪽에 머리카락이 드러나지 않게 한다."""
    on = h[..., 3] > 0
    if not on.any() or (sink == 0 and tail == 0):
        return h, c
    xs = np.nonzero(on.any(0))[0]
    mid = (xs.min() + xs.max()) // 2
    ho, co = np.zeros_like(h), c.copy()
    for x in range(h.shape[1]):
        d = sink + (tail if x < mid else 0)
        ho[:, x] = shift(h[:, x:x + 1], d, 0)[:, 0]
        cs = shift(c[:, x:x + 1], d, 0)[:, 0]
        co[cs[:, 3] > 0, x] = 255
    return ho, co


def steady_hat(item, body):
    lay = op.load(op.GEN / f'{item}.png').copy()
    cp = op.GEN / f'{item}_cut.png'
    cut = op.load(cp).copy()
    for st in HAT_STATES:
        n = len(op.LAY['states'][st]['cells'])
        b0 = op.sheet_cell(body, st, 0)
        h0, c0 = op.sheet_cell(lay, st, 0), op.sheet_cell(cut, st, 0).copy()
        c0[crumbs(b0, h0, c0)] = 255
        op.clear_cell(cut, st, 0)
        op.put_cell(cut, c0, st, 0)
        for k in range(1, n):
            bk = op.sheet_cell(body, st, k)
            dy, dx = head_offset(b0, bk)
            hk, ck = shift(h0, dy, dx), shift(c0, dy, dx)
            if st in WOBBLE:
                hk, ck = wobble(hk, ck, *WOBBLE[st][k])
            under = (hk[..., 3] > 0) & (bk[..., 3] > 0)          # 옮긴 모자 밑 맨몸도 가린다
            ck[under] = 255
            ck[stray_hair(b0, bk, h0, c0, hk, ck, dy, dx)] = 255
            ck[crumbs(bk, hk, ck)] = 255
            for sheet, d in ((lay, hk), (cut, ck)):
                op.clear_cell(sheet, st, k)
                op.put_cell(sheet, d, st, k)
            print(f'  {item} {st}{k}: 머리 이동 ({dy},{dx})')
    for st, info in op.LAY['states'].items():          # 옮겨 쓰지 않는 동작도 부스러기만 가린다
        if st in HAT_STATES:
            continue
        for k in range(len(info['cells'])):
            bk, hk = op.sheet_cell(body, st, k), op.sheet_cell(lay, st, k)
            ck = op.sheet_cell(cut, st, k).copy()
            m = crumbs(bk, hk, ck)
            if m.any():
                ck[m] = 255
                op.clear_cell(cut, st, k)
                op.put_cell(cut, ck, st, k)
                print(f'  {item} {st}{k}: 부스러기 {int(m.sum())}')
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
