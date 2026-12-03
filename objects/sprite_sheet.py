# tools/export_sprite.py 로 내보낸 스프라이트 시트 (도트, 원본 크기 그대로 그린다)
import json
import os

from pico2d import get_time, load_image
from sdl2 import SDL_SetTextureColorMod

import camera
import config

_cache = {}


# 조명: (r, g, b) 0~255 를 곱해 그린다 (None = 그대로). 현실 집에서 주인공이 주변 불빛을 받게 (Player.light)
tint = None

class SpriteSheet:
    def __init__(self, json_path):
        with open(json_path, encoding='utf-8') as f:
            d = json.load(f)
        self.image = load_image(os.path.join(os.path.dirname(json_path), d['sheet']))
        self.sheet_h = d['sheet_h']
        self.cell_w, self.cell_h = d['cell_w'], d['cell_h']
        self.baseline = d['baseline']
        self.facing = 1 if d.get('facing', 'right') == 'right' else -1
        self.states = d['states']

    def frame_count(self, state):
        return len(self.states[state]['cells'])

    def frame_at(self, state, t):
        """경과 시간 t 초에 보여줄 프레임 번호 (loop 가 아니면 마지막 프레임 유지)"""
        s = self.states[state]
        i = int(t * s['fps'])
        n = len(s['cells'])
        return i % n if s['loop'] else min(i, n - 1)

    def draw(self, state, index, x, feet_y, face_dir=1, opacity=1.0):
        cx, cy, w, h = self.states[state]['cells'][index]
        left, bottom = cx, self.sheet_h - cy - h          # 시트는 위에서부터, pico2d 는 아래에서부터
        sx = x - camera.offset
        sy = feet_y - self.baseline + h / 2 - camera.offset_y
        if opacity < 1.0:
            self.image.opacify(opacity)
        if tint is not None:
            SDL_SetTextureColorMod(self.image.texture, *tint)
        if face_dir == self.facing:
            self.image.clip_draw(left, bottom, w, h, sx, sy)
        else:
            self.image.clip_composite_draw(left, bottom, w, h, 0, 'h', sx, sy, w, h)
        if tint is not None:
            SDL_SetTextureColorMod(self.image.texture, 255, 255, 255)
        if opacity < 1.0:
            self.image.opacify(1.0)


def load(name):
    """resource/<name>.json 을 한 번만 읽어서 공유"""
    if name not in _cache:
        _cache[name] = SpriteSheet(os.path.join(config.RESOURCE_DIR, name + '.json'))
    return _cache[name]


