# 입장 컷신 (2026-12-03): 눈이 감기고 -> 층 입장 카드 -> 눈을 뜨며 시작
#   층 카드 (2026-12-04, docs/맵_개편_기획.md 0.3): 꿈의 탑을 따라 지난 층에서 이번 층 높이로 카메라가 올라간다
#   잠들기(현실 -> 꿈)와 다음 층으로 넘어갈 때. 모드가 직접 update()·draw() 한다 (도는 동안 게임은 멈춤).
#   단계: 'close'(눈꺼풀이 위아래에서 감김) -> on_closed() -> 'card'(검은 화면에 층 카드) -> 'open'(눈꺼풀이 열림) -> 끝
import math

from pico2d import get_time

import camera
import config
import game_framework
from objects.ui import draw_text, fill_rect

W, H = config.SCREEN_W, config.SCREEN_H
CLOSE_TIME = 0.8           # 감기는 시간 (끝에 HOLD 만큼 다 감긴 채로)
HOLD = 0.2
OPEN_TIME = 0.8
BLUR_LEVELS = (2, 4, 7, 11) # 감길수록 흐려진다 (PIL 가우스 반지름, 화면을 한 장 찍어서)
CARD_TIME = 3.0
# 탑 층 카드: 연출용 탑 그림(resource/structures/giant_climb_card.png, tools/giant_gen.py ct1~ct9, 1 도트 = 1px)
#   8층 + 꼭대기를 한 조각씩 이어 그림 (첫 조각 512줄, 다음 조각마다 448줄). 층 높이 = 그 층 조각 가운데 (탑 밑에서 px)
TOWER_IMAGE = 'giant_climb_card.png'
TOWER_NAMES = ['구름 정원', '물 위의 침실', '별빛 도서관', '시계탑 복도', '???', '???', '???', '???']   # 5~8층은 아직 없음
TOWER_FLOORS = [(256 + i * 448, n) for i, n in enumerate(TOWER_NAMES)]
TOWER_TOP = 3900                  # 꼭대기 (거대한 눈)
PAN = (0.25, 1.75)                # 카메라가 올라가는 시간 (카드 시작부터 초)
SKY_LOW, SKY_HIGH = (126, 146, 226), (18, 14, 40)   # 탑 아래쪽 하늘 -> 꼭대기 쪽 하늘 (검보라)
_tower = []
BLACK = (6, 5, 14)
LASH = (40, 30, 70)


def eyelids(k):
    """k: 0 = 눈을 뜸, 1 = 다 감김. 위·아래 눈꺼풀이 아몬드 모양으로 (8px 세로 띠로, 2px 도트 격자)"""
    if k <= 0:
        return
    half = H / 2
    for x in range(0, W, 8):
        u = (x + 4 - W / 2) / (W / 2)                    # -1 ~ 1
        # 눈 모양(아몬드): 양옆이 먼저 감기고 가운데가 마지막에 닫힌다 (k = 1 이면 다 감김)
        reach = half * min(1.0, k * (1.0 + 0.8 * u * u))
        reach = int(reach) // 2 * 2
        if k >= 0.999:
            reach = int(half) + 2
        fill_rect(x, H - reach, x + 8, H, BLACK)          # 위 눈꺼풀
        fill_rect(x, 0, x + 8, reach, BLACK)              # 아래 눈꺼풀
        if 0 < reach < half:                             # 속눈썹 선
            fill_rect(x, H - reach - 2, x + 8, H - reach, LASH)
            fill_rect(x, reach, x + 8, reach + 2, LASH)


_blur_n = [0]


