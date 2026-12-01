# 그림자: HIDE (피격 불가) -> CHASE (5초, 공중으로 날아서 추격) -> VANISH -> 다른 면에서 HIDE
import math
import random

import config
from objects.enemy import Enemy

C = config.SHADOW


class Shadow(Enemy):
    SHEET = 'enemies/shadow'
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
        # 후보 자리를 여러 개 뽑아, 그 아래 면(떠 있는 발판 포함)이 플레이어 높이에 가장 가까운 곳으로.
        # 위층이 발판뿐인 방에서 1층 바닥으로만 다시 나타나지 않게
        hw = self.W / 2
        surfs = [s for s in self.terrain.surfaces(0) if s[2] <= self.target.y + 200]
        best = None
        for _ in range(12):
            s_side = random.choice(sides) if sides else side
            x = max(self.min_x, min(self.max_x, self.target.x + s_side * random.uniform(400, 700)))
            for x1, x2, y in surfs:
                if x1 <= x - hw and x + hw <= x2:
                    gap = abs(y - self.target.y)
                    if best is None or gap < best[0]:
                        best = (gap, x, y)
        if best is not None:
            self.x, self.y = best[1], best[2]
        else:
            x = self.target.x + side * random.uniform(400, 700)
            self.x = max(self.min_x, min(self.max_x, x))
            self.y = self.terrain.ground_top(self.x - hw, self.x + hw, below=self.target.y + 200)

    def hittable(self):
        return self.state == 'CHASE'

    def is_dangerous(self):
        return self.state == 'CHASE'

    def draw(self):
        bob = math.sin(self.timer * 4) * 4                          # 둥실둥실
        if self.state == 'HIDE':
            self.draw_hurt_or('hide', self.sheet.frame_at('hide', self.timer), opacity=0.3)
        elif self.state == 'VANISH':
            ratio = self.timer / C['vanish_time']
            self.draw_hurt_or('vanish', self.progress_frame('vanish', ratio), y=self.y + bob,
                              opacity=max(0.0, 1 - ratio * 0.7))
        else:                                                      # CHASE
            self.draw_hurt_or('chase', self.sheet.frame_at('chase', self.timer), y=self.y + bob)
            self.draw_hp_bar()
