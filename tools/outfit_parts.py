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
OUT = ROOT / 'resource' / 'player' / 'parts_ai'      # AI 레이어. 게임용 최종 레이어는 tools/outfit_fit.py 가 parts/ 에 만든다
SHEET_JSON = ROOT / 'resource' / 'player' / 'player.json'
STATES = ['idle', 'run', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']
DRAW_ORDER = ['body', 'pj', 'pillow', 'hat']    # 그리는 순서. 잠옷은 온전한 모양, 베개는 원본에서 보이던 부분만 (raw_gen),
#   raw_gen_full 은 가려진 곳까지 그린 베개 (지금은 쓰지 않음)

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
# 모양이 원본 베개와 다른 장비: 크기·각도·위치는 그대로, 외곽만 바뀐다
SHAPE = {
    'pillow_cloud': ("It is a fluffy CLOUD-SHAPED pillow: its outline is made of 4 to 6 big round puffy bumps like a cartoon cloud, "
                     "with a darker blue colored outline, soft white highlights on the top of each bump and light blue shading underneath. "
                     "It keeps the same center position, angle and overall size as the original white pillow in that frame; "
                     "the round bumps may stick out 1 to 3 pixels beyond the original pillow's outline only into the empty background, "
                     "never over the character's face, body or legs. Every frame shows the same cloud pillow design. "
                     "Wherever the original white pillow was visible (also between the arm and the body), the cloud fills it right up to "
                     "the arm, hand and body outlines: leave NO empty gaps between the cloud and the character."),
}
DESC['pillow_cloud'] = "a pastel sky blue cloud pillow (soft sky blue with white highlights)"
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
    if it['slot'] == 'pj':
        return f"""Edit the first attached image, a horizontal pixel art sprite strip of one game character in several animation frames.
1. Find the character's pajamas (the shirt with its sleeves and collar, and the pants) in every frame and draw them as {look}.{ref} Draw the COMPLETE pajamas as if the character were holding nothing: also draw the parts of the shirt, sleeves and pants that are hidden behind the pillow in the original, following the body's shape. Do NOT draw the pillow at all. Same size, pose and position as the original pajamas.
2. Paint EVERYTHING ELSE of the character (head, face, eyes, hair, skin, hands, feet, nightcap) and the pillow as solid flat pure magenta #FF00FF, with no outlines and no shading on the magenta areas. Where the pillow covered the pajamas, the pajamas are drawn instead of magenta.
The transparent background stays transparent. Keep the number of frames and every frame's position, pose and spacing pixel-for-pixel identical to the original strip.
{STYLE}
"""
    if it['slot'] == 'pillow' and VISIBLE_PILLOW:
        shape = SHAPE.get(name, "It keeps exactly the same size, shape, angle and position as the original white pillow.")
        return f"""Edit the first attached image, a horizontal pixel art sprite strip of one game character in several animation frames.
1. Find the pillow the character holds or swings in every frame and draw it as {look}.{ref} {shape}
2. IMPORTANT: draw ONLY the parts of the pillow that are visible in the original. The character's arm, sleeve and hand that hold the pillow are IN FRONT of it: wherever the arm, sleeve, hand or fingers overlap the pillow in the original, those pixels must NOT be pillow. The hand must stay visible on top of the pillow exactly like in the original.
3. Paint EVERYTHING ELSE of the character (body, head, face, eyes, hair, skin, arms, sleeves, hands, feet, nightcap, pajamas) as solid flat pure magenta #FF00FF, with no outlines and no shading on the magenta areas.
The transparent background stays transparent. Keep the number of frames and every frame's position, pose and spacing pixel-for-pixel identical to the original strip.
{STYLE}
"""
    if it['slot'] == 'pillow':
        return f"""Edit the first attached image, a horizontal pixel art sprite strip of one game character in several animation frames.
1. Find the pillow the character holds or swings in every frame and draw it as {look}.{ref} Draw the COMPLETE pillow as one whole object: also draw the parts that are hidden behind the character's arm, hand, body or head in the original, completing its outline naturally, as if nothing were in front of it. It keeps the same size, angle and position as the original pillow.
2. Paint EVERYTHING ELSE of the character (body, head, face, eyes, hair, skin, hands, feet, nightcap, pajamas) as solid flat pure magenta #FF00FF, with no outlines and no shading on the magenta areas. The pillow is drawn on top of the magenta wherever they overlap.
The transparent background stays transparent. Keep the number of frames and every frame's position, pose and spacing pixel-for-pixel identical to the original strip.
{STYLE}
"""
    return f"""Edit the first attached image, a horizontal pixel art sprite strip of one game character in several animation frames.
1. Find the character's {part} in every frame and draw it as {look}.{ref} It keeps exactly the same size, shape, angle and position as the original.
2. Then paint EVERYTHING ELSE of the character that is not that {part.split(' (')[0]} (body, head, face, eyes, hair, skin, hands, feet and all other clothes and items) as solid flat pure magenta #FF00FF, with no outlines and no shading on the magenta areas.
The transparent background stays transparent. Keep the number of frames and every frame's position, pose and spacing pixel-for-pixel identical to the original strip.
{STYLE}
"""


STOP = False
VISIBLE_PILLOW = True     # 베개는 원본에서 보이는 부분만 (팔·손이 앞을 가림). False: 가려진 곳까지 온전히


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
PURPLE_ITEMS = {'pillow_nightmare', 'pj_starry', 'pillow_monster'}
KEY_DIST = 150


def drop_key(im, dark=True):
    """장비 줄에서 마젠타(부위가 아닌 곳)를 투명하게 (메모리를 아끼려고 16비트 정수로)"""
    import numpy as np
    from PIL import Image
    a = np.array(im.convert('RGBA'))
    r, g, b = (a[..., c].astype(np.int16) for c in range(3))
    d = np.abs(r - KEY[0]) + np.abs(g - KEY[1]) + np.abs(b - KEY[2])
    # 밝거나 칠이 덜 된 마젠타도: 색상 280~320도(빨강·파랑이 비슷하고 초록만 낮음), 밝기 70% 이상, 채도 12% 이상
    mx = np.maximum(np.maximum(r, g), b)
    magentaish = (mx > 178) & (np.abs(r - b) < 0.35 * (mx - g + 1)) & ((np.minimum(r, b) - g) > 0.12 * mx)
    # 어둡게 칠해진 마젠타: 빨강과 파랑이 거의 같고 초록만 뚜렷이 낮음 (보라 잠옷은 파랑이 훨씬 높아서 남는다)
    dark_magenta = (mx > 60) & (np.abs(r - b) < 0.18 * mx) & ((np.minimum(r, b) - g) > 0.35 * mx)
    if not dark:                # 보라색 장비는 자기 색이 지워지지 않게 이 규칙을 쓰지 않는다
        dark_magenta[:] = False
    a[(d < KEY_DIST) | magentaish | dark_magenta, 3] = 0
    del r, g, b, d, magentaish
    return Image.fromarray(a)


NEAR_REACH = {'pillow_nightmare': 40, 'pillow_monster': 18}   # 원래 베개 자리에서 이만큼(px)까지 장비로 본다 (큰 베개)
MIN_SPECK = 12          # 이보다 작은 외딴 점(화면 px)은 생성 잡음으로 보고 지운다


def clean_layer(a, name):
    import numpy as np
    from scipy_free import components
    opaque = a[..., 3] > 0
    for comp in components(opaque):
        if len(comp) < MIN_SPECK:
            a[comp[:, 0], comp[:, 1], 3] = 0
    # 베개: 원본에서 흰 베개가 있던 곳 근처의 덩어리만 남긴다 (AI 가 얼굴 선 등을 같이 그리는 경우가 있어서)
    if name != 'body' and items.ITEMS[name]['slot'] == 'pillow':
        from PIL import Image
        o = np.asarray(Image.open(ROOT / 'resource' / 'player' / 'player.png').convert('RGBA'))
        white = np.zeros(o.shape[:2], bool)
        for c in [(243, 232, 221), (215, 211, 209), (226, 227, 229)]:
            white |= np.all(o[..., :3] == c, axis=-1)
        white &= o[..., 3] > 0
        thin = ~white
        for _ in range(2):                       # 가는 줄무늬(잠옷)는 깎아 낸다
            thin = thin | np.roll(thin, 1, 0) | np.roll(thin, -1, 0) | np.roll(thin, 1, 1) | np.roll(thin, -1, 1)
        near = ~thin
        for _ in range(NEAR_REACH.get(name, 12)):
            near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
        for comp in components(a[..., 3] > 0):
            if not near[comp[:, 0], comp[:, 1]].any():
                a[comp[:, 0], comp[:, 1], 3] = 0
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


# 원본 시트에서 부위별 기준 마스크를 잡는 색 (원본은 41색). 정렬 기준으로만 쓴다
REF_COLORS = {
    'hat': [(252, 206, 93), (248, 200, 86), (252, 207, 99), (252, 206, 97), (249, 199, 126), (205, 140, 56)],
    'pj': [(170, 195, 224), (146, 179, 214), (52, 78, 125), (117, 155, 197), (131, 166, 205), (83, 121, 170),
           (80, 95, 132), (169, 180, 198), (144, 165, 193)],
    'pillow': [(243, 232, 221), (215, 211, 209), (226, 227, 229)],
    'body': [(245, 188, 158), (235, 199, 178), (240, 174, 147), (228, 142, 121), (125, 63, 55), (88, 41, 28),
             (106, 54, 51), (170, 103, 50)],
}
MAX_ALIGN = 8            # 프레임마다 이 범위(화면 px, 2px 단위) 안에서 원본 부위 자리에 맞춘다


def align_layer(out, name):
    """AI 가 프레임마다 1~3도트씩 밀어 그린 것을, 원본 시트에서 그 부위가 있던 자리에 맞춰 2px 단위로 옮긴다"""
    import numpy as np
    from PIL import Image
    slot = 'body' if name == 'body' else items.ITEMS[name]['slot']
    orig = np.asarray(Image.open(ROOT / 'resource' / 'player' / 'player.png').convert('RGBA'))
    lay = json.loads(SHEET_JSON.read_text(encoding='utf-8'))['states']
    res = out.copy()
    for st in lay.values():
        for (x, y, w, h) in st['cells']:
            o = orig[y:y + h, x:x + w]
            ref = np.zeros((h, w), bool)
            for c in REF_COLORS[slot]:
                ref |= np.all(o[..., :3] == c, axis=-1)
            ref &= o[..., 3] > 0
            cell = out[y:y + h, x:x + w]
            m = cell[..., 3] > 0
            if ref.sum() < 20 or m.sum() < 20:
                continue
            best = None
            for dy in range(-MAX_ALIGN, MAX_ALIGN + 1, 2):
                for dx in range(-MAX_ALIGN, MAX_ALIGN + 1, 2):
                    sm = np.roll(np.roll(m, dy, 0), dx, 1)
                    score = int((sm & ref).sum()) - 0.5 * int((sm & ~ref & (o[..., 3] == 0)).sum())   # 원본에서 빈 곳으로 나가면 감점
                    if best is None or score > best[0] or (score == best[0] and abs(dx) + abs(dy) < abs(best[1]) + abs(best[2])):
                        best = (score, dx, dy)
            _, dx, dy = best
            res[y:y + h, x:x + w] = np.roll(np.roll(cell, dy, 0), dx, 1)
    return res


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
                im = drop_key(im, dark=name not in PURPLE_ITEMS)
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
        out = align_layer(out, name)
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
