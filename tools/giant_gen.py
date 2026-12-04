"""거대 배경 구조물 (2026-12-04, docs/맵_개편_기획.md 0단계·1.1 컨셉): 땅 뒤에 우뚝 선, 화면 여러 개 높이의 구조물.

    python tools/giant_gen.py ref|gen|read <이름>
- 세로 격자 200x300 도트 (Codex 세로 그림 1024x1536 과 같은 비율). 회색 틀 = 대강의 실루엣, 위는 그림 밖으로 이어짐.
- 결과: resource/structures/giant_<이름>.png (1 도트 그대로, 게임이 정수 배로 키움). 작업: resource/concept/structures/giant_<이름>/
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_set_test as fs     # noqa: E402
import trinket_icons as ti      # noqa: E402

ROOT = ti.ROOT
GW, GH, PX = 200, 300, 5            # 기본 격자 (구조물마다 'grid' 로 바꿀 수 있음)
GRAY = (172, 170, 182)
HAZE = {'spire': ((150, 170, 245), 0.32), 'spire2': ((150, 170, 245), 0.32), 'spire_tall': ((160, 178, 245), 0.48)}
FOG_BOTTOM = 0.22                           # 이어 붙인 탑: 밑동 쪽 안개를 이만큼 더
FOG_TOP_LESS = 0.22                         # 꼭대기 쪽은 이만큼 덜   # 멀리 있는 느낌: 하늘색으로 바래기 (색, 비율)
FADE_TOP = 0.3                              # 위쪽 이만큼은 하늘에 녹아 사라짐 (그림이 끝나는 자리가 안 보이게)

_CT_COMMON = """Muted lo-fi palette like image 3 (cream and lilac stone, periwinkle shadows, pale moss, a little pale gold).
VERY fine detail for a large view: many tiny arched windows (1-2 pixels), tiny stairways and balconies, tiny plants."""
_CT_FLOORS = {
    2: 'the floor of the WATER BEDROOM dream: wide balconies holding tiny floating beds and night-blue water pools, '
       'waterfalls pouring down the walls, little glowing bedside lamps, curtains in the arches',
    3: 'the floor of the STARLIGHT LIBRARY dream: walls of tall bookshelves showing through arches, tiny star globes and '
       'telescopes on the ledges, books floating out of the windows, a few small closed eyes carved between the shelves',
    4: 'the floor of the CLOCK TOWER CORRIDOR dream: big round clock faces showing different times, brass gears and '
       'cogs half-sunk in the stone, swinging pendulums, a few eyes now looking out from the clock faces',
    5: 'a stranger, unknown dream floor: the stone starts to warp, MANY half-open eyes of different sizes in the walls, '
       'stairways that hang upside down',
    6: 'an unknown dream floor deeper in the horror: pale root-like tentacles wrapping and climbing the tower, more eyes, '
       'balconies breaking off and floating beside the tower',
    7: 'an unknown dream floor: the tower twists into a spiral, impossible staircases loop into themselves, tentacles and '
       'eyes everywhere, tiny windows still glowing',
    8: 'the last floor below the summit: the tower thins and frays, stone fragments drifting loose, eyes and tentacles, '
       'a few star runes glowing pale gold',
}
DEFS = {
    # 층 카드 연출용 탑 (2026-12-04): 1 도트 = 1px 로 보여 줄 촘촘한 탑. 8층 + 꼭대기를 아래부터 한 조각씩 이어 그림
    'ct1': {
        'grid': (340, 512, 3),
        'tiers': [(0, 60, 20, 320), (60, 200, 50, 290), (200, 380, 80, 260), (380, 512, 100, 240)],
        'refs': ['giant_spire2'],
        'prompt': """the BASE (first floor) of a colossal dream tower rising out of a sea of soft clouds: the cloud garden
