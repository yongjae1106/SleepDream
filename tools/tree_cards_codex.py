"""능력치 카드 Codex 판 (2026-12-03): 5장 크기·칸 위치를 똑같이, 채도 낮게.

    python tools/tree_cards_codex.py ref|gen|read [id...]
- 내가 먼저 같은 틀(바깥 크기·안쪽 남색 칸·이름표 자리)을 격자 위에 깔고, Codex 는 테두리 띠만 트리 무늬로 칠한다.
- 읽은 뒤 바깥 경계·안쪽 칸은 틀대로 다시 덮어 5장이 정확히 같게. 1 도트 = 2px (UI 키트와 같음).
결과: resource/ui/tree/<id>_card.png (216x352: 카드 상자 192x344 + 가시가 나가는 여유). 작업: resource/concept/tree_cards_codex/
"""
import colorsys
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
WORK = ROOT / 'resource/concept/tree_cards_codex'
OUT = ROOT / 'resource/ui/tree'
S, PX = 176, 7                     # 격자 176x176 도트, 그림 1232px
CW, CH = 96, 172                   # 카드 바깥 상자 (도트): 몸통 BODY + 아래 가운데 둥근 + 소켓
BODY = 160
BTN_R = 12                         # 둥근 소켓 반지름, 가운데 = (CW/2, BODY)
OX, OY = (S - CW) // 2, (S - CH) // 2
INNER = (12, 30, CW - 12, BODY - 12)   # 안쪽 어두운 칸 (x0, y0, x1, y1), 위는 둥근 아치
ARCH = 10                          # 안쪽 칸 위 아치 높이
NAVY, OUTLINE = (20, 20, 34), (8, 8, 18)
GRAY = (172, 170, 182)
SAT = 0.85                          # 읽은 뒤 채도 배율

THEMES = {
    'atk': ('dark crimson briar: thick twisted thorny vines and curved claw spikes',
            'muted maroon and dark wine red (like #7a3a44, #4e2430, #b0707a) with bone-white highlights'),
    'agi': ('sweeping pale gold blades and stiff feathers fanning out like a crown',
            'muted ochre and old gold (like #a8874e, #6e5634, #d8c08a) with cream highlights'),
    'spd': ('wind-carved grey-teal stone with sharp swept fins and curling gust swirls',
            'muted slate teal (like #5e8a86, #3a5a5a, #a8ccc4) with pale mint highlights'),
    'mag': ('jagged dusky violet crystal shards with small crescent moons and stars',
            'muted dusky violet (like #75689e, #463e6a, #b8acd8) with pale lilac highlights'),
    'def': ('heavy cold steel armor plates with big rivets and short chains',
            'muted steel blue-gray (like #6a7890, #404a5e, #aab6c8) with silver highlights'),
}


def button_dist():
    y, x = np.mgrid[0:CH, 0:CW]
    return np.hypot(x + 0.5 - CW / 2, y + 0.5 - BODY)


def inner_mask():
    """안쪽 칸: 네모 + 위는 둥근 아치 (가운데가 가장 높음)"""
    x0, y0, x1, y1 = INNER
    y, x = np.mgrid[0:CH, 0:CW]
    m = (x >= x0) & (x < x1) & (y >= y0 - ARCH) & (y < y1)
    hw = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    top = y0 - ARCH * np.sqrt(np.clip(1 - ((x + 0.5 - cx) / hw) ** 2, 0, 1))
    return m & (y >= np.floor(top)) & (button_dist() >= BTN_R)


def outline_of(m):
    g = np.zeros_like(m)
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    return g & ~m


def template():
    """카드 틀 (CH, CW, 3): 회색 = 테두리를 칠할 수 있는 곳, 어두운 안쪽 칸, 아래 둥근 소켓"""
    c = np.zeros((CH, CW, 3), np.uint8)
    c[:] = GRAY
    m = inner_mask()
    c[m] = NAVY
    c[outline_of(m)] = OUTLINE
    d = button_dist()
    c[d < BTN_R] = OUTLINE
    c[d < BTN_R - 2] = NAVY
    return c


def card_mask():
    """틀에서 회색을 칠할 수 있는 상자: 몸통 + 아래 소켓"""
    m = np.zeros((CH, CW), bool)
    m[:BODY + 4] = True
    m |= button_dist() < BTN_R + 1
    return m


def ref():
    WORK.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:S, 0:S]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    t = template()
    m = card_mask()
    sub = g[OY:OY + CH, OX:OX + CW]
    sub[m] = t[m]
    Image.fromarray(g).resize((S * PX, S * PX), Image.NEAREST).save(WORK / 'ref.png')


