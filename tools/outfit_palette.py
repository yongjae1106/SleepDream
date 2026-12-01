"""장비 레이어 색 정리: 모든 프레임을 한 팔레트(몇 색)로 묶는다 (2026-12-02).

    python tools/outfit_palette.py <장비> [색 수=16] [--preview 폴더] [--apply]

Codex 모자는 큰 그림을 줄여 만들어 색이 6000~8600 개였다 (프레임당 350~640).
비슷한 색이 프레임마다 조금씩 달라 문양·테두리가 지글거려 보인다.
전체 프레임의 장비 도트로 팔레트를 하나 뽑고(k-means), 모든 도트를 가장 가까운 팔레트 색으로 바꾼다.
반투명 도트는 불투명으로 (도트 그림 원칙). --preview: 원본/정리본 비교 그림, --apply: parts_gen 에 덮어쓰기.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_pixellab as op  # noqa: E402


BODY_SNAP = 24


def kmeans(px, n, iters=30):
    """px: (M,3) float. 시작점은 서로 가장 먼 색부터 (적은 색의 무늬·테두리도 살아남게): 가장 어두운 색에서 출발"""
    q = (px // 16).astype(int)                                   # 16 단계 칸으로 묶어 아주 드문 색(잡티)은 후보에서 뺀다
    keys, inv, cnt = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    cand = px[cnt[inv] >= max(3, len(px) * 0.002)]
    c = [cand[np.argmin(cand.sum(1))]]
    d = ((cand - c[0]) ** 2).sum(1)
    for _ in range(n - 1):
        c.append(cand[np.argmax(d)])
        d = np.minimum(d, ((cand - c[-1]) ** 2).sum(1))
    c = np.array(c)
    for _ in range(iters):
        lab = np.argmin(((px[:, None] - c[None]) ** 2).sum(-1), 1)
        for i in range(n):
            if (lab == i).any():
                c[i] = px[lab == i].mean(0)
    return np.round(c).astype(np.uint8)


def palette(layers, n, snap=True):
    px = np.concatenate([a[a[..., 3] > 0][:, :3] for a in layers]).astype(float)
    rng = np.random.default_rng(0)
    pick = rng.choice(len(px), min(len(px), 60000), replace=False)
    pal = kmeans(px[pick], n)
    if not snap:
        return np.unique(pal, axis=0)
    # 모자 밑 머리카락처럼 맨몸과 같은 부분: 팔레트 색이 맨몸 색과 가까우면 맨몸 색 그대로 (몸과 이어 붙은 자리 색이 안 갈리게)
    body = op.load(op.BODY)
    bc = np.unique(body[body[..., 3] > 0][:, :3], axis=0).astype(int)
    for i, c in enumerate(pal.astype(int)):
        d = np.sqrt(((bc - c) ** 2).sum(1))
        if d.min() <= BODY_SNAP:
            pal[i] = bc[np.argmin(d)]
    return np.unique(pal, axis=0)


def remap(a, pal):
    out = a.copy()
    m = a[..., 3] > 0
    px = a[m][:, :3].astype(int)
    idx = np.argmin(((px[:, None] - pal[None].astype(int)) ** 2).sum(-1), 1)
    out[m, :3] = pal[idx]
    out[m, 3] = 255
    return out


def preview(item, new, out):
    body = op.load(op.BODY)
    old = op.load(op.GEN / f'{item}.png')
    cp = op.GEN / f'{item}_cut.png'
    cut = op.load(cp) if cp.exists() else None
    fs = op.frames()
    rows = []
    for lay in (old, new):
        row = Image.new('RGBA', (82 * len(fs), 82), (150, 160, 200, 255))
        for i, (st, k) in enumerate(fs):
            b = op.sheet_cell(body, st, k)
            if cut is not None:
                b[op.sheet_cell(cut, st, k)[..., 3] > 0] = 0
            im = Image.new('RGBA', (80, 80), (150, 160, 200, 255))
            im.alpha_composite(Image.fromarray(b))
            im.alpha_composite(Image.fromarray(op.sheet_cell(lay, st, k)))
            row.alpha_composite(im, (i * 82, 0))
        rows.append(row)
    # 31 프레임은 길어서 두 줄로 접는다: (원본 앞 16 / 정리 앞 16 / 원본 뒤 15 / 정리 뒤 15)
    half = 16 * 82
    c = Image.new('RGBA', (half, 82 * 4), (40, 38, 63, 255))
    for j, (r, x0) in enumerate([(rows[0], 0), (rows[1], 0), (rows[0], half), (rows[1], half)]):
        c.paste(r.crop((x0, 0, x0 + half, 82)), (0, j * 82))
    c = c.resize((c.width * 2, c.height * 2), Image.NEAREST)
    c.save(out / f'{item}_palette.png')
    # 확대 비교: 대기 0 프레임 머리 부분
    st, k = 'idle', 0
    crops = []
    for lay in (old, new):
        b = op.sheet_cell(body, st, k)
        if cut is not None:
            b[op.sheet_cell(cut, st, k)[..., 3] > 0] = 0
        im = Image.new('RGBA', (80, 80), (150, 160, 200, 255))
        im.alpha_composite(Image.fromarray(b))
        im.alpha_composite(Image.fromarray(op.sheet_cell(lay, st, k)))
        crops.append(im.crop((10, 0, 60, 40)).resize((400, 320), Image.NEAREST))
    z = Image.new('RGBA', (810, 320), (40, 38, 63, 255))
    z.paste(crops[0], (0, 0))
    z.paste(crops[1], (410, 0))
    z.save(out / f'{item}_palette_zoom.png')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:]]
    item = args[0]
    n = int(args[1]) if len(args) > 1 and args[1].isdigit() else 16
    a = op.load(op.GEN / f'{item}.png')
    fp = op.GEN / f'{item}_front.png'                      # 베개 앞 레이어도 같은 팔레트로
    f = op.load(fp) if fp.exists() else None
    pal = palette([a] + ([f] if f is not None else []), n, snap=not item.startswith('pillow_'))   # 베개는 머리카락이 없다: 몸 색에 끌려가면 칙칙해진다
    new = remap(a, pal)
    print(item, '색', len(np.unique(a[a[..., 3] > 0][:, :3], axis=0)), '->', len(pal))
    print('팔레트', ' '.join('#%02x%02x%02x' % tuple(c) for c in sorted(pal.tolist(), key=sum)))
    if '--preview' in args:
        out = Path(args[args.index('--preview') + 1])
        out.mkdir(parents=True, exist_ok=True)
        preview(item, new, out)
    if '--apply' in args:
        Image.fromarray(new).save(op.GEN / f'{item}.png')
        if f is not None:
            Image.fromarray(remap(f, pal)).save(fp)
        print('적용', item)
