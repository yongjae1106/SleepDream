"""주인공 외형 = 맨몸 + 잠옷 + 베개 + 모자 레이어. 부위 찾기와 그리기는 모두 생성 모델(ai-image-creator)이 한다.

    python tools/outfit_parts.py gen  [이름 ...] [--states idle,run]   # AI 생성
    python tools/outfit_parts.py build [이름 ...]                       # 시트로 조립 (sprite-gen 패키지 필요)

이름: body (맨몸) 또는 items.ITEMS 의 장비 id (모자 4 · 잠옷 4 · 베개 4)

생성 (resource/sprites/player/parts/<이름>/raw_gen/<state>.png)
- 원본 상태 줄(resource/sprites/player/run/raw_gen/<state>.png)을 참조로 넣는다.
- body: 모자·잠옷·베개를 벗긴 몸 (머리카락이 보이고, 흰 민소매·반바지, 빈손). 자세·위치는 그대로.
- 장비: 그 부위만 원래 자리·크기·모양 그대로 그리고 나머지는 투명. 손·팔이 앞을 가린 곳은 비운다.
  새 장비는 그 장비 모습으로(아이콘 참조), 기본 장비는 원래 모습 그대로.

조립 (resource/player/parts/<이름>.png, player.png 와 같은 크기·칸 배치)
- 도트가 어긋나지 않게: 원본 줄을 정규화할 때 쓴 블록 크기·위상으로 똑같이 격자에 맞추고(1칸 = 원본 도트 1개),
  원본 줄의 프레임 구간을 그대로 잘라, 원본 프레임이 시트 칸에 놓인 자리에 2배(nearest)로 놓는다.
  (원본 줄 -> 시트 칸은 정확히 2배 대응: tools/normalize_rows.py + sprite-gen extract 가 1:1 복원이라서)
게임은 body 위에 잠옷 -> 베개 -> 모자 순서로 겹쳐 그린다 (objects/sprite_sheet.load_outfit).
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import items  # noqa: E402

GEN = Path(r'C:\Users\82108\.claude\skills\ai-image-creator\scripts\generate-image.py')
RUN = ROOT / 'resource' / 'sprites' / 'player' / 'run'
PARTS = ROOT / 'resource' / 'sprites' / 'player' / 'parts'
OUT = ROOT / 'resource' / 'player' / 'parts'
SHEET_JSON = ROOT / 'resource' / 'player' / 'player.json'
STATES = ['idle', 'run', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']
DRAW_ORDER = ['pj', 'pillow', 'hat']            # body 위에 겹치는 순서

DESC = {
    'hat_nightcap': "the original yellow nightcap with its white pom-pom, exactly as drawn",
    'hat_berry': "a pink strawberry nightcap (soft strawberry pink with tiny pale seed dots, a small green leaf tuft on top, white pom-pom)",
    'hat_mint': "a mint green nightcap (soft pastel mint green with darker mint shading, white pom-pom)",
    'hat_moon': "a navy blue nightcap with a small gold crescent moon on its side and a gold pom-pom",
    'pj_stripe': "the original light-blue striped pajamas, exactly as drawn",
    'pj_wool': "fluffy cream wool pajamas (warm cream white with a soft fleece texture, no stripes, cream buttons)",
    'pj_peach': "soft peach pink pajamas with thin lighter peach stripes",
    'pj_starry': "deep purple pajamas with tiny gold star dots scattered on them",
    'pillow_feather': "the original white pillow, exactly as drawn",
    'pillow_buckwheat': "a tan buckwheat pillow (warm light brown linen with darker stitched seams)",
    'pillow_cloud': "a sky blue cloud-shaped pillow (pastel sky blue with soft white highlights and slightly bumpy cloud edges)",
    'pillow_nightmare': "a dark violet nightmare pillow (deep purple with a small glowing red eye pattern in its center)",
}
PART = {
    'hat': "nightcap (the whole cap including its pom-pom)",
    'pj': "pajamas (the shirt with its sleeves and collar, and the pants; NOT the hands, feet, neck, face or head)",
    'pillow': "pillow that the character holds or swings",
}
STYLE = ("Same pixel art style as the original: the same chunky pixel size, hard square pixels, colored outlines, "
         "lo-fi pastel palette, no anti-aliasing, no blur, no new effects, no text.")


def prompt(name):
    if name == 'body':
        return f"""Edit the first attached image, a horizontal pixel art sprite strip of one game character in several animation frames.
Take off the character's outfit:
- remove the nightcap and its pom-pom completely; show the character's natural messy brown hair where the cap was (same hair color and style as the visible hair)
- replace the pajamas with a plain white sleeveless undershirt and plain white shorts that fit the body closely in exactly the same pose
- remove the pillow completely; the arms and hands keep exactly the same pose, holding nothing
Keep EVERYTHING ELSE pixel-for-pixel identical: the number of frames, every frame's position and spacing, every pose, body, face, eyes, hair, skin, outline weight, pixel size and the transparent background.
{STYLE}
"""
    it = items.ITEMS[name]
    part = PART[it['slot']]
    look = DESC[name]
    ref = "" if it['rarity'] == 'basic' else " The second attached image is an icon of the new item."
    return f"""Edit the first attached image, a horizontal pixel art sprite strip of one game character in several animation frames.
