# 그림자: HIDE (피격 불가) -> CHASE (5초, 공중으로 날아서 추격) -> VANISH -> 다른 면에서 HIDE
import math
import random

import config
from objects.enemy import Enemy
from objects.ui import fill_circle, fill_rect

C = config.SHADOW


class Shadow(Enemy):
    MAX_HP = C['hp']
    SHARDS = C['shards']
    W, H = C['w'], C['h']

    def __init__(self, x, surface, terrain, nightmare, target):
        super().__init__(x, surface, terrain, nightmare, target)
        self.min_x, self.max_x = 60, terrain.width - 60      # 유령이라 지형에 묶이지 않음
        self.set_state('HIDE')

    def dist_to_target(self):
        return math.hypot(self.target.x - self.x, self.target.y - self.y)

    def think(self, dt):
        t = self.target
        if self.state == 'HIDE':
            if self.timer >= C['hide_min'] and not t.is_dead and self.dist_to_target() < C['detect']:
                self.set_state('CHASE')
        elif self.state == 'CHASE':
            dx, dy = t.x - self.x, t.y - self.y
            d = math.hypot(dx, dy)
            if d > 5:
                step = C['chase_speed'] * self.speed_mult * dt
                if abs(dx) > 5:
                    self.face = 1 if dx > 0 else -1
                self.move(dx / d * step)
                self.y = max(self.terrain.floor_y, self.y + dy / d * step)
            if self.timer >= C['chase_time']:
                self.set_state('VANISH')
        elif self.state == 'VANISH':
            if self.timer >= C['vanish_time']:
                self.relocate()
                self.set_state('HIDE')

    def relocate(self):
        # 플레이어에게서 400~700 떨어진 곳(갈 수 있는 쪽)의 지면 위에 재등장
        sides = [s for s in (-1, 1) if self.min_x <= self.target.x + s * 400 <= self.max_x]
        side = random.choice(sides) if sides else (1 if self.target.x < self.max_x / 2 else -1)
        x = self.target.x + side * random.uniform(400, 700)
        self.x = max(self.min_x, min(self.max_x, x))
        self.y = self.terrain.ground_top(self.x - self.W / 2, self.x + self.W / 2)

    def hittable(self):
        return self.state == 'CHASE'

    def is_dangerous(self):
        return self.state == 'CHASE'

    def draw(self):
        x, y, f = self.x, self.y, self.face
        if self.state == 'HIDE':
            a = 45
        elif self.state == 'VANISH':
            a = int(220 * max(0.0, 1 - self.timer / C['vanish_time']))
        else:
            a = 220
        body = (255, 90, 110) if self.flash > 0 else (35, 20, 55)
        wob = math.sin(self.timer * 6) * 3
        fill_rect(x - 22, y, x + 22, y + 70 + wob, body, a)
        fill_circle(x, y + 72 + wob, 22, body, a)
        for i in range(4):               # 흐물거리는 아랫단
            fill_circle(x - 18 + i * 12, y + 2, 7, body, a)
        eye_a = 255 if self.state != 'VANISH' else a
        fill_circle(x + f * 6 - 6, y + 76 + wob, 4, (255, 230, 90), eye_a)
        fill_circle(x + f * 6 + 6, y + 76 + wob, 4, (255, 230, 90), eye_a)
        if self.state == 'CHASE':
            self.draw_hp_bar()
