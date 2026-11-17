# 적 공통 부모
# surface = (x1, x2, y): 적이 서 있는 면(바닥 구간/블록 윗면/발판). 걷는 적은 그 위에서만 움직인다.
import game_framework
from objects import sprite_sheet
from objects.ui import bar


class Enemy:
    SHEET = None          # resource/ 아래 스프라이트 시트 이름 (예: 'enemies/sheep')
    MAX_HP = 30
    SHARDS = 2
    W, H = 60, 60

    def __init__(self, x, surface, terrain, nightmare, target):
        self.surface = surface
        self.terrain = terrain
        self.x, self.y = x, surface[2]
        self.nightmare = nightmare
        self.target = target
        self.hp = self.MAX_HP
        self.face = -1
        self.flash = 0.0
        self.state = None
        self.timer = 0.0
        self.sleep = 0.0      # 자장가로 잠든 남은 시간: 이 동안 멈추고 부딪혀도 다치지 않는다
        self.min_x = surface[0] + self.W / 2
        self.max_x = max(self.min_x, surface[1] - self.W / 2)
        self.x = max(self.min_x, min(self.max_x, x))

    def set_state(self, state):
        self.state = state
        self.timer = 0.0

    @property
    def speed_mult(self):
        return self.nightmare.enemy_speed_mult

    def move(self, dx):
        """경계에 닿으면 True"""
        nx = self.x + dx
        self.x = max(self.min_x, min(self.max_x, nx))
        return self.x != nx

    def get_bb(self):
        return self.x - self.W / 2, self.y, self.x + self.W / 2, self.y + self.H

    def hittable(self):
        return True

    def is_dangerous(self):
        return True

    def same_level(self, margin=80):
        """플레이어가 같은 높이(층)에 있는지"""
        return abs(self.target.y - self.y) < margin

    def take_hit(self, dmg, src_x):
        self.hp -= dmg
        self.flash = 0.12
        self.move((20 if self.x >= src_x else -20))
        return self.hp <= 0

    def handle_collision(self, group, other):
        pass

    def update(self):
        dt = game_framework.frame_time
        self.flash = max(0.0, self.flash - dt)
        if self.sleep > 0:
            self.sleep -= dt
            return
        self.timer += dt
        self.think(dt)

    @property
    def asleep(self):
        return self.sleep > 0

    def think(self, dt):
        pass

    @property
    def sheet(self):
        return sprite_sheet.load(self.SHEET)       # 캔버스가 열린 뒤 첫 draw 때 로드, 종류별로 공유

    def draw_sprite(self, state, index, x=None, y=None, opacity=1.0):
        self.sheet.draw(state, index, self.x if x is None else x, self.y if y is None else y,
                        self.face, opacity)

    def progress_frame(self, state, ratio):
        n = self.sheet.frame_count(state)
        return max(0, min(n - 1, int(ratio * n)))

    def draw_hurt_or(self, state, index, **kw):
        """피격 직후(flash)에는 hurt 프레임"""
        if self.flash > 0:
            self.draw_sprite('hurt', 0 if self.flash > 0.06 else 1, **kw)
        else:
            self.draw_sprite(state, index, **kw)

    def draw_hp_bar(self):
        if self.hp < self.MAX_HP:
            bar(self.x - 30, self.y + self.H + 12, 60, 6, self.hp / self.MAX_HP, (240, 80, 90),
                border=(40, 40, 50))
