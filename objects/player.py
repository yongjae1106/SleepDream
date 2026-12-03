# 주인공: IDLE / RUN / ATTACK / DASH / WAKING / HIT / DEAD
# 공중/지상 여부는 상태가 아니라 물리 플래그(on_ground)로 관리한다. 점프는 IDLE/RUN 에서만 가능.
import math

from sdl2 import (SDL_KEYDOWN, SDL_KEYUP, SDLK_DOWN, SDLK_LEFT, SDLK_RIGHT, SDLK_SPACE, SDLK_UP, SDLK_d,
                  SDLK_a, SDLK_c, SDLK_s, SDLK_x, SDLK_z)

import camera
import config
import game_framework
import game_world
import progress
import sound
from objects import sprite_sheet
from objects.fx_sprite import FxSprite
from objects.ui import bar, draw_text
from state_machine import (StateMachine, done, hit, hp_zero, move_start, move_stop,
                           reset, space_down, space_up, x_down, z_down)

SHEET = 'player/player'      # resource/player/player.json (tools/export_sprite.py 로 내보냄)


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
        if not p.draw_air():
            p.draw_sprite('idle', p.sheet.frame_at('idle', p.anim))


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
        p.anim += ft()
        p.step_t += ft()
        if p.on_ground and p.step_t >= 0.3:            # 발소리
            p.step_t = 0.0
            sound.play('step')
        p.move(p.dir * config.RUN_SPEED_PPS * progress.stat('speed_mul') * ft())

    @staticmethod
    def draw(p):
        if not p.draw_air():
            p.draw_sprite('run', p.sheet.frame_at('run', p.anim))


class Attack:
    @staticmethod
    def enter(p, e):
        p.timer = 0.0
        p.attack_hits = set()
        p.slash_spawned = False
        # 콤보: 직전 공격이 끝난 지 COMBO_WINDOW 안이면 다음 단계, 아니면 1타
        p.combo_step = (p.combo_step + 1) % len(config.COMBO) if p.combo_window > 0 else 0
        p.combo_window = 0.0

    @staticmethod
    def exit(p, e):
        p.combo_window = config.COMBO_WINDOW

    @staticmethod
    def do(p):
        p.timer += ft() * (1 + progress.stat('attack_speed'))     # 능력치 민첩 5·20점: 공격 속도
        a = p.attack_spec()
        if not p.slash_spawned and p.timer >= a['fx_delay']:          # 베개가 앞으로 나오는 순간
            p.slash_spawned = True
            sound.play('press' if a['fixed'] else 'swing3' if p.combo_step == len(config.COMBO) - 1 else 'swing')
            if p.combo_step == len(config.COMBO) - 1:
                p.on_finisher()                          # 능력치 공격 20점: 충격파
            game_world.add_object(FxSprite(a['fx'], p.x, p.y, p.face_dir, follow=None if a['fixed'] else p,
                                           ox=config.SLASH_FX_OFFSET, scale=config.SLASH_FX_SCALE), game_world.EFFECT)
        if p.timer >= a['duration'] or (p.in_attack_recovery() and p.dir != 0):
            # 끝났거나, 후딜 중 이동 입력이 있으면 캔슬 (Idle 이 다음 프레임에 Run 으로 넘김)
            p.sm.handle_event(('DONE', 0))

    @staticmethod
    def draw(p):
        p.draw_sprite('attack', p.progress_frame('attack', p.timer / p.attack_spec()['anim']))   # 끝나면 마지막 프레임 유지


