"""빈손 맨몸: 대기·달리기를 베개 없이 팔을 내린 자세로 (악몽 베개를 몸 뒤에 매달 때 쓰는 바탕).

    PYTHONPATH=<sprite-gen> python tools/free_outfit.py      (먼저 tools/outfit_fit.py)

사용자 지시: "맨몸일때를 애초에 맨손으로 하고 그걸 바탕으로 몸 뒤에 배치하면 돼 악몽 베개를"
1. 생성(AI, 이미 해 둠): resource/sprites/player/free/raw_gen/{idle,run}.png
   원본 상태 줄에서 베개를 빼고 빈손으로 팔을 내린 자세 (prompt.txt)
2. 원본 시트를 만들 때와 같은 기준(노란 모자 면적)으로 격자 크기를 정해 1:1 복원 -> 캐릭터 크기가 다른 동작과 같다.
   프레임마다 모자 위치를 원본 칸의 모자에 맞춰 2배로 놓는다.
3. 원본 41색(palette.lock)으로 잠근다 -> 모자·잠옷 색 바꾸기(outfit_fit.swap_part)가 그대로 먹힌다.
4. 색으로 부위를 나눈다 (모자 / 잠옷 / 몸). 팔이 바뀌는 몸·잠옷 레이어만 대기·달리기 칸을 바꿔
   resource/player/parts_free/<이름>.png 로 (나머지 칸은 parts/ 그대로). 모자는 머리가 그대로라 parts/ 를 쓴다.
게임: objects/sprite_sheet.load_outfit 이 악몽 베개를 장착하면 몸·잠옷을 parts_free 에서 읽는다.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import items  # noqa: E402
import outfit_fit as of  # noqa: E402
import outfit_parts as op  # noqa: E402

FREE = ROOT / 'resource' / 'sprites' / 'player' / 'free' / 'raw_gen'
LOCK = ROOT / 'resource' / 'sprites' / 'player' / 'run' / 'palette.lock.json'
OUT = ROOT / 'resource' / 'player' / 'parts_free'
STATES = ('idle', 'run')
NIGHTCAP_YELLOW = [(252, 206, 93), (248, 200, 86), (252, 207, 99), (252, 206, 97)]   # 목 피부와 비슷한 밝은 색은 빼고
HAT_COLORS = op.REF_COLORS['hat'] + [(243, 232, 221), (215, 211, 209), (50, 27, 14), (134, 72, 37), (170, 103, 50)]


def lock(a):
    """원본 41색 중 가장 가까운 색으로"""
    pal = np.array(json.loads(LOCK.read_text(encoding='utf-8'))['colors'], np.int32)
    op_ = a[..., 3] > 0
    px = a[op_][:, :3].astype(np.int32)
    idx = np.abs(px[:, None, :] - pal[None]).sum(-1).argmin(1)
    out = a.copy()
    out[op_, :3] = pal[idx]
    return out


def hat_mask(c):
    m = np.zeros(c.shape[:2], bool)
    for col in op.REF_COLORS['hat']:
        m |= np.all(c[..., :3] == col, axis=-1)
    return m & (c[..., 3] > 0)


def build_cells(sheet):
    """빈손 줄 -> 원본 시트와 같은 칸 배치의 그림 (대기·달리기 칸만)"""
    from normalize_rows import PITCH, ex, load
    req = json.loads((op.RUN / 'sprite-request.json').read_text(encoding='utf-8'))
    nframes = {s: v['frames'] for s, v in req['states'].items()}
    ref_cap = op.cap_size_light(load(op.RUN / 'raw_gen' / 'idle.png'), nframes['idle'])
    lay = json.loads(of.LAYOUT.read_text(encoding='utf-8'))['states']
    out = np.zeros_like(sheet)
    for st in STATES:
        im = load(FREE / f'{st}.png')
        n = nframes[st]
        pitch = PITCH['player'] * op.cap_size_light(im, n) / ref_cap        # 원본과 같은 기준 -> 같은 캐릭터 크기
        phase = ex._best_phase(im, (pitch, pitch))
        L = np.asarray(ex.grid_snap_downscale(im, (pitch, pitch), phase=phase).convert('RGBA')).copy()
        L[..., 3] = np.where(L[..., 3] >= 128, 255, 0)
        L[L[..., 3] == 0] = 0
        cols = np.nonzero((L[..., 3] > 0).any(0))[0]
        runs, s0, prev = [], cols[0], cols[0]
        for c in cols[1:]:
            if c - prev > 2:
                runs.append((s0, prev))
                s0 = c
            prev = c
        runs.append((s0, prev))
        if len(runs) != n:
            raise SystemExit(f'{st}: 프레임 {len(runs)}개 != {n}')
        for (x0, x1), (cx, cy, cw, ch) in zip(runs, lay[st]['cells']):
            fr = L[:, x0:x1 + 1]
            ys = np.nonzero((fr[..., 3] > 0).any(1))[0]
            fr = fr[ys.min():ys.max() + 1]
            big = np.repeat(np.repeat(fr, 2, 0), 2, 1)
            # 모자 위치를 원본 칸의 모자에 맞춘다 (2px 단위)
            o = sheet[cy:cy + ch, cx:cx + cw]
            hy, hx = np.nonzero(hat_mask(o))
            fy, fx = np.nonzero(hat_mask(lock(big)))
            dy = int(round((hy.mean() - fy.mean()) / 2)) * 2
            dx = int(round((hx.mean() - fx.mean()) / 2)) * 2
            bh, bw = big.shape[:2]
            for yy in range(bh):
                Y = cy + dy + yy
                if not (cy <= Y < cy + ch):
                    continue
                lo, hi = max(cx, cx + dx), min(cx + cw, cx + dx + bw)
                if lo >= hi:
                    continue
                seg = big[yy, lo - cx - dx:hi - cx - dx]
                sel = seg[:, 3] > 0
                out[Y, lo:hi][sel] = seg[sel]
    return lock(out)


def main():
    sheet = of.load(of.ORIG)
    free = build_cells(sheet)
    lay = json.loads(of.LAYOUT.read_text(encoding='utf-8'))['states']
    cells = np.zeros(free.shape[:2], bool)                 # 대기·달리기 칸
    for st in STATES:
        for (x, y, w, h) in lay[st]['cells']:
            cells[y:y + h, x:x + w] = True
    opq = free[..., 3] > 0
    # 부위: 모자 색 / 잠옷 색(외곽선 포함) / 나머지 = 몸
    hat = np.zeros(opq.shape, bool)
    for c in HAT_COLORS:
        hat |= np.all(free[..., :3] == c, axis=-1)
    hat &= opq & of.dilate(hat_mask(free), 6)              # 모자 근처의 흰 방울·갈색 외곽선만 모자로
    pj = np.zeros(opq.shape, bool)
    for cols in of.PJ_ROLES.values():
        for c in cols:
            pj |= np.all(free[..., :3] == c, axis=-1)
    pj &= opq & ~hat
    skin = of.skin_mask(free)
    pj &= ~skin
    # 몸 = 잠옷이 아닌 픽셀 전부 (모자 근처 머리카락도: 모자 레이어는 원래 것이라 빼면 머리에 구멍이 난다.
    #   빈손 그림의 모자 자리는 원래 모자 레이어가 위에서 덮는다)
    nightcap = np.zeros(opq.shape, bool)                  # 수면모자의 진한 노란색만 (다른 모자를 쓸 때 챙 밖으로 삐져나오지 않게)
    for c in NIGHTCAP_YELLOW:
        nightcap |= np.all(free[..., :3] == c, axis=-1)
    body = opq & ~pj & ~nightcap
    # 실루엣 안쪽에 갇힌 빈 픽셀(생성 그림의 작은 구멍: 목 등)은 주변 몸 색으로
    for st in STATES:
        for (x, y, w, h) in lay[st]['cells']:
            c_op = opq[y:y + h, x:x + w]
            closed = ~of.dilate(~of.dilate(c_op, 4), 4)   # 4px 이하로 좁게 파인 틈(턱 밑 등)까지
            holes = (of.fill_holes(c_op) | closed) & ~c_op
            if holes.any():
                col, have = of.fill_nearest(free[y:y + h, x:x + w].copy(), c_op, holes)
                fx_ = holes & have
                free[y:y + h, x:x + w][fx_] = col[fx_]
                free[y:y + h, x:x + w][fx_, 3] = 255
                body[y:y + h, x:x + w] |= fx_ & ~pj[y:y + h, x:x + w]
    OUT.mkdir(parents=True, exist_ok=True)
    # 몸
    b = np.array(Image.open(of.OUT / 'body.png').convert('RGBA'))
    b[cells] = 0
    b[cells & body] = free[cells & body]
    of.save(b, OUT / 'body.png')
    # 잠옷 4종: 기본은 그대로, 나머지는 원본 색 단계를 장비 색으로 (outfit_fit.swap_part)
    for item_id, it in items.ITEMS.items():
        if it['slot'] != 'pj':
            continue
        a = np.array(Image.open(of.OUT / f'{item_id}.png').convert('RGBA'))
        a[cells] = 0
        m = cells & pj
        if it['rarity'] == 'basic':
            a[m] = free[m]
        else:
            lyr = of.swap_part(free, m, item_id, of.PJ_ROLES, body & cells)
            sel = lyr[..., 3] > 0
            a[sel] = lyr[sel]
            stars = of.SRC / f'{item_id}_stars.png'           # 별밤 잠옷 별: 새 잠옷 자리 안쪽만
            if stars.exists():
                s = of.load(stars)
                ss = (s[..., 3] > 0) & m
                a[ss] = s[ss]
        of.save(a, OUT / f'{item_id}.png')
    # 별밤 잠옷 반짝임 자리: 빈손 자세에서 옷 밖에 뜨는 별(팔이 움직인 곳)은 뺀다
    sj = of.OUT / 'pj_starry_stars.json'
    if sj.exists():
        info = json.loads(sj.read_text(encoding='utf-8'))
        st_layer = np.asarray(Image.open(OUT / 'pj_starry.png').convert('RGBA'))
        for st in STATES:
            for k, (x, y, w, h) in enumerate(lay[st]['cells']):
                info[st][k] = [r for r in info[st][k] if st_layer[y + r[1], x + r[0], 3] > 0]
        (OUT / 'pj_starry_stars.json').write_text(json.dumps(info), encoding='utf-8')
    # 앞쪽 손 레이어 (빈손 자세의 대기·달리기 칸만 바꿔서)
    hd = np.array(Image.open(of.OUT / 'hands.png').convert('RGBA'))
    hf = of.hands_layer(np.where(cells[..., None], free, 0).astype(np.uint8))
    hd[cells] = hf[cells]
    of.save(hd, OUT / 'hands.png')
    Image.fromarray(free).save(OUT / '_free_cells.png')    # 확인용
    print('parts_free:', sorted(p.name for p in OUT.glob('*.png')))


if __name__ == '__main__':
    main()
