import math
import random

from pico2d import clear_canvas, get_events, get_time, update_canvas
from sdl2 import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_RETURN, SDLK_SPACE

import config
import game_framework
from objects.ui import draw_text, fill_circle, fill_rect

W, H = config.SCREEN_W, config.SCREEN_H
stars = []


def init():
    global stars
    rnd = random.Random(7)
    stars = [(rnd.uniform(0, W), rnd.uniform(200, H), rnd.uniform(1, 3), rnd.uniform(0, 6)) for _ in range(80)]


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                game_framework.quit()
            elif event.key in (SDLK_SPACE, SDLK_RETURN):
                from modes import reality_mode
                game_framework.change_mode(reality_mode)
                return


def update():
    pass


def render():
    clear_canvas()
    t = get_time()
    fill_rect(0, 0, W, H, (18, 16, 45))
    for x, y, r, ph in stars:
        fill_circle(x, y, r, (255, 245, 200), int(140 + 110 * math.sin(t * 2 + ph)))
    fill_circle(W - 220, H - 160, 70, (255, 240, 190))
    fill_circle(W - 190, H - 140, 62, (18, 16, 45))
    # 구름 언덕
    for i in range(9):
        fill_circle(i * 160, 40, 110, (45, 40, 90))

    draw_text('꿈속 던전', W / 2, H / 2 + 80, 72, (240, 230, 255), 'center')
    draw_text('SleepDream', W / 2, H / 2 + 10, 28, (180, 170, 230), 'center')
    if int(t * 2) % 2 == 0:
        draw_text('SPACE 를 눌러 시작', W / 2, H / 2 - 90, 24, (255, 255, 255), 'center')
    draw_text('prototype · 임시 도형 그래픽', W / 2, 30, 15, (140, 130, 190), 'center')
    update_canvas()
