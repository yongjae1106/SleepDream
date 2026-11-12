# 악몽 게이지 + 악몽 필터
import math

from pico2d import get_time

import camera
import config
from objects.ui import fill_rect


class Nightmare:
    def __init__(self):
        self.value = 0.0

    def add(self, amount):
        self.value = min(100.0, self.value + amount)

    @property
    def stage(self):
        for i in range(len(config.STAGES) - 1, -1, -1):
            if self.value >= config.STAGES[i][1]:
                return i
        return 0

    @property
    def name(self):
        return config.STAGES[self.stage][0]

    @property
    def shard_mult(self):
        # 가위눌림의 ×3.0은 보스 보상용. 일반 조각은 악몽 배율까지만
        return config.STAGES[min(self.stage, 2)][2]

    @property
    def enemy_speed_mult(self):
        return config.STAGE_SPEED_MULT if self.stage >= 1 else 1.0


class NightmareFilter:
    """단계별 반투명 화면 필터 (EFFECT 레이어)"""

    def __init__(self, nightmare):
        self.nightmare = nightmare

    def update(self):
        pass

    def draw(self):
        stage = self.nightmare.stage
        if stage == 0:
            return
        if stage == 1:
            color, a = (90, 90, 100), 70
        elif stage == 2:
            color, a = (150, 0, 10), 60
        else:
            color, a = (170, 0, 0), int(80 + 30 * math.sin(get_time() * 4))
        with camera.screen_space():
            fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, color, a)
