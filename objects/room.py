# 꿈 방 4종 + 현실 방
# 배경: ai-image-creator 로 생성 → tools/build_backgrounds.py 로 정리한 도트 이미지 (resource/backgrounds)
#   먼 배경(<bg>_far.png): 좌우 반복 타일, 카메라의 FAR_PARALLAX 배 속도로 스크롤
#   중간 장식(props/<bg>_n.png): 바닥선에 세운 소품, MID_PARALLAX 배 속도
# 바닥·블록·발판은 아직 도형. 지형은 방에 들어갈 때마다 새로 생성된다 (objects/terrain.py).
import math
import os
import random

from pico2d import get_time, load_image

import camera
import config
import progress
from objects.terrain import PLATFORM_THICK, Terrain, generate
from objects.ui import draw_text, fill_circle, fill_rect, line, line_rect

W, H = config.SCREEN_W, config.SCREEN_H

ROOMS = [
    {'name': '구름 정원', 'width': 3200, 'bg': 'cloud', 'sky': (142, 167, 250), 'floor': (235, 240, 255),
     'edge': (200, 210, 240), 'floor_y': 120, 'deco': 'cloud',
     'block': (205, 215, 245), 'plat': (255, 255, 255)},
    {'name': '별빛 도서관', 'width': 3800, 'bg': 'star', 'sky': (47, 52, 93), 'floor': (95, 65, 55),
     'edge': (140, 100, 80), 'floor_y': 140, 'deco': 'star',
     'block': (110, 75, 60), 'plat': (165, 115, 75)},
    {'name': '시계탑 복도', 'width': 3500, 'bg': 'clock', 'sky': (88, 77, 102), 'floor': (70, 60, 85),
     'edge': (150, 130, 170), 'floor_y': 100, 'deco': 'pillar',
     'block': (95, 80, 115), 'plat': (180, 160, 205)},
    {'name': '물 위의 침실', 'width': 4000, 'bg': 'water', 'sky': (28, 55, 102), 'floor': (40, 80, 120),
     'edge': (120, 190, 220), 'floor_y': 130, 'deco': 'wave',
     'block': (70, 110, 150), 'plat': (235, 235, 250)},
]

FAR_PARALLAX = 0.25     # 먼 배경 스크롤 비율
MID_PARALLAX = 0.45     # 중간 장식 스크롤 비율
MID_SCALE = 0.5         # 중간 장식은 절반 크기 (6px 도트 -> 3px, 정수 배율이라 균일)
MID_OPACITY = 0.7       # 먼 배경에 살짝 섞여 뒤로 물러나 보이게
MID_GAP = (60, 220)     # 중간 장식 사이 간격 (축소 후 기준)
SAFE_START = 650        # 입구 근처에는 적을 두지 않음
SPAWN_GAP = 160         # 적 사이 최소 간격

BG_DIR = os.path.join(config.RESOURCE_DIR, 'backgrounds')
_images = {}


def bg_image(name):
    if name not in _images:
        _images[name] = load_image(os.path.join(BG_DIR, name + '.png'))
    return _images[name]


def prop_names(bg):
    d = os.path.join(BG_DIR, 'props')
    return sorted(f[:-4] for f in os.listdir(d) if f.startswith(bg + '_') and f.endswith('.png'))