class Dash:
    @staticmethod
    def enter(p, e):
        p.timer = 0.0
        if p.dash_charges_max() > 1:                     # 능력치 신속 30점: 대시 충전 2칸
            p.dash_charges -= 1
            if p.dash_cd <= 0:
                p.dash_cd = config.DASH_COOLDOWN * progress.stat('dash_cd_mul')
        else:
            p.dash_cd = config.DASH_COOLDOWN * progress.stat('dash_cd_mul')
        p.dash_hits = set()                              # 능력치 신속 5점: 이번 대시로 지나간 적
        sound.play('dash')
        p.trail = []
        p.dash_ground = p.on_ground         # 땅에서 시작한 대시는 비탈을 따라 오르내린다

    @staticmethod
    def exit(p, e):
        p.trail = []

    @staticmethod
    def do(p):
        p.timer += ft()
        p.trail.append((p.x, p.y))
        p.trail = p.trail[-6:]
        if not p.dash_step(p.face_dir * config.RUN_SPEED_PPS * config.DASH_SPEED_MULT * progress.stat('dash_dist_mul') * ft()):
            p.sm.handle_event(('DONE', 0))  # 공중 대시가 비탈에 부딪힘: 멈춘다
            return
        if p.timer >= config.DASH_DURATION:
            p.sm.handle_event(('DONE', 0))

    @staticmethod
    def draw(p):
        idx = p.progress_frame('dash', p.timer / config.DASH_DURATION)
        for i, (tx, ty) in enumerate(p.trail[:-1:2]):    # 잔상 (비탈을 따라가면 높이도 따라)
            p.sheet.draw('dash', idx, tx, ty, p.face_dir, opacity=0.15 + i * 0.1)
        p.draw_sprite('dash', idx)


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
        p.draw_sprite('waking', p.sheet.frame_at('waking', p.timer))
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
        p.draw_sprite('hit', p.progress_frame('hit', p.timer / config.HIT_STUN))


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
        p.draw_sprite('dead', p.sheet.frame_at('dead', p.timer))
        if p.timer > 0.6:
            draw_text('Zz', p.x + p.face_dir * 30, p.y + 70 + math.sin(p.timer * 4) * 4, 18, (220, 220, 255))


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
        self.up_held = False
        self.stair = None               # 현실 집 계단 (아래 x, 아래 y, 위 x, 위 y, 디딤판). 모드가 연결
        self.on_stair = False
        self.aura_t = 0.0               # 장비 이펙트(루프) 시간
        self.light = None               # (x, y) -> (r, g, b): 이 자리에서 받는 빛. 모드가 연결 (현실 집)
        self.stair_moving = False
        self.step_t = 0.0                   # 발소리 간격
        self.bounced = False            # 튕김 발판으로 뜬 중: 점프 키를 떼도 낮아지지 않는다
        self.riding = None              # 타고 있는 움직이는 발판 (objects.terrain.Mover)
        self.dir = 0
        self.face_dir = 1
        self.pressed = set()
        self.anim = 0.0
        self.timer = 0.0

        self.max_hp = self.hp = config.BASE_HP
        self.atk = config.BASE_ATK
        self.invincible = 0.0
        self.dash_cd = 0.0
        self.dash_charges = 2               # 대시 충전 (능력치 신속 30점이면 2칸)
        self.dash_hits = set()
        self.room_guard = False             # 능력치 방어 10점: 이 방 첫 피격 무시
        self.floor_guard = False            # 능력치 방어 20점: 이 층에서 한 번 버팀
        self.frenzy = 0.0                   # 능력치 공격 30점: 처치 뒤 대미지 증가 남은 시간
        self.on_guard = lambda kind: None   # dream_mode: 막았을 때 연출
        self.on_finisher = lambda: None     # dream_mode: 3타가 나갈 때
        self.knock_dir = 1
        self.trail = []
        self.dash_ground = False        # 이번 대시를 땅에서 시작했나 (비탈을 따라 대시)
        self.attack_hits = set()
        self.combo_step = 0                 # 지금(마지막) 공격의 콤보 단계 0..2
        self.combo_window = 0.0             # 남은 콤보 이어가기 시간
        self.shield = 0.0                   # 꿈 방울 남은 시간
        self.on_skill = lambda slot: None   # dream_mode 가 연결 (A·S 키)
        self.on_shield_pop = lambda: None
        self.on_hurt = lambda: None         # 맞았을 때 (dream_mode: 가시 인형)
        self.on_revive = lambda: None
        self.revives = 0                    # 쓰러지면 다시 일어나는 횟수 (장신구)
        self.air_left = 0                   # 공중 점프 남은 횟수 (장신구 구름 신발)
        self.reported = False
        self._sheet = None

        # dream_mode 가 연결하는 콜백
        self.can_wake = lambda: False
        self.on_wake = lambda: None
        self.on_dead = lambda: None

        common = {hit: Hit, hp_zero: Dead}
        self.sm = StateMachine(self, Idle, {
            Idle:   {move_start: Run, z_down: Attack, x_down: Dash, space_down: Waking, **common},
            Run:    {move_stop: Idle, reset: Idle, z_down: Attack, x_down: Dash, **common},
            Attack: {done: Idle, x_down: Dash, **common},       # 공격 중 대시: 공격을 끊고 바로 대시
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
        if event.key == SDLK_UP:
            self.up_held = down
        if event.key in (SDLK_UP, SDLK_c):
            if down:
                self.jump_buffer = config.JUMP_BUFFER
            elif self.vy > 0 and not self.bounced:      # 일찍 떼면 낮은 점프
                self.vy *= config.JUMP_CUT
            return
        if self.combat and down and event.key in (SDLK_a, SDLK_s, SDLK_d):
            if self.can_cast():
                self.cancel_attack_recovery()
                self.on_skill({SDLK_a: 0, SDLK_s: 1, SDLK_d: 2}[event.key])
            return
        if not self.combat or event.key not in (SDLK_z, SDLK_x, SDLK_SPACE):
            return
        if down and event.key == SDLK_x and not self.can_dash():
            return
        if down and event.key == SDLK_SPACE and (not self.on_ground or not self.can_wake()):
            return
        if down and event.key == SDLK_z and self.attack_locked():
            return                                      # 무거운 공격(악몽 베개 3타): 끝날 때까지 다시 공격 안 됨 (대시로는 끊을 수 있다)
        if down and event.key in (SDLK_z, SDLK_x):
            self.cancel_attack_recovery()               # 후딜 중 재공격/대시는 바로 나간다
        self.sm.handle_event(('INPUT', event))

    def reset_input(self):
        self.pressed.clear()
        self.dir = 0
        self.down_held = False
        self.up_held = False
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
        if self.shield > 0:                         # 꿈 방울: 한 번 막고 터진다
            self.shield = 0.0
            self.invincible = config.SHIELD_POP_INVINCIBLE
            self.on_shield_pop()
            return
        if self.room_guard:                             # 능력치 방어 10점: 이 방 첫 피격 무시
            self.room_guard = False
            self.invincible = 1.0
            self.on_guard('room')
            return
        self.hp = max(0, self.hp - dmg)
        if self.hp == 0 and self.floor_guard:           # 능력치 방어 20점: 층마다 한 번 버팀
            self.floor_guard = False
            self.hp = 1
            self.invincible = 1.5
            self.on_guard('floor')
        self.knock_dir = 1 if self.x >= src_x else -1
        self.invincible = config.HIT_STUN + config.HIT_INVINCIBLE + progress.stat('invuln_add')
        camera.shake(*config.SHAKE_PLAYER_HURT)
        sound.play('hurt')
        self.on_hurt()                              # 장신구 (가시 인형)
        if self.hp == 0 and self.revives > 0:       # 장신구 (양털 베개솜): 한 번 다시 일어난다
            import trinkets
            self.revives -= 1
            self.hp = min(self.max_hp, trinkets.REVIVE_HP)
            self.invincible = 2.0
            self.on_revive()
        self.sm.handle_event(('HP_ZERO', 0) if self.hp == 0 else ('HIT', 0))

    def attack_bb(self):
        if self.sm.cur is not Attack:
            return None
        a = self.attack_spec()
        if not (a['active'][0] <= self.timer <= a['active'][1]):
            return None
        x0 = self.x + self.face_dir * (14 - a['behind'])
        x1 = self.x + self.face_dir * (14 + a['reach'])
        return min(x0, x1), self.y + 14, max(x0, x1), self.y + a['top']

    def get_bb(self):
        if self.is_dead:
            return None
        hw = config.PLAYER_W / 2
        return self.x - hw, self.y, self.x + hw, self.y + config.PLAYER_H

    def handle_collision(self, group, other):
        if group == 'player:enemy' and other.is_dangerous() and not other.asleep:
            self.take_damage(1, other.x)

    # ---------- 루프 ----------
    def move(self, dx):
        if self.terrain is not None:
            from objects.terrain import STEP_UP
            step = STEP_UP if self.on_ground else 0.0       # 서서 걸을 땐 낮은 턱·비탈 끝을 막지 않는다
            nx = self.terrain.move_x(self.x, dx, config.PLAYER_W / 2, self.y, config.PLAYER_H, step)
        else:
            nx = self.x + dx
        self.x = max(self.min_x, min(self.max_x, nx))

    def dash_step(self, dx):
        """대시 한 걸음. 땅에서 시작했으면 비탈·턱을 따라 오르내리고(발이 땅에서 떨어지면 그 높이로 계속),
        공중이면 수평으로 가다가 비탈에 부딪히면 그 자리에서 멈춘다 (False). 비탈을 뚫고 지나가지 않게"""
        t = self.terrain
        if t is None:
            self.move(dx)
            return True
        from objects.terrain import STEP_DOWN, STEP_UP
        hw = config.PLAYER_W / 2
        old_x = self.x
        self.move(dx)
        if self.dash_ground:
            reach = abs(self.x - old_x)
            top = t.snap(self.x - hw, self.x + hw, self.y, up=STEP_UP + reach, down=STEP_DOWN + reach)
            if top is not None:
                self.y = top
                return True
            self.dash_ground = False             # 땅 끝을 지나 공중으로
            self.on_ground = False
        if any(top > self.y + 0.5 for top in t._slope_tops(self.x)):
            self.x = old_x                       # 비탈 면이 발보다 높다: 파고들기 전 자리에서 멈춤
            return False
        return True

    def in_attack_recovery(self):
        a = self.attack_spec()
        return self.sm.cur is Attack and self.timer >= a['active'][1] and not a['lock']

    def attack_locked(self):
        """무거운 공격(악몽 베개 3타) 중: 이동·재공격으로는 못 끊고 대시로만 끊는다"""
        return self.sm.cur is Attack and self.attack_spec()['lock']

    def can_cast(self):
        """스킬은 서 있거나 달릴 때, 공격 후딜 중에만 쓸 수 있다 (대시·피격·깨어나기 중에는 불가)"""
        return self.sm.cur in (Idle, Run) or self.in_attack_recovery()

    def cancel_attack_recovery(self):
        if self.in_attack_recovery():
            self.sm.handle_event(('DONE', 0))

    def try_jump(self):
        if self.jump_buffer > 0:
            self.cancel_attack_recovery()               # 후딜 중 점프도 바로 나간다
        if self.jump_buffer <= 0 or self.sm.cur not in (Idle, Run):
            return
        air = False
        if not (self.on_ground or self.coyote > 0):
            if self.air_left <= 0:
                return
            air = True                              # 공중 점프 (장신구)
        self.jump_buffer = 0.0
        if air:
            sound.play('jump')
            # 공중 점프: 발밑에 구름 고리가 퍼진다 (pixelfx spawn/air-jump, 그 자리에 남음)
            game_world.add_object(FxSprite('effects/player/air_jump', self.x, self.y, 1, scale=2), game_world.EFFECT)
            self.air_left -= 1
            self.vy = config.JUMP_SPEED * 0.9
            self.bounced = False
            return
        hw = config.PLAYER_W / 2
        if self.down_held and self.on_ground and self.terrain and                 self.terrain.on_platform(self.x - hw, self.x + hw, self.y):
            self.drop_timer = config.DROP_THROUGH_TIME      # ↓+점프: 발판 아래로
            return
        self.vy = config.JUMP_SPEED
        self.on_ground = False
        self.coyote = 0.0
        sound.play('jump')

    def physics(self, dt):
        from objects.terrain import BOUNCE_SPEED, Crumble, Mover
        hw = config.PLAYER_W / 2
        t = self.terrain
        # 움직이는 발판을 타고 있으면 발판이 움직인 만큼 같이 (가로는 벽에 막힌다)
        if self.riding is not None and t is not None:
            m = self.riding
            if self.on_ground and abs(self.y - (m.y - m.dy)) < 1.0 and self.x + hw > m.x1 and self.x - hw < m.x2:
                self.move(m.dx)
                self.y = m.y
            else:
                self.riding = None
        if self.sm.cur is Dash:             # 대시 중에는 공중에 뜬 채로 수평 이동
            self.vy = 0.0
            return
        walking = self.on_ground and self.vy <= 0
        self.vy = max(-config.MAX_FALL_SPEED, self.vy - config.GRAVITY * dt)
        new_y = self.y + self.vy * dt
        top = None
        if t is not None and self.vy > 0:   # 머리 위 천장(땅 칸 아랫면)에 부딪힘
            ceil = t.ceiling(self.x - hw + 4, self.x + hw - 4, self.y + config.PLAYER_H, new_y + config.PLAYER_H)
            if ceil is not None:
                new_y, self.vy = ceil - config.PLAYER_H, 0.0
        if t is not None and walking and self.riding is None:     # 서서 걷는 중: 비탈·낮은 턱을 따라 붙는다
            top = t.snap(self.x - hw, self.x + hw, self.y, platforms=self.drop_timer <= 0)
        if t is not None and top is None:
            top = t.land(self.x - hw, self.x + hw, self.y, new_y, platforms=self.drop_timer <= 0)
        if top is not None:
            kind = t.last
            self.y, self.vy = top, 0.0
            self.riding = kind if isinstance(kind, Mover) else None
            if kind == 'bounce':            # 튕김 발판: 높이 튕겨 오른다
                sound.play('bounce')
                self.vy = BOUNCE_SPEED
                self.y = top + 0.5
                self.on_ground = False
                self.bounced = True
                self.coyote = 0.0
                return
            if isinstance(kind, Crumble):
                kind.step_on()
            if not self.on_ground:                  # 공중에서 내려와 닿은 순간 = 착지
                sound.play('land')
            self.bounced = False
            self.on_ground = True
            self.coyote = config.COYOTE_TIME
            self.air_left = int(progress.stat('air_jumps'))
        else:
            self.y = new_y
            self.on_ground = False
            self.coyote = max(0.0, self.coyote - dt)

    def update(self):
        dt = ft()
        self.aura_t += dt
        if self.dash_cd > 0:
            self.dash_cd = max(0.0, self.dash_cd - dt)
            if self.dash_cd == 0 and self.dash_charges < self.dash_charges_max():     # 한 칸씩 다시 찬다
                self.dash_charges += 1
                if self.dash_charges < self.dash_charges_max():
                    self.dash_cd = config.DASH_COOLDOWN * progress.stat('dash_cd_mul')
        self.frenzy = max(0.0, self.frenzy - dt)
        self.invincible = max(0.0, self.invincible - dt)
        self.drop_timer = max(0.0, self.drop_timer - dt)
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        self.combo_window = max(0.0, self.combo_window - dt)
        self.shield = max(0.0, self.shield - dt)
        if self.walk_stairs(dt):
            x, y = self.x, self.y
            self.sm.update()                # 상태·애니메이션만 (Run 이 움직인 x 는 되돌린다)
            self.x, self.y = x, y
            return
        self.try_jump()
        self.sm.update()
        self.physics(dt)

    # ---------- 계단 (현실 집) ----------
    def walk_stairs(self, dt):
        """계단 위면 계단을 따라 걷고 True.
        1층에서는 계단 앞을 그냥 지나가고, 계단 아래 끝에서 ↑ 를 누르면 올라탄다.
        위층에서는 계단 쪽 끝으로 걸어가거나 위 끝에서 ↓ 를 누르면 내려간다."""
        if self.stair is None:
            return False
        xb, yb, xt, yt, steps = self.stair
        up = 1 if xt > xb else -1           # 계단을 오르는 x 방향
        if not self.on_stair:
            if self.sm.cur not in (Idle, Run) or not self.on_ground:
                return False
            reach = config.STAIR_REACH
            if abs(self.y - yb) < 1 and abs(self.x - xb) < reach and self.up_held:
                self.x = xb
            elif abs(self.y - yt) < 1 and abs(self.x - xt) < reach and                     (self.down_held or (self.dir == -up and (self.x - xt) * up <= 0)):
                self.x = xt
            else:
                return False
            self.on_stair = True
        self.jump_buffer = 0.0
        self.vy = 0.0
        self.on_ground = True
        mv = self.dir or (up if self.up_held else -up if self.down_held else 0)
        self.stair_moving = mv != 0
        if mv:
            self.face_dir = mv
            if not self.dir:
                self.anim += dt
        if mv:
            self.step_t += dt
            if self.step_t >= 0.22:                     # 계단 발소리
                self.step_t = 0.0
                sound.play('step')
        self.x += mv * config.STAIR_SPEED * dt
        t = (self.x - xb) / (xt - xb)
        if t >= 1 or t <= 0:                # 끝에 닿으면 그 층에 내려선다
            self.x, self.y = (xt, yt) if t >= 1 else (xb, yb)
            self.on_stair = False
        else:
            self.y = self.step_height(self.x, yb, steps)
        return True

    @staticmethod
    def step_height(x, y0, steps):
        """x 에서 발이 딛는 높이: 지금 디딤판 윗면. 새 디딤판에 들어설 때 STEP_LIFT px 동안 발을 올려 딛는다"""
        prev = y0
        for sx, top in steps:
            if x < sx:
                return prev
            k = (x - sx) / config.STEP_LIFT
            if k < 1:
                k = k * k * (3 - 2 * k)         # 부드럽게 한 칸 올라서기
                return prev + (top - prev) * k
            prev = top
        return prev

    def draw(self):
        aura = self.aura()
        if aura:
            self.draw_aura(aura[0])                 # 캐릭터 뒤
        if self.light is None:
            self._draw()
        else:
            sprite_sheet.tint = self.light(self.x, self.y + config.PLAYER_H / 2)
            self._draw()
            sprite_sheet.tint = None
        if aura:
            self.draw_aura(aura[1])                 # 캐릭터 앞

    # ---------- 장비 이펙트 (스프라이트와 따로) ----------
    @staticmethod
    def pillow():
        return progress.equipped.get('pillow')

    def dash_charges_max(self):
        import stats_tree
        return stats_tree.DASH_CHARGES if progress.has('spd_30') else 1

    def can_dash(self):
        if self.dash_charges_max() > 1:
            return self.dash_charges > 0
        return self.dash_cd <= 0

    def attack_spec(self, step=None):
        """콤보 step 단계 공격 값: config.COMBO + 베개별 덮어쓰기(config.PILLOW_COMBO) + 기본값"""
        step = self.combo_step if step is None else step
        a = {'fx_delay': config.SLASH_FX_DELAY, 'active': config.ATTACK_ACTIVE, 'anim': config.ATTACK_DURATION,
             'duration': config.ATTACK_DURATION, 'reach': config.ATTACK_RANGE, 'behind': 0, 'lock': False, 'fixed': False, 'top': config.PLAYER_H}
        a.update(config.COMBO[step])
        over = config.PILLOW_COMBO.get(self.pillow())
        if over:
            a.update(over[step])
        return a

    def combo_fx(self, step):
        return self.attack_spec(step)['fx']

    def aura(self):
        return None if self.is_dead else config.PILLOW_AURA.get(self.pillow())

    def draw_aura(self, name):
        from objects import fx_sprite
        s = fx_sprite.load(name)
        fx_sprite.draw_frame(s, int(self.aura_t * s.fps) % len(s.frames), self.x, self.y, self.face_dir,
                             k=config.SLASH_FX_SCALE)

    def _draw(self):
        # 무적 중 깜빡임 (경직 중에는 항상 보임)
        if self.invincible > 0 and self.sm.cur not in (Hit, Dead) and int(self.invincible * 12) % 2:
            return
        if self.on_stair and self.stair_moving and not self.dir:    # ↑↓ 로 계단을 걷는 중 (상태는 Idle)
            self.draw_sprite('run', self.sheet.frame_at('run', self.anim))
            return
        self.sm.draw()

    # ---------- 스프라이트 ----------
    @property
    def sheet(self):
        # 장착한 장비 조합의 레이어 시트 (조합마다 한 번만 만든다). 캔버스가 열린 뒤 첫 draw 때 로드
        return sprite_sheet.load_outfit(SHEET, progress.outfit())

    def draw_sprite(self, state, index):
        self.sheet.draw(state, index, self.x, self.y, self.face_dir)

    def progress_frame(self, state, ratio):
        n = self.sheet.frame_count(state)
        return max(0, min(n - 1, int(ratio * n)))

    def draw_air(self):
        """공중이면 점프 프레임(상승 1, 하강 2)을 그리고 True"""
        if self.on_ground:
            return False
        self.draw_sprite('jump', 1 if self.vy > 0 else 2)
        return True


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
        pass                                    # 휘두르기 이펙트는 FxSprite(config.COMBO[..]['fx']) 가 그린다
