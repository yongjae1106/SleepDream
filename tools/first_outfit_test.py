"""처음 뽑은 스프라이트(resource/player/player.png) 위에 장비를 다시 그리는 시험 — 딸기 모자, 달리기 6 프레임 (2026-12-02).

    python tools/first_outfit_test.py ref     # 달리기 6 프레임 -> 3x2 한 장, 1도트=8px 초록 체크무늬 격자 참고 그림
    python tools/first_outfit_test.py gen     # Codex 로 모자만 바꿔 그리기 (6 프레임 한 장에 -> 모자가 프레임마다 같게)
    python tools/first_outfit_test.py read    # 칸대로 읽기 -> 모자 둘레만 새 도트, 나머지는 처음 그림 그대로 -> GIF

게임에는 적용하지 않는다 (결과는 resource/concept/first_outfit_test/).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / 'resource/concept/first_outfit_test'
SG = Path.home() / '.claude/skills/sprite-gen/.venv/Scripts/sprite-gen.exe'
SHEET = ROOT / 'resource/player/player.png'
LAYOUT = json.loads((ROOT / 'resource/player/player.json').read_text(encoding='utf-8'))
DESIGN = ROOT / 'resource/concept/outfit_codex/hat_berry.png'
STATE = 'run'
PX = 2                      # 처음 그림: 1 도트 = 2px
X0, Y0, FW, FH = 36, 24, 48, 66   # 프레임에서 잘라 쓸 곳 (px 시작, 도트 크기) — 달리기 6 프레임이 다 들어감
COLS, ROWS, GAP, M = 3, 2, 2, 2   # 격자 배치 (도트)
GW = M * 2 + COLS * FW + (COLS - 1) * GAP
GH = M * 2 + ROWS * FH + (ROWS - 1) * GAP
N = max(GW, GH)             # 정사각형 격자
FB = 8                      # 1 도트 = 8px
G1, G2 = (0, 255, 0), (40, 200, 40)


def frames():
    sheet = np.asarray(Image.open(SHEET).convert('RGBA'))
    out = []
    for x, y, w, h in LAYOUT['states'][STATE]['cells']:
        c = sheet[y + Y0:y + Y0 + FH * PX:PX, x + X0:x + X0 + FW * PX:PX]      # 2px -> 1 도트
        out.append(c.copy())
    return out


def slot(i):
    return M + (i % COLS) * (FW + GAP), M + (i // COLS) * (FH + GAP)


def checker():
    y, x = np.mgrid[0:N, 0:N]
    return np.where(((x + y) % 2 == 0)[..., None], np.array(G1, np.uint8), np.array(G2, np.uint8))


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    g = np.zeros((N, N, 4), np.uint8)
    for i, f in enumerate(frames()):
        sx, sy = slot(i)
        g[sy:sy + FH, sx:sx + FW] = f
    Image.fromarray(g).save(WORK / 'orig_grid.png')
    rgb = np.where(g[..., 3:] > 0, g[..., :3], checker())
    Image.fromarray(rgb.astype(np.uint8)).resize((N * FB, N * FB), Image.NEAREST).save(WORK / 'ref.png')
    print(WORK / 'ref.png', N, 'x', N)


PROMPT = f"""Image 1 is a pixel art sprite sheet: six frames of a running animation of a sleepy chibi boy (messy brown hair,
light blue striped pajamas, white pillow under his arm, a yellow nightcap with a white pompom). It is drawn on a {N}x{N}
pixel grid where every pixel is one {FB}x{FB} square block; the empty background is a green checkerboard, one green square
per pixel.

Task: replace ONLY the yellow nightcap (and its pompom) with the strawberry hat from image 2: a soft rounded red strawberry
cap with small cream seed dots, a dark red outline, and a small green leaf calyx on top, flopping slightly toward the back
like in image 2. Draw the SAME strawberry hat with the same size, shape and details in all six frames, sitting on the head
exactly where the nightcap sat; the hair under the brim stays visible like in image 2.

