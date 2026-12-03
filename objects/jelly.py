# 별 해파리 (2026-12-04): 2층(물 위의 침실)부터. 공중에 떠서 주인공 위쪽을 맴돌다 별 탄을 쏜다
#   FLOAT (주인공 머리 위 한쪽으로 둥실 다가감) -> SHOOT (움찔 모았다가 펑: 원형으로 퍼지는 별 / 주인공 쪽 세 갈래) -> FLOAT
#   몸에 부딪혀도 다치지 않는다 (탄만 아프다). 탄은 벽·땅에 막히면 사라진다.
import math
import random

import config
import game_framework
import game_world
from objects.enemy import Enemy

C = config.JELLY


class Jelly(Enemy):
    SHEET = 'enemies/jelly'
    MAX_HP = C['hp']
    SHARDS = C['shards']
    W, H = C['w'], C['h']

    def __init__(self, x, surface, terrain, nightmare, target):
        super().__init__(x, surface, terrain, nightmare, target)
        self.min_x, self.max_x = 60, terrain.width - 60          # 떠다녀서 지형에 묶이지 않음
        self.x = max(self.min_x, min(self.max_x, x))              # (부모가 발판 폭으로 자른 x 를 되돌림)
        self.side = random.choice((-1, 1))                       # 주인공의 어느 쪽 위에 머무나
        self.anim = random.random() * 10
        self.cool = random.uniform(1.0, C['shoot_cd'])            # 처음 쏘기까지 (한꺼번에 쏘지 않게)
        self.pattern = random.randrange(2)
        self.fired = False
        self.floor_no = config.JELLY_FROM_FLOOR                  # 몇 층 (spawn 할 때 dream_mode 가 넣음)
        self.set_state('FLOAT')

    def think(self, dt):
        t = self.target
        self.anim += dt
        if self.state == 'FLOAT':
            # 목표: 주인공 머리 위 한쪽. 가끔 반대쪽으로 옮겨 간다
            gx = t.x + self.side * C['keep_x']
            gy = t.y + C['hover']
            dx, dy = gx - self.x, gy - self.y
            d = math.hypot(dx, dy)
            if d > 4:
                step = min(d, C['speed'] * self.speed_mult * dt)
                self.fly(dx / d * step, dy / d * step)
            self.face = 1 if t.x > self.x else -1
            near = abs(t.x - self.x) < C['detect'] and abs(t.y - self.y) < C['detect']
            self.cool -= dt * self.speed_mult
            if self.cool <= 0 and near and not t.is_dead:
                self.set_state('SHOOT')
                self.fired = False
        elif self.state == 'SHOOT':
            if not self.fired and self.timer >= C['windup']:
                self.fire()
                self.fired = True
            if self.timer >= C['windup'] + C['recover']:
                self.cool = C['shoot_cd'] * random.uniform(0.85, 1.15)
                self.pattern = (self.pattern + 1) % 2
                if random.random() < 0.35:
                    self.side = -self.side
                self.set_state('FLOAT')

    def fly(self, dx, dy):
        """떠서 움직이되 땅·벽 속으로는 들어가지 않는다 (가로·세로 따로, 막히면 그쪽만 멈춤)"""
        t = self.terrain
        cy = self.H * 0.5

        def inside(x, y):
            return t.blocked(x, y + cy) or t.blocked(x - self.W / 2, y + cy) or t.blocked(x + self.W / 2, y + cy)                 or t.blocked(x, y + 4) or t.blocked(x, y + self.H)
        if inside(self.x, self.y):                                # 벽 속에서 시작했으면 그냥 빠져나온다
            self.x = max(self.min_x, min(self.max_x, self.x + dx))
            self.y = max(t.floor_y + 40, self.y + dy)
            return
        nx = max(self.min_x, min(self.max_x, self.x + dx))
        if not inside(nx, self.y):
            self.x = nx
        ny = max(t.floor_y + 40, self.y + dy)
        if not inside(self.x, ny):
            self.y = ny

    def fire(self):
        import sound
        sound.play('jelly_shoot')
        mx, my = self.x, self.y + self.H * 0.6
        extra = C['extra_per_floor'] * max(0, self.floor_no - config.JELLY_FROM_FLOOR)     # 층이 오를수록 원형 탄이 많다
        spd = C['bullet_speed'] * (1 + 0.15 * self.nightmare.stage)
        if self.pattern == 0:                                   # 원형으로 퍼짐
            n = C['ring'] + extra
            base = random.random() * math.tau
            for i in range(n):
                a = base + math.tau * i / n
                game_world.add_object(StarBullet(mx, my, math.cos(a) * spd, math.sin(a) * spd, self.terrain, self.target),
                                      game_world.OBJECT)
        else:                                                   # 주인공 쪽 세 갈래
            tx, ty = self.target.x, self.target.y + config.PLAYER_H / 2
            a0 = math.atan2(ty - my, tx - mx)
            for k in range(-1, 2):
                a = a0 + k * C['spread']
                game_world.add_object(StarBullet(mx, my, math.cos(a) * spd * 1.2, math.sin(a) * spd * 1.2,
                                                 self.terrain, self.target), game_world.OBJECT)

    def is_dangerous(self):
        return False

    def draw(self):
        bob = math.sin(self.anim * 2.5) * 5                       # 둥실둥실
        if self.state == 'SHOOT':
            total = C['windup'] + C['recover']
            # 모으기 (0~1 프레임) -> 쏘는 순간 2 -> 3
            i = min(1, int(self.timer / C['windup'] * 2)) if self.timer < C['windup'] else \
                min(3, 2 + int((self.timer - C['windup']) / (total - C['windup']) * 2))
            x = self.x + (math.sin(self.timer * 50) * 2 if self.timer < C['windup'] else 0)
            self.draw_hurt_or('shoot', i, x=x, y=self.y + bob)
        else:
            self.draw_hurt_or('float', self.sheet.frame_at('float', self.anim), y=self.y + bob)
        self.draw_hp_bar()


