# 현실 집 배경을 살아 있게 (2026-12-03): 층으로 나눈 배경(tools/reality_layers.py) 사이사이에 그리는 움직임
#   하늘 -> 별·별똥별 -> 흘러가는 구름 -> 등대 빛줄기 -> 집·마을·땅 -> 반딧불·불빛
#   반짝이는 별 (pixelfx nature/twinkle-star), 반딧불 (pixelfx critters/firefly) -> resource/effects/reality
#   등대·등불·창의 일렁이는 불빛 (반투명 빛 덩어리), 가끔 지나가는 별똥별
#   자리는 그림에서 잰 값 (그림 좌표: 왼쪽 위 0 -> 게임 좌표로 바꿔 씀)
import math
import random

from pico2d import get_time

import config
from objects.fx_sprite import draw_frame, load as load_fx
from objects.ui import fill_ellipse, fill_rect

H = config.SCREEN_H
K = 2                                   # pixelfx 1px -> 게임 2px
CLOUD_SPEED = 9                         # 구름 흐르는 속도 (px/s)
SEA = (966, 394, 1280, 506)             # 바다 (그림 좌표, tools/reality_layers.py 와 같게)

# 하늘의 어두운 곳 (그림에서 고른 자리, 그림 좌표)
STARS = [(62, 26), (74, 150), (190, 186), (194, 10), (382, 62), (534, 18), (698, 18), (818, 42), (946, 38),
         (1026, 122), (1054, 10), (1206, 34), (1262, 190)]
# 반딧불이 맴도는 곳: (가운데 x, 가운데 y, 가로 반경, 세로 반경) 그림 좌표 — 바다 위, 양쪽 울타리 풀밭
FIREFLY_AREAS = [(1110, 470, 140, 40), (1110, 470, 140, 40), (95, 560, 85, 30), (1160, 565, 100, 25), (1040, 555, 60, 25)]
# 일렁이는 불빛: (x, y, 반경, 색, 세기) 그림 좌표
LIGHTS = [
    (262, 80, 50, (255, 190, 110), 60),     # 등대 등
    (572, 210, 70, (255, 170, 90), 40),     # 2층 등불
    (708, 428, 64, (255, 170, 90), 40),     # 1층 등불
    (866, 515, 52, (255, 180, 100), 34),    # 1층 창
    (248, 163, 26, (255, 180, 100), 30),    # 등대 창
]


def g(x, y):
    """그림 좌표 -> 게임 좌표 (아래가 0)"""
    return x, H - y


