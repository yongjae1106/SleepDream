# 보스 누르미: ENTER -> FOLLOW -> WARN(예고) -> FALL -> LAND -> RISE -> FOLLOW ...
#   또는 FOLLOW -> SWEEP_WARN(부들부들 + 바닥에 빨간 줄) -> SWEEP(U자로 내려와 바닥을 쓱 긁고 반대편 위로) -> FOLLOW
# HP 50% 이하 RAGE: 패턴 속도 ×1.5 (예고 시간은 고정)
# 발판은 뚫고 지나가고, 바닥/블록 윗면에 찍는다.
import math
import random

import camera
import config
import game_world
from objects.fx_sprite import FxSprite
from objects.enemy import Enemy
from objects import sprite_sheet
from objects.ui import fill_ellipse, fill_rect

C = config.NURUMI


class Nurumi(Enemy):
    SHEET = 'enemies/nurumi'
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
            if abs(dx) > 10:
                self.face = 1 if dx > 0 else -1
            step = C['move_speed'] * self.r * dt
            self.move(max(-step, min(step, dx)))
            if self.timer >= C['follow_time'] / self.r:
                chance = C['sweep_chance_rage'] if self.rage else C['sweep_chance']
                if random.random() < chance and self.plan_sweep():
                    self.set_state('SWEEP_WARN')
                else:
                    self.set_state('WARN')
        elif self.state == 'SWEEP_WARN':
            if self.timer >= C['sweep_warn']:
                self.set_state('SWEEP')
        elif self.state == 'SWEEP':
            u = min(1.0, self.timer / (C['sweep_time'] / self.r))
            x0, x1, low = self.sweep
            self.x = x0 + (x1 - x0) * (u * u * (3 - 2 * u))
            # U자: 양 끝은 떠 있는 높이, 가운데 대부분은 바닥에 붙어서 (sin 을 키워 바닥 구간을 넓힌다)
            dip = min(1.0, 1.7 * math.sin(math.pi * u))
            self.y = self.hover_y - (self.hover_y - low) * dip
            if dip >= 1.0:
                self.dust_t = getattr(self, 'dust_t', 0.0) + dt
                if self.dust_t >= 0.07:                                   # 긁고 지나간 자리마다 바닥 부스러기
                    self.dust_t = 0.0
                    game_world.add_object(FxSprite('effects/nurumi/ground_scrape', self.x - self.face * self.W / 3, low,
                                                   self.face, scale=2), game_world.EFFECT)
                    camera.shake(3, 0.1)
            if u >= 1.0:
                self.y = self.hover_y
                self.set_state('FOLLOW')
        elif self.state == 'WARN':
            if self.timer >= C['warn']:
                self.set_state('FALL')
        elif self.state == 'FALL':
            ground = self.ground_y
            self.y = max(ground, self.y - C['fall_speed'] * dt)
            if self.y == ground:
                game_world.add_object(FxSprite('effects/nurumi/ground_slam', self.x, ground, 1, scale=2),
                                      game_world.EFFECT)                          # 바닥이 부서진다 (pixelfx impacts/ground-break)
                camera.shake(*config.SHAKE_BOSS_SLAM)
                self.set_state('LAND')
        elif self.state == 'LAND':
            if self.timer >= C['ground_time'] / self.r:
                self.set_state('RISE')
        elif self.state == 'RISE':
            self.y = min(self.hover_y, self.y + C['rise_speed'] * self.r * dt)
            if self.y == self.hover_y:
                self.set_state('FOLLOW')

    def plan_sweep(self):
        """주인공 쪽으로 쓸고 지나갈 길 (x0, x1, 바닥 높이). 싸움터 끝에 막혀 너무 짧으면 False"""
        t = self.target
        d = 1 if t.x >= self.x else -1
        x1 = max(self.min_x, min(self.max_x, self.x + d * C['sweep_dist']))
        if abs(x1 - self.x) < 400:
            d = -d
            x1 = max(self.min_x, min(self.max_x, self.x + d * C['sweep_dist']))
            if abs(x1 - self.x) < 400:
                return False
        self.face = d
        low = self.terrain.floor_y
        self.sweep = (self.x, x1, low)
        return True

    @property
    def ground_y(self):
        """지금 위치 아래 찍을 면 (바닥/블록)"""
        return self.terrain.ground_top(self.x - self.W / 2 + 20, self.x + self.W / 2 - 20)

    def is_dangerous(self):
        if self.state == 'SWEEP':
            return self.y < self.sweep[2] + C['sweep_low']
        return self.state == 'FALL' or (self.state == 'LAND' and self.timer < 0.15)

    def take_hit(self, dmg, src_x):
        self.hp -= dmg
        self.flash = 0.1
        return self.hp <= 0

    @property
    def sheet(self):
        return sprite_sheet.load('enemies/nurumi_rage' if self.rage else self.SHEET)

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
        if self.state == 'SWEEP_WARN' and int(self.timer * 10) % 2 == 0:     # 쓸고 지나갈 바닥에 빨간 줄
            x0, x1, low = self.sweep
            fill_rect(min(x0, x1) - self.W / 2, low, max(x0, x1) + self.W / 2, low + 8, (255, 40, 40), 150)

        if self.state == 'WARN':
            x += math.sin(self.timer * 70) * 4                      # 부들부들
            self.draw_hurt_or('warn', self.progress_frame('warn', self.timer / C['warn']), x=x)
        elif self.state == 'SWEEP_WARN':
            x += math.sin(self.timer * 90) * 6                      # 더 크게 부들부들 (쓸기 예고)
            self.draw_hurt_or('warn', self.progress_frame('warn', self.timer / C['sweep_warn']), x=x)
        elif self.state == 'SWEEP':
            self.draw_hurt_or('fall', self.sheet.frame_at('fall', self.timer))
        elif self.state == 'FALL':
            self.draw_hurt_or('fall', self.sheet.frame_at('fall', self.timer))
        elif self.state == 'LAND':
            ratio = self.timer / (C['ground_time'] / self.r)
            self.draw_hurt_or('land', self.progress_frame('land', ratio * 1.5))  # 마지막 프레임에서 잠시 멈춤
        else:                                                      # ENTER / FOLLOW / RISE
            self.draw_hurt_or('float', self.sheet.frame_at('float', self.timer))
