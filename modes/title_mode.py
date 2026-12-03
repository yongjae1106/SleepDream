# 타이틀: 별빛 도서관 밤하늘(반짝이는 별) + SleepDream 로고 + 하품하는 주인공
#   로고: resource/title/logo.png (tools/build_title.py 가 Title.png 를 2px 도트로 맞춘 것)
import math
import os

from pico2d import clear_canvas, get_events, get_time, load_image, update_canvas
from sdl2 import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_RETURN, SDLK_SPACE

import camera
import config
import game_framework
import progress
from objects import ambient, sprite_sheet
from objects.player import SHEET
from objects.room import bg_image
from objects.ui import draw_text, fill_rect

W, H = config.SCREEN_W, config.SCREEN_H
BG = 'star'                    # 먼 배경: 별빛 도서관 밤하늘
LOGO_Y = H - 250               # 로고 가운데 높이
PLAYER_X, PLAYER_FEET = W / 2, 100

logo = None
amb = None
t0 = 0.0


def init():
    global logo, amb, t0
    camera.reset()
    if logo is None:
        logo = load_image(os.path.join(config.RESOURCE_DIR, 'title', 'logo.png'))
    far = bg_image(BG + '_far')
    amb = ambient.Ambient(BG, far.w, far.h, seed=3)
    t0 = get_time()
    import sound
    sound.music('title')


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
                import sound
                sound.play('confirm')
                from modes import reality_mode
                game_framework.change_mode(reality_mode)
                return


def update():
    pass


def render():
    clear_canvas()
    t = get_time() - t0
    far = bg_image(BG + '_far')
    fill_rect(0, 0, W, H, (32, 45, 93))                 # 먼 배경보다 화면이 높을 때 위쪽 하늘
    # 배경을 화면 가운데에 놓고 반짝이는 별을 얹는다 (좌우는 반복 타일)
    x = (W - far.w) // 2 // 2 * 2
    x -= ((x + far.w - 1) // far.w) * far.w
    while x < W:
        amb.draw_tile(far, x, far.w, far.h)
        amb.draw_sprites(x)
        x += far.w
    fill_rect(0, 0, W, 92, (15, 12, 35), 130)          # 아래쪽을 살짝 어둡게: 안내 문구가 잘 보이게

    # 로고: 천천히 떠오르는 듯 위아래로 (2px 단위)
    bob = int(math.sin(t * 1.6) * 5) // 2 * 2
    logo.draw(W // 2, LOGO_Y + bob)

    # 주인공: 장착한 장비 그대로, 졸린 대기 <-> 하품
    sheet = sprite_sheet.load_outfit(SHEET, progress.outfit())
    cycle = t % 6.0
    if cycle < 4.0:
        sheet.draw('idle', sheet.frame_at('idle', cycle), PLAYER_X, PLAYER_FEET, 1)
    else:
        sheet.draw('waking', sheet.frame_at('waking', cycle - 4.0), PLAYER_X, PLAYER_FEET, 1)

    if int(t * 1.6) % 2 == 0:
        draw_text('SPACE 를 눌러 잠들기', W / 2, 60, 24, (255, 250, 235), 'center')
    draw_text('ESC 종료', W / 2, 24, 14, (170, 165, 210), 'center')
    update_canvas()
