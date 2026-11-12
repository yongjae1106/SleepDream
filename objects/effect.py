# 타격 이펙트 / 떠오르는 텍스트 (EFFECT 레이어)
import game_framework
import game_world
from objects.ui import circle, draw_text


class Ring:
    def __init__(self, x, y, color=(255, 255, 200), radius=30, duration=0.2):
        self.x, self.y = x, y
        self.color = color
        self.radius = radius
        self.duration = duration
        self.t = 0.0

    def update(self):
        self.t += game_framework.frame_time
        if self.t >= self.duration:
            game_world.remove_object(self)

    def draw(self):
        k = self.t / self.duration
        r = int(self.radius * (0.3 + 0.7 * k))
        a = int(255 * (1 - k))
        for i in range(3):
            circle(self.x, self.y, r - i, self.color, a)


class FloatText:
    def __init__(self, x, y, text, color=(255, 255, 255), size=18, duration=0.8):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.size = size
        self.duration = duration
        self.t = 0.0

    def update(self):
        self.t += game_framework.frame_time
        self.y += 40 * game_framework.frame_time
        if self.t >= self.duration:
            game_world.remove_object(self)

    def draw(self):
        draw_text(self.text, self.x, self.y, self.size, self.color, 'center')
