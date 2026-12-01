"""장비 외형을 PixelLab transfer_outfit 으로 다시 그린다 (2026-12-02, 사용자: 장비 스프라이트를 PixelLab 으로).

    python tools/outfit_pixellab.py prep <장비>    # 기준 그림 + 프레임 묶음 -> resource/concept/outfit_px/<장비>/ (batches.json)
    (묶음마다 PixelLab transfer_outfit(frame_urls=묶음 프레임, reference_image_url=ref.png, 지시=묶음 지시)
     결과를 <장비>/out_<묶음>_<번호>.png 로 저장)
    python tools/outfit_pixellab.py job <장비> <묶음> <작업 id>   # 진행 화면에 '생성 중' 표시
    python tools/outfit_pixellab.py build <장비>   # 결과 -> resource/player/parts_gen/<장비>.png (+ _cut, 베개는 _front)

방식 (시험 결과, 2026-12-02):
- 맨몸 프레임(85x85 도트 칸에서 80x80 으로 잘라 1 도트 = 1 px)을 장비를 입은 기준 그림 한 장과 함께 보낸다. 80 이하라 한 번에 7 프레임.
- PixelLab 은 장비와 상관없는 머리 도트도 3~15% 바꾼다 -> 맨몸과 달라진 도트 중 '기준 장비 팔레트에 가까운 색'만 장비 레이어로.
  맨몸은 늘 같은 그림이라 장비끼리 어떻게 조합해도 깨지지 않는다.
- 베개: 몸과 겹치는 부분은 _front (잠옷 위에), 나머지는 몸 뒤. 동작마다 지시가 달라 묶음을 동작별로 나눈다
  (들고 있기 / 공격 / 쓰러짐: 머리를 베개에 베고 잔다).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LAY = json.loads((ROOT / 'resource/player/player.json').read_text(encoding='utf-8'))
BODY = ROOT / 'resource/player/parts_sg/body.png'
GEN = ROOT / 'resource/player/parts_gen'
WORK = ROOT / 'resource/concept/outfit_px'
PH = (1, 0)                 # 시트 도트 격자 위상 (세로, 가로), 1 도트 = 2px
CROP = (5, 2)               # 85x85 도트 칸 -> 80x80 (위 5줄, 왼쪽 2칸을 잘라냄: 그 자리엔 도트가 없다)
N = 80
BATCH = 7
PAL_DIST, DIFF = 60, 24

HOLD = ('Only add the {desc} from the reference. In every frame the pillow is tucked under the back arm, pressed against '
        "the character's back and hip exactly like the reference: it always touches the body, never floats away from it "
        'and never trails behind the legs. It moves together with the torso.')
ATTACK = ('Only add the {desc} from the reference. In these attack frames the pillow is swung forward in the attacking hand '
          'like a weapon, gripped by the visible hand. The whole pillow stays inside the picture, never cut off at the edge.')
DEAD = ('Only add the {desc} from the reference. The character is falling asleep: in the first frames he drops the pillow '
        'in front of him, and in the lying frames his head rests on the pillow, which lies flat on the ground under and in '
        'front of his face like sleeping on it. The pillow stays close to the body and fully inside the picture, never cut off '
        'at the edge, and appears only once.')
WEAR = 'Only add the {desc} from the reference, following the pose in every frame (including lying down).'
KEEP = (' Do not add any other clothes or items. Keep the head, hair, face, skin, arms, hands, underwear and feet exactly as '
        'in each frame, same pixel positions and colors.')
# 잠옷·모자: 팔·속옷은 옷이 덮으니 지키라고 하지 않는다 (줄무늬 잠옷 시험 문구)
KEEP_WEAR = ' Keep the head, hair, face, skin, hands and feet exactly as in each frame, same pixel positions and colors.'
DESC = {
    'pj_stripe': 'light blue striped pajamas (long sleeve top and long pants)',
    'pj_wool': 'fluffy cream wool pajamas (long sleeve top and long pants)',
    'pj_peach': 'coral peach pajamas with a buttoned top and long pants',
    'pj_starry': 'deep purple starry-night pajamas with tiny stars, buttoned top and long pants',
    'hat_berry': 'red strawberry hat with a green leaf stem on top',
    'hat_nightcap': 'yellow knitted nightcap with a long drooping tip and a white pompom',
    'hat_mint': 'mint green knitted beanie with a small sprout on top',
    'hat_moon': 'navy blue nightcap with a yellow crescent moon and a drooping tip with a pompom',
    'hat_wool': 'fluffy cream sheep-wool hood with two little ears, framing the face',
    'pillow_feather': 'small white feather pillow', 'pillow_buckwheat': 'tan buckwheat-husk pillow',
    'pillow_cloud': 'pale blue puffy cloud-shaped pillow', 'pillow_monster': 'big dark purple monster pillow with red monster-face marks',
    'pillow_nightmare': 'nightmare pillow',
}


def frames():
    return [(st, k) for st in LAY['states'] for k in range(len(LAY['states'][st]['cells']))]


def sheet_cell(a, st, k):
    """시트(2px) -> 85x85 도트 칸 -> 80x80"""
    x, y, w, h = LAY['states'][st]['cells'][k]
    c = a[y + PH[0]:y + h, x + PH[1]:x + w][::2, ::2][:85, :85]
    return c[CROP[0]:CROP[0] + N, CROP[1]:CROP[1] + N].copy()


def put_cell(sheet, dots, st, k):
    """80x80 도트를 시트의 칸 자리에 2px 블록으로 되돌린다"""
    x, y, w, h = LAY['states'][st]['cells'][k]
    big = np.repeat(np.repeat(dots, 2, 0), 2, 1)
    y0, x0 = y + PH[0] + CROP[0] * 2, x + PH[1] + CROP[1] * 2
    hh, ww = min(big.shape[0], sheet.shape[0] - y0), min(big.shape[1], sheet.shape[1] - x0)
    region = sheet[y0:y0 + hh, x0:x0 + ww]
    m = big[:hh, :ww, 3] > 0
    region[m] = big[:hh, :ww][m]


def load(p):
    return np.asarray(Image.open(p).convert('RGBA'))


def batches(item):
    """(이름, 지시, [(동작, 번호)])"""
    desc = DESC.get(item, item.replace('_', ' '))
    fs = frames()
    if item.startswith('pillow_'):
        groups = [('hold', HOLD, [f for f in fs if f[0] not in ('attack', 'dead')]),
                  ('attack', ATTACK, [f for f in fs if f[0] == 'attack']),
                  ('dead', DEAD, [f for f in fs if f[0] == 'dead'])]
    else:
        groups = [('wear', WEAR, fs)]
    out = []
    for name, text, fr in groups:
        for b in range(0, len(fr), BATCH):
            keep = KEEP if item.startswith('pillow_') else KEEP_WEAR
            out.append({'name': f'{name}{b // BATCH}', 'text': text.format(desc=desc) + keep, 'frames': fr[b:b + BATCH]})
    return out


def prep(item):
    d = WORK / item
    d.mkdir(parents=True, exist_ok=True)
    body = load(BODY)
    # 기준 그림: 지금 장비 그림(parts_gen)을 맨몸 대기 0 에 게임처럼 입힌 것
    b = sheet_cell(body, 'idle', 0)
    c = sheet_cell(load(GEN / f'{item}_cut.png'), 'idle', 0) if (GEN / f'{item}_cut.png').exists() else None
    if (d / 'orig_cut.png').exists():
        c = sheet_cell(load(d / 'orig_cut.png'), 'idle', 0)
    if c is not None:
        b[c[..., 3] > 0] = 0
    import shutil
    for suf in ('', '_cut', '_front'):                   # 지금(Codex) 장비 그림은 처음 한 번만 보관해 둔다
        src, dst = GEN / f'{item}{suf}.png', d / f'orig{suf}.png'
        if src.exists() and not dst.exists():
            shutil.copy(src, dst)
    it = Image.fromarray(sheet_cell(load(d / 'orig.png'), 'idle', 0))   # 베개 중 parts_gen 에 없는 것은 parts 에서 orig 로 복사해 둔다
    it.save(d / 'ref_item.png')                          # 장비 팔레트 (build 가 장비 색을 가려낼 때)
    if item.startswith('pillow_'):
        ref = it.copy()
        ref.alpha_composite(Image.fromarray(b))
    else:
        ref = Image.fromarray(b)
        ref.alpha_composite(it)
    ref.save(d / 'ref.png')
    bs = batches(item)
    for bt in bs:
        for i, (st, k) in enumerate(bt['frames']):
            Image.fromarray(sheet_cell(body, st, k)).save(d / f"in_{bt['name']}_{i}.png")
    (d / 'batches.json').write_text(json.dumps(bs, indent=1, ensure_ascii=False), encoding='utf-8')
    print(item, '묶음', [(bt['name'], len(bt['frames'])) for bt in bs])


def components(m):
    """8방향으로 이어진 덩어리 번호 (작은 칸이라 단순 채우기)"""
    lab = np.zeros(m.shape, np.int32)
    n = 0
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]:
            continue
        n += 1
        stack = [(y, x)]
        lab[y, x] = n
        while stack:
            cy, cx = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < m.shape[0] and 0 <= nx < m.shape[1] and m[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n
                        stack.append((ny, nx))
    return lab, n


def clean_pillow(m, o):
    """베개 레이어 정리: 베개 테두리 색이 몸 윤곽선 색과 비슷해, PixelLab 이 살짝 옮겨 그린 팔다리 윤곽선이 섞인다
    (2026-12-02 괴물 베개 공격 1). 밝은(테두리가 아닌) 베개 도트 옆이 아닌 어두운 도트를 버리고,
    작은 덩어리(25 도트 미만, 떨어진 조각)도 버린다"""
    lum = o[..., :3].sum(-1)
    body = m & (lum >= 200)
    near = body.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(body, dy, 0), dx, 1)
    m = m & (near | (lum >= 200))
    lab, n = components(m)
    for k in range(1, n + 1):
        part = lab == k
        # 작은 조각, 또는 프레임 왼쪽 끝에 붙은 조각: PixelLab 은 프레임을 나란히 그려 앞 프레임에서 넘친 베개가 들어온다
        if part.sum() < 25 or part[:, :2].any():
            m[part] = False
    return m


STEADY = ('idle', 'waking')     # 베개를 프레임마다 새로 그리면 제자리에서 들썩인다: 첫 프레임 베개를 몸이 오르내린 만큼만 옮겨 쓴다


def clear_cell(sheet, st, k):
    x, y, w, h = LAY['states'][st]['cells'][k]
    y0, x0 = y + PH[0] + CROP[0] * 2, x + PH[1] + CROP[1] * 2
    sheet[y0:y0 + N * 2, x0:x0 + N * 2] = 0


def body_top(b):
    return int(np.nonzero((b[..., 3] > 0).any(1))[0][0])


def steady_pillow(layer, front, body, st):
    """st 동작의 베개를 첫 프레임 베개 하나로 통일 (2026-12-02, 사용자: '베개가 idle 일 때 위아래로 들썩거린다').
    깃털 베개가 대기 4 프레임에서 3 도트씩 들쭉날쭉했다. 몸이 오르내린 만큼(머리 꼭대기 높이 차)만 옮기고,
    몸과 겹치는 부분(앞)과 나머지(뒤)는 프레임마다 다시 나눈다"""
    n = len(LAY['states'][st]['cells'])
    b0 = sheet_cell(body, st, 0)
    full = sheet_cell(layer, st, 0)
    f0 = sheet_cell(front, st, 0)
    full[f0[..., 3] > 0] = f0[f0[..., 3] > 0]
    for k in range(1, n):
        bk = sheet_cell(body, st, k)
        dy = body_top(bk) - body_top(b0)
        moved = np.zeros_like(full)
        if dy >= 0:
            moved[dy:] = full[:N - dy]
        else:
            moved[:N + dy] = full[-dy:]
        on_body = (moved[..., 3] > 0) & (bk[..., 3] > 0)
        back_d, front_d = moved.copy(), moved.copy()
        back_d[on_body] = 0
        front_d[~on_body] = 0
        clear_cell(layer, st, k)
        clear_cell(front, st, k)
        put_cell(layer, back_d, st, k)
        put_cell(front, front_d, st, k)


def build(item):
    d = WORK / item
    bs = json.loads((d / 'batches.json').read_text(encoding='utf-8'))
    body = load(BODY)
    ref = load(d / 'ref_item.png')
    pal = np.unique(ref[ref[..., 3] > 0][:, :3], axis=0).astype(int)
    H, W = body.shape[:2]
    layer = np.zeros((H, W, 4), np.uint8)
    front = np.zeros((H, W, 4), np.uint8)
    cutl = np.zeros((H, W, 4), np.uint8)
    pillow = item.startswith('pillow_')
    report = []
    for bt in bs:
        for i, (st, k) in enumerate(bt['frames']):
            p = d / f"out_{bt['name']}_{i}.png"
            if not p.exists():
                report.append((st, k, '없음'))
                continue
            o = load(p).astype(int)
            b = sheet_cell(body, st, k).astype(int)
            oa, ba = o[..., 3] > 0, b[..., 3] > 0
            cand = oa & ((np.abs(o[..., :3] - b[..., :3]).sum(-1) > DIFF) | ~ba)
            dist = np.full(oa.shape, 999)
            idx = np.nonzero(cand)
            if len(idx[0]):
                dist[idx] = np.abs(o[idx][:, :3][:, None, :] - pal[None]).sum(-1).min(1)
            m = cand & (dist <= PAL_DIST)
            if pillow:
                m = clean_pillow(m, o)
            o8 = o.astype(np.uint8)
            if pillow:                                       # 몸 밖은 몸 뒤, 몸과 겹치는 부분은 앞(잠옷 위)
                back_d = np.zeros_like(o8)
                back_d[m & ~ba] = o8[m & ~ba]
                front_d = np.zeros_like(o8)
                front_d[m & ba] = o8[m & ba]
                put_cell(layer, back_d, st, k)
                put_cell(front, front_d, st, k)
            else:
                lay_d = np.zeros_like(o8)
                lay_d[m] = o8[m]
                put_cell(layer, lay_d, st, k)
                # 가릴 맨몸: 장비가 덮은 자리 + 장비 둘레(2 도트)에서 결과에 없는 맨몸 도트 (모자 밑 머리카락 등)
                near = m.copy()
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        near |= np.roll(np.roll(m, dy, 0), dx, 1)
                cm = (m & ba) | (ba & ~oa & near)
                cut_d = np.zeros_like(o8)
                cut_d[cm] = 255
                put_cell(cutl, cut_d, st, k)
            report.append((st, k, int(m.sum())))
    if pillow:
        for st in STEADY:
            steady_pillow(layer, front, body, st)
    GEN.mkdir(parents=True, exist_ok=True)
    Image.fromarray(layer).save(GEN / f'{item}.png')
    if pillow:
        Image.fromarray(front).save(GEN / f'{item}_front.png')
        cp = GEN / f'{item}_cut.png'
        if cp.exists():
            cp.unlink()                                      # 베개는 맨몸을 지우지 않는다
    else:
        Image.fromarray(cutl).save(GEN / f'{item}_cut.png')
    print(item, '프레임별 장비 도트', report)


def job(item, batch, job_id):
    """보낸 묶음을 진행 화면에 '생성 중' 으로 표시 (<장비>/jobs.json)"""
    import time
    p = WORK / item / 'jobs.json'
    jobs = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    jobs[batch] = {'job': job_id, 'started': time.time()}
    p.write_text(json.dumps(jobs, indent=1), encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1] == 'job':
        job(*sys.argv[2:5])
    else:
        {'prep': prep, 'build': build}[sys.argv[1]](sys.argv[2])
