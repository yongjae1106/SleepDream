# tools/export_sprite.py 로 내보낸 스프라이트 시트 (도트, 원본 크기 그대로 그린다)
import json
import os

from pico2d import load_image

import camera
import config

_cache = {}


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
        if face_dir == self.facing:
            self.image.clip_draw(left, bottom, w, h, sx, sy)
        else:
            self.image.clip_composite_draw(left, bottom, w, h, 0, 'h', sx, sy, w, h)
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

    def __init__(self, json_path, layer_paths):
        super().__init__(json_path)
        self.layers = [_image(p) for p in layer_paths]
        self.image = self.layers[0]

    def draw(self, state, index, x, feet_y, face_dir=1, opacity=1.0):
        for img in self.layers:
            self.image = img
            super().draw(state, index, x, feet_y, face_dir, opacity)
        self.image = self.layers[0]



_images = {}


def _image(path):
    if path not in _images:
        _images[path] = load_image(path)
    return _images[path]


OUTFIT_ORDER = ('pillow_', 'body', 'pj_', 'hat_')   # 그리는 순서: 베개(온전한 모양)는 몸 뒤, 모자는 맨 위


def load_outfit(name, outfit):
    """name: 기본 시트(json 칸 정보), outfit: 장착한 장비 id 들. 같은 조합은 한 번만 만든다."""
    key = (name, outfit)
    if key not in _cache:
        base_dir = os.path.join(config.RESOURCE_DIR, os.path.dirname(name), 'parts')
        names = list(outfit) + ['body']
        ordered = sorted(names, key=lambda i: [i.startswith(p) for p in OUTFIT_ORDER].index(True))
        paths = [os.path.join(base_dir, i + '.png') for i in ordered]
        _cache[key] = LayeredSheet(os.path.join(config.RESOURCE_DIR, name + '.json'), paths)
    return _cache[key]
