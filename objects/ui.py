# 도형/텍스트 그리기 헬퍼 + 꿈속 HUD (글씨는 도트 글씨체 갈무리)
import ctypes
import math
import os

from pico2d import draw_circle, draw_line, draw_rectangle, get_time, load_font, load_image
from sdl2.sdlttf import TTF_SizeUTF8

import camera
import config
import game_framework

_fonts = {}


def get_font(size):
    """도트 글씨체: 요청 크기에 가장 가까운 '또렷한 크기'의 갈무리 (config.PIXEL_FONTS)"""
    if size not in _fonts:
        name, real = next((n, r) for upto, n, r in config.PIXEL_FONTS if size <= upto)
        _fonts[size] = load_font(os.path.join(config.FONT_DIR, name), real)
    return _fonts[size]


def text_width(text, size):
    w, h = ctypes.c_int(), ctypes.c_int()
    TTF_SizeUTF8(get_font(size).font, text.encode('utf-8'), ctypes.byref(w), ctypes.byref(h))
    return w.value


TEXT_SHADOW = (20, 14, 36)      # 글씨 아래 2px 그림자 (도트 1칸): 밤하늘·무늬 위에서도 읽히게


def draw_text(text, x, y, size=20, color=(255, 255, 255), align='left', shadow=True):
    """y는 글자 세로 중앙. align: left / center / right. shadow: 오른쪽 아래로 도트 1칸 그림자"""
    if not text:
        return
    if align == 'center':
        x -= text_width(text, size) / 2
    elif align == 'right':
        x -= text_width(text, size)
    # 도트가 반 칸씩 어긋나지 않게 정수 좌표로
    x, y = int(round(x - camera.offset)), int(round(y - camera.offset_y))
    font = get_font(size)
    if shadow and sum(color) > 200:           # 어두운 글씨(밝은 바탕 위)에는 그림자를 넣지 않는다
        font.draw(x + 2, y - 2, text, TEXT_SHADOW)
    font.draw(x, y, text, color)


# ---------- 도형: 모두 camera.offset / offset_y 를 빼서 그린다 ----------
def line(x1, y1, x2, y2, color, a=255):
    o, oy = camera.offset, camera.offset_y
    draw_line(x1 - o, y1 - oy, x2 - o, y2 - oy, *color, a)


def fill_rect(x1, y1, x2, y2, color, a=255):
    o, oy = camera.offset, camera.offset_y
    draw_rectangle(x1 - o, y1 - oy, x2 - o, y2 - oy, *color, a, filled=True)


def line_rect(x1, y1, x2, y2, color, a=255):
    o, oy = camera.offset, camera.offset_y
    draw_rectangle(x1 - o, y1 - oy, x2 - o, y2 - oy, *color, a)


def fill_circle(x, y, r, color, a=255):
    draw_circle(x - camera.offset, y - camera.offset_y, int(r), *color, a, filled=True)


def circle(x, y, r, color, a=255):
    draw_circle(x - camera.offset, y - camera.offset_y, max(1, int(r)), *color, a)


def fill_ellipse(cx, cy, rx, ry, color, a=255):
    ry = max(1, int(ry))
    for dy in range(-ry, ry + 1):
        dx = rx * math.sqrt(max(0.0, 1 - (dy / ry) ** 2))
        line(cx - dx, cy + dy, cx + dx, cy + dy, color, a)


def bar(x, y, w, h, ratio, fg, bg=(30, 30, 40), border=(230, 230, 240)):
    ratio = max(0.0, min(1.0, ratio))
    fill_rect(x, y, x + w, y + h, bg, 200)
    if ratio > 0:
        fill_rect(x, y, x + w * ratio, y + h, fg)
    line_rect(x, y, x + w, y + h, border)


def draw_heart(x, y, filled):
    color = (230, 60, 80) if filled else (90, 90, 100)
    fill_circle(x - 6, y + 4, 8, color)
    fill_circle(x + 6, y + 4, 8, color)
    for i in range(14):
        line(x - 13 + i, y + 2 - i * 0.9, x + 13 - i, y + 2 - i * 0.9, color)


def draw_shard_icon(x, y, size=8, color=(170, 220, 255)):
    for i in range(size):
        line(x - (size - i), y + i, x + (size - i), y + i, color)
        line(x - (size - i), y - i, x + (size - i), y - i, color)
    fill_circle(x - 2, y + 2, 2, (255, 255, 255))


STAGE_COLORS = [(140, 200, 255), (170, 170, 190), (220, 70, 70), (255, 30, 30)]