class Room:
    def __init__(self):
        self.index = 0
        self.data = ROOMS[0]
        self.exit_open = False
        self.sealed = False
        self.mids = []                    # (소품 이미지 이름, 중간 레이어 좌표 x)
        self.terrain = Terrain(W, 120)

    def load(self, index):
        self.index = index
        self.data = ROOMS[index]
        self.exit_open = False
        self.terrain = generate(self.width, self.floor_y, random.random())
        # 중간 장식: 이 레이어가 실제로 스크롤되는 길이만큼 소품을 섞어서 늘어놓는다
        rnd = random.Random()
        names = prop_names(self.data['bg'])
        mid_len = W + (self.width - W) * MID_PARALLAX
        self.mids, x = [], rnd.uniform(40, 200)
        while x < mid_len + 200:
            name = 'props/' + rnd.choice(names)
            w = int(bg_image(name).w * MID_SCALE)
            self.mids.append((name, x + w / 2))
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
        return self.width - 45

    @property
    def exit_trigger_x(self):
        return self.width - 70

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
        fy = self.floor_y
        x0, x1 = camera.x, camera.x + W       # 보이는 부분만 칠한다
        fill_rect(x0, 0, x1, fy, d['floor'])
        fill_rect(x0, fy - 6, x1, fy, d['edge'])
        for mx in range(int(x0 // 200) * 200, int(x1) + 200, 200):   # 바닥 무늬 (스크롤 체감용)
            line(mx, fy - 20, mx + 60, fy - 20, d['edge'])
        self.draw_terrain()
        self.draw_door()

    def draw_far(self):
        img = bg_image(self.data['bg'] + '_far')
        x = -(int(camera.x * FAR_PARALLAX) % img.w)
        while x < W:
            img.draw_to_origin(x, 0)                # 아래쪽을 화면 바닥에 맞춤 (아랫부분은 바닥이 덮음)
            x += img.w

    def draw_mid(self):
        shift = camera.x * MID_PARALLAX
        for name, mx in self.mids:
            img = bg_image(name)
            w, h = int(img.w * MID_SCALE), int(img.h * MID_SCALE)
            sx = int(mx - shift - w / 2)
            if sx + w < 0 or sx > W:
                continue
            img.opacify(MID_OPACITY)
            img.draw_to_origin(sx, self.floor_y - 2, w, h)
            img.opacify(1.0)

    def draw_terrain(self):
        d = self.data
        for x1, x2, top in self.terrain.blocks:
            if not camera.visible(x1, x2):
                continue
            fill_rect(x1, 0, x2, top, d['block'])
            fill_rect(x1, top - 8, x2, top, d['edge'])
            line_rect(x1, 0, x2, top, (0, 0, 0), 60)
        for x1, x2, y in self.terrain.platforms:
            if not camera.visible(x1, x2):
                continue
            if d['deco'] == 'cloud':          # 구름 발판
                for cx in range(int(x1) + 15, int(x2) - 5, 30):
                    fill_circle(cx, y - 8, 14, d['plat'], 230)
            else:
                fill_rect(x1, y - PLATFORM_THICK, x2, y, d['plat'])
                fill_rect(x1, y - 4, x2, y, d['edge'])
                line_rect(x1, y - PLATFORM_THICK, x2, y, (0, 0, 0), 70)

    def draw_door(self):
        fy = self.floor_y
        x1, x2 = self.door_x - 30, self.door_x + 30
        if self.sealed:
            fill_rect(x1, fy, x2, fy + 130, (110, 0, 10))
            line(x1, fy, x2, fy + 130, (255, 60, 60))
            line(x1, fy + 130, x2, fy, (255, 60, 60))
        elif self.exit_open:
            glow = int(180 + 70 * math.sin(get_time() * 5))
            fill_rect(x1 - 6, fy, x2 + 6, fy + 136, (255, 240, 180), 90)
            fill_rect(x1, fy, x2, fy + 130, (255, 245, 200), glow)
            draw_text('→', self.door_x, fy + 160, 28, (255, 250, 210), 'center')
        else:
            fill_rect(x1, fy, x2, fy + 130, (60, 50, 80))
            fill_circle(x1 + 10, fy + 65, 4, (200, 180, 120))
        line_rect(x1, fy, x2, fy + 130, (20, 15, 30))



# ---------- 현실 (한 화면, 카메라 고정) ----------
REALITY_FLOOR = 150     # reality_bg.png 의 걸레받이(화면 아래 200px) 바로 앞 바닥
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
        bed.draw_to_origin(BED_X - bed.w // 2, fy - 4)
        shop.draw_to_origin(SHOP_X - shop.w // 2, fy - 4)

        # 상호작용 안내
        if self.near_bed:
            draw_text('SPACE: 잠들기', BED_X, fy + bed.h + 22, 22, (60, 40, 90), 'center')
        if self.near_shop:
            draw_text('Z: 영구 강화', SHOP_X, fy + shop.h + 22, 22, (60, 40, 90), 'center')

        # 상태
        fill_rect(16, H - 98, 330, H - 18, (40, 30, 55), 150)
        draw_text(f'꿈 조각 {progress.shards}', 32, H - 40, 24, (240, 235, 255))
        draw_text(f'최대 체력 {progress.max_hp()}   공격력 {progress.attack()}', 32, H - 76, 18, (220, 210, 240))
        draw_text('←→ 이동   ↑/C 점프   SPACE 잠들기(침대)   Z 상점(교환소)   ESC 일시정지',
                  W / 2, 18, 15, (250, 240, 225), 'center')