Everything else must stay pixel-for-pixel identical: face, hair, body, pajamas, pillow, hands, feet, pose and position of
every frame. Redraw on EXACTLY THE SAME PIXEL GRID: every pixel one solid {FB}x{FB} block aligned with the checkerboard,
no anti-aliasing, no blur, no new details, no text. Keep the green checkerboard in every empty pixel.
"""


def gen():
    pf = WORK / 'prompt.txt'
    pf.write_text(PROMPT, encoding='utf-8')
    out = WORK / 'gen.png'
    r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf),
                        '--ref', str(WORK / 'ref.png'), '--ref', str(DESIGN),
                        '--out', str(out), '--report', str(WORK / 'gen.report.json')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
    print('ok' if out.exists() else 'fail', r.returncode, (r.stderr or '')[-400:])


def is_green(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (g > 170) & (r < 110) & (b < 110) & (g - r > 90)


def read_dots(path):
    src = np.asarray(Image.open(path).convert('RGB'))
    py, px = src.shape[0] / N, src.shape[1] / N
    out = np.zeros((N, N, 4), np.uint8)
    for j in range(N):
        for i in range(N):
            blk = src[int(j * py + py * .25):int(j * py + py * .75) + 1, int(i * px + px * .25):int(i * px + px * .75) + 1].reshape(-1, 3)
            g = is_green(blk[None])[0]
            if g.mean() > .6:
                continue
            p = blk[~g].astype(int)
            q = p // 8
            cols, cnt = np.unique(q, axis=0, return_counts=True)
            out[j, i, :3] = p[np.all(q == cols[cnt.argmax()], 1)].mean(0).astype(np.uint8)
            out[j, i, 3] = 255
    return out, src.shape


def grow(m, r):
    o = m.copy()
    for _ in range(r):
        n = o.copy()
        n[1:] |= o[:-1]; n[:-1] |= o[1:]; n[:, 1:] |= o[:, :-1]; n[:, :-1] |= o[:, 1:]
        o = n
    return o


def islands_of(n, max_n=6):
    """몸에 안 붙은 작은 조각 (8방향, max_n 도트 이하)"""
    vis = n[..., 3] > 0
    seen = np.zeros_like(vis)
    out = np.zeros_like(vis)
    h, w = vis.shape
    for y0, x0 in zip(*np.nonzero(vis)):
        if seen[y0, x0]:
            continue
        comp, stack = [], [(y0, x0)]
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and vis[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) <= max_n:
            out[tuple(np.array(comp).T)] = True
    return out


def hat_mask(f):
    """처음 그림의 수면 모자(노랑) + 방울(흰색, 머리 높이)"""
    r, g, b = (f[..., i].astype(int) for i in range(3))
    on = f[..., 3] > 0
    yellow = on & (r > 150) & (g > 110) & (b < 120) & (r - b > 70)
    ys = np.nonzero(on.any(1))[0]
    head = np.zeros_like(on)
    head[:ys.min() + 26] = True
    white = on & (r > 200) & (g > 200) & (b > 180) & head
    m = yellow | white
    return grow(m, 1) & on | m


def quantize(cols, k=12):
    """새로 생긴 모자 색을 k 색으로 (중앙값 자르기)"""
    boxes = [cols]
    while len(boxes) < k:
        i = max(range(len(boxes)), key=lambda j: np.ptp(boxes[j], 0).max() * len(boxes[j]) if len(boxes[j]) > 1 else -1)
        b = boxes.pop(i)
        if len(b) < 2:
            boxes.append(b)
            break
        ax = np.ptp(b, 0).argmax()
        b = b[b[:, ax].argsort()]
        boxes += [b[:len(b) // 2], b[len(b) // 2:]]
    return np.array([np.median(b, 0) for b in boxes if len(b)]).astype(np.uint8)


def read():
    dots, shape = read_dots(WORK / 'gen.png')
    Image.fromarray(dots).save(WORK / 'dots_raw.png')
    origs = frames()
    news, zones = [], []
    for i, f in enumerate(origs):
        sx, sy = slot(i)
        d = dots[sy:sy + FH, sx:sx + FW].copy()
        hat = hat_mask(f)
        on = f[..., 3] > 0
        ys = np.nonzero(on.any(1))[0]
        band = np.zeros_like(on)
        band[:ys.min() + 30] = True                        # 머리 높이 띠 (모자는 여기 안에만)
        zone = grow(hat, 6) & band                         # 새 도트를 받는 곳: 원래 모자 둘레
        n = f.copy()
        n[zone] = d[zone]
        n[hat & ~(d[..., 3] > 0)] = 0                      # 원래 모자 자리인데 새 그림에서 비면 지운다
        news.append(n)
        zones.append(zone)
    # 바뀐 도트의 색: 처음 그림 팔레트에 가까우면 그 색, 아니면 새 모자 색 12 색으로
    pal = np.unique(np.concatenate([f[f[..., 3] > 0][:, :3] for f in origs]), axis=0).astype(int)
    changed = np.concatenate([n[z & (n[..., 3] > 0)][:, :3] for n, z in zip(news, zones)]).astype(int)
    near = np.abs(changed[:, None] - pal[None]).sum(-1).min(1) < 30
    newpal = quantize(changed[~near]) if (~near).any() else np.zeros((0, 3), np.uint8)
    allpal = np.concatenate([pal, newpal.astype(int)])
    for n, z in zip(news, zones):
        m = z & (n[..., 3] > 0)
        px_ = n[m][:, :3].astype(int)
        dist = np.abs(px_[:, None] - pal[None]).sum(-1)
        idx = np.where(dist.min(1) < 30, dist.argmin(1), len(pal) + np.abs(px_[:, None] - newpal[None].astype(int)).sum(-1).argmin(1))
        n[m, :3] = allpal[idx].astype(np.uint8)
    print(f'생성 크기 {shape[1]}x{shape[0]}, 새 모자 색 {len(newpal)}')
    # 결과: 프레임 png + 나란히 비교 + GIF (2px 도트 x 3배)
    S = 6
    for i, n in enumerate(news):
        Image.fromarray(n).save(WORK / f'{STATE}{i}.png')
    bg = (150, 160, 200, 255)
    gif = []
    for f, n in zip(origs, news):
        fr = Image.new('RGBA', (FW * 2 + 6, FH), bg)
        fr.alpha_composite(Image.fromarray(f), (0, 0))
        fr.alpha_composite(Image.fromarray(n), (FW + 6, 0))
        gif.append(fr.resize((fr.width * S, fr.height * S), Image.NEAREST).convert('RGB'))
    gif[0].save(WORK / 'run_berry.gif', save_all=True, append_images=gif[1:], duration=100, loop=0)
    strip = Image.new('RGBA', (FW * 6, FH * 2 + 4), bg)
    for i, (f, n) in enumerate(zip(origs, news)):
        strip.alpha_composite(Image.fromarray(f), (i * FW, 0))
        strip.alpha_composite(Image.fromarray(n), (i * FW, FH + 4))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(WORK / 'compare.png')
    print(WORK / 'run_berry.gif')


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
