# 현실 모드: 침대(SPACE → 잠들기), 상점(Z → 영구 강화)
from pico2d import clear_canvas, get_events, update_canvas
from sdl2 import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_SPACE, SDLK_z

import camera
import game_framework
import game_world
from objects.player import Player
from objects.room import BED_X, REALITY_UPPER, STAIR, RealityRoom, reality_light

player = None
room = None


def init():
    global player, room
    game_world.clear()
    camera.reset()
    player = Player(combat=False)
    player.x, player.y = BED_X - 90, REALITY_UPPER       # 2층 침대 옆에서 시작
    player.stair = STAIR
    player.light = reality_light            # 집 안 불빛을 받는다
    room = RealityRoom(player)
    player.terrain = room.terrain
    game_world.add_object(room, game_world.BACKGROUND)
    game_world.add_object(player, game_world.OBJECT)


def finish():
    global player, room
    game_world.clear()
    player = room = None


def pause():
    player.reset_input()


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                from modes import pause_mode
                game_framework.push_mode(pause_mode)
                return
            if event.key == SDLK_SPACE and room.near_bed:
                from modes import dream_mode
                game_framework.change_mode(dream_mode)
                return
            if event.key == SDLK_z and room.near_shop:
                from modes import shop_mode
                game_framework.push_mode(shop_mode)
                return
        player.handle_event(event)


def update():
    game_world.update()


def render():
    clear_canvas()
    game_world.render()
    update_canvas()
