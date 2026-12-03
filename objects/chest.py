# 보상 상자: 방을 처음 깨면 나온다. 닿으면 열리고 장신구 하나 (trinkets.py)
import math
import os

from pico2d import get_time, load_image

import camera
import config
import game_framework
from objects.ui import draw_icon, fill_ellipse, fill_rect

W, H = 64, 48            # 판정 크기 (그림은 resource/ui/chest_closed.png, chest_open.png)
_img = {}


def image(state):
    if state not in _img:
        path = os.path.join(config.RESOURCE_DIR, 'ui', f'chest_{state}.png')
        _img[state] = load_image(path) if os.path.exists(path) else None
    return _img[state]


class Chest:
    def __init__(self, x, y, on_open, opened=False):
        self.x, self.y = x, y              # 발밑 가운데
        self.on_open = on_open
        self.opened = opened
        self.reveal = None                 # 열 때 떠오르는 장신구 아이콘 이름
        self.picked = False                # 장신구 획득 소리를 냈나
        self.t = 0.0

    def update(self):
        self.t += game_framework.frame_time
        if self.opened and self.reveal and not self.picked and self.t >= 0.35:   # 장신구가 떠오를 때
            self.picked = True
            import sound
            sound.play('pickup')

    def get_bb(self):
        return self.x - W / 2, self.y, self.x + W / 2, self.y + H

    def handle_collision(self, group, other):
        if group == 'player:chest' and not self.opened and self.t > 0.5:      # 생기자마자 열리지 않게
            self.opened = True
            self.t = 0.0
            self.reveal = self.on_open(self)

    def draw(self):
        sx, sy = self.x - camera.offset, self.y - camera.offset_y
        if not self.opened:                                  # 반짝이는 빛
            a = 60 + int(40 * math.sin(get_time() * 4))
            fill_ellipse(self.x, self.y + 30, 56, 30, (255, 230, 150), a)
        img = image('open' if self.opened else 'closed')
        if img is not None:
            img.draw_to_origin(int(sx - img.w / 2) // 2 * 2, int(sy) // 2 * 2)
        else:                                                # 그림이 아직 없을 때
            fill_rect(sx - 30, sy, sx + 30, sy + 40, (150, 95, 60))
            fill_rect(sx - 30, sy + 26, sx + 30, sy + 32, (240, 200, 110))
        if self.opened and self.reveal and self.t < 1.6:     # 장신구가 떠올랐다 사라진다
            rise = min(1.0, self.t / 0.4)
            draw_icon(self.reveal, sx, sy + 70 + 50 * rise, max(0.0, 1.0 - max(0.0, self.t - 1.1) / 0.5))
