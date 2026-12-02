"""처음 뽑은 스프라이트의 모든 동작을 세트 차림으로 — 동작마다 프레임 전체를 한 장 격자에 넣어 Codex 로 (2026-12-02).

    python tools/first_set_all.py ref  [동작...]   # 동작별 격자 참고 그림 (없으면 전부)
    python tools/first_set_all.py gen  [동작...]   # Codex 생성 (이미 있으면 건너뜀)
    python tools/first_set_all.py read [동작...]   # 칸대로 읽기 -> 프레임 전체 Codex 그림, 색은 달리기에서 나온 세트 색에 맞춤 -> GIF

달리기는 first_set_test.py 결과(run0~5.png)를 그대로 쓰고, 그 색을 세트 팔레트로 삼는다.
결과: resource/concept/first_set_test/<세트>/<동작>/ (ref.png, gen.png, <동작><k>.png, compare.png, <동작>.gif)
게임에는 적용하지 않는다.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_outfit_test as fo  # noqa: E402
import first_set_test as fs     # noqa: E402

LAYOUT = fo.LAYOUT
SHEET = fo.SHEET
WORK = fs.WORK
STATES = ['idle', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']
MOTION = {
    'idle': 'standing idle (sleepy breathing)',
    'attack': 'pillow attack (he swings the pillow)',
    'dash': 'forward dash',
    'jump': 'jump (crouch, rise, fall, land)',
    'waking': 'waking up (yawning and rubbing his eyes)',
    'hit': 'getting hit (recoil)',
    'dead': 'collapsing and falling asleep on the floor',
}
COLS = {'idle': 2, 'attack': 2, 'dash': 2, 'jump': 2, 'waking': 2, 'hit': 2, 'dead': 2}
HEAD = 24          # 위쪽 여유 (px): 세트 모자가 수면 모자보다 높을 수 있다
SIDE = 6
M, GAP = 2, 2
TARGET = 1264      # 참고 그림 한 변 (px)


def geom(st):
    sheet = np.asarray(Image.open(SHEET).convert('RGBA'))
    boxes = []
    for x, y, w, h in LAYOUT['states'][st]['cells']:
        ys, xs = np.nonzero(sheet[y:y + h, x:x + w, 3] > 0)
        boxes.append((ys.min(), ys.max(), xs.min(), xs.max()))
    b = np.array(boxes)
    y0 = max(0, (b[:, 0].min() - HEAD) // 2 * 2)
    x0 = max(0, (b[:, 2].min() - SIDE) // 2 * 2)
    y1 = min(170, b[:, 1].max() + 2)
    x1 = min(170, b[:, 3].max() + SIDE)
    fw, fh = (x1 - x0 + 1) // 2, (y1 - y0 + 1) // 2
    n = len(LAYOUT['states'][st]['cells'])
    cols = COLS[st]
    rows = (n + cols - 1) // cols
    gw = M * 2 + cols * fw + (cols - 1) * GAP
    gh = M * 2 + rows * fh + (rows - 1) * GAP
    N = max(gw, gh)
    return dict(x0=x0, y0=y0, fw=fw, fh=fh, n=n, cols=cols, N=N, fb=max(6, TARGET // N))


def frames(st, g):
    sheet = np.asarray(Image.open(SHEET).convert('RGBA'))
    return [sheet[y + g['y0']:y + g['y0'] + g['fh'] * 2:2, x + g['x0']:x + g['x0'] + g['fw'] * 2:2].copy()
            for x, y, w, h in LAYOUT['states'][st]['cells']]


def slot(i, g):
    return M + (i % g['cols']) * (g['fw'] + GAP), M + (i // g['cols']) * (g['fh'] + GAP)


def checker(N):
    y, x = np.mgrid[0:N, 0:N]
    return np.where(((x + y) % 2 == 0)[..., None], np.array(fo.G1, np.uint8), np.array(fo.G2, np.uint8))


def ref(st):
    g = geom(st)
    d = WORK / st
    d.mkdir(parents=True, exist_ok=True)
    grid = np.zeros((g['N'], g['N'], 4), np.uint8)
    for i, f in enumerate(frames(st, g)):
        sx, sy = slot(i, g)
        grid[sy:sy + g['fh'], sx:sx + g['fw']] = f
    rgb = np.where(grid[..., 3:] > 0, grid[..., :3], checker(g['N']))
    Image.fromarray(rgb.astype(np.uint8)).resize((g['N'] * g['fb'], g['N'] * g['fb']), Image.NEAREST).save(d / 'ref.png')
    print(st, g)


def prompt(st, g):
    n = g['n']
    return f"""Image 1 is a pixel art sprite sheet: {n} frames of a {MOTION[st]} animation of a sleepy chibi boy (messy
brown hair, a yellow nightcap with a white pompom, light blue striped pajamas, a white pillow). It is drawn on a
{g['N']}x{g['N']} pixel grid where every pixel is one {g['fb']}x{g['fb']} square block; the empty background is a green
checkerboard, one green square per pixel.

