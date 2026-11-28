"""Codex 가 마젠타 머리(주인공 머리 모양 그대로) 위에 그린 모자 -> 도트 크기 모자 한 장 (2026-11-27, 메이플 방식).
마젠타 머리의 폭(37도트)으로 격자 크기를 재서 그 격자대로 1도트=1칸으로 줄인다. 머리 기준 위치도 함께 저장.
    python tools/maple_hat.py <id>   (resource/sprites/player/maple/<id>_codex/gen2.png)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
MAPLE = ROOT / 'resource/sprites/player/maple'
HEAD_W, HEAD_H = 37, 27                  # 마네킹 머리 도트 크기
HEAD_ORIGIN = (15, 29)                  # 마네킹 격자에서 머리 왼쪽 위 (도트)


def magenta(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (np.abs(r - 255) + g + np.abs(b - 255)) < 140


def white(a):
    return (a[..., :3].astype(int).min(-1) > 225)


def convert(item):
    src = MAPLE / f'{item}_codex' / 'gen2.png'
    a = np.asarray(Image.open(src).convert('RGB'))
    m = magenta(a)
    ys, xs = np.nonzero(m)
    # 모자가 머리 윗부분을 덮으니 폭은 왼·오른 끝, 아래는 아래끝으로 잰다
    pitch = (xs.max() - xs.min() + 1) / HEAD_W
    x0 = xs.min()                          # 머리 왼쪽 끝 = 마네킹 HEAD_ORIGIN[0]
    y1 = ys.max() + 1                      # 머리 아래 끝 = HEAD_ORIGIN[1] + HEAD_H
    gx0 = x0 - HEAD_ORIGIN[0] * pitch
    gy0 = y1 - (HEAD_ORIGIN[1] + HEAD_H) * pitch
    n = 64
    out = np.zeros((n, n, 4), np.uint8)
    for j in range(n):
        for i in range(n):
            ya, yb = int(round(gy0 + j * pitch)), int(round(gy0 + (j + 1) * pitch))
            xa, xb = int(round(gx0 + i * pitch)), int(round(gx0 + (i + 1) * pitch))
            if ya < 0 or xa < 0 or yb > a.shape[0] or xb > a.shape[1]:
                continue
            blk = a[ya:yb, xa:xb]
            # 칸 가운데 60% 만 보고 가장 많은 색 (경계 번짐 제외)
            h, w = blk.shape[:2]
            core = blk[int(h * .2):max(int(h * .8), int(h * .2) + 1), int(w * .2):max(int(w * .8), int(w * .2) + 1)].reshape(-1, 3)
            keep = ~(magenta(core[None])[0] | white(core[None])[0])
            if keep.mean() < 0.5:
                continue
            cols, cnt = np.unique(core[keep] // 8, axis=0, return_counts=True)
            c = core[keep][np.all(core[keep] // 8 == cols[cnt.argmax()], axis=1)].mean(0)
            out[j, i, :3] = c.astype(np.uint8); out[j, i, 3] = 255
    # 머리 왼쪽 위 기준 위치 (도트)
    meta = {'pitch': float(pitch), 'head_origin': HEAD_ORIGIN, 'head': [HEAD_W, HEAD_H]}
    Image.fromarray(out).save(MAPLE / f'{item}.png')
    (MAPLE / f'{item}.json').write_text(json.dumps(meta), encoding='utf-8')
    print(item, 'pitch', round(pitch, 2))


if __name__ == '__main__':
    convert(sys.argv[1])
