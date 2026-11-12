# 꿈 방 4종 + 현실 방 (모두 도형으로 그린 임시 배경)
# 꿈 방은 화면보다 넓고 카메라가 따라간다. 하늘 장식은 패럴랙스, 바닥 위 소품은 월드 좌표.
# 지형(블록/발판)은 방에 들어갈 때마다 새로 생성된다 (objects/terrain.py).
import math
import random

from pico2d import get_time

import camera
import config
import progress
from objects.terrain import PLATFORM_THICK, Terrain, generate
from objects.ui import draw_shard_icon, draw_text, fill_circle, fill_rect, line, line_rect

W, H = config.SCREEN_W, config.SCREEN_H

ROOMS = [
    {'name': '구름 정원', 'width': 3200, 'sky': (150, 185, 235), 'floor': (235, 240, 255),
     'edge': (200, 210, 240), 'floor_y': 120, 'deco': 'cloud',
     'block': (205, 215, 245), 'plat': (255, 255, 255)},
    {'name': '별빛 도서관', 'width': 3800, 'sky': (35, 35, 85), 'floor': (95, 65, 55),
     'edge': (140, 100, 80), 'floor_y': 140, 'deco': 'star',
     'block': (110, 75, 60), 'plat': (165, 115, 75)},
    {'name': '시계탑 복도', 'width': 3500, 'sky': (110, 90, 135), 'floor': (70, 60, 85),
     'edge': (150, 130, 170), 'floor_y': 100, 'deco': 'pillar',
     'block': (95, 80, 115), 'plat': (180, 160, 205)},
    {'name': '물 위의 침실', 'width': 4000, 'sky': (60, 120, 145), 'floor': (40, 80, 120),
     'edge': (120, 190, 220), 'floor_y': 130, 'deco': 'wave',
     'block': (70, 110, 150), 'plat': (235, 235, 250)},
]

PARALLAX = 0.3          # 하늘 장식이 카메라를 따라 움직이는 비율
SAFE_START = 650        # 입구 근처에는 적을 두지 않음
SPAWN_GAP = 160         # 적 사이 최소 간격


