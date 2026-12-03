# 현실 집 배경을 살아 있게 (2026-12-03): 그림 한 장(reality_house.png) 위에 겹쳐 그리는 움직임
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

    def draw(self):
        t = get_time()
        tw = load_fx('effects/reality/twinkle')
        for (x, y), ph, sp in zip(STARS, self.star_phase, self.star_speed):
            i = int((t * sp + ph) * tw.fps) % len(tw.frames)
            gx, gy = g(x, y)
            draw_frame(tw, i, gx, gy, k=K)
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
        self.draw_shooting_star(t)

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
