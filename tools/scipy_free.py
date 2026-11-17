"""scipy 없이 쓰는 작은 이미지 도구"""
import numpy as np


def components(mask):
    """8방향으로 이어진 덩어리들 (좌표 배열 목록)"""
    h, w = mask.shape
    seen = np.zeros_like(mask)
    out = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack, b = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            b.append((cy, cx))
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        out.append(np.array(b))
    return out