floor, terraced gardens with tiny trees and flowers, little waterfalls, arched stone galleries, the tower's wide foot
wrapped in big soft clouds at the bottom. Calm and beautiful, only one big CLOSED eye faintly carved in the stone.
""" + _CT_COMMON,
    },
    **{f'ct{k}': {
        'grid': (340, 512, 3), 'below': f'ct{k - 1}', 'overlap': 64, 'auto': 6,
        'refs': ['giant_spire2'],
        'prompt': f"""the next section of the same colossal dream tower, continuing SEAMLESSLY from the finished part at
the bottom (same stone, same width, same pixel size). This section is {_CT_FLOORS[k]}. Each section looks clearly different
from the one below, but it is still the same tower. """ + _CT_COMMON,
    } for k in range(2, 9)},
    'ct9': {
        'grid': (340, 512, 3), 'below': 'ct8', 'overlap': 64, 'auto': 10, 'auto_top': 220,
        'tiers': [(220, 512, 20, 320)],
        'refs': ['giant_spire2'],
        'prompt': """the very top of the same colossal dream tower, continuing SEAMLESSLY from the finished part at the
bottom. The tower narrows into a twisted needle that pierces a torn RIFT in the sky: a dark indigo-violet cosmic void full
of tiny stars, and in it an ENORMOUS half-open eye ringed by many smaller eyes, pale and calm, looking down. Stone
fragments, stairs and roots drift loose around the rift. Only the void is dark. """ + _CT_COMMON,
    },
    # csa·csb: 빨간 원만큼 큰 꼭대기 (2026-12-04). 768 폭, 두 조각(겹침 160줄)으로 하늘 틈 높이 약 700px
    'csa': {
        'grid': (768, 512, 2), 'below': 'ct8', 'overlap': 64, 'auto': 10, 'auto_top': 110,
        'ovals': [(384, 420, 378, 300), (230, 300, 170, 110), (540, 300, 170, 110)],
        'refs': ['giant_spire2'],
        'prompt': """the summit of the same colossal dream tower, continuing SEAMLESSLY from the finished part at the bottom:
the tower narrows into a twisted needle that pierces the sky, and above it the sky is TORN OPEN into a HUGE cosmic RIFT
that fills the whole width: its ragged walls made of broken sky shards, crumbling stone galleries, stairs and drifting
fragments, inside a deep indigo-violet void with faint nebulae and countless tiny stars. This is the LOWER part of the
rift: pale root-like tentacles hang from its lower lip around the needle, many small eyes are set along its walls.
Do NOT draw the big eye here. The rift is NOT closed at the top: its void and side walls run off the TOP edge of the
picture (it continues in the next section). """ + _CT_COMMON,
    },
    'csb': {
        'grid': (768, 512, 2), 'below': 'csa', 'overlap': 160, 'blend': 12,
        'ovals': [(384, 150, 378, 190), (384, 260, 330, 170), (384, 340, 220, 110)],
        'refs': ['giant_spire2'],
        'prompt': """the UPPER part of the same HUGE cosmic rift. The bottom 160 rows are the finished lower part: continue
