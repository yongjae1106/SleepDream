"""공격 이펙트(pixelfx 시트)를 주인공 공격 동작 위에 게임과 같은 자리·시간으로 겹쳐 GIF 로 (2026-12-02).

    python tools/attack_fx_preview.py <시트 json> [<시트 json> ...]   # 콤보 순서대로, 한 줄에 나란히

게임 규칙 (objects/player.py Attack, objects/fx_sprite.py, config.py):
- 공격 동작 4 프레임이 ATTACK_DURATION 동안 고르게 (progress_frame)
- 이펙트는 SLASH_FX_DELAY 뒤에 생기고, 원점(pivot)이 발밑 + 바라보는 쪽 SLASH_FX_OFFSET, 시트 1px = 게임 SLASH_FX_SCALE px
- 타격 범위(attack_bb)는 상자로, 켜지는 ATTACK_ACTIVE 구간에는 빨갛게 + 아래 빨간 줄
결과: resource/concept/attack_fx/preview.gif (실제 속도) + preview_slow.gif (4 배 느리게) + preview.png (프레임 나열)
"""
import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

OUT = ROOT / os.environ.get('OUT', 'resource/concept/attack_fx')        # 다른 폴더에: OUT=... (장비별 이펙트)
L = json.loads((ROOT / 'resource/player/player.json').read_text(encoding='utf-8'))
SHEET = Image.open(ROOT / 'resource/player' / os.environ.get('SHEET', L['sheet'])).convert('RGBA')   # 예: SHEET=sets/night_nightmare.png
CELLS = L['states']['attack']['cells']
BASE = L['baseline']
FPS = 30
TOTAL = float(os.environ.get('TOTAL', 0.6))
W, H = 300, 200          # 한 칸 (게임 px)
FEET = (100, 175)         # 칸 안의 발밑 자리


def fx_load(path):
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    img = Image.open(Path(path).with_suffix('.png')).convert('RGBA')
    px = d['meta']['pixelfx']
    frames = d['frames']
    keys = sorted(frames, key=int) if isinstance(frames, dict) else range(len(frames))
    fr = [frames[k]['frame'] for k in keys]
    return dict(img=img, fps=px['fps'], w=px['frameSize'][0], h=px['frameSize'][1], pivot=px['pivot'], frames=fr)


def panel(t, fx):
    im = Image.new('RGBA', (W, H), (40, 38, 63, 255))
    d = ImageDraw.Draw(im)
    d.line([(0, FEET[1]), (W, FEET[1])], fill=(80, 76, 110, 255))
    if t < config.ATTACK_DURATION:
        i = max(0, min(3, int(t / config.ATTACK_DURATION * 4)))
    else:
        i = None
    x, y, w, h = CELLS[i if i is not None else 3]
    cell = SHEET.crop((x, y, x + w, y + h))
    if i is None:
        cell = Image.blend(Image.new('RGBA', cell.size, (0, 0, 0, 0)), cell, 0.35)
    im.alpha_composite(cell, (FEET[0] - w // 2, FEET[1] - (h - BASE)))
    u = t - config.SLASH_FX_DELAY
    if u >= 0:
        k = int(u * fx['fps'])
        if k < len(fx['frames']):
            f = fx['frames'][k]
            s = config.SLASH_FX_SCALE
            spr = fx['img'].crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])).resize((f['w'] * s, f['h'] * s), Image.NEAREST)
            ox = FEET[0] + config.SLASH_FX_OFFSET - fx['pivot'][0] * s
            oy = FEET[1] - fx['pivot'][1] * s
            im.alpha_composite(spr, (int(ox), int(oy)))
    a0, a1 = config.ATTACK_ACTIVE
    # 실제 타격 범위 (player.attack_bb: 몸 중심 앞 14 ~ 14+ATTACK_RANGE, 발밑 위 14 ~ PLAYER_H)
    hb = [FEET[0] + 14, FEET[1] - config.PLAYER_H, FEET[0] + 14 + config.ATTACK_RANGE, FEET[1] - 14]
    d.rectangle(hb, outline=(230, 70, 90, 255) if a0 <= t < a1 else (110, 70, 90, 255))
    if a0 <= t < a1:
        d.rectangle([4, H - 10, W - 4, H - 6], fill=(230, 70, 90, 255))
    d.text((6, 6), f'{t:.3f}s', fill=(200, 196, 230, 255))
    return im


def main(paths):
    fxs = [fx_load(p) for p in paths]
    OUT.mkdir(parents=True, exist_ok=True)
    frames = []
    n = int(TOTAL * FPS)
    for k in range(n):
        t = k / FPS
        row = Image.new('RGBA', (W * len(fxs), H))
        for j, fx in enumerate(fxs):
            row.alpha_composite(panel(t, fx), (j * W, 0))
        frames.append(row.convert('RGB'))
    frames[0].save(OUT / 'preview.gif', save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0)
    frames[0].save(OUT / 'preview_slow.gif', save_all=True, append_images=frames[1:], duration=int(4000 / FPS), loop=0)
    keep = frames[1:13]
    strip = Image.new('RGB', (W * len(fxs), H * len(keep)))
    for k, f in enumerate(keep):
        strip.paste(f, (0, k * H))
    strip.save(OUT / 'preview.png')
    print(OUT / 'preview.gif')


if __name__ == '__main__':
    main(sys.argv[1:])
