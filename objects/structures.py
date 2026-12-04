# 큰 구조물 (2026-12-04, docs/맵_개편_기획.md 0단계): 고정 지도 위에 세우는 큰 그림 + 밟는 면
#   그림: resource/structures/<이름>.png (tools/structure_gen.py, 2px 도트), 판정: <이름>.json 의 walks (한 방향 발판)
#   땅 그림보다 먼저 그려 땅 뒤에 서 있는다. 좌우를 뒤집은 방에서는 자리와 그림도 뒤집는다.
import json
import os

import camera
import config
from objects import ambient

DIR = os.path.join(config.RESOURCE_DIR, 'structures')

# 고정 지도 이름 -> [(구조물, 틀 상자 왼쪽 x px)]. 바닥은 그 아래 땅 높이에 맞춘다
PLACEMENTS = {
    # 'cloud_b': [('gazebo', 180)],        # 밟는 정자 시험 (0단계에서 뺌: 작은 구조물이 아니라 거대한 배경 구조물로 방향 바꿈)
}

# 거대 배경 구조물 (tools/giant_gen.py): 땅 뒤에 우뚝 선 화면 여러 개 높이의 구조물
#   (이름, 가운데 x, 밑동 y, 배율, 가로 패럴랙스, 세로 패럴랙스). 카메라보다 느리게 움직여 멀리 있는 느낌.
#   너무 커서 한 화면에 다 안 들어온다: 땅에서는 감긴 눈이 있는 몸통, 맨 위에 오르면 하늘의 틈과 거대한 눈이 보이게 맞춤
GIANTS = {
    'cloud_b': [('spire_tall', 1600, -650, 2, 0.3, 0.12)],   # 2px 도트, 약 680x2370px (화면 3.3배): 탑 3조각 이어 붙임
                                                             #   먼 하늘(0.25)과 섬(0.45) 사이 배경 레이어. 세로로 거의 안 움직여
                                                             #   늘 눈·촉수가 감긴 몸통이 보이게 밑동을 낮춤
}

_meta, _img = {}, {}


def meta(name):
    if name not in _meta:
        with open(os.path.join(DIR, name + '.json'), encoding='utf-8') as f:
            _meta[name] = json.load(f)
    return _meta[name]


def image(name):
    if name not in _img:
        from pico2d import load_image
        _img[name] = load_image(os.path.join(DIR, meta(name)['image']))
    return _img[name]


class Placed:
    def __init__(self, name, left, bottom, mirror):
        self.name, self.left, self.bottom, self.mirror = name, left, bottom, mirror   # 틀 상자 왼쪽·바닥 (월드 px)

    def walks(self):
        m = meta(self.name)
        for x0, x1, y in m['walks']:
            if self.mirror:
                x0, x1 = m['box_w'] - x1, m['box_w'] - x0
            yield self.left + x0, self.left + x1, self.bottom + y

    def draw(self, front=False):
        """front: 앞에 그릴 줄(난간)만 주인공 위에 한 번 더 그린다"""
        m = meta(self.name)
        img = image(self.name)
        # 그림 왼쪽 = 상자 왼쪽 - box_left (뒤집으면 그림 오른쪽 여백이 왼쪽으로)
        pad_r = img.w - m['box_left'] - m['box_w']
        x = self.left - (pad_r if self.mirror else m['box_left'])
        y = self.bottom - m['box_bottom']
        if not camera.visible(x, x + img.w, bottom=y, top=y + img.h):
            return
        sx = ambient.even(x - camera.offset)
        sy = ambient.even(y - camera.offset_y)
        bands = [(m['box_bottom'] + a, m['box_bottom'] + b) for a, b in m.get('front', [])] if front else [(0, img.h)]
        for b0, b1 in bands:                         # 그림 아래에서 b0..b1 px 줄
            b1 = min(b1, img.h)
            h = b1 - b0
            if self.mirror:
                img.clip_composite_draw(0, b0, img.w, h, 0, 'h', sx + img.w / 2, sy + b0 + h / 2, img.w, h)
            else:
                img.clip_draw(0, b0, img.w, h, sx + img.w / 2, sy + b0 + h / 2)


def place(map_name, terrain, mirror):
    """지도에 정한 구조물을 세우고 밟는 면을 지형에 더한다. Placed 목록을 돌려준다"""
    out = []
    for name, left in PLACEMENTS.get(map_name, []):
        if not os.path.exists(os.path.join(DIR, name + '.json')):
            continue
        w = meta(name)['box_w']
        if mirror:
            left = terrain.width - left - w
        bottom = terrain.ground_top(left, left + w)
        p = Placed(name, left, bottom, mirror)
        for x1, x2, y in p.walks():
            terrain.platforms.append((x1, x2, y))
            terrain.structure_tops.add((x1, x2, y))
        out.append(p)
    return out


class Front:
    """큰 구조물의 앞 줄(난간)을 주인공·적 위에 그린다 (dream_mode 가 EFFECT 레이어에 하나 둔다)"""

    def __init__(self, room):
        self.room = room

    def update(self):
        pass

    def draw(self):
        for s in getattr(self.room, 'structures', []):
            s.draw(front=True)


class Giant:
    """거대 배경 구조물: 가로·세로 모두 카메라보다 느리게 (멀리 있는 느낌)"""

    def __init__(self, name, cx, base, scale, par, par_y, mirror, width):
        self.img_name = f'giant_{name}.png'
        self.cx = width - cx if mirror else cx
        self.base, self.scale, self.par, self.par_y, self.mirror = base, scale, par, par_y, mirror

    def draw(self):
        from pico2d import load_image
        if self.img_name not in _img:
            _img[self.img_name] = load_image(os.path.join(DIR, self.img_name))
        img = _img[self.img_name]
        w, h = img.w * self.scale, img.h * self.scale
        W = config.SCREEN_W
        # 카메라 가운데가 cx 에 오면 화면 가운데. 멀어질수록 par 만큼만 밀려난다
        sx = W / 2 + (self.cx - (camera.offset + W / 2)) * self.par - w / 2
        sy = self.base - camera.offset_y * self.par_y
        if sx + w < 0 or sx > W or sy > config.SCREEN_H or sy + h < 0:
            return
        sx, sy = ambient.even(sx), ambient.even(sy)
        if self.mirror:
            img.clip_composite_draw(0, 0, img.w, img.h, 0, 'h', sx + w / 2, sy + h / 2, w, h)
        else:
            img.draw_to_origin(sx, sy, w, h)


def giants(map_name, mirror, width):
    return [Giant(n, cx, base, sc, par, py, mirror, width) for n, cx, base, sc, par, py in GIANTS.get(map_name, [])
            if os.path.exists(os.path.join(DIR, f'giant_{n}.png'))]