EXACTLY from them, the same void, the same side walls rising straight up from where they leave the bottom rows. Do NOT
draw a new lower edge, NO tentacles hanging here, NO tower needle. In the middle of this section ONE COLOSSAL EYE (the
only big eye): half-open and calm, looking down, a huge pale lid with long lashes, a pale gold iris made of concentric
rings of tiny star runes, a dark pupil. Small eyes continue along the walls. Then close the rift with a ragged, rounded-off
upper edge of broken sky shards and stone fragments, a little open sky (green checkerboard) above it. """ + _CT_COMMON,
    },
    # csl: 더 큰 꼭대기 (2026-12-04). 768x512 격자(도트 2px)에 하늘 틈 전체 + 거대한 눈 하나 (폭 약 750px)
    'csl': {
        'grid': (768, 512, 2), 'below': 'ct8', 'overlap': 64, 'auto': 10, 'auto_top': 110,
        # 하늘 틈 실루엣: 격자를 거의 다 채우는 큰 덩어리 (타원 여러 개를 합침, 아래가 0). 위는 여백 12줄
        'ovals': [(384, 300, 376, 196), (210, 360, 170, 136), (560, 365, 180, 134), (384, 400, 240, 98), (384, 190, 250, 90)],
        'prompt_extra': ' The rift fills almost the WHOLE picture: a big IRREGULAR, naturally torn shape (not a perfect oval), its top edge closed and rounded off, never cut by the picture edge, a little open sky (green checkerboard) above it.',
        'refs': ['giant_spire2'],
        'prompt': None,                      # cs 와 같은 글 (아래에서 채움)
    },
    # cs: 더 큰 꼭대기 한 조각 (2026-12-04). 512 폭 격자 하나에 하늘 틈 전체 + 가운데 거대한 눈 하나 (cs1·cs2 두 조각은 이음매가 생겨 안 씀)
    'cs': {
        'grid': (512, 340, 3), 'below': 'ct8', 'overlap': 64, 'auto': 10, 'auto_top': 110,
        'tiers': [(110, 336, 8, 504)],
        'refs': ['giant_spire2'],
        'prompt': """the summit of the same colossal dream tower, continuing SEAMLESSLY from the finished part at the bottom:
the tower narrows into a twisted needle that pierces the sky, and above it the sky is TORN OPEN into ONE HUGE cosmic RIFT
that fills almost the whole width and the rest of the height: a closed ragged shape whose edges are broken sky shards,
crumbling stone galleries, stairs and drifting fragments, inside a deep indigo-violet void with faint nebulae and countless
tiny stars. In the middle of the rift ONE COLOSSAL EYE (the only big eye): half-open and calm, looking down, a huge pale
lid with long lashes, a pale gold iris made of concentric rings of tiny star runes, a dark pupil. Many small eyes along the
rim, pale root-like tentacles hanging from the lower lip around the needle. The whole rift fits inside the picture with a
little open sky (green checkerboard) above it. """ + _CT_COMMON,
    },
    # cs1·cs2: 더 큰 꼭대기 (2026-12-04). 탑(340)보다 넓은 512 폭 격자에 하늘 틈을 크게. 거대한 눈은 cs2 에만
    'cs1': {
        'grid': (512, 340, 3), 'below': 'ct8', 'overlap': 64, 'auto': 10, 'auto_top': 150,
        'tiers': [(150, 340, 16, 496)],
        'refs': ['giant_spire2'],
        'prompt': """the summit of the same colossal dream tower, continuing SEAMLESSLY from the finished part at the bottom:
the tower narrows into a twisted needle that pierces the sky, and the sky TEARS OPEN above it into a HUGE cosmic RIFT that
widens upward to fill almost the whole width: its ragged lips made of broken sky shards and drifting stone fragments,
inside a deep indigo-violet void with faint nebulae and countless tiny stars. This is only the LOWER part of the rift:
pale root-like tentacles hang from its lower lip, many SMALL eyes are set along its rim. Do NOT draw any big eye here
(the one great eye is above, in the next section). The rift keeps going off the TOP edge. """ + _CT_COMMON,
    },
    'cs2': {
        'grid': (512, 340, 3), 'below': 'cs1', 'overlap': 64, 'auto': 0, 'auto_top': 250,
        'tiers': [(250, 340, 60, 452)],
        'refs': ['giant_spire2'],
        'prompt': """the upper part of the same HUGE cosmic rift above the colossal dream tower, continuing SEAMLESSLY from
the finished part at the bottom (same void, same rim, same width). In the middle of this section ONE COLOSSAL EYE, the
only big eye: half-open and calm, looking down, a huge pale lid with long lashes, a pale gold iris made of concentric rings
of tiny star runes, a dark pupil. Smaller eyes continue along the rim. Then CLOSE the rift with a torn, ragged upper edge
of broken sky shards and drifting stone fragments, so the rift is a closed shape with open sky above it (only the green
checkerboard above). """ + _CT_COMMON,
    },
    # ct10: 꼭대기 마무리 (ct9 맨 위에서 잘린 거대한 눈의 윗부분과 하늘 틈의 윗가장자리를 닫음)
    'ct10': {
        'grid': (340, 512, 3), 'below': 'ct9', 'overlap': 64,
        'tiers': [(64, 300, 10, 330)],
        'refs': ['giant_spire2'],
        'prompt': """the top edge of the cosmic RIFT above the colossal dream tower, continuing SEAMLESSLY from the finished
