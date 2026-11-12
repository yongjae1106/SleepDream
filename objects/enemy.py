# 적 공통 부모
import camera
import game_framework
from objects.ui import bar


class Enemy:
    MAX_HP = 30
    SHARDS = 2
    W, H = 60, 60

    def __init__(self, x, floor_y, nightmare, target):
        self.x, self.y = x, floor_y
        self.floor_y = floor_y
        self.nightmare = nightmare
        self.target = target
        self.hp = self.MAX_HP
        self.face = -1
        self.flash = 0.0
        self.state = None
        self.timer = 0.0
        self.min_x, self.max_x = 60, camera.world_w - 90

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
        self.timer += dt
        self.think(dt)

    def think(self, dt):
        pass

    def draw_hp_bar(self):
        if self.hp < self.MAX_HP:
            bar(self.x - 30, self.y + self.H + 12, 60, 6, self.hp / self.MAX_HP, (240, 80, 90),
                border=(40, 40, 50))
