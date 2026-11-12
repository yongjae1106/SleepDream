from pico2d import open_canvas, close_canvas
import pico2d.pico2d as p2d
from sdl2 import (SDL_BLENDMODE_BLEND, SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint,
                  SDL_SetRenderDrawBlendMode, SDL_SetWindowTitle)

import config
import game_framework
from modes import title_mode as start_mode

SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')   # 도트: 확대해도 nearest-neighbor 로 선명하게
open_canvas(config.SCREEN_W, config.SCREEN_H)
SDL_SetRenderDrawBlendMode(p2d.renderer, SDL_BLENDMODE_BLEND)   # 반투명 도형(악몽 필터 등)
SDL_SetWindowTitle(p2d.window, config.WINDOW_TITLE.encode('utf-8'))
game_framework.run(start_mode)
close_canvas()
