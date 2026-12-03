"""조합 그림에서 베개 색만 다른 조합의 같은 베개 색으로 맞춘다 (2026-12-03).

    SET=night PILLOW=nightmare FROM=basic python tools/fix_pillow_color.py

밤하늘 잠옷 + 악몽 베개: Codex 가 베개를 잠옷 보라로 밝게 그려서, 기본+악몽 베개 색(남색)과 달라 보였다.
베개 자리 = 세트 그림(흰 베개)의 흰 베개 덩어리 + 둘레 1칸 + 그 근처에 새로 생긴 도트(가시·삐죽한 모서리).
그 안의 보라·어두운 도트만 밝기 순서대로 FROM 조합의 베개 색으로 바꾼다 (손·빨간 눈·분홍은 그대로).
"""
import colorsys
import os
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SET, PILLOW, FROM = os.environ.get('SET', 'night'), os.environ.get('PILLOW', 'nightmare'), os.environ.get('FROM', 'basic')
SET_DIR = ROOT / 'resource/concept/first_set_test' / SET
WORK = ROOT / 'resource/concept/first_pillow_test' / PILLOW / f'whole_{SET}'
STATES = {'run': 6, 'idle': 4, 'attack': 4, 'dash': 3, 'jump': 4, 'waking': 4, 'hit': 2, 'dead': 4}


def lum(c):
    c = np.asarray(c, float)
    return c[..., 0] * 0.299 + c[..., 1] * 0.587 + c[..., 2] * 0.114


PAL_STATE = os.environ.get('PAL_STATE', 'idle')     # 이 동작의 FROM 조합 베개 색을 쓴다 (사용자: 기본+악몽 대기 베개 색)


def pillow_colors():
    """FROM 조합의 PAL_STATE 동작에서 FROM 세트에 없는 색 = 베개 색 (빨간 눈 빼고)"""
    def cols(d):
        fs = [d / f'run{k}.png' for k in range(6)] if PAL_STATE == 'run' else sorted((d / PAL_STATE).glob(f'{PAL_STATE}[0-9].png'))
        c = np.concatenate([np.asarray(Image.open(f).convert('RGBA')).reshape(-1, 4) for f in fs])
        return np.unique(c[c[:, 3] > 0][:, :3], axis=0).astype(int)
    combo = cols(ROOT / 'resource/concept/first_pillow_test' / PILLOW / f'whole_{FROM}')
    setp = cols(ROOT / 'resource/concept/first_set_test' / FROM)
    pc = combo[np.abs(combo[:, None] - setp[None]).sum(-1).min(1) > 0]
    hue = np.array([colorsys.rgb_to_hsv(*(c / 255))[0] for c in pc])
    return pc[(hue > 0.55) & (hue < 0.85)]                       # 남색·보라 (빨간 눈 제외)


def files(st):
    n = STATES[st]
    if st == 'run':
        return [(SET_DIR / f'run{k}.png', WORK / f'run{k}.png') for k in range(n)]
    return [(SET_DIR / st / f'{st}{k}.png', WORK / st / f'{st}{k}.png') for k in range(n)]


def dilate(m, n):
    m = m.copy()
    for _ in range(n):
        p = np.pad(m, 1)
        m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def largest(m):
    """가장 큰 붙은 덩어리 (4방향)"""
    seen = np.zeros(m.shape, bool)
    best = []
    for y, x in zip(*np.nonzero(m)):
        if seen[y, x]:
            continue
        stack, comp = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            comp.append((cy, cx))
            for yy, xx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        if len(comp) > len(best):
            best = comp
    out = np.zeros(m.shape, bool)
    if best:
        out[tuple(np.array(best).T)] = True
    return out


def pillow_mask(base, new):
    r, g, b = [base[..., i].astype(int) for i in range(3)]
    white = (base[..., 3] > 0) & (r + g + b > 600) & (b <= r + 5)
    main = largest(white)                                        # 가장 큰 흰 덩어리 = 베개 (별·달 무늬 빼고)
    near = dilate(main, 8)
    extra = (new[..., 3] > 0) & (base[..., 3] == 0) & near       # 흰 베개보다 삐져나온 새 도트
    return dilate(main, 1) | extra


def main():
    pc = pillow_colors()
    pl = lum(pc)
    print('베개 색', [tuple(c) for c in pc])
    for st in STATES:
        for bf, nf in files(st):
            base = np.asarray(Image.open(bf).convert('RGBA'))
            new = np.asarray(Image.open(nf).convert('RGBA')).copy()
            m = pillow_mask(base, new) & (new[..., 3] > 0)
            hsv = np.array([colorsys.rgb_to_hsv(*(c / 255)) for c in new[..., :3].reshape(-1, 3)]).reshape(new.shape[:2] + (3,))
            violet = ((hsv[..., 0] > 0.55) & (hsv[..., 0] < 0.85)) | (hsv[..., 2] < 0.2)   # 보라·남색 또는 아주 어두운 윤곽
            m &= violet
            ys, xs = np.nonzero(m)
            L = lum(new[ys, xs, :3])
            new[ys, xs, :3] = pc[np.abs(L[:, None] - pl[None]).argmin(1)]
            Image.fromarray(new).save(nf)
            print(nf.relative_to(ROOT), int(m.sum()))


if __name__ == '__main__':
    main()
