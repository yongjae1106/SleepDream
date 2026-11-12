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
