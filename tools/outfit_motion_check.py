"""장비가 몸과 따로 튀는 프레임 찾기 (검사만, 그림은 바꾸지 않는다). 2026-12-02, 베개가 대기 동작에서 들썩인 뒤.

    python tools/outfit_motion_check.py [--gif 폴더]    # 표 출력, --gif 면 걸린 장비·동작의 확인용 GIF 도 만든다

프레임이 바뀔 때 장비 레이어(베개는 뒤+앞)의 위치·크기 변화에서 몸(맨몸)의 변화를 뺀 '따로 튄 양'을 잰다.
  위치: 위쪽 끝 y, 가운데 x / 크기: 폭, 높이 (도트)
제자리 동작(대기·깨어나기·피격)은 2 도트, 나머지는 4 도트가 넘으면 표시한다.
(sprite-gen inspect-motion 은 발 접지·타이밍을 재는 도구라 이 검사에 맞지 않아 직접 잰다)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_pixellab as op  # noqa: E402

STILL = ('idle', 'waking', 'hit')
LIMIT = {True: 2, False: 4}
ITEMS = sorted(p.stem for p in op.GEN.glob('*.png')
               if not p.stem.endswith(('_cut', '_front')) and p.stem.startswith(('pj_', 'hat_', 'pillow_')))


def box(a):
    m = a[..., 3] > 0
    if not m.any():
        return None
    ys, xs = np.nonzero(m)
    return np.array([ys.min(), (xs.min() + xs.max()) / 2, xs.max() - xs.min() + 1, ys.max() - ys.min() + 1], float)


def item_cell(lay, front, st, k):
    a = op.sheet_cell(lay, st, k)
    if front is not None:
        f = op.sheet_cell(front, st, k)
        a[f[..., 3] > 0] = f[f[..., 3] > 0]
    return a


LOOP = ('idle', 'run')                 # 반복 동작만 마지막 -> 첫 프레임도 비교
PILLOW_STILL = ('idle', 'waking')       # 베개는 들고 가만히 있는 동작만 (공격·달리기에서는 원래 따로 움직인다)


def head(b):
    """머리 부분(몸 위쪽 30 도트)만 남긴 맨몸: 모자는 머리를 따라가야 한다"""
    m = b[..., 3] > 0
    top = np.nonzero(m.any(1))[0][0]
    h = b.copy()
    h[top + 30:] = 0
    return h


def check():
    body = op.load(op.BODY)
    states = list(op.LAY['states'])
    rows = []
    for it in ITEMS:
        lay = op.load(op.GEN / f'{it}.png')
        fp = op.GEN / f'{it}_front.png'
        front = op.load(fp) if fp.exists() else None
        for st in states:
            if it.startswith('pillow_') and st not in PILLOW_STILL:
                continue
            n = len(op.LAY['states'][st]['cells'])
            ib = [box(item_cell(lay, front, st, k)) for k in range(n)]
            ref = [box(head(op.sheet_cell(body, st, k)) if it.startswith('hat_') else op.sheet_cell(body, st, k))
                   for k in range(n)]
            pairs = [(k, k + 1) for k in range(n - 1)] + ([(n - 1, 0)] if st in LOOP else [])
            worst, where = 0.0, None
            for k, j in pairs:
                if ib[k] is None or ib[j] is None:
                    continue
                d = np.abs((ib[j] - ib[k]) - (ref[j] - ref[k]))      # 기준(머리·몸)이 변한 만큼은 빼고
                if not it.startswith('pj_'):
                    d[2:] = np.abs(ib[j][2:] - ib[k][2:])            # 모자·베개 크기는 그대로여야 한다
                if d.max() > worst:
                    worst, where = float(d.max()), (k, j, ['위치y', '위치x', '폭', '높이'][int(d.argmax())])
            lim = LIMIT[st in STILL]
            rows.append((it, st, worst, where, worst > lim))
    return rows


def gif(it, st, out):
    body = op.load(op.BODY)
    lay = op.load(op.GEN / f'{it}.png')
    fp = op.GEN / f'{it}_front.png'
    front = op.load(fp) if fp.exists() else None
    cut = op.load(op.GEN / f'{it}_cut.png') if (op.GEN / f'{it}_cut.png').exists() else None
    frames = []
    for k in range(len(op.LAY['states'][st]['cells'])):
        b = op.sheet_cell(body, st, k)
        if cut is not None:
            b[op.sheet_cell(cut, st, k)[..., 3] > 0] = 0
        L = Image.fromarray(op.sheet_cell(lay, st, k))
        im = Image.new('RGBA', (80, 80), (150, 160, 200, 255))
        if it.startswith('pillow_'):
            im.alpha_composite(L)
            im.alpha_composite(Image.fromarray(b))
        else:
            im.alpha_composite(Image.fromarray(b))
            im.alpha_composite(L)
        if front is not None:
            im.alpha_composite(Image.fromarray(op.sheet_cell(front, st, k)))
        frames.append(im.resize((240, 240), Image.NEAREST).convert('RGB'))
    frames[0].save(out / f'{it}_{st}.gif', save_all=True, append_images=frames[1:], duration=150, loop=0)


if __name__ == '__main__':
    rows = check()
    bad = [r for r in rows if r[4]]
    for it, st, worst, where, flag in rows:
        if flag:
            print(f'걸림  {it:18} {st:7} 따로 튄 양 {worst:.0f} 도트  (프레임 {where[0]}->{where[1]}, {where[2]})')
    print(f'검사 {len(rows)} 개 중 걸림 {len(bad)} 개')
    if '--gif' in sys.argv:
        out = Path(sys.argv[sys.argv.index('--gif') + 1])
        out.mkdir(parents=True, exist_ok=True)
        for it, st, *_ in bad:
            gif(it, st, out)
        print('GIF', out)