class RealityAmbient:
    def __init__(self):
        rnd = random.Random(11)
        self.star_phase = [rnd.uniform(0, 10) for _ in STARS]
        self.star_speed = [rnd.uniform(0.7, 1.2) for _ in STARS]
        self.flies = [(area, rnd.uniform(0, 100), rnd.uniform(0.15, 0.3), rnd.uniform(0, 10)) for area in FIREFLY_AREAS]
        self.shoot_at = get_time() + rnd.uniform(4, 8)
        self.rnd = rnd

    def update(self):
        pass

    def draw_sky(self):
        """하늘 층 위·구름 아래: 반짝이는 별, 별똥별"""
        t = get_time()
        tw = load_fx('effects/reality/twinkle')
        for (x, y), ph, sp in zip(STARS, self.star_phase, self.star_speed):
            i = int((t * sp + ph) * tw.fps) % len(tw.frames)
            gx, gy = g(x, y)
            draw_frame(tw, i, gx, gy, k=K)
        self.draw_shooting_star(t)

    def draw_clouds(self):
        """구름 층을 천천히 왼쪽으로 흘린다 (화면 폭으로 되감아 이어 붙임)"""
        from objects.room import bg_image
        img = bg_image('reality_clouds')
        x = -int(get_time() * CLOUD_SPEED) % img.w // 2 * 2
        img.draw_to_origin(x - img.w, 0)
        img.draw_to_origin(x, 0)

    def draw_beam(self):
        """등대 빛줄기: 천천히 밝아졌다 어두워짐"""
        from objects.room import bg_image
        img = bg_image('reality_beam')
        t = get_time()
        img.opacify(0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 1.6)))
        img.draw_to_origin(0, 0)
        img.opacify(1.0)

    def draw_sea(self):
        """바다 물결: 물 도트(reality_sea.png)를 2px 줄마다 좌우로 조금씩 밀어서 그린다 (줄마다 박자가 달라 일렁임).
        그리는 칸은 바다 사각형 안으로만 (밀린 만큼 원본에서 옆을 가져온다)"""
        from objects.room import bg_image
        img = bg_image('reality_sea')
        t = get_time()
        x1, y1, x2, y2 = SEA
        w, h = img.w, img.h
        for row in range(0, h, 2):
            y = y1 + row                                       # 그림 좌표 (위가 0)
            depth = row / h                                    # 아래(가까운 물)일수록 크게
            dx = int(round((1 + 2 * depth) * math.sin(t * 1.3 + row * 0.21) + math.sin(t * 2.9 + row * 0.53))) * 2
            sx, dw = (dx, w - dx) if dx >= 0 else (0, w + dx)
            dest_x = x1 if dx >= 0 else x1 - dx
            img.clip_draw_to_origin(sx, h - row - 2, dw, 2, dest_x, H - y - 2)
        # 달빛 반사 위 반짝임: 짧게 켜졌다 꺼지는 점 (자리는 1.2초마다 바뀜)
        for i in range(6):
            n = int(t / 1.2 + i * 0.37)
            rnd = random.Random(n * 31 + i)
            u = (t / 1.2 + i * 0.37) % 1.0
            if u > 0.35:
                continue
            gx = int(rnd.uniform(1170, 1250)) // 2 * 2
            gy = H - int(rnd.uniform(404, 470)) // 2 * 2
            fill_rect(gx, gy, gx + 2, gy + 2, (255, 250, 225), int(255 * (1 - u / 0.35)))
            if u < 0.12:
                fill_rect(gx - 2, gy, gx + 4, gy + 2, (230, 235, 255), 120)

    def draw_front(self):
        """집 위: 반딧불, 일렁이는 불빛"""
        t = get_time()
        ff = load_fx('effects/reality/firefly')
        for (cx, cy, rx, ry), ph, sp, ph2 in self.flies:
            # 넓은 고리를 천천히 돌면서 (그 위에서 시트 자체가 작게 맴돌고 빛난다)
            a = t * sp + ph
            x = cx + rx * math.sin(a) * math.cos(a * 0.37 + ph2)
            y = cy + ry * math.sin(a * 1.3 + ph2)
            i = int((t + ph2) * ff.fps) % len(ff.frames)
            gx, gy = g(x, y)
            draw_frame(ff, i, gx, gy, k=K)
        for x, y, r, col, a in LIGHTS:
            fl = 0.75 + 0.15 * math.sin(t * 2.3 + x) + 0.1 * math.sin(t * 7.1 + y)   # 촛불처럼 일렁임
            gx, gy = g(x, y)
            R = r * (0.95 + 0.08 * fl)
            for k in range(5):                                  # 다섯 겹: 가운데로 갈수록 밝게 (계단진 부드러운 빛)
                rr = int(R * (1 - k * 0.18)) // 2 * 2
                fill_ellipse(gx, gy, rr, rr, col, int(a * fl * 0.3))

    def draw_shooting_star(self, t):
        """6~12초마다 하늘 위쪽을 비스듬히 지나가는 별똥별 (0.7초)"""
        if t >= self.shoot_at + 0.7:
            self.shoot_at = t + self.rnd.uniform(6, 12)
            self.shoot_from = (self.rnd.uniform(300, 1150), self.rnd.uniform(8, 60))
        if t < self.shoot_at:
            return
        if not hasattr(self, 'shoot_from'):
            self.shoot_from = (self.rnd.uniform(300, 1150), self.rnd.uniform(8, 60))
        u = (t - self.shoot_at) / 0.7
        x0, y0 = self.shoot_from
        hx, hy = x0 - 260 * u, y0 + 90 * u                     # 오른쪽 위 -> 왼쪽 아래
        fade = 1 - u
        for k in range(14):                                     # 꼬리: 머리에서 멀어질수록 흐리게
            px, py = hx + k * 8, hy - k * 8 * 90 / 260
            gx, gy = g(px, py)
            gx, gy = int(gx) // 2 * 2, int(gy) // 2 * 2
            a = int(255 * fade * (1 - k / 14))
            fill_rect(gx, gy, gx + (4 if k < 2 else 2), gy + 2, (255, 250, 230) if k < 3 else (200, 190, 255), a)