class LayeredSheet(SpriteSheet):
    """같은 칸 배치의 이미지 여러 장을 겹쳐 그리는 시트 (주인공 장비 외형: 맨몸 + 잠옷 + 베개 + 모자).
    레이어는 tools/outfit_parts.py 가 AI 로 부위별로 그려 resource/player/parts/ 에 만든다."""

    def __init__(self, json_path, layer_paths, sparkle=None, aura=None):
        super().__init__(json_path)
        self.layers = [_image(p) for p in layer_paths]
        self.image = self.layers[0]
        self.sparkle = sparkle          # (이 레이어 다음에 그린다, 별 자리 dict) — 별밤 잠옷 반짝임
        self.aura = aura                # 상태 -> 프레임 -> [x, y] — 악몽 베개 진홍 불씨 (캐릭터 앞에)

    def draw(self, state, index, x, feet_y, face_dir=1, opacity=1.0):
        for k, img in enumerate(self.layers):
            self.image = img
            super().draw(state, index, x, feet_y, face_dir, opacity)
            if self.sparkle and k == self.sparkle[0] and opacity >= 1.0:   # 대시 잔상(반투명)에는 없음
                self.draw_sparkle(self.sparkle[1], state, index, x, feet_y, face_dir)
        self.image = self.layers[0]
        if self.aura and opacity >= 1.0:
            self.draw_aura(state, index, x, feet_y, face_dir)

    def draw_aura(self, state, index, x, feet_y, face_dir):
        """악몽 베개에서 피어오르는 진홍 불씨 (pixelfx fire/slime-embers 를 악몽 색으로, effects/outfit/nightmare_embers).
        기준점: tools/nightmare_pxl.py 가 만든 parts/pillow_nightmare_fx.json (베개 등 뒤쪽, 오른쪽을 볼 때 기준)"""
        rows = self.aura.get(state)
        if not rows or index >= len(rows) or rows[index] is None:
            return
        fx = _embers()
        lx, ly = rows[index]
        _, _, w, h = self.states[state]['cells'][index]
        sx = x - camera.offset
        sy = feet_y - self.baseline + h / 2 - camera.offset_y
        face = -1 if face_dir != self.facing else 1
        ax = sx + face * (lx - w / 2)                     # 기준점(불씨 원점)의 화면 좌표
        ay = sy + h / 2 - ly
        k = TWINKLE_SCALE
        cx = ax + face * (fx.w / 2 - fx.pivot[0]) * k     # 프레임 중심 (원점이 기준점에 오도록)
        cy = ay + (fx.pivot[1] - fx.h / 2) * k
        fx_x, fx_y = fx.frames[int(get_time() * fx.fps) % len(fx.frames)]
        bottom = fx.sheet_h - fx_y - fx.h
        if face > 0:
            fx.image.clip_draw(fx_x, bottom, fx.w, fx.h, cx, cy, fx.w * k, fx.h * k)
        else:
            fx.image.clip_composite_draw(fx_x, bottom, fx.w, fx.h, 0, 'h', cx, cy, fx.w * k, fx.h * k)

    def draw_sparkle(self, stars, state, index, x, feet_y, face_dir):
        """잠옷 별 위에 pixelfx 반짝임(effects/outfit/pajama_twinkle)을 겹친다. 별마다 다른 박자, 같은 별은 프레임이
        바뀌어도 이어진다 (별 id). 별 자리: tools/outfit_full.py stars 가 만든 parts/<잠옷>_stars.json"""
        rows = stars.get(state)
        if not rows or index >= len(rows):
            return
        fx = _twinkle()
        _, _, w, h = self.states[state]['cells'][index]
        sx = x - camera.offset
        sy = feet_y - self.baseline + h / 2 - camera.offset_y
        flip = face_dir != self.facing
        n = len(fx.frames)
        t = get_time()
        for lx, ly, sid, twinkle in rows[index]:
            if not twinkle:
                continue
            if twinkle == 2:            # 공격 소매: 0.3 초라 박자를 따르면 꺼진 구간에 걸린다 -> 공격 프레임에 맞춰 번쩍
                i = SWING_FRAMES[min(index, len(SWING_FRAMES) - 1)]
            else:
                i = (int(t * fx.fps) + sid * TWINKLE_OFFSET) % n
            fx_x, fx_y = fx.frames[i]
            X = sx + (w / 2 - lx if flip else lx - w / 2)
            Y = sy + h / 2 - ly
            fx.image.clip_draw(fx_x, fx.sheet_h - fx_y - fx.h, fx.w, fx.h, X, Y, fx.w * TWINKLE_SCALE, fx.h * TWINKLE_SCALE)


TWINKLE_SCALE = 2       # pixelfx 1px 도트 -> 게임 2px 도트
TWINKLE_OFFSET = 7      # 별 id 마다 반짝임 박자를 이만큼(프레임) 어긋나게
SWING_FRAMES = (6, 8, 9, 11)    # 공격 프레임별 소매 반짝임 프레임: 십자 -> 번쩍 -> 번쩍 -> 십자 (pajama_twinkle 8·9 = 번쩍)


def _twinkle():
    from objects.fx_sprite import load as load_fx
    return load_fx('effects/outfit/pajama_twinkle')


def _embers():
    from objects.fx_sprite import load as load_fx
    return load_fx('effects/outfit/nightmare_embers')



