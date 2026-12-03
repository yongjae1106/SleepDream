# 입장 컷신 (2026-12-03): 눈이 감기고 -> 아이작처럼 층 입장 카드 -> 눈을 뜨며 시작
#   잠들기(현실 -> 꿈)와 다음 층으로 넘어갈 때. 모드가 직접 update()·draw() 한다 (도는 동안 게임은 멈춤).
#   단계: 'close'(눈꺼풀이 위아래에서 감김) -> on_closed() -> 'card'(검은 화면에 층 카드) -> 'open'(눈꺼풀이 열림) -> 끝
import math

from pico2d import get_time

import camera
import config
import game_framework
from objects.ui import draw_text, fill_rect

W, H = config.SCREEN_W, config.SCREEN_H
CLOSE_TIME = 0.55
OPEN_TIME = 0.6
CARD_TIME = 2.2
BLACK = (6, 5, 14)
LASH = (40, 30, 70)


def eyelids(k):
    """k: 0 = 눈을 뜸, 1 = 다 감김. 위·아래 눈꺼풀이 아몬드 모양으로 (8px 세로 띠로, 2px 도트 격자)"""
    if k <= 0:
        return
    half = H / 2
    for x in range(0, W, 8):
        u = (x + 4 - W / 2) / (W / 2)                    # -1 ~ 1
        # 눈 모양(아몬드): 양옆이 먼저 감기고 가운데가 마지막까지 열려 있다
        reach = half * min(1.0, k * (0.7 + 0.75 * u * u))
        reach = int(reach) // 2 * 2
        if k >= 1:
            reach = int(half) + 2
        fill_rect(x, H - reach, x + 8, H, BLACK)          # 위 눈꺼풀
        fill_rect(x, 0, x + 8, reach, BLACK)              # 아래 눈꺼풀
        if 0 < reach < half:                             # 속눈썹 선
            fill_rect(x, H - reach - 2, x + 8, H - reach, LASH)
            fill_rect(x, reach, x + 8, reach + 2, LASH)


class Cutscene:
    """phases: 'close' 부터 할지 (False 면 감긴 채로 카드부터). card: dict(title, sub, theme, floor) 또는 None"""

    def __init__(self, card=None, on_closed=None, on_done=None, close=True, open_=True):
        self.card = card
        self.on_closed = on_closed
        self.on_done = on_done
        self.open_ = open_
        self.phase = 'close' if close else ('card' if card else 'open')
        self.t = 0.0
        if not close and on_closed:
            on_closed()

    @property
    def active(self):
        return self.phase != 'done'

    def update(self):
        self.t += game_framework.frame_time
        if self.phase == 'close' and self.t >= CLOSE_TIME:
            self.t = 0.0
            if self.on_closed:
                self.on_closed()
            self.phase = 'card' if self.card else ('open' if self.open_ else 'done')
        elif self.phase == 'card' and self.t >= CARD_TIME:
            self.t = 0.0
            self.phase = 'open' if self.open_ else 'done'
        elif self.phase == 'open' and self.t >= OPEN_TIME:
            self.phase = 'done'
        if self.phase == 'done' and self.on_done:
            self.on_done()

    def draw(self):
        with camera.screen_space():
            if self.phase == 'close':
                k = self.t / CLOSE_TIME
                eyelids(k * k * (3 - 2 * k))
            elif self.phase == 'card':
                self.draw_card()
            elif self.phase == 'open':
                k = 1 - self.t / OPEN_TIME
                # 한 번 살짝 떴다 감았다 (졸린 눈) 뒤에 다 뜬다
                k = k * k * (3 - 2 * k)
                eyelids(min(1.0, k + 0.25 * max(0.0, math.sin(min(1.0, self.t / OPEN_TIME) * math.pi * 2)) * (1 - self.t / OPEN_TIME)))

    def draw_card(self):
        c = self.card
        fill_rect(0, 0, W, H, BLACK)
        fade = min(1.0, self.t / 0.35) * min(1.0, (CARD_TIME - self.t) / 0.3)
        if fade <= 0:
            return
        # 가운데 그림 창: 그 층 테마 먼 배경 + 잠든 주인공 + Zz
        from objects.room import ROOMS, bg_image
        pw, ph = 520, 240
        px, py = (W - pw) // 2, (H - ph) // 2 - 10
        bg = bg_image(ROOMS[c['theme']]['bg'] + '_far')
        k = ph / bg.h
        drift = (self.t * 20) % (bg.w * k)
        bg.opacify(fade)
        bg.clip_draw(int(bg.w / 2 - pw / k / 2 + drift / k) % max(1, int(bg.w - pw / k)), 0, int(pw / k), bg.h,
                     px + pw / 2, py + ph / 2, pw, ph)
        bg.opacify(1.0)
        self.draw_frame(px, py, pw, ph)
        self.draw_sleeper(px + pw / 2, py + 40, fade)
        # 층 이름
        draw_text(c['title'], W / 2, py + ph + 70, 40, (255, 240, 200), 'center')
        draw_text(c['sub'], W / 2, py + ph + 30, 20, (205, 195, 235), 'center')
        # 지나온 층 줄 (아이작처럼): 점과 선, 지금 층에 반짝이
        n = max(4, c['floor'] + 1)
        gap = 46
        x0 = W / 2 - (n - 1) * gap / 2
        y = py - 46
        for i in range(n):
            x = x0 + i * gap
            if i < n - 1:
                fill_rect(x + 6, y - 1, x + gap - 6, y + 1, (90, 80, 130) if i + 1 >= c['floor'] else (186, 148, 202))
            col = (186, 148, 202) if i + 1 < c['floor'] else (255, 230, 150) if i + 1 == c['floor'] else (60, 55, 95)
            fill_rect(x - 5, y - 5, x + 5, y + 5, col)
            if i + 1 == c['floor'] and int(get_time() * 4) % 2:
                fill_rect(x - 8, y - 8, x + 8, y + 8, (255, 230, 150), 90)

    @staticmethod
    def draw_frame(x, y, w, h):
        """그림 창 테두리: UI 키트와 같은 남색·연보라 선"""
        for (c, d) in (((10, 12, 43), 0), ((186, 148, 202), 2), ((10, 12, 43), 4)):
            fill_rect(x - d - 2, y - d - 2, x + w + d + 2, y - d, c)
            fill_rect(x - d - 2, y + h + d, x + w + d + 2, y + h + d + 2, c)
            fill_rect(x - d - 2, y - d, x - d, y + h + d, c)
            fill_rect(x + w + d, y - d, x + w + d + 2, y + h + d, c)

    def draw_sleeper(self, x, y, fade):
        """잠든 주인공 (쓰러진 자세 마지막 프레임 = 누워 자는 모습) + Zz"""
        import progress
        from objects import sprite_sheet
        sheet = sprite_sheet.load_outfit('player/player', progress.outfit())
        bob = int(math.sin(self.t * 2.4) * 3) // 2 * 2
        n = sheet.frame_count('dead')
        sheet.draw('dead', n - 1, x, y + bob, 1)
        for i, s in enumerate((16, 20, 26)):
            ph = (self.t * 0.8 + i * 0.33) % 1.0
            draw_text('z' if i < 2 else 'Z', x + 40 + i * 16 + ph * 10, y + 70 + i * 18 + ph * 30, s,
                      (230, 225, 255))