class HUD:
    """체력, 악몽 게이지, 조각 수, 방 이름, 보스 체력, 중앙 메시지"""

    def __init__(self, player, nightmare):
        self.player = player
        self.nightmare = nightmare
        self.shards = 0.0
        self.room_name = ''
        self.rooms_cleared = 0
        self.boss = None
        self.enemies = []
        self.world_w = config.SCREEN_W
        self.exit_open = False
        self.message = ''
        self.message_time = 0.0
        self.skill_cd = [0.0, 0.0]

    def show(self, text, duration=1.5):
        self.message = text
        self.message_time = duration

    def update(self):
        if self.message_time > 0:
            self.message_time -= game_framework.frame_time

    def draw(self):
        W, H = config.SCREEN_W, config.SCREEN_H
        p, nm = self.player, self.nightmare

        # 체력
        for i in range(p.max_hp):
            draw_heart(40 + i * 36, H - 40, i < p.hp)
        # 조각
        draw_shard_icon(40, H - 80)
        draw_text(f'{int(self.shards)}', 58, H - 80, 22, (220, 240, 255))

        # 악몽 게이지
        gx, gw = W / 2 - 220, 440
        color = STAGE_COLORS[nm.stage]
        if nm.stage == 3 and int(get_time() * 4) % 2:
            color = (255, 120, 120)
        bar(gx, H - 52, gw, 22, nm.value / 100.0, color)
        for th in (34, 67):
            x = gx + gw * th / 100.0
            line(x, H - 52, x, H - 30, (255, 255, 255))
        draw_text(f'{nm.name}  {nm.value:4.1f}%   조각 ×{nm.shard_mult:.1f}',
                  W / 2, H - 16, 16, (240, 240, 250), 'center')

        # 방 정보
        draw_text(self.room_name, W - 30, H - 35, 20, (240, 240, 250), 'right')
        draw_text(f'돌파한 방 {self.rooms_cleared}', W - 30, H - 62, 16, (200, 200, 220), 'right')
        n = len(self.enemies)
        draw_text(f'남은 적 {n}' if n else '적 없음', W - 30, H - 86, 16,
                  (255, 190, 190) if n else (200, 255, 200), 'right')
        fill_rect(0, 0, W, 60, (15, 12, 30), 150)          # 하단 띠: 무늬 있는 바닥 위에서도 미니맵·안내가 읽히게
        self.draw_minimap(W / 2 - 300, 44, 600)

        # 보스 체력
        if self.boss is not None:
            b = self.boss
            name = '누르미' + ('  [RAGE]' if b.rage else '')
            # 커진 누르미(위로 약 650px 까지)에 가리지 않게 화면 아래쪽 띠 위에 표시
            draw_text(name, W / 2, 100, 20, (255, 200, 200), 'center')
            bar(W / 2 - 300, 68, 600, 16, b.hp / b.MAX_HP, (200, 40, 60))

        # 메시지
        if self.message_time > 0:
            draw_text(self.message, W / 2, H / 2 + 120, 32, (255, 255, 255), 'center')

        self.draw_skills()

        # 조작 안내 (미니맵 아래)
        draw_text('←→ 이동  ↑/C 점프(↓+점프 내려가기)  Z 공격  X 대시  A·S 스킬  SPACE(2초) 깨어나기  ESC 일시정지',
                  W / 2, 18, 15, (220, 220, 230), 'center')

    def draw_skills(self):
        """왼쪽 아래 스킬 2칸: 아이콘, 키, 재사용 대기(어둡게 덮고 남은 초)"""
        import items
        import progress
        for i, key in enumerate(('A', 'S')):
            x1, y1 = 24 + i * 78, 70
            x2, y2 = x1 + 66, y1 + 66
            fill_rect(x1, y1, x2, y2, (25, 20, 45), 190)
            sid = progress.skill_slots[i]
            if sid is not None:
                draw_icon(items.icon(sid), (x1 + x2) / 2, (y1 + y2) / 2)
                cd = self.skill_cd[i]
                if cd > 0:
                    full = items.SKILLS[sid]['cd'] * progress.stat('skill_cd_mul')
                    fill_rect(x1, y1, x2, y1 + (y2 - y1) * min(1.0, cd / full), (10, 8, 20), 170)
                    draw_text(f'{cd:.1f}', (x1 + x2) / 2, (y1 + y2) / 2, 18, (255, 255, 255), 'center')
            line_rect(x1, y1, x2, y2, (200, 185, 240))
            fill_rect(x1, y2 - 18, x1 + 18, y2, (200, 185, 240))
            draw_text(key, x1 + 9, y2 - 9, 14, (30, 20, 50), 'center')

    def draw_minimap(self, x, y, w):
        """방 전체 위치: 플레이어(하늘색), 적(빨강), 보스(크게), 출구(오른쪽 끝)"""
        k = w / self.world_w
        fill_rect(x - 4, y - 7, x + w + 4, y + 7, (20, 20, 35), 160)
        # 지금 보이는 화면 범위
        fill_rect(x + camera.x * k, y - 5, x + (camera.x + config.SCREEN_W) * k, y + 5, (255, 255, 255), 50)
        line(x, y, x + w, y, (150, 150, 170))
        exit_color = (255, 240, 160) if self.exit_open else (110, 100, 130)
        fill_rect(x + w - 3, y - 6, x + w + 3, y + 6, exit_color)
        for e in self.enemies:
            r = 5 if e is self.boss else 3
            fill_circle(x + e.x * k, y, r, (255, 80, 90))
        fill_circle(x + self.player.x * k, y, 4, (140, 210, 255))


# ---------- 장비·스킬 아이콘 (resource/ui/icons, tools/build_icons.py) ----------
_icons = {}


def icon_image(name):
    """name: items.icon(id) 가 돌려주는 'ui/icons/...'"""
    if name not in _icons:
        _icons[name] = load_image(os.path.join(config.RESOURCE_DIR, name + '.png'))
    return _icons[name]


def draw_icon(name, x, y, opacity=1.0):
    """화면 좌표 (x, y) 를 가운데로 아이콘(56px)을 그린다"""
    img = icon_image(name)
    if opacity < 1.0:
        img.opacify(opacity)
    img.draw(int(x) // 2 * 2, int(y) // 2 * 2)
    if opacity < 1.0:
        img.opacify(1.0)