part at the bottom: complete the ENORMOUS half-open eye (its upper lid and lashes) and the ring of smaller eyes around it,
then close the dark indigo-violet starry void with a torn, ragged upper edge of the sky (broken sky shards, drifting stone
fragments, a few roots), so the rift is a closed shape with open sky above it. Above the rift only the green checkerboard.
""" + _CT_COMMON,
    },
    # 위로 이어 그리는 조각: below 의 꼭대기 overlap 줄을 그림 그대로 깔고, 그 위로 Codex 가 이어 그림
    'spire_up1': {
        'grid': (340, 512, 3), 'below': 'spire2', 'overlap': 96,
        'tiers': [(96, 300, 136, 200), (300, 512, 140, 196)],
        'prompt': """the upper body of the same colossal dream spire, continuing SEAMLESSLY from the finished part at the
bottom (same stone, same palette, same pixel size). Going up, the tower grows STRANGER and cosmic-horror: its tiers start
to twist and lean in impossible ways, MANY eyes of different sizes are carved and half-open in the walls (some closed,
some looking sideways), pale root-like tentacles climb and wrap around the tower, staircases lead nowhere and hang upside
down, a few tiny windows still glow. Calm but deeply unsettling. Keep the muted lilac/cream palette, the eyes and tentacles
in slightly colder lilac-grey with pale gold star runes.""",
    },
    'spire_up2': {
        'grid': (340, 512, 3), 'below': 'spire_up1', 'overlap': 96,
        'tiers': [(96, 250, 148, 192), (250, 512, 30, 310)],
        'prompt': """the very top of the same colossal dream spire, continuing SEAMLESSLY from the finished part at the
bottom. The tower narrows into a twisted needle that dissolves into a torn RIFT in the sky: a dark indigo-violet cosmic void
full of tiny stars, and floating in it an ENORMOUS ring of eyes around one great half-open eye, pale and calm, looking down.
Stone fragments, stairs and roots drift loose around the rift. The void is the only dark part; outside it everything stays
soft and pale. Muted palette: lilac, cream, cold grey-violet, deep indigo for the void, pale gold star runes.""",
    },
    # spire2: spire 와 같은 탑을 촘촘한 격자(340x512, 도트 3px)에 다시. 게임에서 2px 도트 그대로 (다른 그림과 같은 도트 크기)
    'spire2': {
        'grid': (340, 512, 3),
        'from': 'spire',                     # 이 구조물의 읽은 그림을 실루엣·디자인 참고로
        'prompt': """the SAME colossal dream spire as image 3 (same design: tiers, the huge closed eye with star runes,
tiny windows, stairways, trees and waterfalls, clouds at the base), redrawn at double resolution with finer pixel detail:
more and smaller windows, finer stone courses, more tiny balconies and plants. Muted lo-fi palette like image 3.""",
    },
    'spire': {
        # 실루엣: (아래 y, 위 y, 왼쪽 x, 오른쪽 x) 층층이 (도트, 아래가 0)
        'tiers': [(0, 40, 20, 180), (40, 120, 40, 160), (120, 200, 58, 142), (200, 260, 72, 128), (260, 300, 86, 114)],
        'prompt': """a COLOSSAL ancient dream spire rising out of a sea of clouds, seen from far away, so tall its top
