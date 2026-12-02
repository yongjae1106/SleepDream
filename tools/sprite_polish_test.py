"""sprite-gen(Codex)으로 장비 입은 프레임을 같은 격자 위에서 다듬어 보기 — 시험 (2026-12-02).

    python tools/sprite_polish_test.py ref            # 시험 프레임 -> 1도트=16px 체크무늬 격자 참고 그림
    python tools/sprite_polish_test.py gen            # Codex 로 다듬기 (프레임마다 1 장)
    python tools/sprite_polish_test.py read           # 결과를 칸대로 읽어 80x80 도트 + 비교 그림

격자 먼저 원칙: 참고 그림을 1도트=16px 블록, 빈 칸은 두 초록을 번갈아 칠한 체크무늬. 결과는 칸 가운데 색으로만 읽는다.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_pixellab as op  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / 'resource/concept/polish_test'
SG = Path.home() / '.claude/skills/sprite-gen/.venv/Scripts/sprite-gen.exe'
FB = 16
N = 80
G1, G2 = (0, 255, 0), (40, 200, 40)
OUTFIT = ('pj_stripe', 'hat_moon')
FRAMES = [('idle', 0), ('run', 2), ('attack', 2)]


def compose(st, k):
    body = op.load(op.BODY)
    b = op.sheet_cell(body, st, k)
    for it in OUTFIT:
        cp = op.GEN / f'{it}_cut.png'
        if cp.exists():
            b[op.sheet_cell(op.load(cp), st, k)[..., 3] > 0] = 0
    im = Image.fromarray(b)
    for it in OUTFIT:
        im.alpha_composite(Image.fromarray(op.sheet_cell(op.load(op.GEN / f'{it}.png'), st, k)))
    return np.asarray(im)


def checker():
    y, x = np.mgrid[0:N, 0:N]
    return np.where(((x + y) % 2 == 0)[..., None], np.array(G1, np.uint8), np.array(G2, np.uint8))


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    for st, k in FRAMES:
        d = compose(st, k)
        Image.fromarray(d).save(WORK / f'orig_{st}{k}.png')
        rgb = np.where(d[..., 3:] > 0, d[..., :3], checker())
        Image.fromarray(rgb.astype(np.uint8)).resize((N * FB, N * FB), Image.NEAREST).save(WORK / f'ref_{st}{k}.png')


PROMPT = f"""Polish the attached pixel art game sprite: a sleepy chibi boy with messy brown hair wearing light blue striped
pajamas and a navy nightcap with a yellow crescent moon. It is drawn on a {N}x{N} pixel grid where every pixel is a
{FB}x{FB} square block; the empty background is a green checkerboard, one green square per pixel.

Redraw it ON EXACTLY THE SAME PIXEL GRID, every pixel one solid {FB}x{FB} block aligned with the checkerboard squares.
Keep the same pose, silhouette, position, proportions, design and colour palette. Only improve the pixel art craft:
clean continuous coloured outlines one pixel thick (a darker shade of each colour, not pure black), tidy consistent
shading with 2-3 shades per colour, remove stray noisy pixels, crisp hair clusters, clean regular pajama stripes and
clean knit texture on the cap. No anti-aliasing, no blur, no new details, no text.
Keep the green checkerboard background exactly as it is in every empty pixel.
"""


def gen():
    pf = WORK / 'prompt.txt'
    pf.write_text(PROMPT, encoding='utf-8')
    for st, k in FRAMES:
        out = WORK / f'gen_{st}{k}.png'
        if out.exists():
            continue
        r = subprocess.run([str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(pf), '--ref', str(WORK / f'ref_{st}{k}.png'),
                            '--out', str(out), '--report', str(WORK / f'gen_{st}{k}.report.json')],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
        if r.returncode == 75:
            print('CODEX UNAVAILABLE', r.stderr.strip().splitlines()[-1:], flush=True)
            raise SystemExit(75)
        print('ok' if out.exists() else 'fail', st, k, r.returncode, (r.stderr or '')[-300:], flush=True)


def is_green(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (g > 170) & (r < 110) & (b < 110) & (g - r > 90)


def read_dots(path):
    src = np.asarray(Image.open(path).convert('RGB'))
    py, px = src.shape[0] / N, src.shape[1] / N
    out = np.zeros((N, N, 4), np.uint8)
    fit = n = 0
    for j in range(N):
        for i in range(N):
            blk = src[int(j * py + py * .25):int(j * py + py * .75) + 1, int(i * px + px * .25):int(i * px + px * .75) + 1].reshape(-1, 3)
            g = is_green(blk[None])[0]
            if g.mean() > .6:                       # 40% 넘게 칠해졌으면 채운다
                continue
            px_ = blk[~g].astype(int)
            med = np.median(px_, 0)
            n += 1
            fit += (np.abs(px_ - med).sum(1) < 40).mean() > .9
            q = px_ // 8
            cols, cnt = np.unique(q, axis=0, return_counts=True)
            out[j, i, :3] = px_[np.all(q == cols[cnt.argmax()], 1)].mean(0).astype(np.uint8)
            out[j, i, 3] = 255
    return out, fit / max(n, 1), src.shape


def read():
    rows = []
    for st, k in FRAMES:
        p = WORK / f'gen_{st}{k}.png'
        if not p.exists():
            continue
        d, fit, shape = read_dots(p)
        Image.fromarray(d).save(WORK / f'dots_{st}{k}.png')
        o = np.asarray(Image.open(WORK / f'orig_{st}{k}.png'))
        same = ((o[..., 3] > 0) == (d[..., 3] > 0)).mean()
        print(f'{st}{k}: 생성 크기 {shape[1]}x{shape[0]}  격자 맞음 {fit:.0%}  윤곽 일치 {same:.1%}  '
              f'색 {len(np.unique(o[o[...,3]>0][:, :3], axis=0))} -> {len(np.unique(d[d[...,3]>0][:, :3], axis=0))}')
        pair = Image.new('RGBA', (N * 2 + 4, N), (150, 160, 200, 255))
        pair.alpha_composite(Image.fromarray(o), (0, 0))
        pair.alpha_composite(Image.fromarray(d), (N + 4, 0))
        rows.append(pair)
    if rows:
        c = Image.new('RGBA', (rows[0].width, N * len(rows) + 4 * (len(rows) - 1)), (40, 38, 63, 255))
        for i, r in enumerate(rows):
            c.paste(r, (0, i * (N + 4)))
        c.resize((c.width * 5, c.height * 5), Image.NEAREST).save(WORK / 'compare.png')
        print(WORK / 'compare.png')


if __name__ == '__main__':
    {'ref': ref, 'gen': gen, 'read': read}[sys.argv[1]]()
