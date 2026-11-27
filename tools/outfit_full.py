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


DOT_COLORS = {'pillow_nightmare': 14, 'pillow_monster': 8}   # 팔레트 잠금 색 수 (보라·검정·진홍·자홍·흰 이빨 등)


SCALE_TO_BODY = {'pillow_nightmare', 'pillow_monster'}   # tools/outfit_codex.py 로 다시 만든 장비: 캐릭터 크기 기준으로 맞춘다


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
        im = op.drop_key(load(op.PARTS / name / 'raw_gen' / f'{s}.png'), dark=name not in op.PURPLE_ITEMS)
        k = im.width / m['size'][0]
        # 도트 크기: 캐릭터 전체 생성본(full_gen)에서 잰다 (마스크 그림은 마젠타 면이 커서 자주 틀리게 잰다: 3px 등)
        #   마스크는 full_gen 을 같은 크기로 고친 것이라 도트 크기도 같다
        fg = ex.estimate_pixel_grid_runlen(load(op.PARTS / name / 'full_gen' / f'{s}.png'))
        fg = [v for v in fg if v > 4]
        pm = m['pitch'] * k                                   # 원본 격자 (생성 캔버스 px) = 캐릭터 시트의 크기 기준
        pc = float(np.mean(fg)) if fg else pm                 # 재지 못하면 캐릭터 기준으로 바로
        phase = ex._best_phase(im, (pc, pc))
        C = np.asarray(ex.grid_snap_downscale(im, (pc, pc), phase=phase).convert('RGBA')).copy()
        C[C[..., 3] < 128] = 0
        if name in SCALE_TO_BODY and abs(pc / pm - 1) > 0.02:
            # AI 도트 크기로 깨끗하게 맞춘 뒤, 캐릭터 시트 크기 기준(모자 크기로 맞춘 원본 격자)으로 색을 섞지 않고(nearest)
            #   다시 맞춘다 -> 장비가 캐릭터와 같은 비율 (도트 크기 그대로면 동작에 따라 5~25% 커짐)
            f_ = pc / pm
            C = np.asarray(Image.fromarray(C).resize((max(1, round(C.shape[1] * f_)), max(1, round(C.shape[0] * f_))),
                                                     Image.NEAREST)).copy()
            pc = pm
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
    skin = of.skin_mask(orig)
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
            K = skin[y:y + h, x:x + w][py::2, px::2]
            pts = []
            for comp in components(keep[y:y + h, x:x + w]):   # 위치는 시트 해상도에서 (격자 경계에 걸려도 일정하게)
                pts.append((int(round((comp[:, 0].mean() - py - 0.5) / 2)), int(round((comp[:, 1].mean() - px - 0.5) / 2))))
            frames.append((P, pts, K))
        # 별 id: 첫 프레임의 가장 가까운 별 (같은 별 = 같은 id -> 몸통 중앙 판정·반짝임 박자를 프레임 사이에 이어 간다)
        ref = frames[0][1]
        cut = {i for i, (cy, cx) in enumerate(ref) if torso_center(frames[0][0], cy, cx)}
        twinkle = {i for i, (cy, cx) in enumerate(ref) if twinkle_part(frames[0][0], cy, cx, href)}
        out_frames = []
        for (P, pts, K), (x, y, w, h) in zip(frames, v['cells']):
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
                if st in ARM_STATES:               # 팔이 크게 움직이는 동작: 프레임마다 소매 별(+다리)만
                    tw = cy > P.nonzero()[0].max() - ATTACK_LEG * href if P.any() else False
                else:
                    tw = i in twinkle
                row.append([px + cx * 2 + 1, py + cy * 2 + 1, i, int(tw)])
            if st in ARM_STATES:                   # 소매에 별이 없으면: 소매 한가운데에 반짝임 자리 하나 (점도 찍는다)
                sl = sleeve_point(P, K)
                if sl and not any(r_[3] and abs(r_[0] - (px + sl[1] * 2 + 1)) + abs(r_[1] - (py + sl[0] * 2 + 1)) < 12
                                  for r_ in row):
                    cy, cx = sl
                    Y, X = y + py + cy * 2, x + px + cx * 2
                    layer[Y:Y + 2, X:X + 2, :3] = STAR_SHAPE[0][2]
                    layer[Y:Y + 2, X:X + 2, 3] = 255
                    row.append([px + cx * 2 + 1, py + cy * 2 + 1, SLEEVE_ID, 2])   # 2 = 공격 프레임에 맞춰 늘 빛남
            out_frames.append(row)
        info[st] = out_frames
    Image.fromarray(layer).save(op.OUT / f'{name}_stars.png')
    (op.OUT / f'{name}_stars.json').write_text(json.dumps(info), encoding='utf-8')
    # 게임이 읽는 사본 (objects/sprite_sheet.load_outfit 이 반짝임을 겹칠 자리)
    (ROOT / 'resource' / 'player' / 'parts' / f'{name}_stars.json').write_text(json.dumps(info), encoding='utf-8')
    print(name, '별', n_all, '몸통 중앙이라 뺌', n_cut)


