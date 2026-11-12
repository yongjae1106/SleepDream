# 꿈 조각: 튀어나왔다가 지형(바닥/블록/발판)에 떨어지고, 가까우면 플레이어에게 빨려온다
import math
import random

import game_framework
from objects.ui import draw_shard_icon

GRAVITY = 1400
MAGNET_RANGE = 220
MAGNET_SPEED = 650
RADIUS = 10


class Shard:
    def __init__(self, x, y, terrain, target, on_collect):
        self.x, self.y = x, y               # y = 조각 아래쪽
        self.terrain = terrain
        self.vx = random.uniform(-220, 220)
        self.vy = random.uniform(300, 520)
        self.target = target
        self.on_collect = on_collect
        self.age = 0.0
        self.landed = False
        self.collected = False

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        tx, ty = self.target.x, self.target.y + 35
        dist = math.hypot(tx - self.x, ty - self.y)
        if self.age > 0.5 and dist < MAGNET_RANGE and not self.target.is_dead:
            k = MAGNET_SPEED * dt / max(dist, 1)
            self.x += (tx - self.x) * min(1.0, k)
            self.y += (ty - self.y) * min(1.0, k)
            self.landed, self.vx, self.vy = False, 0.0, 0.0   # 끌려가다 놓치면 다시 떨어짐
            return
        if self.landed:
            return
        self.vy -= GRAVITY * dt
        self.x = self.terrain.move_x(self.x, self.vx * dt, RADIUS, self.y)
        new_y = self.y + self.vy * dt
        top = self.terrain.land(self.x - RADIUS, self.x + RADIUS, self.y, new_y)
        if top is not None:
            self.y, self.landed = top, True
        else:
            self.y = new_y

    def get_bb(self):
        return self.x - RADIUS, self.y, self.x + RADIUS, self.y + 2 * RADIUS

    def handle_collision(self, group, other):
        if group == 'player:shard' and self.age > 0.3 and not self.collected:
            self.collected = True
            self.on_collect(self)

    def draw(self):
        bob = math.sin(self.age * 5) * 2 if self.landed else 0
        draw_shard_icon(self.x, self.y + RADIUS + bob, 7)
