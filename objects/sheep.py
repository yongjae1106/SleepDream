# 졸린 양: WANDER -> (WINDUP) -> CHARGE -> TIRED
import math
import random

import config
from objects.enemy import Enemy
from objects.ui import draw_text, fill_circle, fill_rect

C = config.SHEEP


class Sheep(Enemy):
    MAX_HP = C['hp']
    SHARDS = C['shards']
    W, H = C['w'], C['h']

    def __init__(self, x, surface, terrain, nightmare, target):
        super().__init__(x, surface, terrain, nightmare, target)
        self.walk_dir = random.choice((-1, 1))
        self.next_turn = random.uniform(1.5, 3.0)
        self.anim = random.random() * 10
        self.set_state('WANDER')

    def think(self, dt):
        t = self.target
        self.anim += dt
        if self.state == 'WANDER':
            if self.timer >= self.next_turn:
                self.walk_dir = -self.walk_dir
                self.next_turn = self.timer + random.uniform(1.5, 3.0)
            self.face = self.walk_dir
            if self.move(self.walk_dir * C['wander_speed'] * self.speed_mult * dt):
                self.walk_dir = -self.walk_dir
            if not t.is_dead and abs(t.x - self.x) < C['detect'] and self.same_level() and self.timer > 0.5:
                self.face = 1 if t.x > self.x else -1
                self.set_state('WINDUP')
        elif self.state == 'WINDUP':
            if self.timer >= C['windup'] / self.speed_mult:
                self.set_state('CHARGE')
        elif self.state == 'CHARGE':
            hit_wall = self.move(self.face * C['charge_speed'] * self.speed_mult * dt)
            if hit_wall or self.timer >= C['charge_time']:
                self.set_state('TIRED')
        elif self.state == 'TIRED':
            if self.timer >= C['tired']:
                self.set_state('WANDER')

    def is_dangerous(self):
        return self.state != 'TIRED'

    def draw(self):
        x, y, f = self.x, self.y, self.face
        if self.state == 'WINDUP':
            x += math.sin(self.timer * 60) * 3
        wool = (255, 120, 120) if self.flash > 0 else (245, 245, 250)
        if self.state == 'TIRED':
            wool = (215, 215, 225)
        leg_off = math.sin(self.anim * (25 if self.state == 'CHARGE' else 8)) * 4
        if self.state in ('TIRED', 'WINDUP'):
            leg_off = 0
        # 다리
        for i, lx in enumerate((-22, -8, 8, 22)):
            off = leg_off if i % 2 else -leg_off
            fill_rect(x + lx - 3 + off, y, x + lx + 3 + off, y + 16, (70, 70, 80))
        # 몸통 (털 뭉치)
        for cx, cy, r in ((-20, 30, 16), (0, 36, 19), (20, 30, 16), (-10, 22, 14), (12, 22, 14)):
            fill_circle(x + cx, y + cy, r, wool)
        # 머리
        hx, hy = x + f * 36, y + 32
        fill_circle(hx, hy, 12, (80, 80, 95))
        eye = (255, 60, 60) if self.state in ('WINDUP', 'CHARGE') else (240, 240, 240)
        if self.state == 'TIRED':
            fill_rect(hx + f * 3 - 3, hy + 2, hx + f * 3 + 3, hy + 3, eye)
            draw_text('z', x + 10, y + 75 + math.sin(self.timer * 3) * 4, 18, (230, 230, 255))
            draw_text('Z', x + 24, y + 92 + math.sin(self.timer * 3 + 1) * 4, 22, (230, 230, 255))
        else:
            fill_circle(hx + f * 4, hy + 3, 3, eye)
        self.draw_hp_bar()
