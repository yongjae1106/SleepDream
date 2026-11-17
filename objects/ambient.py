# 꿈 방 먼 배경 애니메이션: 바람에 흘러가는 하늘, 흔들리는 물결, 반짝이는 별, 반딧불
#   - 흘러가기: 먼 배경 타일을 시간에 따라 천천히 옆으로 민다 (카메라 패럴랙스와 별개)
#   - 물결: 물 영역(수평선 아래)을 2px 줄 단위로 좌우로 흔든다. 수평선에서 멀수록(가까운 물) 크게
#   - 반짝임·반딧불: pixelfx 로 만든 이펙트 시트 (resource/effects/ambient, 만든 방법은 recipe.json)
# 모든 이동량은 짝수 px 로 맞춰 2px 도트 격자가 깨지지 않게 한다.
import math
import random

from pico2d import get_time

from objects.fx_sprite import load as load_fx

FX_SCALE = 2            # pixelfx 1px 도트 -> 게임 2px 도트

# 방(bg)별 설정. y 는 먼 배경 이미지의 아래에서부터 잰 높이(px)
AMBIENT = {
    'cloud': {'drift': 8, 'twinkle': ('effects/ambient/twinkle_day', 12, (440, 680))},
    'star':  {'drift': 3, 'twinkle': ('effects/ambient/twinkle_night', 26, (260, 740))},
    'clock': {'drift': 5, 'twinkle': ('effects/ambient/twinkle_dusk', 14, (420, 730))},
    'water': {'drift': 0, 'twinkle': ('effects/ambient/twinkle_night', 18, (440, 810)),
              'wave': {'top': 404, 'amp': (0, 6), 'speed': 1.4, 'freq': 0.09},
              'firefly': ('effects/ambient/firefly', 10, (170, 380))},
}


def even(v):
    return int(math.floor(v / 2)) * 2


class Ambient:
    def __init__(self, bg, far_w, far_h, seed=None):
        self.cfg = AMBIENT.get(bg, {})
        self.far_w, self.far_h = far_w, far_h
        rnd = random.Random(seed)
        self.sprites = []                    # (sheet, x, y, 위상 s, 속도 배율)
        for key in ('twinkle', 'firefly'):
            if key not in self.cfg:
                continue
            name, count, (y0, y1) = self.cfg[key]
            sheet = load_fx(name)
            for _ in range(count):
                self.sprites.append((sheet, even(rnd.uniform(0, far_w)), even(rnd.uniform(y0, min(y1, far_h - 20))),
                                     rnd.uniform(0, 10), rnd.uniform(0.8, 1.25)))

    def drift_offset(self):
        return get_time() * self.cfg.get('drift', 0)

    def draw_tile(self, img, x, w, h):
        """먼 배경 타일 하나를 x 에 그린다 (물결이 있으면 물 영역을 줄마다 흔들어서)"""
        wave = self.cfg.get('wave')
        if not wave:
            img.draw_to_origin(x, 0, w, h)
            return
        top = wave['top']
        img.clip_draw_to_origin(0, top, img.w, img.h - top, x, top)          # 수평선 위는 그대로
        t = get_time()
        a0, a1 = wave['amp']
        for y in range(0, top, 2):
            depth = 1 - y / top                                               # 0 수평선 .. 1 화면 아래
            amp = a0 + (a1 - a0) * depth
            dx = even(amp * math.sin(t * wave['speed'] * math.tau + y * wave['freq'])) if amp >= 1 else 0
            img.clip_draw_to_origin(0, y, img.w, 2, x + dx, y)

    def draw_sprites(self, tile_x):
        t = get_time()
        for sheet, sx, sy, phase, rate in self.sprites:
            i = int(((t * rate + phase) % sheet.duration) * sheet.fps) % len(sheet.frames)
            fx, fy = sheet.frames[i]
            left, bottom = fx, sheet.sheet_h - fy - sheet.h
            k = FX_SCALE
            # pivot 이 (tile_x + sx, sy) 에 오도록 왼쪽 아래 기준으로 그린다
            ox = tile_x + sx - sheet.pivot[0] * k
            oy = sy - (sheet.h - sheet.pivot[1]) * k
            sheet.image.clip_draw_to_origin(left, bottom, sheet.w, sheet.h, ox, oy, sheet.w * k, sheet.h * k)
