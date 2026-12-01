"""구름 정원 땅 그림(cloud_tiles.py 결과)에서 비탈·섬 아랫면 자리만 PixelLab inpaint 로 새로 그리게 준비하고, 결과를 붙인다.

    python tools/maps/cloud_inpaint.py prep      # -> pixellab/regions/<이름>_src.png, _mask.png, regions.json
    (PixelLab inpaint_image_pro_flash 로 각 영역을 그려 <이름>_out.png 로 저장)
    python tools/maps/cloud_inpaint.py apply     # _out.png 를 land_dots.png 에 붙이고 land_<줄>_<칸>.png 다시 저장

비탈: 충돌 윗면(지도 칸의 45도 선) 위로 16, 아래로 22 도트 띠만 다시 그린다. 충돌선 위의 잔선(타일 모서리 기둥)은 미리 지운다.
(2026-12-02 시험: 띠를 ±10 으로 좁히면 흰 얼룩·잔선이 남았고, 더 넓히면 풀이 둥근 언덕처럼 충돌선보다 14 도트 위로 솟았다)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cloud_tiles as ct  # noqa: E402

REG = ct.SRC / 'regions'
SIDE, UP, DOWN, PAD = 24, 16, 22, 24


def slope_runs(slopes):
    """이어진 비탈 칸끼리 묶는다 -> [(글자, [(i, j)...])]"""
    groups = []
    for i, j, ch in sorted(slopes, key=lambda t: (t[2], t[0])):
        for g in groups:
            li, lj = g[1][-1]
            if g[0] == ch and i == li + 1 and j == lj + (-1 if ch == '/' else 1):
                g[1].append((i, j))
                break
        else:
            groups.append((ch, [(i, j)]))
    return groups


def surface(solid):
    """열마다 충돌 윗면 (맨 위 땅 도트)"""
    tops = np.full(solid.shape[1], -1)
    for x in range(solid.shape[1]):
        ys = np.flatnonzero(solid[:, x])
        if len(ys):
            tops[x] = ys[0]
    return tops


def prep():
    rows, n_rows, n_cols = ct.read_map()
    mat, _, slopes = ct.masks(rows, n_rows, n_cols)
    land = np.array(Image.open(ct.SRC / 'land_dots.png'))
    REG.mkdir(parents=True, exist_ok=True)
    regions = []
    for k, (ch, cells) in enumerate(slope_runs(slopes)):
        xa, xb = cells[0][0] * ct.CELL, (cells[-1][0] + 1) * ct.CELL
        ja, jb = min(j for _, j in cells), max(j for _, j in cells)
        x0, x1 = xa - SIDE - PAD, xb + SIDE + PAD
        y0, y1 = ja * ct.CELL - UP - PAD, (jb + 1) * ct.CELL + DOWN + PAD
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, land.shape[1]), min(y1, land.shape[0])
        x1 -= (x1 - x0) % 4                            # Pro Flash: 가로·세로가 4 의 배수
        y1 -= (y1 - y0) % 4
        src = land[y0:y1, x0:x1].copy()
        # 띠 안 충돌 윗면: 그 열의 맨 위 땅 (구간 [y0, y1) 안에서)
        local = mat[y0:y1, x0:x1] > 0
        tops = surface(local)
        mask = np.zeros(src.shape[:2], bool)
        for x in range(src.shape[1]):
            X = x + x0
            if not (xa - SIDE <= X < xb + SIDE) or tops[x] < 0:
                continue
            src[:tops[x], x] = 0
            mask[max(tops[x] - UP, 0):tops[x] + DOWN, x] = True
        stone = mat[(jb + 1) * ct.CELL + 2, (xa + xb) // 2] == 2
        name = f'slope{k}'
        Image.fromarray(src).save(REG / f'{name}_src.png')
        Image.fromarray(np.where(mask[..., None], 255, 0).repeat(3, 2).astype(np.uint8)).save(REG / f'{name}_mask.png')
        regions.append({'name': name, 'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0, 'dir': ch,
                        'material': 'stone' if stone else 'dirt'})
    (REG / 'regions.json').write_text(json.dumps(regions, indent=1), encoding='utf-8')
    for r in regions:
        print(r)


def apply():
    regions = json.loads((REG / 'regions.json').read_text(encoding='utf-8'))
    land = np.array(Image.open(ct.SRC / 'land_dots.png'))
    for r in regions:
        out = REG / f"{r['name']}_out.png"
        if not out.exists():
            print('없음', out.name)
            continue
        o = np.array(Image.open(out).convert('RGBA'))
        m = np.array(Image.open(REG / f"{r['name']}_mask.png").convert('L')) > 127
        sub = land[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']]
        src = np.array(Image.open(REG / f"{r['name']}_src.png"))
        sub[:] = src                       # 잔선 지운 원본
        sub[m] = o[m]                      # 새로 그린 띠
        print('붙임', r['name'])
    save(land)


UW, U_UP, U_DOWN, U_WIN = 200, 14, 36, 16      # 아랫면 영역 폭, 아랫면 위로·아래로 다시 그릴 도트, 계단을 덮는 창


def label(solid):
    """4방향으로 이어진 땅 덩어리 번호 (scipy 없이: 가로 구간 단위 합치기)"""
    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    seg = np.zeros(solid.shape, np.int32)
    nid, prev = 0, []
    for y in range(solid.shape[0]):
        cur = []
        for a, b in ct.runs(solid[y]):
            nid += 1
            parent[nid] = nid
            seg[y, a:b] = nid
            for pa, pb, pid in prev:
                if pa < b and a < pb:
                    parent[find(nid)] = find(pid)
            cur.append((a, b, nid))
        prev = cur
    roots, lab = {}, np.zeros_like(seg)
    for s in range(1, nid + 1):
        r = find(s)
        roots.setdefault(r, len(roots) + 1)
    lut = np.zeros(nid + 1, np.int32)
    for s in range(1, nid + 1):
        lut[s] = roots[find(s)]
    lab = lut[seg]
    return lab, len(roots)


def under_chunks():
    """떠 있는 덩어리(맨 아래 바닥에 붙지 않은 땅)의 아랫면 구간 -> [(재질, x0, x1)] 폭 UW 이하, 1·2차로 번갈아"""
    rows, n_rows, n_cols = ct.read_map()
    mat, _, _ = ct.masks(rows, n_rows, n_cols)
    lab, n = label(mat > 0)
    ground = set(np.unique(lab[-1])) - {0}
    out = []
    for k in range(1, n + 1):
        if k in ground:
            continue
        ys, xs = np.nonzero(lab == k)
        material = 'stone' if np.bincount(mat[ys, xs]).argmax() == 2 else 'dirt'
        xa, xb = xs.min(), xs.max() + 1
        cuts = list(range(xa, xb, UW)) + [xb]
        for c, (a, b) in enumerate(zip(cuts, cuts[1:])):
            out.append({'mass': int(k), 'material': material, 'x0': int(a), 'x1': int(b), 'pass': 1 + c % 2})
    return out, lab


def prep_under(pass_no):
    chunks, lab = under_chunks()
    land = np.array(Image.open(ct.SRC / 'land_painted.png'))
    regions = []
    for c in chunks:
        if c['pass'] != pass_no:
            continue
        mine = lab == c['mass']
        a, b = c['x0'], c['x1']
        ea, eb = (max(a - 8, 0), min(b + 8, land.shape[1])) if pass_no == 2 else (a, b)   # 2차: 이웃 결과에 8 도트 겹쳐 잇기
        bot = np.full(land.shape[1], -1)
        for x in range(max(ea - U_WIN, 0), min(eb + U_WIN, land.shape[1])):
            ys = np.flatnonzero(mine[:, x])
            if len(ys):
                bot[x] = ys[-1]
        span = bot[ea:eb][bot[ea:eb] >= 0]
        if not len(span):
            continue
        y0 = max(int(span.min()) - U_UP - 24, 0)
        y1 = min(int(span.max()) + U_DOWN + 8, land.shape[0])
        x0, x1 = max(ea - 20, 0), min(eb + 20, land.shape[1])          # Pro Flash 최대 256 도트
        x1 -= (x1 - x0) % 4
        y1 -= (y1 - y0) % 4
        src = land[y0:y1, x0:x1].copy()
        mask = np.zeros(src.shape[:2], bool)
        other = (lab[y0:y1, x0:x1] > 0) & (lab[y0:y1, x0:x1] != c['mass'])
        for x in range(ea, eb):
            w = bot[max(x - U_WIN, 0):x + U_WIN + 1]
            w = w[w >= 0]
            if not len(w) or x < x0 or x >= x1:
                continue
            lo, hi = max(int(w.min()) - U_UP - y0, 0), min(int(w.max()) + U_DOWN - y0, y1 - y0)
            mask[lo:hi, x - x0] = True
        mask &= ~other
        if not mask.any():
            continue
        name = f"under{pass_no}_{c['mass']}_{a}"
        Image.fromarray(src).save(REG / f'{name}_src.png')
        Image.fromarray(np.where(mask[..., None], 255, 0).repeat(3, 2).astype(np.uint8)).save(REG / f'{name}_mask.png')
        regions.append({'name': name, 'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0, 'material': c['material']})
    (REG / f'under{pass_no}.json').write_text(json.dumps(regions, indent=1), encoding='utf-8')
    for r in regions:
        print(r['name'], r['material'], r['w'], 'x', r['h'])


def apply_under(pass_no):
    regions = json.loads((REG / f'under{pass_no}.json').read_text(encoding='utf-8'))
    land = np.array(Image.open(ct.SRC / 'land_painted.png'))
    for r in regions:
        out = REG / f"{r['name']}_out.png"
        if not out.exists():
            print('없음', out.name)
            continue
        o = np.array(Image.open(out).convert('RGBA'))
        m = np.array(Image.open(REG / f"{r['name']}_mask.png").convert('L')) > 127
        land[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']][m] = o[m]
    save(land)


# 정리할 자리 (x0, y0, x1, y1 도트, 재질, 설명): 덩어리 사이 홈, 타일 모서리 잔선, 계단 모양 아랫면
FIX = [
    ('fix_cliff', 964, 876, 1044, 940, 'dirt', 'the foot of a rose-brown dirt cliff meeting the grassy ground, a clean corner '
     'with grass, no stray posts or stubs'),
    ('fix_isle', 1056, 316, 1124, 384, 'dirt', 'the rounded left end of a floating grassy earth island, clean edge, '
     'no stray posts or stubs'),
    ('fix_bridge', 584, 700, 688, 800, 'stone', 'the underside of an ancient stone bridge: weathered cream stone blocks '
     'with a shallow rounded arch and a few ivy strands, continuing smoothly on both sides, no straight seams'),
]
KEEP = 8                                          # 걷는 윗면 위아래로 이만큼은 그대로 둔다


def prep_fix():
    rows, n_rows, n_cols = ct.read_map()
    mat, _, _ = ct.masks(rows, n_rows, n_cols)
    land = np.array(Image.open(ct.SRC / 'land_painted.png'))
    solid = mat > 0
    top = solid & ~np.vstack([np.zeros((1, solid.shape[1]), bool), solid[:-1]])
    keep = np.zeros_like(solid)
    for k in range(-KEEP, KEEP):
        keep |= np.roll(top, k, axis=0)
    # 땅 속(충돌 땅 안쪽 3 도트 넘게)은 다시 그리지 않는다: 영역에 넣었더니 PixelLab 이 땅 속을 하늘로 지워 구멍·틈이 났다
    inner = solid.copy()
    for dy, dx in ((-3, 0), (3, 0), (0, -3), (0, 3)):
        inner &= np.roll(np.roll(solid, dy, 0), dx, 1)
    only = sys.argv[3:] if len(sys.argv) > 3 else None
    regions = []
    for name, x0, y0, x1, y1, material, desc in FIX:
        if only and name not in only:
            continue
        src = land[y0:y1, x0:x1].copy()
        mask = ~keep[y0:y1, x0:x1] & ~inner[y0:y1, x0:x1]
        Image.fromarray(src).save(REG / f'{name}_src.png')
        Image.fromarray(np.where(mask[..., None], 255, 0).repeat(3, 2).astype(np.uint8)).save(REG / f'{name}_mask.png')
        regions.append({'name': name, 'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0, 'material': material, 'desc': desc})
    (REG / 'fix.json').write_text(json.dumps(regions, indent=1, ensure_ascii=False), encoding='utf-8')
    for r in regions:
        print(r['name'], r['w'], 'x', r['h'])


def save(land):
    img = Image.fromarray(land)
    img.save(ct.SRC / 'land_painted.png')
    ct.export(img)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'prep':
        prep()
    elif cmd == 'apply':
        apply()
    elif cmd == 'under':
        (prep_under if sys.argv[2] == 'prep' else apply_under)(int(sys.argv[3]))
    elif cmd == 'fix':
        if sys.argv[2] == 'prep':
            prep_fix()
        else:                                          # 아랫면과 같은 방식으로 붙인다
            (REG / 'under9.json').write_text((REG / 'fix.json').read_text(encoding='utf-8'), encoding='utf-8')
            apply_under(9)
