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
TOWER_TOP = 4220                  # 꼭대기 거대한 눈의 높이 (꼭대기 csa·csb: 768 폭, 하늘 틈 약 760x680, 탑 그림 768x4448px)
# 마지막 층(8층)은 꼭대기 (그 층 조각 가운데가 아니라 눈 높이에 표시: 7층과 꼭대기 사이에 8층이 하나 더 보이지 않게)
TOWER_FLOORS = [(256 + i * 448, n) for i, n in enumerate(TOWER_NAMES[:-1])] + [(TOWER_TOP, TOWER_NAMES[-1])]
FINAL_PAN = 1.6                   # 마지막 층(8층): 탑 꼭대기를 지나 하늘의 거대한 눈까지 더 올라가는 시간
FINAL_EXTRA = 2.4                 #   그만큼 + 여운으로 장면을 늘림
FINAL_VIEW = TOWER_TOP - 120      #   카메라가 멈추는 높이: 꼭대기 하늘 틈 전체가 화면에 (눈은 화면 위쪽)
FINAL_LINE = '그것이 보고 있다'
PAN = (0.25, 1.75)                # 카메라가 올라가는 시간 (카드 시작부터 초)
SKY_LOW, SKY_HIGH = (126, 146, 226), (18, 14, 40)   # 탑 아래쪽 하늘 -> 꼭대기 쪽 하늘 (검보라)
_tower = []


def rand01(i, k):
    """0~1 고정 난수 (컷신 배경의 별·구름 자리)"""
    v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return v - math.floor(v)


SEA_BACK = [70]                              # 구름 바다 뒷줄 높이 (탑 밑에서 px, 탑 뒤)
SEA_FRONT = [-10, -110, -210, -310, -410, -510, -610]   # 앞줄들 (탑 밑동 앞 -> 아래로)
SEA_FILL = (196, 206, 238)                   # 맨 아랫줄 아래 구름 속 색 (구름 그늘색)
_clouds = {}
_layout = []


def climb_clouds():
    """층 연출 배경 구름 (resource/ui/climb/cloud_<묶음><n>.png): a·b 큰 덩어리, c 중간 구름"""
    if not _clouds:
        import os
        from pico2d import load_image
        d = os.path.join(config.RESOURCE_DIR, 'ui', 'climb')
        for n in sorted(f for f in os.listdir(d) if f.startswith('cloud_')):
            _clouds[n[len('cloud_'):-4]] = load_image(os.path.join(d, n))
    return _clouds


