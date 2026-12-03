# 졸린 양: WANDER -> (WINDUP) -> CHARGE -> TIRED
import math
import random

import config
from objects.enemy import Enemy
from objects.ui import draw_text

C = config.SHEEP


class Sheep(Enemy):
    SHEET = 'enemies/sheep'
    MAX_HP = C['hp']
    SHARDS = C['shards']
    W, H = C['w'], C['h']

    def __init__(self, x, surface, terrain, nightmare, target):
        super().__init__(x, surface, terrain, nightmare, target)
        self.walk_dir = random.choice((-1, 1))
        self.next_turn = random.uniform(1.5, 3.0)
        self.anim = random.random() * 10
        self.set_state('WANDER')

    def move(self, dx):
        """지형을 따라 걷는다: 비탈·낮은 턱은 오르내리고, 벽이나 발밑이 꺼지는 곳(낭떠러지·꺼지는 구름·움직이는 섬)
        앞에서 멈춘다 (True). 처음 선 면에 묶이지 않아 돌진하다 비탈을 만나면 비탈을 타고 온다"""
        from objects.terrain import STEP_DOWN, STEP_UP, Crumble, Mover
        t = self.terrain
        hw = self.W / 2
        # 벽 판정은 발 쪽 좁은 폭으로: 몸 전체 폭이면 비탈 아래에서 몸 끝이 비탈 밑 흙칸 옆면에 먼저 걸린다
        nx = t.move_x(self.x, dx, min(hw, config.PLAYER_W / 2), self.y, self.H, STEP_UP)
        reach = abs(nx - self.x)
        keep = t.last                                        # 플레이어가 읽는 '마지막 착지 면'을 건드리지 않게
        top = t.snap(nx - hw, nx + hw, self.y, up=STEP_UP + reach, down=STEP_DOWN + reach)
        ground_kind, t.last = t.last, keep
        if top is None or isinstance(ground_kind, (Crumble, Mover)):
            return True
        blocked = abs(nx - (self.x + dx)) > 0.5
        self.x, self.y = nx, top
        return blocked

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
                import sound
                sound.play('sheep_attack')                  # 돌진 준비 (주인공 근처의 양만 여기 온다)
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
        x = self.x
        if self.state == 'WALK' or self.state == 'WANDER':
            self.draw_hurt_or('walk', self.sheet.frame_at('walk', self.anim))
        elif self.state == 'WINDUP':
            x += math.sin(self.timer * 60) * 2                    # 부르르 떨기
            ratio = self.timer / (C['windup'] / self.speed_mult)
            self.draw_hurt_or('windup', self.progress_frame('windup', ratio), x=x)
        elif self.state == 'CHARGE':
            self.draw_hurt_or('charge', self.sheet.frame_at('charge', self.timer))
        else:                                                      # TIRED
            self.draw_hurt_or('tired', self.sheet.frame_at('tired', self.timer))
            zy = self.y + self.H + 34                              # 체력바 위
            draw_text('z', x + self.face * 10, zy + math.sin(self.timer * 3) * 4, 18, (230, 230, 255))
            draw_text('Z', x + self.face * 22, zy + 16 + math.sin(self.timer * 3 + 1) * 4, 22, (230, 230, 255))
        self.draw_hp_bar()
