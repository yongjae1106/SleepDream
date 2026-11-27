"""악몽·괴물 베개: AI 가 그린 깔끔한 베개 스프라이트 한 장을, 줄이거나 돌리지 않고 프레임마다 원래 베개 자리에 놓는다.

    python tools/nightmare_pxl.py [pillow_nightmare|pillow_monster]   (기본: 둘 다)
    (sprite-gen 패키지, pxl 스킬 ~/.claude/skills/pxl-pixel-art 은 lint 에만)

원본 그림 (2026-11-27, sprite-gen gen --provider codex): resource/concept/nightmare_codex3/d4.png(괴물), d5.png(악몽)
  주인공과 나란히 같은 도트 크기로 그린 그림을 격자(13px)에 맞춰 베개만 떼어 냄 -> *_master_raw.png (이미 1도트 = 1px)
    그다음 python tools/outfit_fit.py  (캐릭터 뒤에 그린다: objects/sprite_sheet.OUTFIT_BEHIND)

왜 이렇게:
- 프레임마다 AI 가 따로 그린 베개를 정리하면 31 프레임이 제각각 깨진다 -> 한 장을 모든 프레임에.
- 그림을 줄이면(62 -> 48 도트) 색이 섞여 뭉개지고, 15·30도처럼 돌리면 픽셀을 다시 찍어 선이 투박해진다
  -> AI 그림을 자기 도트 격자에 맞춰 1도트 = 1도트로 옮기고, 돌리지 않는다 (촉수 달린 그림자 덩어리라 방향이 크게 상관없다).
1. 원본: resource/concept/nightmare_master/m2.png (AI, 약 60 도트) -> 자기 격자에 맞춤 -> 팔레트 잠금(dotify, sprite-gen recolor)
2. 원래 흰 베개의 프레임별 중심(손에 가려진 곳 포함)에 2배로 놓는다. 칸(170px) 밖으로 나가면 칸 안으로 당긴다.
3. pxl lint 로 외톨이 픽셀·계단 현상 검사 (pxl/master.px.js)
-> resource/player/parts_ai/pillow_nightmare_dot.png
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path.home() / '.claude' / 'skills' / 'sprite-gen'))
import outfit_fit as of  # noqa: E402
from dotify import dotify  # noqa: E402

PXL = Path.home() / '.claude' / 'skills' / 'pxl-pixel-art' / 'bin' / 'pxl.js'
CONCEPT = ROOT / 'resource' / 'concept' / 'nightmare_codex3'
CONFIG = {   # back: 대기·달리기에서 등에 매단다(빈손 자세), fx: 불씨 기준점(parts/<id>_fx.json)을 만든다
    'pillow_nightmare': {'master': CONCEPT / 'pillow_nightmare_master_raw.png', 'back': True, 'fx': True},
    'pillow_monster': {'master': CONCEPT / 'pillow_monster_master_raw.png', 'back': False, 'fx': False},
}
COLORS = 12             # 팔레트 잠금 색 수
FX_BACK, FX_DOWN = 18, 24   # 불씨(effects/outfit/nightmare_embers) 기준점: 베개 가운데에서 등 뒤로 24px, 무게중심에서 아래로 34px
                            #   (불씨가 나오는 둥근 영역이 베개 몸통을 덮고, 뒤로 흩날려 얼굴에 덜 겹치게)
CELL = 170


def master(item):
    """AI 그림 -> 자기 도트 격자에 맞춰 1도트 = 1px (이미 그렇다면 그대로) -> 팔레트 잠금"""
    m = Image.open(CONFIG[item]['master']).convert('RGBA')
    if max(m.size) > 256:
        from sprite_gen.frames import extract as ex
        p = [v for v in ex.estimate_pixel_grid_runlen(m) if v > 4]
        pitch = (float(np.mean(p)),) * 2
        snapped = np.asarray(ex.grid_snap_downscale(m, pitch, phase=ex._best_phase(m, pitch)).convert('RGBA')).copy()
    else:
        snapped = np.asarray(m).copy()
    snapped[..., 3] = np.where(snapped[..., 3] >= 128, 255, 0)
    snapped[snapped[..., 3] == 0] = 0
    ys, xs = np.nonzero(snapped[..., 3])
    snapped = snapped[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    WORK = work(item)
    WORK.mkdir(parents=True, exist_ok=True)
    raw = WORK / 'master_raw.png'
    Image.fromarray(snapped).save(raw)
    locked = dotify(raw, COLORS)                       # -> master_raw_dot.png
    final = WORK / 'master.png'
    locked.replace(final)
    return np.asarray(Image.open(final).convert('RGBA'))


def work(item):
    return ROOT / 'resource' / 'sprites' / 'player' / 'parts' / item / 'pxl'


def lint(item):
    WORK = work(item)
    (WORK / 'master.px.js').write_text(
        '// 악몽 베개 원본 스프라이트 검사용 (tools/nightmare_pxl.py)\n'
        'sprite("master", image("master.png", 0, 0, { palette: false }))\n', encoding='utf-8')
    r = subprocess.run(['node', str(PXL), 'lint', 'master.px.js', '--no-preview'], cwd=WORK, capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    print(r.stdout.strip()[-800:])


BACK_STATES = {'idle', 'run'}   # 이 동작에서는 베개를 등 뒤에 매단 것처럼 (사용자 지시)
# 매단 물건처럼 출렁이는 움직임 (px, 2px 단위, 프레임별): 몸통 위치를 따라간 위에 더한다 (사용자: 캐릭터 움직임에 따라 움직이게)
#   대기: 숨쉬기에 맞춰 천천히 오르내림 / 달리기: 발을 디딜 때 한 박자 늦게 아래로 출렁였다 튀어 오름, 등 쪽으로 살짝 흔들림
BOB = {'idle': [(0, 0), (0, 2), (0, 4), (0, 2)],
       'run': [(0, 0), (2, 4), (4, 6), (2, 0), (0, 4), (2, 6)]}
BACK_DX, BACK_DY = -6, -4       # 등 뒤 기준: 상의 등 쪽 가장자리·상의 가운데 높이에서 이만큼 (px)


def back_point(pj):
    """상의(잠옷 위쪽 45%)의 등 쪽 가장자리(오른쪽을 볼 때 왼쪽)와 상의 가운데 높이"""
    ys, xs = np.nonzero(pj)
    top, bot = ys.min(), ys.max()
    shirt = ys <= top + 0.45 * (bot - top)
    return np.percentile(xs[shirt], 10) + BACK_DX, ys[shirt].mean() + BACK_DY


def front_cut(pj):
    """몸통 가운데 선(상의 가운데 x): 등에 맨 베개는 이보다 앞쪽(손 쪽)을 지운다 (사용자: 손 쪽은 아예 지워도 된다)"""
    ys, xs = np.nonzero(pj)
    top, bot = ys.min(), ys.max()
    return int(np.median(xs[ys <= top + 0.45 * (bot - top)]))


def poses(back=True):
    """베개 중심(칸 안 px): back 이면 대기·달리기는 등 뒤, 나머지는 원래 흰 베개(손에 가려진 곳 포함)의 중심"""
    orig = of.load(of.ORIG)
    lab = of.segment(orig)
    pil, hand, pjm = lab == 3, of.skin_mask(orig), lab == 2
    free_pj = ROOT / 'resource' / 'player' / 'parts_free' / 'pj_stripe.png'      # 빈손 자세 (tools/free_outfit.py)
    pj_back = np.asarray(Image.open(free_pj).convert('RGBA'))[..., 3] > 0 if free_pj.exists() else pjm
    lay = json.loads(of.LAYOUT.read_text(encoding='utf-8'))['states']
    res = []
    for st, v in lay.items():
        for (x, y, w, h) in v['cells']:
            if back and st in BACK_STATES:
                pc = pj_back[y:y + h, x:x + w]          # 악몽 베개를 장착하면 대기·달리기는 빈손 자세
                bx, by = back_point(pc)
                k = len([r for r in res if r[5] == st])
                bdx, bdy = BOB[st][k % len(BOB[st])]
                res.append((x, y, bx, by, front_cut(pc), st, bdx, bdy))
                continue
            P, H = pil[y:y + h, x:x + w], hand[y:y + h, x:x + w]
            reg = of.fill_holes(P | (H & of.dilate(P, 6)))
            ys, xs = np.nonzero(reg)
            if len(ys) >= 40:
                res.append((x, y, xs.mean(), ys.mean(), None, st, 0, 0))
    return res


def main(item):
    s = master(item)
    print(item, 'master', s.shape[1], 'x', s.shape[0], '도트')
    lint(item)
    OUT = ROOT / 'resource' / 'player' / 'parts_ai' / f'{item}_dot.png'
    FX_JSON = ROOT / 'resource' / 'player' / 'parts' / f'{item}_fx.json'
    big = np.repeat(np.repeat(s, 2, 0), 2, 1)
    bh, bw = big.shape[:2]
    ys, xs = np.nonzero(s[..., 3] > 0)
    my, mx = (ys.mean() + 0.5) * 2, (xs.mean() + 0.5) * 2      # 몸통 무게중심 (2배 좌표)
    sheet = np.asarray(Image.open(of.ORIG).convert('RGBA'))
    out = np.zeros_like(sheet)
    py, px = of.PHASE
    from scipy_free import components
    for x, y, cx, cy, cut, _, bdx, bdy in poses(CONFIG[item]['back']):
        ox = int(round((cx - mx - px) / 2)) * 2 + px
        oy = int(round((cy - my - py) / 2)) * 2 + py
        ox = min(max(ox, px), CELL - bw) + bdx                 # 칸 밖으로 나가면 안으로 당긴 뒤 출렁임
        oy = min(max(oy, py), CELL - bh) + bdy
        dst = out[y + oy:y + oy + bh, x + ox:x + ox + bw]
        sel = big[:dst.shape[0], :dst.shape[1], 3] > 0
        dst[sel] = big[:dst.shape[0], :dst.shape[1]][sel]
        if cut is not None:                                     # 등에 맨 베개: 몸통 가운데보다 앞(손 쪽)은 지운다
            cell = out[y:y + CELL, x:x + CELL]
            cell[:, cut:] = 0
            for comp in components(cell[..., 3] > 0):           # 잘리고 남은 작은 조각(촉수 끝 등)도
                if len(comp) < 24:
                    cell[comp[:, 0], comp[:, 1]] = 0
    Image.fromarray(out).save(OUT)
    if CONFIG[item]['fx']:
        write_fx(item, out)
    print('->', OUT)


def write_fx(item, out=None):
    """불씨 기준점 (parts/<id>_fx.json): 베개 레이어(parts_ai/<id>_dot.png)에서 계산"""
    if out is None:
        out = np.asarray(Image.open(ROOT / 'resource' / 'player' / 'parts_ai' / f'{item}_dot.png').convert('RGBA'))
    FX_JSON = ROOT / 'resource' / 'player' / 'parts' / f'{item}_fx.json'
    # 불씨 기준점: 상태 -> 프레임 -> [칸 안 x, y] (오른쪽을 볼 때 기준, 게임이 뒤집는다)
    lay = json.loads(of.LAYOUT.read_text(encoding='utf-8'))['states']
    fx = {}
    for st, v in lay.items():
        rows = []
        for (x, y, w, h) in v['cells']:
            a = out[y:y + h, x:x + w, 3] > 0
            ys, xs = np.nonzero(a)
            rows.append([int((xs.min() + xs.max()) / 2) - FX_BACK, int(ys.mean()) + FX_DOWN] if len(ys) else None)
        fx[st] = rows
    FX_JSON.write_text(json.dumps(fx), encoding='utf-8')
    print('->', FX_JSON)


if __name__ == '__main__':
    if sys.argv[1:2] == ['fx']:                 # python tools/nightmare_pxl.py fx pillow_nightmare (레이어는 그대로, 불씨 기준점만)
        write_fx(sys.argv[2])
    else:
        for it in (sys.argv[1:] or list(CONFIG)):
            main(it)