_images = {}


def _image(path):
    if path not in _images:
        _images[path] = load_image(path)
    return _images[path]


OUTFIT_ORDER = ('body', 'pj_', 'pillow_', 'hands', 'hat_')   # 그리는 순서: 손 레이어를 베개 위에 다시 (손이 늘 베개를 잡게)
OUTFIT_BEHIND = set()                # 아주 큰 베개: 캐릭터(맨몸) 뒤에 그린다 (몸·팔·손이 늘 앞에)
FREE_HAND = {'pillow_nightmare'}                    # 이 장비를 장착하면 대기·달리기에서 빈손 자세(몸 뒤에 매단다)


def combo_sheet(name, outfit):
    """장비가 (set_<세트>, pillow_<베개>) 이면 resource/player/sets/<세트>_<베개>.png (tools/export_combo_sheets.py).
    player.json 과 같은 칸 배치. 없으면 None"""
    sets = [i[4:] for i in outfit if i.startswith('set_')]
    pillows = [i[7:] for i in outfit if i.startswith('pillow_')]
    if len(sets) != 1 or len(pillows) != 1:
        return None
    path = os.path.join(config.RESOURCE_DIR, os.path.dirname(name), 'sets', f'{sets[0]}_{pillows[0]}.png')
    return path if os.path.exists(path) else None


def load_outfit(name, outfit):
    """name: 기본 시트(json 칸 정보), outfit: 장착한 장비 id 들. 같은 조합은 한 번만 만든다."""
    key = (name, outfit)
    if key not in _cache:
        combo = combo_sheet(name, outfit)
        if combo is not None:                      # 잠옷 세트 x 베개 조합 시트 (조합마다 통째로 그린 것)
            _cache[key] = LayeredSheet(os.path.join(config.RESOURCE_DIR, name + '.json'), [combo])
            return _cache[key]
        composed = compose_gen_outfit(name, outfit)
        if composed is not None:                   # 새 장비 그림(맨몸 위에 Codex 로 그린 것)이 다 있으면 그걸로
            _cache[key] = LayeredSheet(os.path.join(config.RESOURCE_DIR, name + '.json'), [composed])
            return _cache[key]
        base_dir = os.path.join(config.RESOURCE_DIR, os.path.dirname(name), 'parts')
        names = list(outfit) + ['body'] + (['hands'] if os.path.exists(os.path.join(base_dir, 'hands.png')) else [])
        ordered = sorted(names, key=lambda i: -1 if i in OUTFIT_BEHIND else
                         [i.startswith(p) for p in OUTFIT_ORDER].index(True))
        # 악몽 베개를 장착하면 몸·잠옷은 빈손 자세(대기·달리기, tools/free_outfit.py)의 parts_free 에서
        free_dir = os.path.join(config.RESOURCE_DIR, os.path.dirname(name), 'parts_free')
        free = any(i in FREE_HAND for i in outfit) and os.path.isdir(free_dir)

        def path_of(i, ext='.png'):
            if free and (i in ('body', 'hands') or i.startswith('pj_')) and os.path.exists(os.path.join(free_dir, i + ext)):
                return os.path.join(free_dir, i + ext)
            return os.path.join(base_dir, i + ext)
        # 외형 그림이 아직 없는 장비(새로 만드는 중)는 건너뛴다: 없는 파일을 불러오다 게임이 멈추지 않게
        ordered = [i for i in ordered if os.path.exists(path_of(i))]
        paths = [path_of(i) for i in ordered]
        # 반짝이는 무늬가 있는 장비(별밤 잠옷): parts/<id>_stars.json 이 있으면 그 레이어 다음에 반짝임을 겹친다
        sparkle = None
        for k, i in enumerate(ordered):
            stars_path = path_of(i, '_stars.json')
            if os.path.exists(stars_path):
                with open(stars_path, encoding='utf-8') as f:
                    sparkle = (k, json.load(f))
        # 이펙트가 붙는 장비(악몽 베개 불씨): parts/<id>_fx.json 이 있으면 캐릭터를 다 그린 뒤 겹친다
        aura = None
        for i in ordered:
            fx_path = os.path.join(base_dir, i + '_fx.json')
            if os.path.exists(fx_path):
                with open(fx_path, encoding='utf-8') as f:
                    aura = json.load(f)
        _cache[key] = LayeredSheet(os.path.join(config.RESOURCE_DIR, name + '.json'), paths, sparkle, aura)
    return _cache[key]