class StarBullet:
    """탄 (pixelfx projectiles/glint-orb: 반짝이는 작은 구슬): 곧게 날아가 주인공에 닿으면 하트 1.
    베개 공격에 닿으면 톡 터져 사라지고, 벽·땅에 막히거나 시간이 다 되면 사라짐"""
    _sheet = None

    def __init__(self, x, y, vx, vy, terrain, target):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.terrain, self.target = terrain, target
        self.age = 0.0
        self.t = random.random() * 1.2           # 반짝임 위상 (탄마다 다르게, 한 주기 1.2초)

    @property
    def sheet(self):
        if StarBullet._sheet is None:
            from objects.fx_sprite import load
            StarBullet._sheet = load('effects/enemies/orb_bullet')
        return StarBullet._sheet

    def update(self):
        dt = game_framework.frame_time
        self.t += dt
        self.age += dt
        px, py = self.x, self.y
        self.x += self.vx * dt
        self.y += self.vy * dt
        p = self.target
        ab = p.attack_bb()                                  # 베개로 쳐서 지우기
        if ab and ab[0] - 8 < self.x < ab[2] + 8 and ab[1] - 8 < self.y < ab[3] + 8:
            self.pop(self.x, self.y)
            return
        if not p.is_dead:
            bb = p.get_bb()
            r = C['bullet_r']
            if bb and bb[0] - r < self.x < bb[2] + r and bb[1] - r < self.y < bb[3] + r:
                p.take_damage(1, self.x)
                self.pop(self.x, self.y)
                return
        if self.terrain.blocked(self.x, self.y):                  # 벽·땅: 부딪히기 바로 앞 자리에서 톡
            self.pop(px, py)
            return
        if self.age > C['bullet_life'] or not (0 < self.x < self.terrain.width):
            game_world.remove_object(self)

    def pop(self, x, y):
        """톡 터지며 사라짐 (pixelfx impacts/orb-pop): 벽·땅에 부딪힘, 베개로 쳐냄, 주인공에 맞음"""
        from objects.fx_sprite import FxSprite
        game_world.add_object(FxSprite('effects/enemies/orb_pop', x, y, scale=2), game_world.EFFECT)
        game_world.remove_object(self)

    def handle_collision(self, group, other):
        pass

    def get_bb(self):
        return self.x - 5, self.y - 5, self.x + 5, self.y + 5

    def draw(self):
        from objects.fx_sprite import draw_frame
        s = self.sheet
        draw_frame(s, int(self.t * s.fps) % len(s.frames), self.x, self.y, 1, k=2)
