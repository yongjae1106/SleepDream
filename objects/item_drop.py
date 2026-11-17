# 장비 드롭: 적이 떨어뜨린 장비 아이콘이 튀어나와 지형에 떨어지고, 플레이어가 닿으면 줍는다
#   주운 장비는 이번 꿈의 가방(dream_mode.run_items)에 들어가고, 깨어나거나 보스를 잡으면 가져간다 (죽으면 잃음)
import math
import random

import camera
import config
import game_framework
import items
from objects.ui import draw_icon, fill_ellipse

GRAVITY = 1400
HALF = 22


class ItemDrop:
    def __init__(self, item_id, x, y, terrain, on_collect):
        self.item_id = item_id
        self.x, self.y = x, y
        self.terrain = terrain
        self.vx = random.uniform(-120, 120)
        self.vy = 560
        self.on_collect = on_collect
        self.age = 0.0
        self.landed = False
        self.collected = False

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        if self.landed:
            return
        self.vy -= GRAVITY * dt
        self.x = self.terrain.move_x(self.x, self.vx * dt, HALF, self.y)
        new_y = self.y + self.vy * dt
        top = self.terrain.land(self.x - HALF, self.x + HALF, self.y, new_y)
        if top is not None:
            self.y, self.landed = top, True
        else:
            self.y = new_y

    def get_bb(self):
        return self.x - HALF, self.y, self.x + HALF, self.y + 2 * HALF

    def handle_collision(self, group, other):
        if group == 'player:item' and self.age > config.ITEM_PICKUP_DELAY and not self.collected:
            self.collected = True
            self.on_collect(self)

    def draw(self):
        rarity = items.ITEMS[self.item_id]['rarity']
        bob = int(math.sin(self.age * 4) * 3) // 2 * 2 if self.landed else 0
        # 희귀도 색 빛 (뒤에 깔리는 타원, 월드 좌표)
        a = 70 + int(40 * math.sin(self.age * 5))
        fill_ellipse(self.x, self.y + HALF + bob, HALF + 8, HALF + 4, items.RARITY_COLORS[rarity], a)
        draw_icon(items.icon(self.item_id), self.x - camera.offset, self.y + HALF + bob - camera.offset_y)
