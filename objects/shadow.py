# 그림자: HIDE (피격 불가) -> CHASE (5초) -> VANISH -> 다른 곳에서 HIDE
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

    def __init__(self, x, floor_y, nightmare, target):
        super().__init__(x, floor_y, nightmare, target)
        self.set_state('HIDE')

    def think(self, dt):
        t = self.target
        if self.state == 'HIDE':
            if self.timer >= C['hide_min'] and not t.is_dead and abs(t.x - self.x) < C['detect']:
                self.set_state('CHASE')
        elif self.state == 'CHASE':
            if abs(t.x - self.x) > 5:
                self.face = 1 if t.x > self.x else -1
                self.move(self.face * C['chase_speed'] * self.speed_mult * dt)
            if self.timer >= C['chase_time']:
                self.set_state('VANISH')
        elif self.state == 'VANISH':
            if self.timer >= C['vanish_time']:
                self.relocate()
                self.set_state('HIDE')

    def relocate(self):
        # 플레이어에게서 400~700 떨어진 곳(갈 수 있는 쪽)에 재등장
        sides = [s for s in (-1, 1) if self.min_x <= self.target.x + s * 400 <= self.max_x]
        side = random.choice(sides) if sides else (1 if self.target.x < self.max_x / 2 else -1)
        x = self.target.x + side * random.uniform(400, 700)
        self.x = max(self.min_x, min(self.max_x, x))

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
