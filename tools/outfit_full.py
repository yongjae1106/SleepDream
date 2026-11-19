"""새 모양 장비(구름 베개 등)를 주인공을 처음 만들 때와 같은 방식으로: 캐릭터 전체를 다시 생성 -> 격자 정렬 -> 팔레트 잠금 -> 장비만 추출.

    PYTHONPATH=<sprite-gen> python tools/outfit_full.py pillow_cloud

1. 생성 (이미 해 둔 것): resource/sprites/player/parts/<이름>/full_gen/<state>.png
   원본 상태 줄 전체를 참조로 '베개만 바꾸고 나머지는 그대로' 캐릭터 전체를 그린다
   -> 손·팔이 장비 앞에 오는 것, 장비 바깥 테두리가 한 그림 안에서 자연스럽게 나온다.
2. 정렬: 원본 줄과 같은 블록 크기·위상으로 격자에 맞춰(outfit_parts 의 mapping.json) 시트 칸에 놓고,
   피부 색 기준으로 원본 자리에 맞춘다 (outfit_parts.align_layer 'body').
3. 팔레트 잠금: 원본 41색(palette.lock.json) + 장비 새 색 몇 개. 색 교체는 sprite-gen recolor.
4. 추출: 장비 새 색 픽셀 중 원본 베개 자리 근처만 -> resource/player/parts_ai/<이름>_dot.png
   (tools/outfit_fit.py 가 이것을 원본 손·몸과 맞춰 parts/<이름>.png 로 만든다)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_parts as op  # noqa: E402
from dotify import SG, kmeans  # noqa: E402

LOCK = ROOT / 'resource' / 'sprites' / 'player' / 'run' / 'palette.lock.json'
NEW_COLORS = 5           # 장비 새 색 수
NEW_DIST = 60            # 원본 41색 어느 것과도 이만큼 먼 색 = 장비 새 색 후보
CLOUD_BLUE = 80          # 파랑 - 빨강 이 이보다 크면 구름 (잠옷 회청색은 50~75)
REACH = 14               # 원본 베개 자리에서 이 거리(px) 안만 장비로 본다


def sheet_from_full(name):
    from normalize_rows import ex, load
    maps = json.loads((op.PARTS / 'mapping.json').read_text(encoding='utf-8'))
    lay = json.loads(op.SHEET_JSON.read_text(encoding='utf-8'))
    out = np.zeros((lay['sheet_h'], lay['sheet_w'], 4), np.uint8)
    for s in op.STATES:
        m = maps[s]
        im = load(op.PARTS / name / 'full_gen' / f'{s}.png')
        k = im.width / m['size'][0]
        L = np.asarray(ex.grid_snap_downscale(im, (m['pitch'] * k,) * 2,
                                              phase=(m['phase'][0] * k, m['phase'][1] * k)).convert('RGBA'))
        for f, (px, py, cx, cy, cw, ch) in enumerate(m['places']):
            big = np.repeat(np.repeat(L[:, m['bounds'][f]:m['bounds'][f + 1]], 2, 0), 2, 1)
            for yy in range(big.shape[0]):
                ty = py + yy
                if not (cy <= ty < cy + ch):
                    continue
                x_lo, x_hi = max(cx, px), min(cx + cw, px + big.shape[1])
                if x_lo >= x_hi:
                    continue
                seg = big[yy, x_lo - px:x_hi - px]
                sel = seg[:, 3] > 128
                out[ty, x_lo:x_hi][sel] = seg[sel]
                out[ty, x_lo:x_hi][sel, 3] = 255
    return op.align_layer(out, 'body')


def build_own_pitch(name):
    """마스크된 장비 줄(raw_gen, 장비 외에는 마젠타)을 '장비 자기 도트 크기'로 격자에 맞춰 1도트 = 시트 2px 로 놓는다.
    AI 가 원본 줄과 다른 도트 크기로 그리면 원본 격자로 자를 때 도트가 쪼개져 하이라이트·돌기가 뭉개지므로."""
    from normalize_rows import ex, load
    from scipy_free import components
    maps = json.loads((op.PARTS / 'mapping.json').read_text(encoding='utf-8'))
    lay = json.loads(op.SHEET_JSON.read_text(encoding='utf-8'))
    out = np.zeros((lay['sheet_h'], lay['sheet_w'], 4), np.uint8)
    for s in op.STATES:
        m = maps[s]
        im = op.drop_key(load(op.PARTS / name / 'raw_gen' / f'{s}.png'))
        k = im.width / m['size'][0]
        pc = ex.estimate_pixel_grid_runlen(im)
        pc = max(pc) if max(pc) > 2 else ex.estimate_pixel_grid_runlen(load(op.PARTS / name / 'full_gen' / f'{s}.png'))[0]
        if pc <= 2:
            pc = m['pitch'] * k
        phase = ex._best_phase(im, (pc, pc))
        C = np.asarray(ex.grid_snap_downscale(im, (pc, pc), phase=phase).convert('RGBA')).copy()
        C[C[..., 3] < 128] = 0
        pm = m['pitch'] * k                                   # 원본 격자 (생성 캔버스 px)
        for f, (px, py, cx, cy, cw, ch) in enumerate(m['places']):
            # 이 프레임 구간 (원본 논리 x -> 생성 캔버스 x -> 구름 논리 x)
            x0 = (m['bounds'][f] * pm + m['phase'][0] * k - phase[0]) / pc
            x1 = (m['bounds'][f + 1] * pm + m['phase'][0] * k - phase[0]) / pc
            part = C[:, max(0, int(x0)):int(np.ceil(x1))]
            ys, xs = np.nonzero(part[..., 3] > 0)
            if len(ys) < 4:
                continue
            # 구름 중심을 시트 좌표로: 구름 논리 -> 캔버스 -> 원본 논리 -> 시트
            sx_c = (xs.mean() + 0.5 + max(0, int(x0))) * pc + phase[0]
            sy_c = (ys.mean() + 0.5) * pc + phase[1]
            lx = (sx_c - m['phase'][0] * k) / pm - m['bounds'][f]
            ly = (sy_c - m['phase'][1] * k) / pm
            tx, ty = px + 2 * lx, py + 2 * ly                 # 시트에서 구름 중심
            y0, x0b = ys.min(), xs.min()
            crop = part[y0:ys.max() + 1, x0b:xs.max() + 1]
            big = np.repeat(np.repeat(crop, 2, 0), 2, 1)
            oy = int(round(ty - (ys.mean() - y0 + 0.5) * 2))
            ox = int(round(tx - (xs.mean() - x0b + 0.5) * 2))
            oy += (oy - 1) % 2 and 0                          # 2px 위상은 align_layer 가 맞춘다
            for yy in range(big.shape[0]):
                Y = oy + yy
                if not (cy <= Y < cy + ch):
                    continue
                row = big[yy]
                lo, hi = max(cx, ox), min(cx + cw, ox + row.shape[0])
                if lo >= hi:
                    continue
                seg = row[lo - ox:hi - ox]
                sel = seg[:, 3] > 0
                out[Y, lo:hi][sel] = seg[sel]
    out = op.clean_layer(out, name)
    return op.align_layer(out, name)


def main(name):
    import outfit_fit as of
    full = sheet_from_full(name)
    src = op.OUT / f'{name}_full.png'
    Image.fromarray(full).save(src)

    orig = of.load(of.ORIG)
    label = of.segment(orig)
    near = of.dilate(label == 3, REACH)                    # 원본 베개 자리 근처

    # 1) 구름 색 NEW_COLORS 개: 원본 베개 근처에서 원본 41색과 확실히 다른 파랑·흰색 픽셀들의 대표 색
    base = np.array(json.loads(LOCK.read_text(encoding='utf-8'))['colors'], float)
    opq = (full[..., 3] > 0) & near
    px = full[opq][:, :3].astype(float)
    dbase = np.abs(px[:, None, :] - base[None]).sum(-1).min(1)
    cand = (dbase > NEW_DIST) & (px[:, 2] >= px[:, 0])
    cols, cnt = np.unique(px[cand], axis=0, return_counts=True)
    new, _ = kmeans(cols, cnt.astype(float), NEW_COLORS)
    # 2) 근처 픽셀마다 원본 41색 + 구름 색 중 가장 가까운 색 -> 구름 색이면 구름 (색도 그 구름 색으로 잠근다)
    pal = np.vstack([base, new])
    idx = np.abs(px[:, None, :] - pal[None]).sum(-1).argmin(1)
    is_cloud = idx >= len(base)
    mask = np.zeros(full.shape[:2], bool)
    ys, xs = np.nonzero(opq)
    mask[ys[is_cloud], xs[is_cloud]] = True
    from scipy_free import components
    for comp in components(mask):                          # 작은 파편은 버린다
        if len(comp) < 40:
            mask[comp[:, 0], comp[:, 1]] = False
    layer = np.zeros_like(full)
    layer[mask] = full[mask]
    raw = op.OUT / f'{name}_cloudraw.png'
    Image.fromarray(layer).save(raw)
    # 3) 팔레트 잠금 (sprite-gen recolor): 구름 픽셀의 색 -> 가장 가까운 구름 색
    hexc = lambda c: '#%02x%02x%02x' % tuple(int(round(v)) for v in c)
    lc = np.unique(layer[mask][:, :3], axis=0)
    near_new = np.abs(lc[:, None, :].astype(float) - new[None]).sum(-1).argmin(1)
    spec = {'version': 1, 'kind': 'sprite-gen-recolor', 'match': 'exact', 'tolerance': 0,
            'variants': [{'name': f'{name}_dot',
                          'map': {hexc(c): hexc(new[j]) for c, j in zip(lc, near_new) if hexc(c) != hexc(new[j])}}]}
    sp = op.OUT / f'{name}_dot.spec.json'
    sp.write_text(json.dumps(spec), encoding='utf-8')
    (op.OUT / f'{name}_dot.png').unlink(missing_ok=True)
    subprocess.run([str(SG), 'recolor', '--base', str(raw), '--spec', str(sp), '--out-dir', str(op.OUT)],
                   check=True, capture_output=True)
    (op.OUT / f'{name}_cloudraw_dot.png').unlink(missing_ok=True)
    print(name, '구름 색', [hexc(c) for c in new], '픽셀', int(mask.sum()))


def stars(name):
    """무늬만 AI 에서: 캐릭터 전체 생성본(full_gen)의 금색 별 픽셀 중 원본 잠옷 자리 안쪽만 -> parts_ai/<이름>_stars.png
    (AI 는 한 줄 안에서 무늬를 프레임마다 같은 자리에 그린다 -> 별이 옷에 붙어 다닌다. 옷 모양은 원본 팔레트 교체 그대로)"""
    import outfit_fit as of
    full = sheet_from_full(name)
    orig = of.load(of.ORIG)
    label = of.segment(orig)
    pj = label == 2
    r, g, b = (full[..., c].astype(int) for c in range(3))
    gold = (full[..., 3] > 0) & (r > 170) & (g > 130) & (r - b > 70) & (g - b > 40)
    keep = gold & pj
    # 도트 정리: 격자에 맞추며 쪼개진 별을 AI 가 놓은 자리(덩어리 중심)에 깔끔한 모양으로
    #   큰 덩어리(3도트 이상) = 십자 반짝이(가운데 밝은 금색 + 팔 금색), 작은 것 = 점 하나
    from scipy_free import components
    py, px = of.PHASE
    layer = np.zeros_like(full)
    lay = json.loads(op.SHEET_JSON.read_text(encoding='utf-8'))['states']
    # 서 있는 자세(idle)의 잠옷 높이: 웅크린 자세(점프 등)에서도 다리 판정을 이 높이로 (가슴이 다리로 잡히지 않게)
    hs = []
    for (x, y, w, h) in lay['idle']['cells']:
        ys_ = np.nonzero(pj[y:y + h, x:x + w][py::2, px::2])[0]
        hs.append(ys_.max() - ys_.min())
    href = float(np.median(hs))
    info = {}                                  # 게임용: 상태 -> 프레임 -> [[칸 안 x, y(px), 별 id], ...] (반짝임을 겹칠 자리)
    n_all = n_cut = 0
    for st, v in lay.items():
        frames = []
        for (x, y, w, h) in v['cells']:
            P = pj[y:y + h, x:x + w][py::2, px::2]
            pts = []
            for comp in components(keep[y:y + h, x:x + w]):   # 위치는 시트 해상도에서 (격자 경계에 걸려도 일정하게)
                pts.append((int(round((comp[:, 0].mean() - py - 0.5) / 2)), int(round((comp[:, 1].mean() - px - 0.5) / 2))))
            frames.append((P, pts))
        # 별 id: 첫 프레임의 가장 가까운 별 (같은 별 = 같은 id -> 몸통 중앙 판정·반짝임 박자를 프레임 사이에 이어 간다)
        ref = frames[0][1]
        cut = {i for i, (cy, cx) in enumerate(ref) if torso_center(frames[0][0], cy, cx)}
        twinkle = {i for i, (cy, cx) in enumerate(ref) if twinkle_part(frames[0][0], cy, cx, href)}
        out_frames = []
        for (P, pts), (x, y, w, h) in zip(frames, v['cells']):
            row = []
            for cy, cx in pts:
                i = int(np.argmin([abs(cy - ry) + abs(cx - rx) for ry, rx in ref])) if ref else 0
                n_all += 1
                if i in cut:                       # 몸통 중앙 별은 뺀다
                    n_cut += 1
                    continue
                for dy, dx, c in STAR_SHAPE:
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < P.shape[0] and 0 <= xx < P.shape[1] and P[yy, xx]:
                        Y, X = y + py + yy * 2, x + px + xx * 2
                        layer[Y:Y + 2, X:X + 2, :3] = c
                        layer[Y:Y + 2, X:X + 2, 3] = 255
                row.append([px + cx * 2 + 1, py + cy * 2 + 1, i, int(i in twinkle)])
            out_frames.append(row)
        info[st] = out_frames
    Image.fromarray(layer).save(op.OUT / f'{name}_stars.png')
    (op.OUT / f'{name}_stars.json').write_text(json.dumps(info), encoding='utf-8')
    print(name, '별', n_all, '몸통 중앙이라 뺌', n_cut)


# 잠옷 위 별: 작은 금색 점 (반짝임은 게임에서 pixelfx nature/pajama-twinkle 을 겹친다)
STAR_SHAPE = [(0, 0, (230, 186, 84))]
TORSO_ROWS = 0.45        # 잠옷 위쪽 이 비율까지가 상의
TORSO_HALF = 0.25        # 상의 가운데에서 상의 폭의 이 비율 안 = 몸통 중앙


def twinkle_part(P, cy, cx, href):
    """반짝이는 별: 왼쪽 팔(상의 줄, 상의 가운데 띠보다 왼쪽) 또는 다리(바지 줄).
    다리 줄은 아래쪽 끝에서 서 있는 잠옷 높이(href)의 45% 안 -> 웅크려도 가슴은 다리가 아니다"""
    ys, xs = np.nonzero(P)
    if not len(ys):
        return False
    top, bot = ys.min(), ys.max()
    if cy > bot - TORSO_ROWS * href:                       # 다리
        return True
    if cy > top + TORSO_ROWS * (bot - top):              # 허리 언저리: 반짝이지 않음
        return False
    shirt = xs[ys <= top + TORSO_ROWS * (bot - top)]
    mid = np.median(shirt)
    width = np.percentile(shirt, 90) - np.percentile(shirt, 10)
    return cx < mid - TORSO_HALF * width                 # 왼쪽 팔


def torso_center(P, cy, cx):
    """칸의 잠옷 마스크(2px 도트) 기준: 상의 줄이고 상의 가운데 띠 안이면 몸통 중앙"""
    ys, xs = np.nonzero(P)
    if not len(ys):
        return False
    top, bot = ys.min(), ys.max()
    if cy > top + TORSO_ROWS * (bot - top):
        return False
    shirt = xs[ys <= top + TORSO_ROWS * (bot - top)]
    mid = np.median(shirt)
    width = np.percentile(shirt, 90) - np.percentile(shirt, 10)
    return abs(cx - mid) < TORSO_HALF * width


if __name__ == '__main__':
    if sys.argv[1] == 'stars':                  # python tools/outfit_full.py stars pj_starry
        stars(sys.argv[2])
    elif sys.argv[1] == 'own':                    # python tools/outfit_full.py own pillow_cloud
        name = sys.argv[2]
        Image.fromarray(build_own_pitch(name)).save(op.OUT / f'{name}.png')
        from dotify import dotify
        dotify(op.OUT / f'{name}.png', 6)
    else:
        main(sys.argv[1])