1. Find the character's {part} in every frame and draw it as {look}.{ref} It keeps exactly the same size, shape, angle and position as the original.
2. Then paint EVERYTHING ELSE of the character that is not that {part.split(' (')[0]} (body, head, face, eyes, hair, skin, hands, feet and all other clothes and items) as solid flat pure magenta #FF00FF, with no outlines and no shading on the magenta areas.
The transparent background stays transparent. Keep the number of frames and every frame's position, pose and spacing pixel-for-pixel identical to the original strip.
{STYLE}
"""


STOP = False


def gen_one(name, state):
    global STOP
    out = PARTS / name / 'raw_gen' / f'{state}.png'
    if out.exists() or STOP:
        return 'skip'
    pf = PARTS / name / 'prompt.txt'
    pf.parent.mkdir(parents=True, exist_ok=True)
    pf.write_text(prompt(name), encoding='utf-8')
    cmd = [sys.executable, str(GEN), '-o', str(out), '-m', 'gpt-sunburst', '-t', '-r', str(RUN / 'raw_gen' / f'{state}.png')]
    if name != 'body' and items.ITEMS[name]['rarity'] != 'basic':
        cmd += ['-r', str(ROOT / 'resource' / 'ui' / 'icons' / f'{name}.png')]
    cmd += ['--prompt-file', str(pf)]
    for attempt in range(4):
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
        if out.exists():
            return 'ok'
        if '402' in r.stdout + r.stderr:
            STOP = True
            return 'credits'
        time.sleep(8 * (attempt + 1))
    return 'fail'


def gen(names, states, workers=4):
    jobs = [(n, s) for n in names for s in states]
    with ThreadPoolExecutor(workers) as ex:
        for (n, s), res in zip(jobs, ex.map(lambda j: gen_one(*j), jobs)):
            if res != 'skip':
                print(f'{res} {n}/{s}', flush=True)
    if STOP:
        print('STOPPED: OpenRouter 크레딧 부족 (HTTP 402)', flush=True)


# ---------------- 조립 ----------------
KEY = (255, 0, 255)
KEY_DIST = 150


def drop_key(im):
    """장비 줄에서 마젠타(부위가 아닌 곳)를 투명하게 (메모리를 아끼려고 16비트 정수로)"""
    import numpy as np
    from PIL import Image
    a = np.array(im.convert('RGBA'))
    r, g, b = (a[..., c].astype(np.int16) for c in range(3))
    d = np.abs(r - KEY[0]) + np.abs(g - KEY[1]) + np.abs(b - KEY[2])
    # 밝거나 칠이 덜 된 마젠타도: 색상 280~320도(빨강·파랑이 비슷하고 초록만 낮음), 밝기 70% 이상, 채도 12% 이상
    mx = np.maximum(np.maximum(r, g), b)
    magentaish = (mx > 178) & (np.abs(r - b) < 0.35 * (mx - g + 1)) & ((np.minimum(r, b) - g) > 0.12 * mx)
    a[(d < KEY_DIST) | magentaish, 3] = 0
    del r, g, b, d, magentaish
    return Image.fromarray(a)


MIN_SPECK = 12          # 이보다 작은 외딴 점(화면 px)은 생성 잡음으로 보고 지운다


def clean_layer(a, name):
    import numpy as np
    from scipy_free import components
    opaque = a[..., 3] > 0
    for comp in components(opaque):
        if len(comp) < MIN_SPECK:
            a[comp[:, 0], comp[:, 1], 3] = 0
    # 베개 레이어에 모자 방울이 같이 칠해진 프레임이 있다 -> 기본 모자 자리(조금 넓혀서)는 베개에서 뺀다
    if name != 'body' and items.ITEMS[name]['slot'] == 'pillow':
        hat = OUT / 'hat_nightcap.png'
        if hat.exists():
            from PIL import Image
            h = np.asarray(Image.open(hat).convert('RGBA'))[..., 3] > 0
            grow = h.copy()
            for dy in (-4, -2, 0, 2, 4):
                for dx in (-4, -2, 0, 2, 4):
                    grow |= np.roll(np.roll(h, dy, 0), dx, 1)
            a[grow, 3] = 0
    a[a[..., 3] == 0] = 0
    return a


def cap_size_light(im, frames):
    """normalize_rows.cap_size 와 같은 값 (노란 모자 면적), float 배열 없이 계산해 메모리를 아낀다"""
    import numpy as np
    a = np.asarray(im)
    r, g, b, al = (a[..., c].astype(np.int16) for c in range(4))
    yellow = (al > 128) & (r > 190) & (g > 140) & (b < 120) & (r - b > 90)
    return (int(yellow.sum()) / frames) ** 0.5


def state_mapping(state, nframes, ref_cap):
    """원본 줄의 격자(블록 크기·위상), 프레임 구간, 시트 칸에 놓인 자리"""
    import numpy as np
    from PIL import Image
    from normalize_rows import PITCH, ex, load
    im = load(RUN / 'raw_gen' / f'{state}.png')
    pitch = PITCH['player'] * cap_size_light(im, nframes) / ref_cap
    phase = ex._best_phase(im, (pitch, pitch))
    L = np.asarray(ex.grid_snap_downscale(im, (pitch, pitch), phase=phase).convert('RGBA'))
    xs = np.nonzero((L[..., 3] > 0).any(0))[0]
    runs, s, prev = [], xs[0], xs[0]
    for x in xs[1:]:
        if x - prev > 2:
            runs.append((s, prev))
            s = x
        prev = x
    runs.append((s, prev))
    if len(runs) != nframes:
        raise RuntimeError(f'{state}: 원본 줄 프레임 {len(runs)}개 != {nframes}')
    # 프레임 구간 경계 = 두 프레임 사이 빈칸의 가운데 (장비 줄에서 조금 삐져나와도 같은 프레임에 들어가게)
    bounds = [0] + [(runs[k][1] + runs[k + 1][0]) // 2 for k in range(len(runs) - 1)] + [L.shape[1]]
    lay = json.loads(SHEET_JSON.read_text(encoding='utf-8'))['states'][state]['cells']
    sheet = np.asarray(Image.open(ROOT / 'resource' / 'player' / 'player.png').convert('RGBA'))
    places = []
    for k, (x0, x1) in enumerate(runs):
        F = L[:, x0:x1 + 1, 3] > 0
        fy = np.nonzero(F.any(1))[0]
        cx, cy, cw, ch = lay[k]
        a = sheet[cy:cy + ch, cx:cx + cw, 3] > 0
        ay, ax = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]
        # 논리 좌표 (x0, fy[0]) 가 칸의 (ax[0], ay[0]) 에 오도록
        places.append((cx + ax[0] - (x0 - bounds[k]) * 2, cy + ay[0] - fy[0] * 2, cx, cy, cw, ch))
    return dict(pitch=pitch, phase=phase, size=im.size, bounds=bounds, places=places)


def build(names):
    import numpy as np
    from PIL import Image
    from normalize_rows import ex, load
    req = json.loads((RUN / 'sprite-request.json').read_text(encoding='utf-8'))
    nframes = {s: v['frames'] for s, v in req['states'].items()}
    ref_cap = cap_size_light(load(RUN / 'raw_gen' / 'idle.png'), nframes['idle'])
    cache = PARTS / 'mapping.json'
    if cache.exists():
        maps = json.loads(cache.read_text(encoding='utf-8'))
    else:
        maps = {s: state_mapping(s, nframes[s], ref_cap) for s in STATES}
        for m in maps.values():
            m['phase'] = [float(v) for v in m['phase']]
            m['bounds'] = [int(v) for v in m['bounds']]
            m['places'] = [[int(v) for v in pl] for pl in m['places']]
        cache.write_text(json.dumps(maps), encoding='utf-8')
    lay = json.loads(SHEET_JSON.read_text(encoding='utf-8'))
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        out = np.zeros((lay['sheet_h'], lay['sheet_w'], 4), np.uint8)
        for s in STATES:
            src = PARTS / name / 'raw_gen' / f'{s}.png'
            if not src.exists():
                print(f'  ! {name}/{s} 없음')
                continue
            m = maps[s]
            im = load(src)
            if name != 'body':
                im = drop_key(im)
            k = im.width / m['size'][0]                       # 생성 캔버스가 원본과 다르면 비율만큼
            pitch = (m['pitch'] * k, m['pitch'] * k)
            phase = (m['phase'][0] * k, m['phase'][1] * k)
            L = np.asarray(ex.grid_snap_downscale(im, pitch, phase=phase).convert('RGBA'))
            for f, (px, py, cx, cy, cw, ch) in enumerate(m['places']):
                b0, b1 = m['bounds'][f], m['bounds'][f + 1]
                part = L[:, b0:b1]
                big = np.repeat(np.repeat(part, 2, 0), 2, 1)
                # 칸 밖으로 나가는 부분은 자른다
                for yy in range(big.shape[0]):
                    ty = py + yy
                    if not (cy <= ty < cy + ch):
                        continue
                    row = big[yy]
                    x_lo, x_hi = max(cx, px), min(cx + cw, px + row.shape[0])
                    if x_lo >= x_hi:
                        continue
                    seg = row[x_lo - px:x_hi - px]
                    sel = seg[:, 3] > 0
                    out[ty, x_lo:x_hi][sel] = seg[sel]
        out = clean_layer(out, name)
        Image.fromarray(out).save(OUT / f'{name}.png')
        print(f'{name}: ok', flush=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    cmd = args.pop(0) if args else ''
    states = STATES
    if '--states' in args:
        i = args.index('--states')
        states = args[i + 1].split(',')
        del args[i:i + 2]
    names = args or (['body'] + list(items.ITEMS))
    if cmd == 'gen':
        gen(names, states)
    elif cmd == 'build':
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        build(names)
    else:
        print(__doc__)
