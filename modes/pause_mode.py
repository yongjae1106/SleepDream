# 일시 정지 (현실/꿈 위에 push): ESC 계속, Q 타이틀로
from pico2d import clear_canvas, get_events, update_canvas
from sdl2 import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_q

import config
import game_framework
import game_world
from objects.ui import draw_text, fill_rect, nine

W, H = config.SCREEN_W, config.SCREEN_H


def init():
    import sound
    sound.play('pause')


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
            return
        if event.type != SDL_KEYDOWN:
            continue
        if event.key == SDLK_ESCAPE:
            game_framework.pop_mode()
            return
        if event.key == SDLK_q:
            from modes import title_mode
            game_framework.pop_mode()
            game_framework.change_mode(title_mode)
            return


def update():
    pass


def render():
    clear_canvas()
    game_world.render()
    fill_rect(0, 0, W, H, (0, 0, 20), 150)
    nine('panel', W / 2 - 420, H / 2 - 80, W / 2 + 420, H / 2 + 100)
    draw_text('일시 정지', W / 2, H / 2 + 40, 48, (255, 255, 255), 'center')
    draw_text('ESC 계속하기     Q 타이틀로 (꿈에서 나가면 이번 조각은 사라집니다)',
              W / 2, H / 2 - 30, 18, (210, 210, 230), 'center')
    update_canvas()