class Room:
    def __init__(self):
        self.index = 0
        self.data = ROOMS[0]
        self.exit_open = False
        self.sealed = False
        self.sky_decos = []
        self.props = []
        self.terrain = Terrain(W, 120)

    def load(self, index):
        self.index = index
        self.data = ROOMS[index]
        self.exit_open = False
        rnd = random.Random(index)
        sky_w = W + (self.width - W) * PARALLAX
        self.sky_decos = [(rnd.uniform(0, sky_w), rnd.uniform(self.floor_y + 200, H - 40), rnd.uniform(0.6, 1.4))
                          for _ in range(int(sky_w / 70))]
        # 바닥 위 소품: 일정 간격 + 약간의 흔들림
        self.props = [x + rnd.uniform(-40, 40) for x in range(250, self.width - 200, 420)]
        self.terrain = generate(self.width, self.floor_y, random.random())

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
            fill_rect(0, 0, W, H, d['sky'])
            self.draw_sky(d['deco'])
        self.draw_props(d['deco'])
        fy = self.floor_y
        x0, x1 = camera.x, camera.x + W       # 보이는 부분만 칠한다
        fill_rect(x0, 0, x1, fy, d['floor'])
        fill_rect(x0, fy - 6, x1, fy, d['edge'])
        for mx in range(int(x0 // 200) * 200, int(x1) + 200, 200):   # 바닥 무늬 (스크롤 체감용)
            line(mx, fy - 20, mx + 60, fy - 20, d['edge'])
        self.draw_terrain()
        self.draw_door()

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

    # ---------- 하늘 (화면 좌표, 패럴랙스) ----------
    def draw_sky(self, kind):
        t = get_time()
        shift = camera.x * PARALLAX
        for i, (sx, y, s) in enumerate(self.sky_decos):
            x = sx - shift
            if x < -120 or x > W + 120:
                continue
            if kind == 'cloud':
                x += math.sin(t * 0.3 + i) * 15
                for dx, dy, r in ((-25, 0, 18), (0, 8, 24), (25, 0, 18)):
                    fill_circle(x + dx * s, y + dy * s, r * s, (255, 255, 255), 200)
            elif kind == 'star':
                a = int(150 + 100 * math.sin(t * 2 + i))
                fill_circle(x, y, 2 + s * 2, (255, 240, 170), a)
            elif kind == 'pillar':
                if i % 4 == 0:
                    fill_circle(x, y, 10 * s, (200, 180, 220), 90)       # 떠다니는 톱니
            elif kind == 'wave':
                fill_circle(x, y, 3 * s, (200, 240, 255), 120)          # 물방울

    # ---------- 바닥 위 소품 (월드 좌표) ----------
    def draw_props(self, kind):
        t = get_time()
        fy = self.floor_y
        for i, px in enumerate(self.props):
            if not camera.visible(px - 100, px + 300):
                continue
            if kind == 'cloud':
                fill_rect(px - 6, fy, px + 6, fy + 90, (190, 200, 230))       # 구름 기둥
                for dx, dy, r in ((-30, 95, 26), (0, 110, 32), (30, 95, 26)):
                    fill_circle(px + dx, fy + dy, r, (250, 250, 255))
            elif kind == 'star':
                fill_rect(px, fy, px + 50, fy + 180, (70, 45, 40))           # 책장
                for k in range(4):
                    fill_rect(px + 5, fy + 10 + k * 42, px + 45, fy + 40 + k * 42,
                              ((150, 60, 60), (60, 110, 150), (160, 140, 60), (80, 140, 90))[(k + i) % 4])
            elif kind == 'pillar':
                fill_rect(px, fy, px + 40, H, (130, 110, 155))                # 기둥
                fill_rect(px - 8, H - 30, px + 48, H - 15, (160, 140, 185))
                if i % 3 == 1:                                                # 큰 시계
                    cx, cy = px + 210, H - 190
                    fill_circle(cx, cy, 60, (230, 220, 200))
                    ang = -t * 0.8 + i
                    line(cx, cy, cx + 48 * math.cos(ang), cy + 48 * math.sin(ang), (40, 30, 50))
                    line(cx, cy, cx + 30 * math.cos(ang / 12), cy + 30 * math.sin(ang / 12), (40, 30, 50))
            elif kind == 'wave':
                fill_rect(px - 50, fy, px + 50, fy + 40, (230, 230, 240))     # 떠다니는 침대
                fill_rect(px - 50, fy + 40, px - 20, fy + 55, (255, 255, 255))
                fill_rect(px - 15, fy + 35, px + 50, fy + 50, (130, 170, 235))
        if kind == 'wave':                                                    # 물결
            x0 = int(camera.x // 40) * 40
            for k in range(4):
                wy = fy - 30 - k * 18
                for wx in range(x0, int(camera.x + W) + 40, 40):
                    oy = math.sin(t * 2 + wx * 0.03 + k) * 4
                    line(wx, wy + oy, wx + 25, wy + oy, (170, 220, 240))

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
REALITY_FLOOR = 140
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
        fill_rect(0, 0, W, H, (215, 200, 180))                     # 벽
        fill_rect(0, fy, W, fy + 30, (185, 160, 135))               # 걸레받이
        fill_rect(0, 0, W, fy, (150, 110, 80))                      # 마루
        for x in range(0, W, 90):
            line(x, 0, x + 30, fy, (130, 95, 70))
        # 창문 + 달
        fill_rect(560, 380, 760, 590, (40, 50, 100))
        fill_circle(700, 530, 30, (255, 245, 200))
        fill_circle(712, 540, 26, (40, 50, 100))
        line_rect(560, 380, 760, 590, (240, 230, 220))
        line(660, 380, 660, 590, (240, 230, 220))
        # 침대
        fill_rect(BED_X - 130, fy, BED_X + 130, fy + 70, (120, 80, 60))
        fill_rect(BED_X - 130, fy + 70, BED_X + 130, fy + 95, (250, 250, 255))
        fill_rect(BED_X - 40, fy + 60, BED_X + 130, fy + 100, (130, 170, 235))   # 이불
        fill_rect(BED_X - 120, fy + 95, BED_X - 60, fy + 115, (255, 255, 255))  # 베개
        fill_rect(BED_X - 140, fy, BED_X - 125, fy + 160, (100, 65, 50))
        # 상점 (꿈 조각 교환소)
        fill_rect(SHOP_X - 110, fy, SHOP_X + 110, fy + 100, (110, 80, 140))
        fill_rect(SHOP_X - 120, fy + 100, SHOP_X + 120, fy + 112, (150, 120, 180))
        fill_circle(SHOP_X, fy + 150, 28, (240, 220, 255))           # 점원(꿈 요정)
        fill_circle(SHOP_X - 9, fy + 154, 3, (60, 40, 80))
        fill_circle(SHOP_X + 9, fy + 154, 3, (60, 40, 80))
        fill_rect(SHOP_X - 80, fy + 200, SHOP_X + 80, fy + 236, (90, 60, 120))
        draw_text('꿈 조각 교환소', SHOP_X, fy + 218, 18, (255, 240, 255), 'center')

        # 상호작용 안내
        if self.near_bed:
            draw_text('SPACE: 잠들기', BED_X, fy + 190, 22, (60, 40, 90), 'center')
        if self.near_shop:
            draw_text('Z: 영구 강화', SHOP_X, fy + 265, 22, (60, 40, 90), 'center')

        # 상태
        draw_shard_icon(40, H - 40, 9)
        draw_text(f'꿈 조각 {progress.shards}', 60, H - 40, 24, (50, 40, 70))
        draw_text(f'최대 체력 {progress.max_hp()}   공격력 {progress.attack()}', 30, H - 78, 18, (70, 60, 90))
        draw_text('현실', W - 30, H - 40, 24, (70, 60, 90), 'right')
        draw_text('←→ 이동   ↑/C 점프   SPACE 잠들기(침대)   Z 상점(교환소)   ESC 일시정지',
                  W / 2, 18, 15, (240, 230, 220), 'center')
