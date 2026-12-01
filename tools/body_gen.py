"""맨몸 도트 시트를 그대로 Codex 에 넣어 장비를 입힌 새 그림을 만든다 (2026-11-27, 사용자: "맨몸 기준으로 도트 크기 그대로 새로 생성").
    python tools/body_gen.py ref <state>                 # 맨몸 줄 -> 참고 그림 (1도트 = BLOCKpx, 초록 배경)
    python tools/body_gen.py back <item> <state>         # Codex 결과 -> 도트 시트 칸으로 되돌림 (격자 그대로 나눔)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LAY = json.loads((ROOT / 'resource/player/player.json').read_text(encoding='utf-8'))
BODY = ROOT / 'resource/player/parts_sg/body.png'
WORK = ROOT / 'resource/sprites/player/bodygen'
DOT = 2                      # 시트 1도트 = 2px
PH = (1, 0)                  # 시트 도트 격자 위상 (세로, 가로)
CELL = 170 // DOT            # 칸 = 85도트
BLOCK = 8                    # 참고 그림 1도트 = 8px
GREEN = (0, 255, 0)


def body_dots(state):
    a = np.asarray(Image.open(BODY).convert('RGBA'))
    cells = []
    for (x, y, w, h) in LAY['states'][state]['cells']:
        c = a[y + PH[0]:y + h, x + PH[1]:x + w][::DOT, ::DOT][:CELL, :CELL]
        cells.append(c)
    return np.concatenate(cells, 1)            # 85 x (85*n) 도트


def make_ref(state):
    d = body_dots(state)
    rgb = np.where(d[..., 3:] > 0, d[..., :3], np.array(GREEN, np.uint8))
    WORK.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(rgb.astype(np.uint8)).resize((d.shape[1] * BLOCK, d.shape[0] * BLOCK), Image.NEAREST)
    im.save(WORK / f'body_{state}.png')
    print(WORK / f'body_{state}.png', im.size)


def is_green(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (g > 180) & (r < 110) & (b < 110)


def back(item, state):
    """Codex 결과를 85 x 85n 도트로: 그림 전체 크기를 도트 수로 나눈 격자, 칸 가운데 색"""
    src = np.asarray(Image.open(WORK / item / f'{state}.png').convert('RGB'))
    n = len(LAY['states'][state]['cells'])
    H, W = CELL, CELL * n
    py, px = src.shape[0] / H, src.shape[1] / W
    out = np.zeros((H, W, 4), np.uint8)
    for j in range(H):
        for i in range(W):
            ya, yb = int(j * py + py * .25), int(j * py + py * .75) + 1
            xa, xb = int(i * px + px * .25), int(i * px + px * .75) + 1
            blk = src[ya:yb, xa:xb].reshape(-1, 3)
            g = is_green(blk[None])[0]
            if g.mean() > 0.5:
                continue
            q = blk[~g] // 8
            cols, cnt = np.unique(q, axis=0, return_counts=True)
            out[j, i, :3] = blk[~g][np.all(q == cols[cnt.argmax()], 1)].mean(0).astype(np.uint8)
            out[j, i, 3] = 255
    # 시트 칸으로
    sheet = np.zeros((LAY['sheet_h'], LAY['sheet_w'], 4), np.uint8)
    for k, (x, y, w, h) in enumerate(LAY['states'][state]['cells']):
        c = out[:, k * CELL:(k + 1) * CELL]
        big = np.repeat(np.repeat(c, DOT, 0), DOT, 1)
        hh, ww = min(big.shape[0], h - PH[0]), min(big.shape[1], w - PH[1])
        sheet[y + PH[0]:y + PH[0] + hh, x + PH[1]:x + PH[1] + ww] = big[:hh, :ww]
    Image.fromarray(out).save(WORK / item / f'{state}_dots.png')
    Image.fromarray(sheet).save(WORK / item / f'{state}_sheet.png')
    print(item, state, 'block', round(py, 2), round(px, 2))


SG = Path.home() / '.claude' / 'skills' / 'sprite-gen' / '.venv' / 'Scripts' / 'sprite-gen.exe'
FB = 16                                   # 칸 하나를 Codex 에 줄 때 1도트 = 16px (85도트 -> 1360px)
sys.path.insert(0, str(Path(__file__).resolve().parent))


def frame_ref(state, k):
    d = body_dots(state)[:, k * CELL:(k + 1) * CELL]
    rgb = np.where(d[..., 3:] > 0, d[..., :3], np.array(GREEN, np.uint8)).astype(np.uint8)
    p = WORK / 'ref' / f'{state}{k}.png'
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        Image.fromarray(rgb).resize((CELL * FB, CELL * FB), Image.NEAREST).save(p)
    return p


ORIG = ROOT / 'resource/player/player.png'      # 원본 주인공 시트 (베개를 든 위치의 기준)


def orig_ref(state, k):
    """원본 프레임(베개를 옆구리에 낀 모습)을 맨몸 참고 그림과 같은 격자·크기로"""
    a = np.asarray(Image.open(ORIG).convert('RGBA'))
    x, y, w, h = LAY['states'][state]['cells'][k]
    d = a[y + PH[0]:y + h, x + PH[1]:x + w][::DOT, ::DOT][:CELL, :CELL]
    rgb = np.where(d[..., 3:] > 0, d[..., :3], np.array(GREEN, np.uint8)).astype(np.uint8)
    p = WORK / 'ref_orig' / f'{state}{k}.png'
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        Image.fromarray(rgb).resize((CELL * FB, CELL * FB), Image.NEAREST).save(p)
    return p


BACK = {('pillow_nightmare', 'idle'), ('pillow_nightmare', 'run')}   # 등에 매는 동작


def prompt(item, back=False):
    from outfit_codex import DESIGN
    part, desc, _ = DESIGN[item]
    desc = desc.replace(' (as worn in the second attached image)', '')
    head = ('Edit the FIRST attached image: a pixel art game character (a sleepy boy with messy brown hair, white undershirt and '
            f'shorts) on a flat pure green background, drawn on a {CELL}x{CELL} pixel grid where every pixel is a '
            f'{FB}x{FB} square block.\n')
    if part == 'hat':
        what = ('Put on his head EXACTLY the hat worn in the SECOND attached image (the design reference): the same shape, '
                'silhouette, proportions, colours and details, sitting on the head the same way and at the same depth, '
                f'following this frame\'s head pose ({desc}). Copy only the hat from the second image, nothing else. '
                'The hair it covers is hidden; his face and the hair below it stay visible.\n')
    elif part == 'pj':
        what = ('Dress him, instead of the undershirt and shorts, in EXACTLY the pajamas worn in the SECOND attached image '
                f'(the design reference): the same shapes, colours, patterns and details ({desc}). They fit his body and limbs in '
                'this exact pose.\n')
    else:
        # 베개는 몸 뒤에: 팔·손을 다시 그리면 잠옷 소매와 따로 놀아 팔이 두 벌로 보인다 (2026-12-02 사용자 지적)
        what = (f'Add EXACTLY the pillow from the SECOND attached image (the design reference): {desc}. '
                + ('He carries it strapped on his BACK like a backpack, behind his body. ' if back else
                   'Place it exactly where the white pillow is in the THIRD attached image (the original animation frame '
                   'of this same pose): tucked under his arm at his side and back, or swung in his hand when he attacks. ')
                + 'The pillow is BEHIND his body, arms and hands: they stay pixel-for-pixel identical and are NOT redrawn '
                'or moved; only the parts of the pillow that stick out around his body are visible. '
                'The pillow is about as tall as his head.\n')
    return (head + what +
            'Draw it ON THE SAME PIXEL GRID at the same pixel size: hard square blocks aligned with the existing pixels, '
            'colored outlines one pixel thick (a darker shade of each colour, never pure black), 2-3 soft shades per colour, '
            'the same lo-fi soft pastel palette, no anti-aliasing, no blur, no text.\n'
            'Keep EVERYTHING ELSE pixel-for-pixel identical: the body, face, pose, position, canvas size and the flat pure '
            'green background.\n')


def gen(item, states):
    import subprocess
    d = WORK / item
    d.mkdir(parents=True, exist_ok=True)
    for st in states:
        pf = d / ('prompt_back.txt' if (item, st) in BACK else 'prompt.txt')
        pf.write_text(prompt(item, (item, st) in BACK), encoding='utf-8')
        for k in range(len(LAY['states'][st]['cells'])):
            out = d / f'{st}{k}.png'
            if out.exists():
                continue
            from outfit_codex import DESIGN
            refs = ['--ref', str(frame_ref(st, k)), '--ref', str(DESIGN[item][2])]
            if item.startswith('pillow_') and (item, st) not in BACK:
                refs += ['--ref', str(orig_ref(st, k))]      # 베개 위치는 원본 프레임 그대로
            r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf), *refs,
                                '--out', str(out), '--report', str(d / f'{st}{k}.report.json')],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
            # Codex 를 쓸 수 없음: 75 로 오거나, 사용량 한도인데 일반 실패(1)로 오는 경우도 있다 -> 멈추고 사용자에게 묻는다
            if r.returncode == 75 or 'usage limit' in (r.stdout + r.stderr):
                print('CODEX UNAVAILABLE', [ln for ln in (r.stdout + r.stderr).splitlines() if 'limit' in ln][-1:],
                      flush=True)
                raise SystemExit(75)
            print('ok' if out.exists() else 'fail', item, st, k, flush=True)


def to_dots(path):
    src = np.asarray(Image.open(path).convert('RGB'))
    py, px = src.shape[0] / CELL, src.shape[1] / CELL
    out = np.zeros((CELL, CELL, 4), np.uint8)
    for j in range(CELL):
        for i in range(CELL):
            blk = src[int(j * py + py * .25):int(j * py + py * .75) + 1,
                      int(i * px + px * .25):int(i * px + px * .75) + 1].reshape(-1, 3)
            g = is_green(blk[None])[0]
            if g.mean() > .5:
                continue
            q = blk[~g] // 8
            cols, cnt = np.unique(q, axis=0, return_counts=True)
            out[j, i, :3] = blk[~g][np.all(q == cols[cnt.argmax()], 1)].mean(0).astype(np.uint8)
            out[j, i, 3] = 255
    return out


STATES = ['idle', 'run', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']

# ---- 게임 레이어로: 생성 그림에서 맨몸과 달라진 부분 = 장비 (+ 가려진 맨몸 도트 = 지울 자리) ----
OUT = ROOT / 'resource/player/parts_gen'
DIFF = 60          # 같은 도트로 보는 색 차이
MIN_DOTS = 6       # 이보다 작은 변화 조각은 Codex 잡티로 보고 버린다
GROW = 2           # 장비 둘레로 이만큼(도트) 더 가져온다 (Codex 가 다시 그린 머리카락 끝 등)


def _grow(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def _drop_small(m):
    from scipy_free import components
    m = m.copy()
    for comp in components(m):
        if len(comp) < MIN_DOTS:
            m[comp[:, 0], comp[:, 1]] = False
    return m



def _fill_holes(m):
    """m 에 둘러싸인 빈 곳을 채운다 (칸 가장자리에서 m 밖으로 이어지지 않는 곳)"""
    h, w = m.shape
    outside = np.zeros_like(m)
    stack = [(y, x) for y in range(h) for x in (0, w - 1) if not m[y, x]] +             [(y, x) for x in range(w) for y in (0, h - 1) if not m[y, x]]
    while stack:
        y, x = stack.pop()
        if outside[y, x] or m[y, x]:
            continue
        outside[y, x] = True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < h and 0 <= xx < w and not outside[yy, xx] and not m[yy, xx]:
                stack.append((yy, xx))
    return m | ~outside

def frame_layer(item, st, k, body=None):
    """한 프레임: (생성 도트, 맨몸 도트, 장비 레이어 도트, 지울 맨몸 자리) 85x85"""
    if body is None:
        body = body_dots(st)
    g = to_dots(WORK / item / f'{st}{k}.png')
    b = body[:, k * CELL:(k + 1) * CELL]
    go, bo = g[..., 3] > 0, b[..., 3] > 0
    if item.startswith('pillow_'):
        # 베개는 몸 뒤에 그린다 (게임에서도 맨몸·잠옷 아래 레이어): 몸 바깥으로 보이는 베개만, 맨몸은 지우지 않는다
        out = _drop_small(go & ~bo)
        lay_d = np.where(out[..., None], g, 0).astype(np.uint8)
        return g, b, lay_d, np.zeros_like(out)
    diff = np.abs(g[..., :3].astype(int) - b[..., :3].astype(int)).sum(-1) > DIFF
    changed = _drop_small(go & (~bo | diff))
    near = _grow(changed, 6)                       # 장비 근처에서 사라진 맨몸 도트는 작아도 지운다 (머리카락 끝)
    hidden = (bo & ~go & near) | _drop_small(bo & ~go)
    # 모자는 다시 그린 머리카락 끝까지 둘레를 조금 넓혀 가져오고, 베개·잠옷은 바뀐 도트만 (맨몸 속옷이 딸려 오지 않게)
    region = _grow(changed | hidden, GROW) if item.startswith('hat_') else (changed | hidden)
    if not item.startswith('hat_'):
        region = _fill_holes(region) & go             # 장비가 둘러싼 빈 곳(베개와 속옷 색이 같아 안 바뀐 도트)도 장비로
    lay_d = np.where((region & go)[..., None], g, 0).astype(np.uint8)
    return g, b, lay_d, region & hidden


def layer(item):
    a = np.asarray(Image.open(BODY).convert('RGBA'))
    lay_sheet = np.zeros_like(a)
    cut_sheet = np.zeros_like(a)
    for st, v in LAY['states'].items():
        body = body_dots(st)
        for k, (x, y, w, h) in enumerate(v['cells']):
            if not (WORK / item / f'{st}{k}.png').exists():
                continue
            _, _, lay_d, cut = frame_layer(item, st, k, body)
            cut_d = np.where(cut[..., None], np.array([255, 0, 255, 255], np.uint8), 0).astype(np.uint8)
            for src, dst in ((lay_d, lay_sheet), (cut_d, cut_sheet)):
                big = np.repeat(np.repeat(src, DOT, 0), DOT, 1)
                hh, ww = min(big.shape[0], h - PH[0]), min(big.shape[1], w - PH[1])
                dst[y + PH[0]:y + PH[0] + hh, x + PH[1]:x + PH[1] + ww] = big[:hh, :ww]
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(lay_sheet).save(OUT / f'{item}.png')
    Image.fromarray(cut_sheet).save(OUT / f'{item}_cut.png')
    print(item, '->', OUT / f'{item}.png')


def grid_fit(path):
    """Codex 그림이 격자를 얼마나 지켰나: 칸 안쪽 색이 한 가지인 비율 (1 = 완벽한 정사각 블록)"""
    src = np.asarray(Image.open(path).convert('RGB')).astype(int)
    py, px = src.shape[0] / CELL, src.shape[1] / CELL
    good = n = 0
    for j in range(CELL):
        for i in range(CELL):
            blk = src[int(j * py + py * .2):int(j * py + py * .8) + 1, int(i * px + px * .2):int(i * px + px * .8) + 1]
            blk = blk.reshape(-1, 3)
            if is_green(blk[None])[0].all():
                continue
            n += 1
            med = np.median(blk, 0)
            good += (np.abs(blk - med).sum(1) < 40).mean() > 0.9
    return good / max(n, 1), py, px


if __name__ == '__main__':
    if sys.argv[1] == 'layer':
        layer(sys.argv[2])
    elif sys.argv[1] == 'gen':
        gen(sys.argv[2], sys.argv[3:] or STATES)
    elif sys.argv[1] == 'ref':
        make_ref(sys.argv[2])
    else:
        back(sys.argv[2], sys.argv[3])
