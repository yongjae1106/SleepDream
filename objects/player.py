# 주인공: IDLE / RUN / ATTACK / DASH / WAKING / HIT / DEAD
# 공중/지상 여부는 상태가 아니라 물리 플래그(on_ground)로 관리한다. 점프는 IDLE/RUN 에서만 가능.
import math

from sdl2 import (SDL_KEYDOWN, SDL_KEYUP, SDLK_DOWN, SDLK_LEFT, SDLK_RIGHT, SDLK_SPACE, SDLK_UP,
                  SDLK_c, SDLK_x, SDLK_z)

import config
import game_framework
from objects.ui import bar, draw_text, fill_circle, fill_rect, line
from state_machine import (StateMachine, done, hit, hp_zero, move_start, move_stop,
                           reset, space_down, space_up, x_down, z_down)

PAJAMA = (130, 170, 235)
PAJAMA_DARK = (90, 125, 200)
SKIN = (250, 222, 195)
CAP = (240, 240, 120)


def ft():
    return game_framework.frame_time


class Idle:
    @staticmethod
    def enter(p, e):
        p.anim = 0.0

    @staticmethod
    def exit(p, e):
        pass

    @staticmethod
    def do(p):
        p.anim += ft()
        if p.dir != 0:                      # 키를 누른 채 다른 상태에서 돌아온 경우
            p.sm.handle_event(('MOVE', p.dir))

    @staticmethod
    def draw(p):
        p.draw_body(bob=math.sin(p.anim * 3) * 1.5)


class Run:
    @staticmethod
    def enter(p, e):
        p.anim = 0.0

    @staticmethod
    def exit(p, e):
        pass

    @staticmethod
    def do(p):
        p.face_dir = p.dir
        p.anim += config.RUN_ANIM_FPS * ft()
        p.move(p.dir * config.RUN_SPEED_PPS * ft())

    @staticmethod
    def draw(p):
        p.draw_body(leg=math.sin(p.anim * 1.6) * 7, bob=abs(math.sin(p.anim * 1.6)) * 3)


class Attack:
    @staticmethod
    def enter(p, e):
        p.timer = 0.0
        p.attack_hits = set()

    @staticmethod
    def exit(p, e):
        pass

    @staticmethod
    def do(p):
        p.timer += ft()
        if p.timer >= config.ATTACK_DURATION:
            p.sm.handle_event(('DONE', 0))

    @staticmethod
    def draw(p):
        p.draw_body(arm=min(1.0, p.timer / config.ATTACK_ACTIVE[1]))


class Dash:
    @staticmethod
    def enter(p, e):
        p.timer = 0.0
        p.dash_cd = config.DASH_COOLDOWN
        p.trail = []

    @staticmethod
    def exit(p, e):
        p.trail = []

    @staticmethod
    def do(p):
        p.timer += ft()
        p.trail.append(p.x)
        p.trail = p.trail[-6:]
        p.move(p.face_dir * config.RUN_SPEED_PPS * config.DASH_SPEED_MULT * ft())
        if p.timer >= config.DASH_DURATION:
            p.sm.handle_event(('DONE', 0))

    @staticmethod
    def draw(p):
        for i, tx in enumerate(p.trail):
            a = 30 + i * 20
            fill_rect(tx - 18, p.y + 5, tx + 18, p.y + 80, (200, 220, 255), a)
        p.draw_body(lean=p.face_dir * 6)


class Waking:
    @staticmethod
    def enter(p, e):
        p.timer = 0.0

    @staticmethod
    def exit(p, e):
        pass

    @staticmethod
    def do(p):
        p.timer += ft()
        if p.timer >= config.WAKE_HOLD_TIME and not p.reported:
            p.reported = True
            p.on_wake()

    @staticmethod
    def draw(p):
        p.draw_body(bob=math.sin(p.timer * 20) * 1.5)
        bar(p.x - 40, p.y + 112, 80, 10, p.timer / config.WAKE_HOLD_TIME, (255, 240, 150))
        draw_text('깨어나는 중...', p.x, p.y + 132, 15, (255, 240, 180), 'center')


class Hit:
    @staticmethod
    def enter(p, e):
        p.timer = 0.0

    @staticmethod
    def exit(p, e):
        pass

    @staticmethod
    def do(p):
        p.timer += ft()
        k = max(0.0, 1 - p.timer / config.HIT_STUN)
        p.move(p.knock_dir * config.KNOCKBACK_PPS * k * ft())
        if p.timer >= config.HIT_STUN:
            p.sm.handle_event(('DONE', 0))

    @staticmethod
    def draw(p):
        p.draw_body(tint=(255, 120, 120), lean=p.knock_dir * 6)


class Dead:
    @staticmethod
    def enter(p, e):
        p.timer = 0.0

    @staticmethod
    def exit(p, e):
        pass

    @staticmethod
    def do(p):
        p.timer += ft()
        if p.timer >= config.DEAD_DELAY and not p.reported:
            p.reported = True
            p.on_dead()

    @staticmethod
    def draw(p):
        # 누워서 쓰러진 모습
        x, y = p.x, p.y
        fill_rect(x - 40, y, x + 25, y + 26, PAJAMA)
        fill_circle(x + 40, y + 14, 15, SKIN)
        draw_text('Zz', x + 45, y + 50 + math.sin(p.timer * 4) * 4, 18, (220, 220, 255))


