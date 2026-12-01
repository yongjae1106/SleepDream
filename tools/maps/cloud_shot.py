"""구름 정원 전체를 HUD 없이 렌더링한다. python tools/maps/cloud_shot.py"""
import ctypes
import os
from pathlib import Path
import sys

from PIL import Image
import pico2d.pico2d as pico
import sdl2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import camera
import config
from objects import room as rooms
from objects.nightmare import Nightmare
from objects.player import Player
from objects.shadow import Shadow
from objects.sheep import Sheep


def capture():
    sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    pico.open_canvas(config.SCREEN_W, config.SCREEN_H)
    sdl2.SDL_HideWindow(pico.window)
    try:
        room = rooms.Room()
        room.load(0)
        w, h = room.width, room.height + camera.BELOW_FLOOR
        texture = sdl2.SDL_CreateTexture(pico.renderer, sdl2.SDL_PIXELFORMAT_ABGR8888,
                                         sdl2.SDL_TEXTUREACCESS_TARGET, w, h)
        if not texture or sdl2.SDL_SetRenderTarget(pico.renderer, texture) < 0:
            raise RuntimeError('전체 방 렌더링 대상 생성 실패')
        try:
            pico.canvas_width, pico.canvas_height = w, h
            config.SCREEN_W, config.SCREEN_H = rooms.W, rooms.H = w, h
            camera.reset(room.width, room.height)
            camera.y = camera.offset_y = -camera.BELOW_FLOOR
            sdl2.SDL_SetRenderDrawBlendMode(pico.renderer, sdl2.SDL_BLENDMODE_BLEND)
            room.draw()
            player = Player(combat=True)
            player.x, player.y = room.start
            player.draw()
            nightmare = Nightmare()
            for x, y, kind in room.level.spawns:
                cls = Shadow if kind == 'shadow' else Sheep
                monster = cls(x, (x-60, x+60, y), room.terrain, nightmare, player)
                # 화면 표시용 체력바 없이 평소 스프라이트를 그린다.
                state = 'hide' if kind == 'shadow' else 'walk'
                monster.draw_sprite(state, 0, opacity=.65 if kind == 'shadow' else 1)
            buf = ctypes.create_string_buffer(w * h * 4)
            if sdl2.SDL_RenderReadPixels(pico.renderer, None, sdl2.SDL_PIXELFORMAT_ABGR8888,
                                        buf, w * 4) < 0:
                raise RuntimeError('게임 화면 읽기 실패')
            out = ROOT / 'resource/concept/levels/cloud/result_full.png'
            Image.frombytes('RGBA', (w, h), buf.raw).convert('RGB').save(out)
            print(f'전체 방 저장 {out}')
        finally:
            sdl2.SDL_SetRenderTarget(pico.renderer, None)
            sdl2.SDL_DestroyTexture(texture)
    finally:
        pico.close_canvas()


if __name__ == '__main__':
    capture()