Task: dress him in the MINT OUTFIT from image 2 in all {n} frames: replace the yellow nightcap and pompom with the mint
green knit beanie with the small sprout on top, and replace the blue striped pajamas with the mint green pajamas (cream
collar, cream cuff piping, cream buttons, plain fabric, no stripes). The beanie and pajamas must look the same in every
frame and follow each frame's pose exactly; the beanie sits on the head where the nightcap sat, hair under the brim
stays visible. If the head is tilted or lying down, the beanie tilts with it.

Everything else stays identical: face, hair, hands, feet, the white pillow, pose and position of every frame. Redraw on
EXACTLY THE SAME PIXEL GRID: every pixel one solid {g['fb']}x{g['fb']} block aligned with the checkerboard, no
anti-aliasing, no blur, no text. Keep the green checkerboard in every empty pixel.
"""


def gen(st):
    g = geom(st)
    out = WORK / st / 'gen.png'
    if not out.exists():
        fs.sg(prompt(st, g), [WORK / st / 'ref.png', fs.CONCEPT], out)


def set_palette():
    """달리기 결과에서 나온 색 = 세트 팔레트 (모든 동작이 같은 색을 쓰게)"""
    cols = np.concatenate([np.asarray(Image.open(WORK / f'run{k}.png').convert('RGBA')).reshape(-1, 4)
                           for k in range(len(LAYOUT['states']['run']['cells']))])
    return np.unique(cols[cols[:, 3] > 0][:, :3], axis=0).astype(int)


def read_dots(path, N):
    fo.N = N
    return fo.read_dots(path)


def read(st):
    g = geom(st)
    d = WORK / st
    dots, shape = read_dots(d / 'gen.png', g['N'])
    Image.fromarray(dots).save(d / 'dots_raw.png')
    pal = set_palette()
    origs = frames(st, g)
    news = []
    for i, f in enumerate(origs):
        sx, sy = slot(i, g)
        n = dots[sy:sy + g['fh'], sx:sx + g['fw']].copy()
        m = n[..., 3] > 0
        px_ = n[m][:, :3].astype(int)
        n[m, :3] = pal[np.abs(px_[:, None] - pal[None]).sum(-1).argmin(1)].astype(np.uint8)
        fs.despeckle(n, np.ones(m.shape, bool))
        n[fo.islands_of(n)] = 0
        news.append(n)
        Image.fromarray(n).save(d / f'{st}{i}.png')
    S, bg = 5, (150, 160, 200, 255)
    fw, fh = g['fw'], g['fh']
    gif = []
    fps = LAYOUT['states'][st]['fps']
    for f, n in zip(origs, news):
        fr = Image.new('RGBA', (fw * 2 + 6, fh), bg)
        fr.alpha_composite(Image.fromarray(f), (0, 0))
        fr.alpha_composite(Image.fromarray(n), (fw + 6, 0))
        gif.append(fr.resize((fr.width * S, fr.height * S), Image.NEAREST).convert('RGB'))
    gif[0].save(d / f'{st}.gif', save_all=True, append_images=gif[1:], duration=int(1000 / fps), loop=0)
    strip = Image.new('RGBA', (fw * len(news), fh * 2 + 4), bg)
    for i, (f, n) in enumerate(zip(origs, news)):
        strip.alpha_composite(Image.fromarray(f), (i * fw, 0))
        strip.alpha_composite(Image.fromarray(n), (i * fw, fh + 4))
    strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(d / 'compare.png')
    print(st, f'생성 {shape[1]}x{shape[0]}', d / f'{st}.gif', flush=True)


if __name__ == '__main__':
    step = sys.argv[1]
    for st in sys.argv[2:] or STATES:
        {'ref': ref, 'gen': gen, 'read': read}[step](st)
