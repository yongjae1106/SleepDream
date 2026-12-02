"""장비 바깥 테두리 메우기 (2026-12-02): 배경 쪽으로 드러난 가장자리인데 밝은 도트 -> 근처 테두리 색으로.

    python tools/outfit_outline.py <장비> [--preview 폴더] [--apply]

- 바깥 가장자리: 장비 도트 중 상하좌우에 장비도 맨몸(가리개 뺀)도 없는 칸이 있는 것. 몸과 닿는 자리는 손대지 않는다.
- 밝은 도트(RGB 합 > 200)만 바꾼다. 새 칸을 바깥에 덧붙이지 않아 테두리가 두꺼워지지 않는다.
- 바꿀 색: 반경 3 안의 어두운 바깥 가장자리 색 중 원래 색과 가장 가까운 것
  (그 자리의 색 외곽선을 따른다. '가장 많은 색'은 모자 위에 머리카락 갈색을 찍었다), 근처 색이 원래 색과 동떨어지면 장비 전체 어두운 색 중 원래 색에 가장 가까운 것.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_pixellab as op  # noqa: E402

BRIGHT = 200
# 원래 연한 색 테두리로 그린 장비는 빼기: 테두리 칸만 군데군데 어두워져 찢어진 것처럼 보인다 (깃털 베개 공격, 2026-12-02 사용자 지적)
SKIP = ('pillow_feather', 'pillow_cloud')
R = 3


def nb_empty(m):
    e = np.zeros_like(m)
    e[1:] |= ~m[:-1]
    e[:-1] |= ~m[1:]
    e[:, 1:] |= ~m[:, :-1]
    e[:, :-1] |= ~m[:, 1:]
    return e


def fix_cell(h, b, darks):
    """h: 장비 칸(뒤+앞 합친 것), b: 가리개 뺀 맨몸 칸 -> 바꿀 자리와 색"""
    hm = h[..., 3] > 0
    edge = hm & nb_empty(hm | (b[..., 3] > 0))
    lum = h[..., :3].astype(int).sum(-1)
    bad = edge & (lum > BRIGHT)
    good = edge & ~bad
    out = {}
    for y, x in zip(*np.nonzero(bad)):
        o = h[y, x, :3].astype(int)
        gd = np.sqrt(((darks - o) ** 2).sum(1))
        best = darks[np.argmin(gd)]                          # 장비 전체 어두운 색 중 가장 가까운 것
        y0, y1, x0, x1 = max(0, y - R), y + R + 1, max(0, x - R), x + R + 1
        g = good[y0:y1, x0:x1]
        if g.any():
            cols = np.unique(h[y0:y1, x0:x1][g][:, :3], axis=0).astype(int)
            d = np.sqrt(((cols - o) ** 2).sum(1))
            if d.min() <= gd.min() * 1.3:                    # 근처 테두리 색이 엉뚱하지 않으면(파랑 옆 머리카락 갈색 등) 그것
                best = cols[np.argmin(d)]
        out[(y, x)] = best
    return out


def run(item):
    body = op.load(op.BODY)
    lay = op.load(op.GEN / f'{item}.png').copy()
    fp = op.GEN / f'{item}_front.png'
    front = op.load(fp).copy() if fp.exists() else None
    cp = op.GEN / f'{item}_cut.png'
    cut = op.load(cp) if cp.exists() else None
    allpx = np.unique(lay[lay[..., 3] > 0][:, :3], axis=0).astype(int)
    darks = allpx[allpx.sum(1) <= BRIGHT]
    total = 0
    for st, k in op.frames():
        b = op.sheet_cell(body, st, k)
        if cut is not None:
            b[op.sheet_cell(cut, st, k)[..., 3] > 0] = 0
        L = op.sheet_cell(lay, st, k)
        F = op.sheet_cell(front, st, k) if front is not None else None
        h = L.copy()
        if F is not None:
            h[F[..., 3] > 0] = F[F[..., 3] > 0]
        fixes = fix_cell(h, b, darks)
        for (y, x), c in fixes.items():
            tgt = F if F is not None and F[y, x, 3] > 0 else L
            tgt[y, x, :3] = c
        for sheet, d in ((lay, L), (front, F)):
            if d is not None:
                op.clear_cell(sheet, st, k)
                op.put_cell(sheet, d, st, k)
        total += len(fixes)
    return lay, front, total


def preview(item, lay, front, out):
    body = op.load(op.BODY)
    old = op.load(op.GEN / f'{item}.png')
    fp = op.GEN / f'{item}_front.png'
    oldf = op.load(fp) if fp.exists() else None
    cp = op.GEN / f'{item}_cut.png'
    cut = op.load(cp) if cp.exists() else None
    fs = op.frames()
    rows = []
    for L, F in ((old, oldf), (lay, front)):
        row = Image.new('RGBA', (82 * len(fs), 82), (150, 160, 200, 255))
        for i, (st, k) in enumerate(fs):
            b = op.sheet_cell(body, st, k)
            if cut is not None:
                b[op.sheet_cell(cut, st, k)[..., 3] > 0] = 0
            im = Image.new('RGBA', (80, 80), (150, 160, 200, 255))
            Li, Bi = Image.fromarray(op.sheet_cell(L, st, k)), Image.fromarray(b)
            for x in ((Li, Bi) if item.startswith('pillow_') else (Bi, Li)):
                im.alpha_composite(x)
            if F is not None:
                im.alpha_composite(Image.fromarray(op.sheet_cell(F, st, k)))
            row.alpha_composite(im, (i * 82, 0))
        rows.append(row)
    half = 16 * 82
    c = Image.new('RGBA', (half, 82 * 4), (40, 38, 63, 255))
    for j, (r, x0) in enumerate([(rows[0], 0), (rows[1], 0), (rows[0], half), (rows[1], half)]):
        c.paste(r.crop((x0, 0, x0 + half, 82)), (0, j * 82))
    c.resize((c.width * 2, c.height * 2), Image.NEAREST).save(out / f'{item}_outline.png')
    return rows


if __name__ == '__main__':
    args = sys.argv[1:]
    item = args[0]
    if item in SKIP:
        sys.exit(f'{item}: 연한 테두리 그림이라 빼는 장비 (SKIP)')
    lay, front, total = run(item)
    print(item, '바꾼 도트', total, '(31 프레임 합)')
    if '--preview' in args:
        out = Path(args[args.index('--preview') + 1])
        out.mkdir(parents=True, exist_ok=True)
        preview(item, lay, front, out)
    if '--apply' in args:
        Image.fromarray(lay).save(op.GEN / f'{item}.png')
        if front is not None:
            Image.fromarray(front).save(op.GEN / f'{item}_front.png')
        print('적용', item)
