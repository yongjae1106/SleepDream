"""AI 가 그린 '가짜 도트'(수천 색, 번진 음영)를 진짜 도트(몇 색 팔레트)로 정리한다. 색 교체는 sprite-gen recolor 가 한다.

    python tools/dotify.py <AI 레이어.png> [색 수=5]

1. AI 레이어의 색들을 k-means 로 N 개 대표 색에 묶는다 (대표 색도 AI 그림에서 나온 색 -> 그림체 유지)
2. 원래 색 -> 대표 색 대응표(sprite-gen-recolor spec)를 만들고
3. sprite-gen recolor 로 굽는다 -> <이름>_dot.png (모양·알파는 그대로, 색만 바뀜)
격자는 outfit_parts.py build 가 이미 2px 에 맞춰 둔다.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SG = Path(r'C:\Users\82108\.claude\skills\sprite-gen\.venv\Scripts\sprite-gen.exe')


def kmeans(cols, weights, k, iters=30):
    lum = cols @ np.array([0.3, 0.59, 0.11])
    order = np.argsort(lum)
    cw = np.cumsum(weights[order]) / weights.sum()
    centers = np.array([cols[order[np.searchsorted(cw, (i + 0.5) / k)]] for i in range(k)], float)
    for _ in range(iters):
        d = ((cols[:, None, :] - centers[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for i in range(k):
            sel = lab == i
            if sel.any():
                centers[i] = (cols[sel] * weights[sel, None]).sum(0) / weights[sel].sum()
    d = ((cols[:, None, :] - centers[None]) ** 2).sum(-1)
    return centers.round().astype(int), d.argmin(1)


def dotify(src, k=5):
    src = Path(src)
    a = np.asarray(Image.open(src).convert('RGBA'))
    op = a[..., 3] > 8
    cols, cnt = np.unique(a[op][:, :3], axis=0, return_counts=True)
    centers, lab = kmeans(cols.astype(float), cnt.astype(float), k)
    # 거의 같은 대표 색은 하나로 (많이 쓰인 쪽으로)
    use = np.bincount(lab, weights=cnt, minlength=len(centers))
    for i in np.argsort(use):
        for j in np.argsort(-use):
            if i != j and use[j] > 0 and use[i] > 0 and np.abs(centers[i] - centers[j]).sum() <= 45:   # 흰 하이라이트는 남게 (흰색-연하늘 ~52)
                lab[lab == i] = j
                use[j] += use[i]
                use[i] = 0
                break
    hexc = lambda c: '#%02x%02x%02x' % tuple(int(v) for v in c)
    spec = {'version': 1, 'kind': 'sprite-gen-recolor', 'match': 'exact', 'tolerance': 0,
            'variants': [{'name': src.stem + '_dot',
                          'map': {hexc(c): hexc(centers[l]) for c, l in zip(cols, lab) if hexc(c) != hexc(centers[l])}}]}
    spec_path = src.with_name(src.stem + '_dot.spec.json')
    spec_path.write_text(json.dumps(spec), encoding='utf-8')
    subprocess.run([str(SG), 'recolor', '--base', str(src), '--spec', str(spec_path), '--out-dir', str(src.parent)],
                   check=True, capture_output=True)
    print(src.stem, f'{len(cols)}색 ->', [hexc(c) for c in centers])
    return src.with_name(src.stem + '_dot.png')


if __name__ == '__main__':
    dotify(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5)