def cloud_layout():
    """(높이, 화면 가로 비율, 그림, 패럴랙스, 진하기, 뒤집기) 목록: 높이 150px 마다 먼 겹 1~2 개 + 가까운 겹 1 개"""
    if not _layout:
        names = sorted(climb_clouds())
        big = [n for n in names if n[0] in 'ab']
        mid = [n for n in names if n[0] == 'c'] or names
        for row in range(-1, 30):
            Y = row * 150
            for j in range(1 + (row % 2)):                     # 먼 겹: 중간 구름, 조금 흐리게
                k = row * 7 + j
                _layout.append((Y + rand01(k, 11) * 90, rand01(k, 12), mid[int(rand01(k, 13) * len(mid)) % len(mid)],
                                0.45, 0.75, rand01(k, 14) < 0.5))
            k = row * 7 + 5                                    # 가까운 겹: 큰 덩어리
            _layout.append((Y + 40 + rand01(k, 11) * 80, rand01(k, 12), big[int(rand01(k, 13) * len(big)) % len(big)],
                            0.7, 1.0, rand01(k, 14) < 0.5))
        _layout.sort(key=lambda c: c[3])                       # 먼 겹부터 그린다
    return _layout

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
        final = bool(card) and card.get('floor', 0) >= len(TOWER_FLOORS)
        self.card_time = CARD_TIME + (FINAL_EXTRA if final else 0)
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
        elif self.phase == 'card' and self.t >= self.card_time:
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
        final = cur == n - 1
        if final:                                      # 마지막 층: 탑 꼭대기를 지나 하늘의 거대한 눈까지
            to_y = FINAL_VIEW
        pan_end = PAN[1] + (FINAL_PAN if final else 0)
        u = min(1.0, max(0.0, (self.t - PAN[0]) / (pan_end - PAN[0])))
        u = u * u * (3 - 2 * u)
        view = from_y + (to_y - from_y) * u            # 화면 가운데에 오는 탑 높이
        fade = min(1.0, self.t / 0.35) * min(1.0, (self.card_time - self.t) / 0.3)
        # 하늘: 탑의 높이에 따라 위로 갈수록 검보라
        for sy in range(0, H, 8):
            k = min(1.0, max(0.0, (view + sy + 4 - H / 2) / TOWER_TOP)) ** 1.3
            col = tuple(int(a + (b - a) * k) for a, b in zip(SKY_LOW, SKY_HIGH))
            fill_rect(0, sy, W, sy + 8, col)
        tx = W / 2 + 120
        # 배경도 탑을 따라 올라간다: 높이 Y (탑 밑에서 px) 에 있는 것은 화면 y = H/2 + (Y - view) * 패럴랙스
        def at(Y, par):
            return H / 2 + (Y - view) * par
        # 먼 별 (0.35): 높이 오를수록 많고 밝게
        for i in range(260):
            Y = 300 + rand01(i, 1) * 4600
            sy = at(Y, 0.35)
            if not (0 <= sy < H):
                continue
            k = min(1.0, max(0.0, (Y - 900) / 2600))
            tw = 0.5 + 0.5 * math.sin(self.t * 3 + i * 1.7)
            if rand01(i, 3) < 0.25 + 0.75 * k:
                a = int(255 * (0.25 + 0.75 * k) * (0.4 + 0.6 * tw))
                x = int(rand01(i, 2) * W) // 2 * 2
                fill_rect(x, int(sy) // 2 * 2, x + 2, int(sy) // 2 * 2 + 2, (255, 246, 220), a)
        # 구름 (tools/climb_clouds.py, 1 도트 = 1px): 하늘을 채우게 높이 150px 마다 2~3 개씩 화면 폭 전체에.
        # 먼 겹(0.45, 중간 구름, 조금 흐리게)과 가까운 겹(0.7, 큰 덩어리) 두 겹. 위로 갈수록 하늘에 녹아 흐려진다
        imgs = climb_clouds()
        for Y, xr, name, par, alpha, flip in cloud_layout():
            cl = imgs[name]
            sy = at(Y, par)
            if not (-cl.h < sy < H + cl.h):
                continue
            x = xr * (W + 400) - 200 + math.sin(self.t * 0.3 + Y) * 6
            cl.opacify(fade * alpha * max(0.3, 1.0 - 0.7 * Y / TOWER_TOP) * (1 - 0.75 * u if final else 1))
            if flip:
                cl.composite_draw(0, 'h', int(x), int(sy), cl.w, cl.h)
            else:
                cl.draw(int(x), int(sy))
            cl.opacify(1.0)
        self.draw_cloud_sea(at, tx, fade, back=True)       # 탑 밑의 구름 바다 (뒷줄: 탑 뒤)
        # 탑, 탑 밑이 화면 가운데에서 view 만큼 아래
        bottom = int(H / 2 - view)
        shake = 0
        since = self.t - pan_end
        if final and 0 <= since < 0.9:                     # 마지막 층: 눈과 마주친 순간 낮게 떨림
            shake = int(math.sin(since * 55) * 4 * (1 - since / 0.9))
        img.draw_to_origin(int(tx - img.w / 2) + shake, bottom)      # 그림 1 도트 = 1px (촘촘하게)
        self.draw_cloud_sea(at, tx, fade, back=False)      # 구름 바다 앞줄: 탑 밑동을 덮어 구름을 뚫고 솟은 것처럼
        # 층 표시: 탑 왼쪽에 점과 이름. 지나온 층 연보라, 이번 층 반짝이는 금색, 아직 안 간 층은 어둡게
        for i, (fy, name) in enumerate(TOWER_FLOORS):
            y = bottom + fy
            if not (-20 < y < H + 20):
                continue
            top = fy >= TOWER_TOP                       # 꼭대기 표시는 하늘 틈(폭 약 760px) 오른쪽에 (왼쪽 큰 제목과 안 겹치게)
            x = tx + 410 if top else tx - 260
            on = i == cur and u >= 1.0
            col = (186, 148, 202) if i < cur else (255, 230, 150) if i == cur else (70, 64, 104)
            fill_rect(x - 50 if top else x, y - 1, x if top else x + 50, y + 1, col, 160)   # 탑 쪽으로 짧은 선
            fill_rect(x - 6, y - 6, x + 6, y + 6, col)
            if on and int(get_time() * 4) % 2:
                fill_rect(x - 10, y - 10, x + 10, y + 10, (255, 230, 150), 90)
            draw_text(f'{i + 1}층  {name}', x + 18 if top else x - 18, y, 18, col if i <= cur else (110, 100, 150),
                      'left' if top else 'right')
        if final:
            self.draw_dread(pan_end, fade)
        # 이번 층 이름 (다 올라간 뒤 떠오름). 마지막 층은 글자가 떨리고 한 줄이 더 떠오른다
        k = min(1.0, max(0.0, (self.t - pan_end) / 0.35)) * fade
        if k > 0:
            jx = int(math.sin(self.t * 37) * 2) if final else 0
            jy = int(math.cos(self.t * 29) * 1) if final else 0
            draw_text(c['title'], 150 + jx, H / 2 + 120 + jy, 44, tuple(int(v * k + 20 * (1 - k)) for v in (255, 240, 200)))
            draw_text(c['sub'], 152, H / 2 + 76, 22, tuple(int(v * k + 20 * (1 - k)) for v in (215, 205, 240)))
            if final:
                k2 = min(1.0, max(0.0, (self.t - pan_end - 0.6) / 0.8)) * fade
                if k2 > 0:
                    draw_text(FINAL_LINE, 152, H / 2 + 36, 20, tuple(int(v * k2 + 20 * (1 - k2)) for v in (200, 90, 110)))
        # 처음·끝에 검은 화면에서 밝아지고 어두워짐
        if fade < 1.0:
            fill_rect(0, 0, W, H, BLACK, int(255 * (1 - fade)))

    def draw_cloud_sea(self, at, tx, fade, back):
        """탑이 솟아오른 두꺼운 구름 바다 (큰 구름 덩어리를 화면 폭 가득 여러 줄). 탑과 같이 움직여 올라가면 아래로 사라진다.
        back: 탑 뒤 한 줄 / 아니면 탑 밑동 앞에서 화면 아래 끝까지 여러 줄"""
        imgs = climb_clouds()
        big = sorted(n for n in imgs if n[0] in 'ab')
        rows = SEA_BACK if back else SEA_FRONT
        for r, Y in enumerate(rows):
            sy = at(Y, 1.0)
            if sy > H + 300 or sy < -300:
                continue
            step = 330
            x0 = tx - 4 * step + (r % 2) * step / 2
            for c in range(9):
                cl = imgs[big[(r * 3 + c) % len(big)]]
                x = x0 + c * step + math.sin(self.t * 0.25 + r + c) * 5
                y = sy + (c % 3) * 10
                cl.opacify(fade)
                if (r + c) % 2:
                    cl.composite_draw(0, 'h', int(x), int(y), cl.w, cl.h)
                else:
                    cl.draw(int(x), int(y))
                cl.opacify(1.0)
        if not back:                                       # 맨 아랫줄 아래는 구름 속 (빈 하늘이 안 보이게)
            bottom = at(rows[-1], 1.0)
            if bottom > 0:
                fill_rect(0, 0, W, int(bottom), SEA_FILL, int(255 * fade))

    def draw_dread(self, pan_end, fade):
        """마지막 층: 화면 가장자리가 어둡게 조여 오고, 눈과 마주친 뒤 심장 박동처럼 어둠이 두 번 깜빡인다"""
        since = self.t - pan_end
        close = min(1.0, max(0.0, (self.t - PAN[0]) / (pan_end - PAN[0])))
        for i in range(10):                                # 가장자리 어둠 (안쪽으로 갈수록 옅게)
            a = int(fade * close * 150 * (1 - i / 10) ** 2)
            d = 14 * i
            fill_rect(0, H - d - 14, W, H - d, BLACK, a)
            fill_rect(0, d, W, d + 14, BLACK, a)
            fill_rect(d, 0, d + 14, H, BLACK, a)
            fill_rect(W - d - 14, 0, W - d, H, BLACK, a)
        for beat in (0.15, 0.55):                          # 심장 박동 두 번
            x = since - beat
            if 0 <= x < 0.25:
                fill_rect(0, 0, W, H, BLACK, int(fade * 120 * (1 - x / 0.25)))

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
