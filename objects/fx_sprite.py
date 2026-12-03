# pixelfx 로 구운 이펙트 시트(Aseprite 형식 JSON) 재생 — EFFECT 레이어에 넣고 한 번 재생 후 사라진다
import json
import os

from pico2d import load_image

import camera
import config
import game_framework
import game_world

_cache = {}


class FxSheet:
    def __init__(self, name):
        path = os.path.join(config.RESOURCE_DIR, name + '.json')
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        meta = d['meta']
        self.image = load_image(os.path.join(os.path.dirname(path), name.split('/')[-1] + '.png'))
        self.sheet_h = meta['size']['h']
        px = meta['pixelfx']
        self.fps = px['fps']
        self.w, self.h = px['frameSize']
        self.pivot = px['pivot']                       # 프레임 왼쪽 위 기준, 이펙트의 원점(발밑)
        frames = d['frames']
        keys = sorted(frames, key=int) if isinstance(frames, dict) else range(len(frames))
        self.frames = [(frames[k]['frame']['x'], frames[k]['frame']['y']) for k in keys]

    @property
    def duration(self):
        return len(self.frames) / self.fps


def load(name):
    if name not in _cache:
        _cache[name] = FxSheet(name)
    return _cache[name]


class FxSprite:
    """x, y 는 이펙트 원점(pivot)이 놓일 월드 좌표. follow 가 있으면 그 오브젝트를 따라간다.
    ox 는 바라보는 방향으로 원점을 밀어내는 거리."""

    def __init__(self, name, x, y, face=1, follow=None, ox=0, scale=1):
        self.sheet = load(name)
        self.ox = ox
        self.scale = scale                     # 정수 배율 (nearest): pixelfx 1px 도트 -> 게임 2px 도트
        self.x, self.y = x, y
        self.face = face
        self.follow = follow
        self.t = 0.0

    def update(self):
        self.t += game_framework.frame_time
        if self.follow is not None:
            self.x, self.y = self.follow.x, self.follow.y
        if self.t >= self.sheet.duration:
            game_world.remove_object(self)

    def draw(self):
        s = self.sheet
        draw_frame(s, min(len(s.frames) - 1, int(self.t * s.fps)), self.x, self.y, self.face, self.ox, self.scale)


def draw_frame(s, i, x, y, face=1, ox=0, k=1):
    """시트 s 의 i 번 프레임을 원점(pivot)이 월드 (x, y) 에 오게 그린다. ox: 바라보는 쪽으로 밀기, k: 정수 배율"""
    fx, fy = s.frames[i]
    left, bottom = fx, s.sheet_h - fy - s.h
    cx = x + face * ox - camera.offset + face * (s.w / 2 - s.pivot[0]) * k     # 프레임 중심
    cy = y + (s.pivot[1] - s.h / 2) * k - camera.offset_y
    if face >= 0:
        s.image.clip_draw(left, bottom, s.w, s.h, cx, cy, s.w * k, s.h * k)
    else:
        s.image.clip_composite_draw(left, bottom, s.w, s.h, 0, 'h', cx, cy, s.w * k, s.h * k)
