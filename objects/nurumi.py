# 보스 누르미: ENTER -> FOLLOW -> WARN(예고) -> FALL -> LAND -> RISE -> FOLLOW ...
# HP 50% 이하 RAGE: 패턴 속도 ×1.5 (예고 시간은 고정)
# 발판은 뚫고 지나가고, 바닥/블록 윗면에 찍는다.
import math

import config
import game_world
from objects.effect import Ring
from objects.enemy import Enemy
from objects.ui import fill_circle, fill_ellipse, fill_rect

C = config.NURUMI


class Nurumi(Enemy):
    MAX_HP = C['hp']
    SHARDS = 0
    W, H = C['w'], C['h']

    def __init__(self, x, terrain, nightmare, target):
        super().__init__(x, (0, terrain.width, terrain.floor_y), terrain, nightmare, target)
        self.hover_y = terrain.floor_y + C['hover']
        self.y = config.SCREEN_H + 50
        self.min_x, self.max_x = self.W / 2 + 10, terrain.width - self.W / 2 - 10
        self.set_state('ENTER')

    @property
    def rage(self):
        return self.hp <= self.MAX_HP * C['rage_ratio']

    @property
    def r(self):
        return C['rage_mult'] if self.rage else 1.0

    def think(self, dt):
        t = self.target
        if self.state == 'ENTER':
            self.y = max(self.hover_y, self.y - 300 * dt)
            if self.y == self.hover_y:
                self.set_state('FOLLOW')
        elif self.state == 'FOLLOW':
            dx = t.x - self.x
            step = C['move_speed'] * self.r * dt
            self.move(max(-step, min(step, dx)))
            if self.timer >= C['follow_time'] / self.r:
                self.set_state('WARN')
        elif self.state == 'WARN':
            if self.timer >= C['warn']:
                self.set_state('FALL')
        elif self.state == 'FALL':
            ground = self.ground_y
            self.y = max(ground, self.y - C['fall_speed'] * dt)
            if self.y == ground:
                game_world.add_object(Ring(self.x, ground + 10, (255, 200, 200), 160, 0.35),
                                      game_world.EFFECT)
                self.set_state('LAND')
        elif self.state == 'LAND':
            if self.timer >= C['ground_time'] / self.r:
                self.set_state('RISE')
        elif self.state == 'RISE':
            self.y = min(self.hover_y, self.y + C['rise_speed'] * self.r * dt)
            if self.y == self.hover_y:
                self.set_state('FOLLOW')

    @property
    def ground_y(self):
        """지금 위치 아래 찍을 면 (바닥/블록)"""
        return self.terrain.ground_top(self.x - self.W / 2 + 20, self.x + self.W / 2 - 20)

    def is_dangerous(self):
        return self.state == 'FALL' or (self.state == 'LAND' and self.timer < 0.15)

    def take_hit(self, dmg, src_x):
        self.hp -= dmg
        self.flash = 0.1
        return self.hp <= 0

    def draw(self):
        x, y = self.x, self.y
        # 바닥 그림자 (낙하 지점 예고)
        gy = self.ground_y
        height = max(0.0, y - gy)
        rx = self.W / 2 * (1 - min(0.6, height / 800))
        if self.state == 'WARN' and int(self.timer * 10) % 2 == 0:
            fill_ellipse(x, gy + 2, rx + 10, 12, (255, 40, 40), 170)
        else:
            fill_ellipse(x, gy + 2, rx, 10, (0, 0, 0), 110)

        if self.state == 'WARN':
            x += math.sin(self.timer * 70) * 4
        hw, h = self.W / 2, self.H
        if self.flash > 0:
            body = (255, 140, 150)
        elif self.rage:
            body = (120, 25, 60)
        else:
            body = (55, 40, 110)
        # 둥근 덩어리 몸통
        fill_rect(x - hw, y + 25, x + hw, y + h - 25, body)
        fill_rect(x - hw + 25, y, x + hw - 25, y + h, body)
        for cx, cy in ((-hw + 25, 25), (hw - 25, 25), (-hw + 25, h - 25), (hw - 25, h - 25)):
            fill_circle(x + cx, y + cy, 25, body)
        # 손 (누르는 손바닥)
        fill_rect(x - hw + 10, y - 6, x - hw + 60, y + 6, body)
        fill_rect(x + hw - 60, y - 6, x + hw - 10, y + 6, body)
        # 얼굴
        eye = (255, 80, 80) if self.rage else (255, 240, 150)
        fill_circle(x - 40, y + 80, 12, eye)
        fill_circle(x + 40, y + 80, 12, eye)
        fill_circle(x - 40, y + 78, 5, (20, 10, 30))
        fill_circle(x + 40, y + 78, 5, (20, 10, 30))
        fill_rect(x - 35, y + 42, x + 35, y + 50, (20, 10, 30))
