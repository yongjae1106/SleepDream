# 꿈 방 4종 + 현실 방
# 배경: ai-image-creator 로 생성 → tools/build_backgrounds.py 로 정리한 도트 이미지 (resource/backgrounds)
#   먼 배경(<bg>_far.png): 좌우 반복 타일, 카메라의 FAR_PARALLAX 배 속도로 스크롤
#   중간 장식(props/<bg>_n.png): 바닥선에 세운 소품, MID_PARALLAX 배 속도
# 바닥·블록·발판·문: tools/build_tiles.py 로 정리한 도트 타일 (resource/tiles).
# 지형은 방에 들어갈 때마다 새로 생성된다 (objects/terrain.py).
import math
import os
import random

from pico2d import get_time, load_image

import camera
import config
import progress
from objects import ambient
from objects.terrain import Terrain, generate
from objects.ui import draw_shard_icon, draw_text, fill_rect, nine

W, H = config.SCREEN_W, config.SCREEN_H

ROOMS = [
    {'name': '구름 정원', 'width': 3200, 'bg': 'cloud', 'sky': (131, 155, 243), 'floor': (235, 240, 255),
     'edge': (200, 210, 240), 'floor_y': 120, 'deco': 'cloud',
     'block': (205, 215, 245), 'plat': (255, 255, 255)},
    {'name': '별빛 도서관', 'width': 3800, 'bg': 'star', 'sky': (32, 45, 93), 'floor': (95, 65, 55),
     'edge': (140, 100, 80), 'floor_y': 140, 'deco': 'star',
     'block': (110, 75, 60), 'plat': (165, 115, 75)},
    {'name': '시계탑 복도', 'width': 3500, 'bg': 'clock', 'sky': (98, 94, 136), 'floor': (70, 60, 85),
     'edge': (150, 130, 170), 'floor_y': 100, 'deco': 'pillar',
     'block': (95, 80, 115), 'plat': (180, 160, 205)},
    {'name': '물 위의 침실', 'width': 4000, 'bg': 'water', 'sky': (32, 51, 87), 'floor': (40, 80, 120),
     'edge': (120, 190, 220), 'floor_y': 130, 'deco': 'wave',
     'block': (70, 110, 150), 'plat': (235, 235, 250)},
]

FAR_PARALLAX = 0.25     # 먼 배경 스크롤 비율
MID_PARALLAX = 0.45     # 중간 장식 스크롤 비율
MID_SCALE = 1.0         # 중간 장식은 빌드 단계에서 먼 배경 속 오브젝트와 같은 크기·도트(2px)로 맞춤
MID_OPACITY = 0.85      # 먼 배경에 살짝 섞여 뒤로 물러나 보이게
MID_GAP = (120, 360)    # 중간 장식 사이 간격 (떠 있는 오브젝트라 듬성듬성)

# 중간 장식이 놓이는 높이: 소품 아래쪽 y 의 범위 (화면 바닥 기준 px). 먼 배경 속 같은 오브젝트가 있는 높이에 맞춤.
#   구름 정원: 섬은 구름바다 위 하늘에, 구름은 그보다 위
#   별빛 도서관: 섬은 구름층 위, 책·등불은 하늘 여기저기
#   시계탑 복도: 탑 섬은 구름층 위, 톱니바퀴·매달린 시계는 하늘 높이
#   물 위의 침실: 수평선(406) 아래 물 위. 큰 것일수록 가까우니 아래쪽에
PROP_Y = {
    'cloud_0': (240, 380), 'cloud_1': (260, 400), 'cloud_2': (300, 450), 'cloud_3': (390, 540), 'cloud_4': (420, 580),
    'star_0': (220, 340), 'star_1': (250, 400), 'star_2': (280, 520), 'star_3': (260, 500),
    'star_4': (350, 580), 'star_5': (380, 600),
    'clock_0': (180, 280), 'clock_1': (220, 330), 'clock_2': (400, 520), 'clock_3': (430, 560), 'clock_4': (420, 460),
    'water_0': (150, 230), 'water_1': (230, 320), 'water_2': (200, 330), 'water_3': (180, 340), 'water_4': (170, 260),
}
FAR_SCALE = 1.0         # 먼 배경 표시 배율
SAFE_START = 650        # 입구 근처에는 적을 두지 않음
SPAWN_GAP = 160         # 적 사이 최소 간격

BG_DIR = os.path.join(config.RESOURCE_DIR, 'backgrounds')
TILE_DIR = os.path.join(config.RESOURCE_DIR, 'tiles')
_images = {}


def bg_image(name, folder=BG_DIR):
    key = (folder, name)
    if key not in _images:
        _images[key] = load_image(os.path.join(folder, name + '.png'))
    return _images[key]


def tile_image(name):
    return bg_image(name, TILE_DIR)