def prompt(tid, styled):
    motif, colors = THEMES[tid]
    style = (' Image 2 is a finished card of the same set: match its pixel style, frame thickness, chunkiness, shading '
             'and how muted its colors are exactly; only change the theme.') if styled else ''
    return f"""Image 1 is a pixel grid: {S}x{S} pixels, every pixel one {PX}x{PX} square. On a green checkerboard sits a flat
placeholder of a tall game stat card: the light gray area is where the FRAME goes, a dark inner panel with an arched top,
and a round dark socket at the bottom centre.{style}

Turn the light gray area into a HEAVY, chunky, sculpted pixel art frame for a dark fantasy roguelike stat card:
- theme: {motif}.
- colors: {colors}. Dark, desaturated, moody; mostly one hue in 3-4 shades plus a little highlight. NOT vivid, NOT neon.
- the frame is thick and monolithic, like carved relief: big readable shapes, strong dark outline, 3-4 step shading.
- its outer silhouette can be broken and spiky (thorns, points, fins, plates) but stays INSIDE the gray area;
  wherever the silhouette cuts inward, paint the green checkerboard there.
- the top of the frame forms a tall arch above the panel.
- the round socket at the bottom is part of the frame: a round button with a thick rim in the theme, its centre a flat
  dark disc left EMPTY (no plus sign, no symbol).

Rules: keep the dark inner panel exactly flat, empty and the same shape. Keep the card in the same place and size.
Keep the green checkerboard everywhere outside the frame. Pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX}
block aligned with the checkerboard, hard edges, no anti-aliasing, no blur, no text, no letters, no numbers.
"""


def gen(ids):
    for tid in ids:
        out = WORK / f'gen_{tid}.png'
        if out.exists():
            continue
        styled = tid != 'atk' and (WORK / 'read_atk.png').exists()
        refs = [WORK / 'ref.png'] + ([WORK / 'read_atk.png'] if styled else [])
        fs.sg(prompt(tid, styled), refs, out)
        read([tid])


def desat(rgb, k):
    out = rgb.copy()
    flat = out.reshape(-1, 3)
    for i, (r, g, b) in enumerate(flat):
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        rr, gg, bb = colorsys.hls_to_rgb(h, l, s * k)
        flat[i] = (round(rr * 255), round(gg * 255), round(bb * 255))
    return out


MX, MY = 6, 2                       # 상자 밖으로 나간 가시·장식을 살리는 여유 (도트): 그림 = (CW+2MX)x(CH+2MY)


def pad(a, v=0):
    out = np.full((CH + 2 * MY, CW + 2 * MX) + a.shape[2:], v, a.dtype)
    out[MY:MY + CH, MX:MX + CW] = a
    return out


def read(ids):
    from sprite_gen.frames import extract as ex
    for tid in ids:
        src = Image.open(WORK / f'gen_{tid}.png').convert('RGBA')
        pitch = (src.width / S, src.height / S)
        dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGB'))[:S, :S]
        card = dots[OY - MY:OY + CH + MY, OX - MX:OX + CW + MX].copy()
        px = card.astype(int)
        r, g, b = px[..., 0], px[..., 1], px[..., 2]
        green = np.zeros(card.shape[:2], bool)
        for c in (ti.G1, ti.G2):
            green |= np.abs(px - np.array(c)).sum(-1) < 60
        green |= (g > r + 40) & (g > b + 40) & (r < 160)
        gray = np.abs(px - np.array(GRAY)).sum(-1) < 24          # 칠하지 않고 남은 회색도 지움
        card = desat(card, SAT)
        t = pad(template())
        inner = pad(inner_mask())
        keep = inner | outline_of(inner)                         # 안쪽 칸은 틀 그대로
        card[keep] = t[keep]
        sock = pad(button_dist() < BTN_R - 3)                    # 소켓 가운데 원은 한 색 (+ 는 게임이 그림)
        card[sock] = NAVY
        alpha = ~((green | gray) & ~keep & ~sock)
        # 소켓 원: 아래가 그림 끝에 눌려 납작하게 나옴 -> 위 절반(멀쩡함)을 아래로 뒤집어 동그랗게
        ring = pad(button_dist() < BTN_R + 1.5)
        cy = MY + BODY                                           # 원 가운데 (행 cy-1 과 cy 가 대칭)
        for y in range(cy, card.shape[0]):
            src_y = 2 * cy - 1 - y
            row = ring[y]
            card[y, row] = card[src_y, row]
            alpha[y, row] = alpha[src_y, row]
        rgba = np.dstack([card, np.where(alpha, 255, 0).astype(np.uint8)])
        rgba[~alpha] = 0
        img = Image.fromarray(rgba)
        img.save(WORK / f'read_{tid}.png')
        OUT.mkdir(parents=True, exist_ok=True)
        img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(OUT / f'{tid}_card.png')
        print('read', tid, img.size)


def preview():
    ims = [Image.open(OUT / f'{t}_card.png') for t in THEMES if (OUT / f'{t}_card.png').exists()]
    W = Image.new('RGBA', (230 * len(ims), 352), (25, 29, 59, 255))
    for i, im in enumerate(ims):
        W.paste(im, (i * 230, 0), im)
    W.save(WORK / 'preview.png')


if __name__ == '__main__':
    cmd, ids = sys.argv[1], sys.argv[2:] or list(THEMES)
    if cmd == 'ref':
        ref()
    elif cmd == 'gen':
        gen(ids)
        preview()
    elif cmd == 'read':
        read(ids)
        preview()