leaves the picture: pale cream and lilac stone, tier upon tier, weathered and overgrown with soft moss and tiny hanging
gardens. To show its enormous scale it has MANY TINY details: rows of tiny arched windows (1-2 pixels), tiny stairways
winding round it, tiny trees on its ledges, tiny waterfalls spilling from terraces. Carved into the middle of the tower
is one HUGE closed eye (cosmic, unsettling, calm), and faint glowing star runes around it. The base is wrapped in big
soft clouds. Soft hazy daylight, muted lo-fi palette (cream, lilac, periwinkle, pale moss green, a little pale gold),
slightly faded by distance.""",
    },
}


DEFS['csl']['prompt'] = DEFS['cs']['prompt']
CARD_SAT = 0.6                              # 층 연출용 탑(카드) 채도: 차분하게


def work(name):
    return ROOT / 'resource/concept/structures' / f'giant_{name}'


def grid(name):
    return DEFS[name].get('grid', (GW, GH, PX))


def ref(name):
    w = work(name)
    w.mkdir(parents=True, exist_ok=True)
    gw, gh, px = grid(name)
    y, x = np.mgrid[0:gh, 0:gw]
    g = np.where(((x + y) % 2 == 0)[..., None], np.array(ti.G1, np.uint8), np.array(ti.G2, np.uint8))
    d = DEFS[name]
    if 'below' in d:                           # 아래 조각의 꼭대기 줄을 그림 그대로 (투명한 곳은 격자)
        below = np.asarray(Image.open(work(d['below']) / 'read.png').convert('RGBA'))
        ov = d['overlap']
        strip = below[:ov]
        pad = (gw - strip.shape[1]) // 2               # 아래 조각이 더 좁으면 가운데에 맞춤
        on = strip[..., 3] > 0
        g[gh - ov:, pad:pad + strip.shape[1]][on] = strip[..., :3][on]
    if 'from' in d:                            # 앞서 그린 구조물의 실루엣을 키워서
        a = np.asarray(Image.open(work(d['from']) / 'read.png').convert('RGBA').resize((gw, gh), Image.NEAREST))[..., 3] > 0
        g[a] = GRAY
    if 'auto' in d:                            # 아래 조각 꼭대기 폭을 그대로 이어 올림 (auto 만큼 안쪽으로)
        below = np.asarray(Image.open(work(d['below']) / 'read.png').convert('RGBA'))[..., 3] > 0
        xs = np.nonzero(below[:12].any(0))[0] + (gw - below.shape[1]) // 2
        x0, x1 = xs.min() + d['auto'], xs.max() - d['auto']
        g[gh - d.get('auto_top', gh):gh - d['overlap'], x0:x1] = GRAY
    for y0, y1, x0, x1 in d.get('tiers', []):
        g[gh - y1:gh - y0, x0:x1] = GRAY
    for ocx, ocy, orx, ory in d.get('ovals', []):
        yy, xx = np.mgrid[0:gh, 0:gw]
        g[((xx - ocx) / orx) ** 2 + ((gh - 1 - yy - ocy) / ory) ** 2 <= 1] = GRAY
    Image.fromarray(g).resize((gw * px, gh * px), Image.NEAREST).save(w / 'ref.png')


def prompt(name):
    GW, GH, PX = grid(name)
    return f"""Image 1 is a pixel grid: {GW}x{GH} pixels, every pixel one {PX}x{PX} square, green checkerboard. The light gray
shape is a rough placeholder silhouette, standing on the bottom edge and running off the top edge.
Image 2 shows the game's art style (pixel ground and floating islands): match its pixel style and palette.
{('The bottom ' + str(DEFS[name]['overlap']) + ' rows are ALREADY PAINTED (the finished part below): keep them exactly as they are and continue the structure upward from them without a seam.') if 'below' in DEFS[name] else ''}

Paint over the placeholder: {DEFS[name]['prompt']}{DEFS[name].get('prompt_extra', '')}

- Side view, straight on. Keep roughly the placeholder's silhouette and width (you may make the outline irregular:
  ledges, buttresses, balconies, crumbling edges, cloud puffs), it still runs off the TOP edge of the picture.
- Colored (not black) outline, soft 3-4 step shading.

