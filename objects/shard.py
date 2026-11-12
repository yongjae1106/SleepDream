# 꿈 조각: 튀어나왔다가 바닥에 떨어지고, 가까우면 플레이어에게 빨려온다
import math
import random

import game_framework
from objects.ui import draw_shard_icon

GRAVITY = 1400
MAGNET_RANGE = 220
MAGNET_SPEED = 650


class Shard:
    def __init__(self, x, y, floor_y, target, on_collect):
        self.x, self.y = x, y
        self.floor_y = floor_y + 12
        self.vx = random.uniform(-220, 220)
        self.vy = random.uniform(300, 520)
        self.target = target
        self.on_collect = on_collect
        self.age = 0.0
        self.collected = False

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        tx, ty = self.target.x, self.target.y + 45
        dist = math.hypot(tx - self.x, ty - self.y)
        if self.age > 0.5 and dist < MAGNET_RANGE and not self.target.is_dead:
            k = MAGNET_SPEED * dt / max(dist, 1)
            self.x += (tx - self.x) * min(1.0, k)
            self.y += (ty - self.y) * min(1.0, k)
            return
        self.vy -= GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y <= self.floor_y:
            self.y = self.floor_y
            self.vy = 0
            self.vx *= 0.85

    def get_bb(self):
        return self.x - 10, self.y - 10, self.x + 10, self.y + 10

    def handle_collision(self, group, other):
        if group == 'player:shard' and self.age > 0.3 and not self.collected:
            self.collected = True
            self.on_collect(self)

    def draw(self):
        bob = math.sin(self.age * 5) * 2 if self.y == self.floor_y else 0
        draw_shard_icon(self.x, self.y + bob, 7)