def prop_names(bg):
    d = os.path.join(BG_DIR, 'props')
    return sorted(f[:-4] for f in os.listdir(d) if f.startswith(bg + '_') and f.endswith('.png'))


class Room:
    def __init__(self):
        self.index = 0
        self.data = ROOMS[0]
        self.exit_open = False
        self.sealed = False
        self.ambient = None
        self.mids = []                    # (소품 이미지 이름, 중간 레이어 좌표 x, 아래쪽 y)
        self.terrain = Terrain(W, 120)

    def load(self, index):
        self.index = index
        self.data = ROOMS[index]
        self.exit_open = False
        self.terrain = generate(self.width, self.floor_y, random.random())
        far = bg_image(self.data['bg'] + '_far')
        self.ambient = ambient.Ambient(self.data['bg'], int(far.w * FAR_SCALE), int(far.h * FAR_SCALE))
        # 중간 장식: 이 레이어가 실제로 스크롤되는 길이만큼 소품을 섞어서 늘어놓는다
        rnd = random.Random()
        names = prop_names(self.data['bg'])
        mid_len = W + (self.width - W) * MID_PARALLAX
        self.mids, x = [], rnd.uniform(40, 200)
        bag = []                                  # 섞은 목록을 한 바퀴씩 돌려서 같은 소품이 연달아 오지 않게
        while x < mid_len + 200:
            if not bag:
                last = self.mids[-1][0] if self.mids else None
                bag = names[:]
                rnd.shuffle(bag)
                if len(bag) > 1 and 'props/' + bag[-1] == last:
                    bag[0], bag[-1] = bag[-1], bag[0]
            name = 'props/' + bag.pop()
            w = int(bg_image(name).w * MID_SCALE)
            y0, y1 = PROP_Y.get(name[len('props/'):], (self.floor_y - 2, self.floor_y - 2))
            self.mids.append((name, x + w / 2, ambient.even(rnd.uniform(y0, y1))))
            x += w + rnd.uniform(*MID_GAP)

    @property
    def name(self):
        return self.data['name']

    @property
    def width(self):
        return self.data['width']

    @property
    def floor_y(self):
        return self.data['floor_y']

    @property
    def door_x(self):
        return self.width - 90

    @property
    def exit_trigger_x(self):
        return self.width - 110

    def spawn_points(self, count):
        """입구에서 떨어진 곳부터 방 끝까지 고르게 흩어진 스폰 위치"""
        lo, hi = SAFE_START, self.width - 250
        section = (hi - lo) / count
        return [lo + section * i + random.uniform(0, max(0.0, section - SPAWN_GAP)) for i in range(count)]

    def spawn_surface(self, x, enemy_w):
        """x 위치에서 적을 세울 면. 높은 곳(블록/발판)이 있으면 절반 확률로 거기에"""
        cands = [s for s in self.terrain.surfaces(enemy_w + 40) if s[0] + enemy_w / 2 <= x <= s[1] - enemy_w / 2]
        if not cands:                     # x 근처에 넓은 면이 없으면 가장 가까운 면
            cands = [min(self.terrain.surfaces(enemy_w + 40), key=lambda s: min(abs(s[0] - x), abs(s[1] - x)))]
        high = [s for s in cands if s[2] > self.floor_y]
        if high and random.random() < 0.5:
            return random.choice(high)
        low = [s for s in cands if s[2] == min(c[2] for c in cands)]
        return random.choice(low)

    def update(self):
        pass

    def draw(self):
        d = self.data
        with camera.screen_space():
            fill_rect(0, 0, W, H, d['sky'])        # 먼 배경보다 화면이 높을 때 위쪽
            self.draw_far()
            self.draw_mid()
        self.draw_ground(camera.x - 20, camera.x + W + 20, self.floor_y, origin=0)   # 바닥 (보이는 부분만)
        self.draw_terrain()
        self.draw_door()

    def draw_far(self):
        img = bg_image(self.data['bg'] + '_far')
        w, h = int(img.w * FAR_SCALE), int(img.h * FAR_SCALE)
        amb = self.ambient
        shift = ambient.even(camera.x * FAR_PARALLAX)     # 짝수 px 로 맞춰 2px 도트 격자 유지
        x = -(shift % w)
        while x < W:
            amb.draw_tile(img, x, w, h)             # 아래쪽을 화면 바닥에 맞춤 (아랫부분은 바닥이 덮음)
            amb.draw_sprites(x)                     # 반짝이는 별, 반딧불 (먼 배경에 붙어서 함께 흘러감)
            x += w

    def draw_mid(self):
        shift = camera.x * MID_PARALLAX
        for name, mx, my in self.mids:
            img = bg_image(name)
            w, h = int(img.w * MID_SCALE), int(img.h * MID_SCALE)
            sx = ambient.even(mx - shift - w / 2)
            if sx + w < 0 or sx > W:
                continue
            img.opacify(MID_OPACITY)
            img.draw_to_origin(sx, my, w, h)
            img.opacify(1.0)

    # ---------- 지형 타일 ----------
    def draw_ground(self, x1, x2, top, origin):
        """[x1, x2) 구간을 바닥(0)부터 top 까지 지면 타일로 채운다.
        지면 기둥 이미지의 위쪽(윗면 포함)부터 top 높이만큼 잘라 그리고, 가로로 반복한다.
        origin: 무늬가 시작하는 x (바닥은 0, 블록은 블록 왼쪽 끝)"""
        img = tile_image(self.data['bg'] + '_ground')
        tw, th = img.w, img.h
        h = int(min(top, th))
        o, oy = camera.offset, camera.offset_y
        x = origin + ((x1 - origin) // tw) * tw
        while x < x2:
            a, b = max(x, x1), min(x + tw, x2)
            if b > a:
                img.clip_draw_to_origin(int(a - x), th - h, int(b - a), h, int(a - o), int(top - h - oy))
            x += tw

    def draw_platform(self, x1, x2, y):
        bg = self.data['bg']
        l, m, r = tile_image(bg + '_plat_l'), tile_image(bg + '_plat_m'), tile_image(bg + '_plat_r')
        o, oy = camera.offset, camera.offset_y
        top = int(y - l.h - oy)                       # 이미지 윗면 = 발판 윗면(y)
        l.draw_to_origin(int(x1 - o), top)
        r.draw_to_origin(int(x2 - r.w - o), top)
        x, end = x1 + l.w, x2 - r.w
        while x < end:
            w = int(min(m.w, end - x))
            m.clip_draw_to_origin(0, 0, w, m.h, int(x - o), top)
            x += m.w

    def draw_terrain(self):
        for x1, x2, top in self.terrain.blocks:
            if not camera.visible(x1, x2):
                continue
            self.draw_ground(x1, x2, top, origin=x1)
            fill_rect(x1, 0, x1 + 2, top, (20, 15, 30), 140)       # 옆면 테두리로 바닥과 구분
            fill_rect(x2 - 2, 0, x2, top, (20, 15, 30), 140)
        for x1, x2, y in self.terrain.platforms:
            if camera.visible(x1, x2):
                self.draw_platform(x1, x2, y)

    def draw_door(self):
        fy = self.floor_y
        state = 'sealed' if self.sealed else 'open' if self.exit_open else 'closed'
        img = tile_image('door_' + state)
        img.draw_to_origin(int(self.door_x - img.w / 2 - camera.offset), int(fy - 2 - camera.offset_y))
        if self.exit_open:
            bob = math.sin(get_time() * 5) * 4
            draw_text('→', self.door_x, fy + img.h + 24 + bob, 28, (255, 250, 210), 'center')


# ---------- 현실 (한 화면, 카메라 고정) ----------
REALITY_FLOOR = 88      # reality_bg.png: 걸레받이 128~102px 아래 마루. 침대·상점 바닥과 같은 높이에 선다
BED_X = 220
SHOP_X = 1040
INTERACT_RANGE = 110


class RealityRoom:
    def __init__(self, player):
        self.player = player
        self.terrain = Terrain(W, REALITY_FLOOR)

    @property
    def near_bed(self):
        return abs(self.player.x - BED_X) < INTERACT_RANGE

    @property
    def near_shop(self):
        return abs(self.player.x - SHOP_X) < INTERACT_RANGE

    def update(self):
        pass

    def draw(self):
        fy = REALITY_FLOOR
        bg_image('reality_bg').draw_to_origin(0, 0)
        bed, shop = bg_image('reality_bed'), bg_image('reality_shop')
        # 왼쪽 아래 좌표를 짝수로: 배경의 2px 도트 격자와 어긋나지 않게
        bed.draw_to_origin((BED_X - bed.w // 2) // 2 * 2, fy)
        shop.draw_to_origin((SHOP_X - shop.w // 2) // 2 * 2, fy)

        # 상호작용 안내
        if self.near_bed:
            draw_text('SPACE: 잠들기', BED_X, fy + bed.h + 22, 22, (60, 40, 90), 'center')
        if self.near_shop:
            draw_text('Z: 교환소 (강화·스킬·장비)', SHOP_X, fy + shop.h + 22, 22, (60, 40, 90), 'center')

        # 상태
        nine('info', 16, H - 98, 330, H - 18, 0.9)
        draw_shard_icon(38, H - 40)
        draw_text(f'꿈 조각 {progress.shards}', 54, H - 40, 24, (240, 235, 255))
        draw_text(f'최대 체력 {progress.max_hp()}   공격력 {progress.attack()}', 32, H - 76, 18, (220, 210, 240))
        draw_text('←→ 이동   ↑/C 점프   SPACE 잠들기(침대)   Z 상점(교환소)   ESC 일시정지',
                  W / 2, 18, 15, (250, 240, 225), 'center')
