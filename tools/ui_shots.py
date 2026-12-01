"""게임 화면(타이틀·현실·상점·꿈속 HUD·일시정지·결과)을 차례로 띄워 캡처한다 (UI 확인용).
    python tools/ui_shots.py <out_dir>
"""
import ctypes
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'

import pico2d  # noqa: E402
import pico2d.pico2d as P2  # noqa: E402
import sdl2  # noqa: E402
from PIL import Image  # noqa: E402

import config  # noqa: E402

sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY, b'0')
pico2d.open_canvas(config.SCREEN_W, config.SCREEN_H)
sdl2.SDL_SetRenderDrawBlendMode(P2.renderer, sdl2.SDL_BLENDMODE_BLEND)
import game_framework  # noqa: E402

W, H = config.SCREEN_W, config.SCREEN_H
shot = {}


def grab():
    buf = ctypes.create_string_buffer(W * H * 4)
    sdl2.SDL_RenderReadPixels(P2.renderer, None, sdl2.SDL_PIXELFORMAT_ABGR8888, buf, W * 4)
    return Image.frombuffer('RGBA', (W, H), buf.raw, 'raw', 'RGBA', 0, 1).copy()


def present():
    shot['img'] = grab()
    sdl2.SDL_RenderPresent(P2.renderer)


def capture(name, mode, frames=20, prepare=None):
    try:
        mode.update_canvas = present
        game_framework.stack = [mode]
        mode.init()
        if prepare:
            prepare()
        game_framework.frame_time = 1 / 60
        for _ in range(frames):
            mode.update()
            mode.render()
        shot['img'].convert('RGB').save(os.path.join(OUT, f'ui_{name}.png'))
        print('ok', name)
    except Exception:
        print('fail', name)
        traceback.print_exc()


from modes import title_mode, reality_mode, shop_mode, dream_mode, pause_mode, result_mode  # noqa: E402

capture('title', title_mode, 60)
capture('reality', reality_mode)
capture('shop', shop_mode)
capture('dream', dream_mode, 90)
try:
    pause_mode.update_canvas = present
    game_framework.stack = [dream_mode, pause_mode]
    pause_mode.init()
    pause_mode.render()
    shot['img'].convert('RGB').save(os.path.join(OUT, 'ui_pause.png'))
    print('ok pause')
except Exception:
    traceback.print_exc()
capture('result', result_mode)
pico2d.close_canvas()