# ---------- 새 장비 그림 (tools/body_gen.py: 맨몸 도트 그림 위에 Codex 로 장비를 그린 것) ----------
GEN_ORDER = ('pj_', 'pillow_', 'hat_')      # 맨몸 위에 겹치는 순서


def compose_gen_outfit(name, outfit):
    """장착한 장비가 모두 resource/player/parts_gen/<id>.png 를 가지고 있으면, 맨몸(parts_sg/body.png)에서
    장비에 가려지는 도트(<id>_cut.png)를 지우고 잠옷 -> 베개 -> 모자 순서로 겹친 시트 한 장을 만든다.
    조합마다 한 번 만들어 임시 폴더에 저장해 두고 그 경로를 돌려준다. 하나라도 없으면 None (예전 방식)"""
    import tempfile
    root = os.path.join(config.RESOURCE_DIR, os.path.dirname(name))
    gen_dir = os.path.join(root, 'parts_gen')
    body = os.path.join(root, 'parts_sg', 'body.png')
    items = sorted(outfit, key=lambda i: [i.startswith(p) for p in GEN_ORDER].index(True)
                   if any(i.startswith(p) for p in GEN_ORDER) else 9)
    paths = [os.path.join(gen_dir, i + '.png') for i in items]
    if not os.path.exists(body) or not all(os.path.exists(p) for p in paths):
        return None
    fronts = [os.path.join(gen_dir, i + '_front.png') for i in items if i.startswith('pillow_')]
    stamp = int(max(os.path.getmtime(p) for p in paths + [body] + [f for f in fronts if os.path.exists(f)]))
    out_dir = os.path.join(tempfile.gettempdir(), 'sleepdream_outfit')
    out = os.path.join(out_dir, '_'.join(items) + f'_{stamp}.png')
    if not os.path.exists(out):
        import numpy as np
        from PIL import Image
        base = np.asarray(Image.open(body).convert('RGBA')).copy()
        for i in items:
            cut = os.path.join(gen_dir, i + '_cut.png')
            if os.path.exists(cut):
                base[np.asarray(Image.open(cut).convert('RGBA'))[..., 3] > 0] = 0
        # 베개는 몸 뒤에 (팔·손·잠옷 소매가 늘 베개 앞), 잠옷·모자는 몸 위에
        im = Image.new('RGBA', (base.shape[1], base.shape[0]))
        for i, p in zip(items, paths):
            if i.startswith('pillow_'):
                im.alpha_composite(Image.open(p).convert('RGBA'))
        im.alpha_composite(Image.fromarray(base))
        for i, p in zip(items, paths):
            if i.startswith('pj_'):
                im.alpha_composite(Image.open(p).convert('RGBA'))
        # 베개 중 몸과 겹치는 부분(<id>_front.png, tools/outfit_pixellab.py): 잠옷 위·모자 아래 (등에 끼운 베개가 잠옷에 가려지지 않게)
        for i in items:
            front = os.path.join(gen_dir, i + '_front.png')
            if i.startswith('pillow_') and os.path.exists(front):
                im.alpha_composite(Image.open(front).convert('RGBA'))
        for i, p in zip(items, paths):
            if i.startswith('hat_'):
                im.alpha_composite(Image.open(p).convert('RGBA'))
        os.makedirs(out_dir, exist_ok=True)
        im.save(out)
    return out
