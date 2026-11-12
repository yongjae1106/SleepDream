# 상점 (현실 위에 push): ↑↓ 선택, Z/ENTER 구매, X/ESC 닫기
from pico2d import clear_canvas, get_events, update_canvas
from sdl2 import (SDL_KEYDOWN, SDL_QUIT, SDLK_DOWN, SDLK_ESCAPE, SDLK_RETURN, SDLK_UP,
                  SDLK_x, SDLK_z)

import config
import game_framework
import game_world
import progress
from objects.ui import draw_shard_icon, draw_text, fill_rect, line_rect

W, H = config.SCREEN_W, config.SCREEN_H
KEYS = ['hp', 'atk']
cursor = 0
notice = ''


def init():
    global cursor, notice
    cursor, notice = 0, ''


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    global cursor, notice
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type != SDL_KEYDOWN:
            continue
        if event.key in (SDLK_ESCAPE, SDLK_x):
            game_framework.pop_mode()
            return
        if event.key == SDLK_UP:
            cursor = (cursor - 1) % len(KEYS)
        elif event.key == SDLK_DOWN:
            cursor = (cursor + 1) % len(KEYS)
        elif event.key in (SDLK_z, SDLK_RETURN):
            key = KEYS[cursor]
            name = config.UPGRADES[key]['name']
            if progress.is_maxed(key):
                notice = f'{name}은(는) 이미 최대 레벨입니다'
            elif progress.buy(key):
                notice = f'{name} 강화 완료! (Lv.{progress.levels[key]})'
            else:
                notice = '꿈 조각이 부족합니다'


def update():
    pass


def render():
    clear_canvas()
    game_world.render()
    fill_rect(0, 0, W, H, (0, 0, 0), 140)

    x1, y1, x2, y2 = W / 2 - 300, H / 2 - 170, W / 2 + 300, H / 2 + 190
    fill_rect(x1, y1, x2, y2, (45, 35, 70), 240)
    line_rect(x1, y1, x2, y2, (200, 180, 240))
    draw_text('꿈 조각 교환소', W / 2, y2 - 40, 30, (255, 240, 255), 'center')
    draw_shard_icon(W / 2 - 70, y2 - 85, 8)
    draw_text(f'보유 조각 {progress.shards}', W / 2 - 52, y2 - 85, 20, (200, 230, 255))

    for i, key in enumerate(KEYS):
        u = config.UPGRADES[key]
        lv = progress.levels[key]
        y = y2 - 150 - i * 75
        selected = i == cursor
        if selected:
            fill_rect(x1 + 30, y - 28, x2 - 30, y + 28, (110, 90, 160), 220)
        cost = '최대' if progress.is_maxed(key) else f'{progress.upgrade_cost(key)} 조각'
        color = (255, 255, 255) if selected else (190, 180, 210)
        draw_text(f'{"▶ " if selected else "   "}{u["name"]} +{u["step"]}', x1 + 50, y, 22, color)
        draw_text(f'Lv.{lv}/{u["max"]}', W / 2 + 40, y, 20, color, 'center')
        draw_text(cost, x2 - 50, y, 20, color, 'right')

    draw_text(notice, W / 2, y1 + 70, 18, (255, 230, 150), 'center')
    draw_text('↑↓ 선택   Z 구매   X 닫기', W / 2, y1 + 30, 16, (200, 190, 220), 'center')
    update_canvas()