class Player:
    def __init__(self, combat=True):
        self.combat = combat            # False: 현실 (이동만)
        self.x, self.y = 200, 120       # y = 발 위치
        self.min_x, self.max_x = 30, config.SCREEN_W - 30
        self.terrain = None             # 모드가 연결 (objects.terrain.Terrain)
        self.vy = 0.0
        self.on_ground = True
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.drop_timer = 0.0
        self.down_held = False
        self.dir = 0
        self.face_dir = 1
        self.pressed = set()
        self.anim = 0.0
        self.timer = 0.0

        self.max_hp = self.hp = config.BASE_HP
        self.atk = config.BASE_ATK
        self.invincible = 0.0
        self.dash_cd = 0.0
        self.knock_dir = 1
        self.trail = []
        self.attack_hits = set()
        self.reported = False

        # dream_mode 가 연결하는 콜백
        self.can_wake = lambda: False
        self.on_wake = lambda: None
        self.on_dead = lambda: None

        common = {hit: Hit, hp_zero: Dead}
        self.sm = StateMachine(self, Idle, {
            Idle:   {move_start: Run, z_down: Attack, x_down: Dash, space_down: Waking, **common},
            Run:    {move_stop: Idle, reset: Idle, z_down: Attack, x_down: Dash, **common},
            Attack: {done: Idle, **common},
            Dash:   {done: Idle},
            Waking: {space_up: Idle, reset: Idle, **common},
            Hit:    {done: Idle, hp_zero: Dead},
            Dead:   {},
        })

    # ---------- 입력 ----------
    def handle_event(self, event):
        if event.type not in (SDL_KEYDOWN, SDL_KEYUP):
            return
        down = event.type == SDL_KEYDOWN
        if event.key in (SDLK_LEFT, SDLK_RIGHT):
            if down:
                self.pressed.add(event.key)
            else:
                self.pressed.discard(event.key)
            self.dir = int(SDLK_RIGHT in self.pressed) - int(SDLK_LEFT in self.pressed)
            self.sm.handle_event(('MOVE', self.dir))
            return
        if event.key == SDLK_DOWN:
            self.down_held = down
            return
        if event.key in (SDLK_UP, SDLK_c):
            if down:
                self.jump_buffer = config.JUMP_BUFFER
            elif self.vy > 0:               # 일찍 떼면 낮은 점프
                self.vy *= config.JUMP_CUT
            return
        if not self.combat or event.key not in (SDLK_z, SDLK_x, SDLK_SPACE):
            return
        if down and event.key == SDLK_x and self.dash_cd > 0:
            return
        if down and event.key == SDLK_SPACE and (not self.on_ground or not self.can_wake()):
            return
        self.sm.handle_event(('INPUT', event))

    def reset_input(self):
        self.pressed.clear()
        self.dir = 0
        self.down_held = False
        self.jump_buffer = 0.0
        self.sm.handle_event(('RESET', 0))

    def cancel_waking(self):
        if self.sm.cur is Waking:
            self.sm.handle_event(('RESET', 0))

    # ---------- 전투 ----------
    @property
    def is_dead(self):
        return self.sm.cur is Dead

    def is_invincible(self):
        return self.invincible > 0 or self.sm.cur in (Dash, Dead)

    def take_damage(self, dmg, src_x):
        if self.is_invincible():
            return
        self.hp = max(0, self.hp - dmg)
        self.knock_dir = 1 if self.x >= src_x else -1
        self.invincible = config.HIT_STUN + config.HIT_INVINCIBLE
        self.sm.handle_event(('HP_ZERO', 0) if self.hp == 0 else ('HIT', 0))

    def attack_bb(self):
        if self.sm.cur is not Attack:
            return None
        if not (config.ATTACK_ACTIVE[0] <= self.timer <= config.ATTACK_ACTIVE[1]):
            return None
        x0 = self.x + self.face_dir * 10
        x1 = x0 + self.face_dir * config.ATTACK_RANGE
        return min(x0, x1), self.y + 10, max(x0, x1), self.y + 85

    def get_bb(self):
        if self.is_dead:
            return None
        hw = config.PLAYER_W / 2
        return self.x - hw, self.y, self.x + hw, self.y + config.PLAYER_H

    def handle_collision(self, group, other):
        if group == 'player:enemy' and other.is_dangerous():
            self.take_damage(1, other.x)

    # ---------- 루프 ----------
    def move(self, dx):
        if self.terrain is not None:
            nx = self.terrain.move_x(self.x, dx, config.PLAYER_W / 2, self.y)
        else:
            nx = self.x + dx
        self.x = max(self.min_x, min(self.max_x, nx))

    def try_jump(self):
        if self.jump_buffer <= 0 or self.sm.cur not in (Idle, Run):
            return
        if not (self.on_ground or self.coyote > 0):
            return
        self.jump_buffer = 0.0
        hw = config.PLAYER_W / 2
        if self.down_held and self.on_ground and self.terrain and                 self.terrain.on_platform(self.x - hw, self.x + hw, self.y):
            self.drop_timer = config.DROP_THROUGH_TIME      # ↓+점프: 발판 아래로
            return
        self.vy = config.JUMP_SPEED
        self.on_ground = False
        self.coyote = 0.0

    def physics(self, dt):
        if self.sm.cur is Dash:             # 대시 중에는 공중에 뜬 채로 수평 이동
            self.vy = 0.0
            return
        self.vy = max(-config.MAX_FALL_SPEED, self.vy - config.GRAVITY * dt)
        new_y = self.y + self.vy * dt
        hw = config.PLAYER_W / 2
        top = None
        if self.terrain is not None:
            top = self.terrain.land(self.x - hw, self.x + hw, self.y, new_y, platforms=self.drop_timer <= 0)
        if top is not None:
            self.y, self.vy = top, 0.0
            self.on_ground = True
            self.coyote = config.COYOTE_TIME
        else:
            self.y = new_y
            self.on_ground = False
            self.coyote = max(0.0, self.coyote - dt)

    def update(self):
        dt = ft()
        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.invincible = max(0.0, self.invincible - dt)
        self.drop_timer = max(0.0, self.drop_timer - dt)
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        self.try_jump()
        self.sm.update()
        self.physics(dt)

    def draw(self):
        # 무적 중 깜빡임 (경직 중에는 항상 보임)
        if self.invincible > 0 and self.sm.cur not in (Hit, Dead) and int(self.invincible * 12) % 2:
            return
        self.sm.draw()

    def draw_body(self, leg=0.0, bob=0.0, lean=0.0, arm=None, tint=None):
        x, y, f = self.x, self.y, self.face_dir
        body = tint or PAJAMA
        # 다리 (공중: 무릎을 굽힌 자세)
        if not self.on_ground:
            fill_rect(x - 14, y + 6, x - 4, y + 18, PAJAMA_DARK)
            fill_rect(x + 4, y + 2, x + 14, y + 16, PAJAMA_DARK)
            bob = 0.0
        else:
            fill_rect(x - 13 + leg, y, x - 3 + leg, y + 18, PAJAMA_DARK)
            fill_rect(x + 3 - leg, y, x + 13 - leg, y + 18, PAJAMA_DARK)
        # 몸통 (파자마 줄무늬)
        by = y + 16 + bob
        fill_rect(x - 18 + lean, by, x + 18 + lean, by + 46, body)
        for sy in (by + 12, by + 26, by + 40):
            line(x - 18 + lean, sy, x + 18 + lean, sy, PAJAMA_DARK)
        # 머리 + 수면모자
        hx, hy = x + lean * 1.3, by + 62
        fill_circle(hx, hy, 16, tint or SKIN)
        fill_rect(hx - 17, hy + 6, hx + 17, hy + 14, CAP)
        fill_rect(hx - 12 - f * 4, hy + 14, hx + 8 - f * 4, hy + 22, CAP)
        fill_circle(hx - f * 18, hy + 22, 5, (255, 255, 255))
        fill_circle(hx + f * 7, hy + 1, 2, (40, 40, 60))      # 눈
        # 팔 / 베개 무기
        if arm is None:
            fill_rect(x + f * 14 - 4 + lean, by + 14, x + f * 14 + 4 + lean, by + 36, SKIN)
        else:
            reach = 20 + 55 * arm
            px = x + f * reach
            fill_rect(min(x, px), by + 30, max(x, px), by + 36, SKIN)
            fill_rect(px - 16, by + 22, px + 16, by + 46, (250, 250, 255))   # 베개
            line_col = (180, 180, 220)
            line(px - 16, by + 22, px + 16, by + 46, line_col)


class AttackBox:
    """공격 히트박스 (EFFECT 레이어). 'attack:enemy' 충돌 그룹에 쓰인다."""

    def __init__(self, player, on_hit):
        self.player = player
        self.on_hit = on_hit

    def get_bb(self):
        return self.player.attack_bb()

    def handle_collision(self, group, enemy):
        p = self.player
        if group == 'attack:enemy' and enemy not in p.attack_hits and enemy.hittable():
            p.attack_hits.add(enemy)
            self.on_hit(enemy)

    def update(self):
        pass

    def draw(self):
        bb = self.get_bb()
        if bb:
            # 휘두르기 궤적
            p = self.player
            k = (p.timer - config.ATTACK_ACTIVE[0]) / (config.ATTACK_ACTIVE[1] - config.ATTACK_ACTIVE[0])
            cx, cy = p.x + p.face_dir * 20, p.y + 50
            for i in range(5):
                ang = math.radians(70 - 140 * min(1.0, k) + i * 8)
                r = config.ATTACK_RANGE - i * 4
                line(cx, cy, cx + p.face_dir * r * math.cos(ang), cy + r * math.sin(ang),
                     (255, 255, 210), 200 - i * 35)