# 잠옷 위 별: 작은 금색 점 (반짝임은 게임에서 pixelfx nature/pajama-twinkle 을 겹친다)
STAR_SHAPE = [(0, 0, (230, 186, 84))]
TORSO_ROWS = 0.45        # 잠옷 위쪽 이 비율까지가 상의
TORSO_HALF = 0.25        # 상의 가운데에서 상의 폭의 이 비율 안 = 몸통 중앙


ARM_STATES = {'attack'}
ATTACK_LEG = 0.30        # 공격 동작의 다리 = 바지 맨 아래에서 서 있는 높이의 이 비율 안 (다리를 벌려 엉덩이까지 잡히지 않게)  # 팔을 뻗거나 머리 위로 올리는 동작: '상의 가운데보다 왼쪽'이 몸통이 되므로 소매 기준


SLEEVE_ID = 99          # 소매 반짝임 자리의 별 id (프레임 사이에 같은 박자로 이어지게)


def below_crotch(P, cy):
    """가랑이(바지가 두 다리로 갈라지는 줄) 아래 = 다리. 갈라지는 줄이 없으면 맨 아래 1/4 만"""
    ys, xs = np.nonzero(P)
    if not len(ys):
        return False
    top, bot = ys.min(), ys.max()
    crotch = None
    for yy in range(bot, top, -1):                        # 아래에서 위로: 한 줄에 덩어리가 2개 이상인 동안 다리
        row = np.nonzero(P[yy])[0]
        runs = 1 + int((np.diff(row) > 1).sum()) if len(row) else 0
        if runs >= 2:
            crotch = yy
        elif crotch is not None:
            break
    if crotch is None:
        crotch = bot - (bot - top) // 4
    return cy >= crotch + 1                              # 가랑이 줄 바로 아래부터


def sleeve_point(P, K):
    """손(피부색 작은 덩어리) 에서 몸 쪽으로 조금 올라간 소매 도트. 손이 없으면 None"""
    import sys as _s
    from scipy_free import components
    comps = sorted(components(K), key=len)
    ys, xs = np.nonzero(P)
    if not len(ys) or len(comps) < 2:
        return None
    hands = comps[:-1]                                   # 가장 큰 덩어리 = 얼굴
    face = comps[-1]
    fy = face[:, 0].mean()
    bot = ys.max()
    hands = [c for c in hands if len(c) >= 3 and c[:, 0].mean() < bot - 6]   # 발(바지 아래) 제외. 손은 얼굴보다 위일 수도 있다
    best = None
    inner = _erode(P)
    cx0 = xs.mean()
    for hc in hands:
        hy, hx = hc[:, 0].mean(), hc[:, 1].mean()
        # 손에서 몸 중심 쪽으로 30% 지점에 가장 가까운 소매 안쪽 도트
        ty, tx = hy + (ys.mean() - hy) * 0.15, hx + (cx0 - hx) * 0.3
        iy, ix = np.nonzero(inner)
        if not len(iy):
            continue
        d = (iy - ty) ** 2 + (ix - tx) ** 2
        k = int(np.argmin(d))
        if d[k] > 64:                                    # 손 근처(8도트)에 소매가 없으면 건너뜀
            continue
        if best is None or abs(hx - cx0) > best[2]:      # 몸에서 더 멀리 뻗은 손의 소매
            best = (int(iy[k]), int(ix[k]), abs(hx - cx0))
    if best:
        return best[:2]
    # 손이 얼굴과 붙어 한 덩어리면: 잠옷과 피부가 맞닿는 곳(손목) 중 몸 중심에서 가장 먼 곳 -> 소매 안쪽으로 3도트
    touch = np.zeros_like(P)
    touch[:, :-1] |= P[:, :-1] & K[:, 1:]
    touch[:, 1:] |= P[:, 1:] & K[:, :-1]
    ty, tx = np.nonzero(touch & inner)
    if not len(ty):
        ty, tx = np.nonzero(touch)
    sel = ty < bot - 6                                   # 발목 제외
    if not sel.any():
        return None
    ty, tx = ty[sel], tx[sel]
    k = int(np.argmax(np.abs(tx - cx0)))
    if abs(tx[k] - cx0) < 6:                             # 목 등 몸 중심 가까운 곳뿐이면 없음
        return None
    step = -3 if tx[k] > cx0 else 3
    yy, xx = int(ty[k]), int(tx[k] + step)
    iy, ix = np.nonzero(inner)
    j = int(np.argmin((iy - yy) ** 2 + (ix - xx) ** 2))
    return int(iy[j]), int(ix[j])


def _erode(m):
    out = m.copy()
    out[1:] &= m[:-1]; out[:-1] &= m[1:]; out[:, 1:] &= m[:, :-1]; out[:, :-1] &= m[:, 1:]
    return out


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
        dotify(op.OUT / f'{name}.png', DOT_COLORS.get(name, 6))
    else:
        main(sys.argv[1])