Rules: keep the green checkerboard everywhere outside the structure (the sky is NOT painted).
Pixel art on EXACTLY this grid, every pixel one solid {PX}x{PX} block aligned with the checkerboard, hard edges,
no anti-aliasing, no blur, no text. Moss is pale yellow-green, never the checker green.
"""


def gen(name):
    out = work(name) / 'gen.png'
    if not out.exists():
        refs = [work(name) / 'ref.png', ROOT / 'resource/concept/structures/gazebo/style_ref.png']
        if 'from' in DEFS[name]:
            refs.append(work(DEFS[name]['from']) / 'gen.png')
        if 'below' in DEFS[name]:
            refs.append(work(DEFS[name]['below']) / 'gen.png')
        for r in DEFS[name].get('refs', []):
            refs.append(ROOT / 'resource/concept/structures' / r / 'gen.png')
        fs.sg(prompt(name), refs, out)


def read(name):
    from sprite_gen.frames import extract as ex
    GW, GH, _ = grid(name)
    src = Image.open(work(name) / 'gen.png').convert('RGBA')
    pitch = (src.width / GW, src.height / GH)
    dots = np.asarray(ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGB'))[:GH, :GW]
    c = dots.astype(int)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    green = np.zeros(c.shape[:2], bool)
    for col in (ti.G1, ti.G2):
        green |= np.abs(c - np.array(col)).sum(-1) < 50
    green |= (g > r + 40) & (g > b + 40) & (r < 150)
    gray = np.abs(c - np.array(GRAY)).sum(-1) < 20
    alpha = ~(green | gray)
    rgba = np.dstack([dots, np.where(alpha, 255, 0).astype(np.uint8)])
    rgba[~alpha] = 0
    img = Image.fromarray(rgba)
    img.save(work(name) / 'read.png')
    # 게임용: 하늘색으로 살짝 바래고, 위쪽은 점점 투명하게 (도트마다 한 값이라 도트 격자는 그대로)
    out = rgba.astype(float)
    col, k = HAZE.get(name, ((131, 155, 243), 0.15))
    out[..., :3] = out[..., :3] * (1 - k) + np.array(col) * k
    n = int(GH * FADE_TOP)
    ramp = np.clip(np.arange(GH) / n, 0, 1) ** 1.5             # 맨 위 0 -> n 줄에서 1
    out[..., 3] *= ramp[:, None]
    Image.fromarray(out.round().astype(np.uint8)).save(ROOT / 'resource/structures' / f'giant_{name}.png')
    print('read', name, img.size)


CUT = {'spire_up1': (200, 360)}    # 이어 붙일 때 이 조각에서 빼는 줄 (위에서부터 a..b): 탑이 지도보다 너무 길어 가운데를 줄임


BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def blend_seam(upper, lower, margin):
    """같은 자리를 그린 두 조각의 겹친 줄 (upper: 위 조각 아래쪽, lower: 아래 조각 위쪽).
    두 조각 픽셀이 가장 비슷한 곳을 따라 구불구불 이어지는 경계선을 찾아(심 카빙, 한 열에 한 줄씩 위아래 1줄까지)
    그 위는 위 조각, 아래는 아래 조각을 그대로 쓴다. 섞은 색이나 무늬가 없어 도트가 깨끗하다"""
    ov, w = upper.shape[:2]
    a, b = upper.astype(int), lower.astype(int)
    cost = np.abs(a[..., :3] - b[..., :3]).sum(-1) + np.abs(a[..., 3] - b[..., 3])   # (ov, w)
    lo, hi = margin, ov - margin
    INF = 10 ** 9
    acc = np.full((ov, w), INF, dtype=np.int64)
    acc[lo:hi, 0] = cost[lo:hi, 0]
    back = np.zeros((ov, w), dtype=np.int64)
    for x in range(1, w):
        prev = acc[:, x - 1]
        for j in range(lo, hi):
            best = min((prev[jj], jj) for jj in (j - 1, j, j + 1) if lo <= jj < hi)
            acc[j, x] = best[0] + cost[j, x]
            back[j, x] = best[1]
    j = int(np.argmin(acc[:, w - 1]))
    path = [0] * w
    for x in range(w - 1, -1, -1):
        path[x] = j
        j = back[j, x]
    out = lower.copy()
    for x in range(w):
        out[:path[x], x] = upper[:path[x], x]
    print('seam path rows', min(path), '~', max(path), 'mean cost', round(float(np.mean([cost[path[x], x] for x in range(w)])), 1))
    return out


def stitch(name, parts):
    """아래 조각부터 위로 이어 붙인다 (위 조각의 overlap 줄은 아래 조각 그림을 씀). 게임용 바래기·위쪽 녹기 적용"""
    imgs = [np.asarray(Image.open(work(p) / 'read.png').convert('RGBA')) for p in parts]
    for i, p in enumerate(parts):
        if p in CUT:
            a, b = CUT[p]
            imgs[i] = np.concatenate([imgs[i][:a], imgs[i][b:]], axis=0)
    wmax = max(im.shape[1] for im in imgs)               # 폭이 다른 조각은 가운데에 맞춰 넓힘
    imgs = [np.pad(im, ((0, 0), ((wmax - im.shape[1]) // 2, wmax - im.shape[1] - (wmax - im.shape[1]) // 2), (0, 0)))
            for im in imgs]
    out = imgs[0]
    for p, im in zip(parts[1:], imgs[1:]):
        ov = DEFS[p]['overlap']
        if DEFS[p].get('blend'):                      # 겹친 줄 안에서 이음매를 자연스럽게
            out = np.concatenate([im[:-ov], blend_seam(im[-ov:], out[:ov], DEFS[p]['blend']), out[ov:]], axis=0)
        else:
            out = np.concatenate([im[:-ov], out], axis=0)
    rgba = out.astype(float)
    col, k = HAZE.get(name, ((150, 170, 245), 0.32))
    h = rgba.shape[0]
    # 공기 원근: 하늘색으로 바래고, 밑동 쪽일수록 안개가 짙다 (아래 1/3 에서 +FOG_BOTTOM)
    kk = k + FOG_BOTTOM * np.clip((np.arange(h) - h * 2 / 3) / (h / 3), 0, 1)
    kk = kk - FOG_TOP_LESS * np.clip(1 - np.arange(h) / (h * 0.25), 0, 1)   # 꼭대기(하늘의 틈)는 덜 바래 어둠이 남게
    mean = rgba[..., :3].mean(-1, keepdims=True)                 # 대비도 조금 눌러 멀리 있는 느낌
    rgba[..., :3] = rgba[..., :3] * 0.8 + mean * 0.2
    rgba[..., :3] = rgba[..., :3] * (1 - kk[:, None, None]) + np.array(col) * kk[:, None, None]
    n = int(h * 0.12)
    ramp = np.clip(np.arange(h) / n, 0, 1) ** 1.5
    rgba[..., 3] *= ramp[:, None]
    Image.fromarray(out).save(work(parts[0]).parent / f'giant_{name}_stitched.png')
    card = out.astype(float)                                    # 층 카드용: 바래지 않되 채도를 낮춰 차분하게
    grey = card[..., :3].mean(-1, keepdims=True)
    card[..., :3] = grey + (card[..., :3] - grey) * CARD_SAT
    Image.fromarray(card.round().clip(0, 255).astype(np.uint8)).save(ROOT / 'resource/structures' / f'giant_{name}_card.png')
    Image.fromarray(rgba.round().astype(np.uint8)).save(ROOT / 'resource/structures' / f'giant_{name}.png')
    print('stitched', name, out.shape)


if __name__ == '__main__':
    if sys.argv[1] == 'stitch':
        stitch(sys.argv[2], sys.argv[3:])
        sys.exit()
    cmd, name = sys.argv[1], sys.argv[2]
    {'ref': ref, 'gen': gen, 'read': read}[cmd](name)