def snapshot_blurs():
    """지금 화면(컷신을 그리기 직전)을 찍어 BLUR_LEVELS 단계로 흐린 그림들 (pico2d Image)"""
    import ctypes
    import os
    import tempfile
    import sdl2
    import pico2d.pico2d as P2
    from pico2d import load_image
    from PIL import Image, ImageFilter
    buf = ctypes.create_string_buffer(W * H * 4)
    sdl2.SDL_RenderReadPixels(P2.renderer, None, sdl2.SDL_PIXELFORMAT_ABGR8888, buf, W * 4)
    shot = Image.frombuffer('RGBA', (W, H), buf.raw, 'raw', 'RGBA', 0, 1).convert('RGB')
    small = shot.resize((W // 2, H // 2))                   # 반으로 줄여 흐리면 빠르다
    out = []
    for i, r in enumerate(BLUR_LEVELS):
        _blur_n[0] += 1
        path = os.path.join(tempfile.gettempdir(), f'sleepdream_blur_{_blur_n[0] % 16}.png')
        small.filter(ImageFilter.GaussianBlur(r / 2)).save(path, compress_level=1)   # 반 크기 그대로 (그릴 때 2배)
        out.append(load_image(path))
    return out


def draw_blur(levels, b):
    """b: 0 = 안 흐림, 1 = 가장 흐림. 단계 사이는 겹쳐서 부드럽게"""
    if not levels or b <= 0:
        return
    x = b * len(levels)
    i = min(len(levels) - 1, int(x))
    if i > 0 or x >= 1:
        base = levels[i - 1] if x < len(levels) else levels[-1]
        base.draw(W / 2, H / 2, W, H)
    top = levels[i]
    top.opacify(min(1.0, x - i) if x < len(levels) else 1.0)
    top.draw(W / 2, H / 2, W, H)
    top.opacify(1.0)


class Cutscene:
    """phases: 'close' 부터 할지 (False 면 감긴 채로 카드부터). card: dict(title, sub, theme, floor) 또는 None"""

    def __init__(self, card=None, on_closed=None, on_done=None, close=True, open_=True):
        self.card = card
        self.on_closed = on_closed
        self.on_done = on_done
        self.open_ = open_
        self.phase = 'close' if close else ('card' if card else 'open')
        self.t = 0.0
        self.blurs = None                  # 단계가 바뀌면 다시 찍는다
        if not close and on_closed:
            on_closed()

    @property
    def active(self):
        return self.phase != 'done'

    def update(self):
        self.t += game_framework.frame_time
        if self.phase == 'close' and self.t >= CLOSE_TIME + HOLD:
            self.t = 0.0
            self.blurs = None
            if self.on_closed:
                self.on_closed()
            self.phase = 'card' if self.card else ('open' if self.open_ else 'done')
        elif self.phase == 'card' and self.t >= CARD_TIME:
            self.t = 0.0
            self.blurs = None
            self.phase = 'open' if self.open_ else 'done'
        elif self.phase == 'open' and self.t >= OPEN_TIME:
            self.phase = 'done'
        if self.phase == 'done' and self.on_done:
            self.on_done()

    def draw(self):
        with camera.screen_space():
            if self.phase == 'close':
                if self.blurs is None:
                    self.blurs = snapshot_blurs()
                k = min(1.0, self.t / CLOSE_TIME)
                k = k * k * (3 - 2 * k)
                draw_blur(self.blurs, k)                    # 감길수록 흐려진다
                eyelids(k)
            elif self.phase == 'card':
                self.draw_card()
            elif self.phase == 'open':
                if self.blurs is None:
                    self.blurs = snapshot_blurs()
                u = min(1.0, self.t / OPEN_TIME)
                k = 1 - u
                k = k * k * (3 - 2 * k)
                draw_blur(self.blurs, min(1.0, k * 1.3))   # 뜨면서 초점이 돌아온다
                # 한 번 살짝 떴다 감았다 (졸린 눈) 뒤에 다 뜬다
                eyelids(min(1.0, k + 0.25 * max(0.0, math.sin(u * math.pi * 2)) * (1 - u)))

    def draw_card(self):
        """꿈의 탑 층 카드: 지난 층 높이에서 이번 층 높이로 탑을 따라 올라가고, 층 표시가 반짝인 뒤 층 이름"""
        import os
        from pico2d import load_image
        c = self.card
        if not _tower:
            _tower.append(load_image(os.path.join(config.RESOURCE_DIR, 'structures', TOWER_IMAGE)))
        img = _tower[0]
        n = len(TOWER_FLOORS)
        cur = min(c['floor'], n) - 1                   # 탑에 그린 층까지 (8층)
        to_y = TOWER_FLOORS[cur][0]
        from_y = TOWER_FLOORS[cur - 1][0] if cur > 0 else -260   # 첫 층: 탑 밑 구름에서
        u = min(1.0, max(0.0, (self.t - PAN[0]) / (PAN[1] - PAN[0])))
        u = u * u * (3 - 2 * u)
        view = from_y + (to_y - from_y) * u            # 화면 가운데에 오는 탑 높이
        fade = min(1.0, self.t / 0.35) * min(1.0, (CARD_TIME - self.t) / 0.3)
        # 하늘: 탑의 높이에 따라 위로 갈수록 검보라
        for sy in range(0, H, 8):
            k = min(1.0, max(0.0, (view + sy + 4 - H / 2) / TOWER_TOP)) ** 1.3
            col = tuple(int(a + (b - a) * k) for a, b in zip(SKY_LOW, SKY_HIGH))
            fill_rect(0, sy, W, sy + 8, col)
        tx = W / 2 + 120
        # 최종 보스(꼭대기의 거대한 눈)의 흔적: 탑 위 하늘에 금·틈·별 룬·촉수 그림자 (pixelfx arcane/sky-rift).
        # 층이 오를수록 단계가 올라 커진다 (눈 자체는 안 보임). 탑 뒤에 그려 탑 꼭대기 너머 하늘에 걸린 느낌
        from objects.fx_sprite import draw_frame, load
        stage = min(8, c['floor'])
        rift = load(f'effects/sky/rift_{stage}')
        rift_k = min(1.0, self.t / 0.6) * fade
        if rift_k > 0:
            rift.image.opacify(rift_k)
            draw_frame(rift, int(self.t * rift.fps) % len(rift.frames), tx, H - 150, 1, 0, 2)
            rift.image.opacify(1.0)
        # 탑, 탑 밑이 화면 가운데에서 view 만큼 아래
        bottom = int(H / 2 - view)
        img.draw_to_origin(int(tx - img.w / 2), bottom)              # 그림 1 도트 = 1px (촘촘하게)
        # 층 표시: 탑 왼쪽에 점과 이름. 지나온 층 연보라, 이번 층 반짝이는 금색, 아직 안 간 층은 어둡게
        for i, (fy, name) in enumerate(TOWER_FLOORS):
            y = bottom + fy
            if not (-20 < y < H + 20):
                continue
            x = tx - 260                                                     # 탑(폭 약 340px)에 안 겹치게
            on = i == cur and u >= 1.0
            col = (186, 148, 202) if i < cur else (255, 230, 150) if i == cur else (70, 64, 104)
            fill_rect(x, y - 1, x + 50, y + 1, col, 160)                     # 탑 쪽으로 짧은 선
            fill_rect(x - 6, y - 6, x + 6, y + 6, col)
            if on and int(get_time() * 4) % 2:
                fill_rect(x - 10, y - 10, x + 10, y + 10, (255, 230, 150), 90)
            draw_text(f'{i + 1}층  {name}', x - 18, y, 18, col if i <= cur else (110, 100, 150), 'right')
        # 이번 층 이름 (다 올라간 뒤 떠오름)
        k = min(1.0, max(0.0, (self.t - PAN[1]) / 0.35)) * fade
        if k > 0:
            draw_text(c['title'], 150, H / 2 + 120, 44, tuple(int(v * k + 20 * (1 - k)) for v in (255, 240, 200)))
            draw_text(c['sub'], 152, H / 2 + 76, 22, tuple(int(v * k + 20 * (1 - k)) for v in (215, 205, 240)))
        # 처음·끝에 검은 화면에서 밝아지고 어두워짐
        if fade < 1.0:
            fill_rect(0, 0, W, H, BLACK, int(255 * (1 - fade)))

    @staticmethod
    def draw_frame(x, y, w, h):
        """그림 창 테두리: UI 키트와 같은 남색·연보라 선"""
        for (c, d) in (((10, 12, 43), 0), ((186, 148, 202), 2), ((10, 12, 43), 4)):
            fill_rect(x - d - 2, y - d - 2, x + w + d + 2, y - d, c)
            fill_rect(x - d - 2, y + h + d, x + w + d + 2, y + h + d + 2, c)
            fill_rect(x - d - 2, y - d, x - d, y + h + d, c)
            fill_rect(x + w + d, y - d, x + w + d + 2, y + h + d, c)

    def draw_sleeper(self, x, y, fade):
        """잠든 주인공 (쓰러진 자세 마지막 프레임 = 누워 자는 모습) + Zz"""
        import progress
        from objects import sprite_sheet
        sheet = sprite_sheet.load_outfit('player/player', progress.outfit())
        bob = int(math.sin(self.t * 2.4) * 3) // 2 * 2
        n = sheet.frame_count('dead')
        sheet.draw('dead', n - 1, x, y + bob, 1)
        for i, s in enumerate((16, 20, 26)):
            ph = (self.t * 0.8 + i * 0.33) % 1.0
            draw_text('z' if i < 2 else 'Z', x + 40 + i * 16 + ph * 10, y + 70 + i * 18 + ph * 30, s,
                      (230, 225, 255))
