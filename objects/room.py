# 꿈 방 4종 + 현실 방
# 배경: ai-image-creator 로 생성 → tools/build_backgrounds.py 로 정리한 도트 이미지 (resource/backgrounds)
#   먼 배경(<bg>_far.png): 좌우 반복 타일, 카메라의 FAR_PARALLAX 배 속도로 스크롤
#   중간 장식(props/<bg>_n.png): 바닥선에 세운 소품, MID_PARALLAX 배 속도
# 바닥·블록·발판·문: tools/build_tiles.py 로 정리한 도트 타일 (resource/tiles).
# 지형은 방에 들어갈 때마다 새로 생성된다 (objects/terrain.py).
import math
import os
import random

from pico2d import get_time, load_image

import camera
import config
import progress
from objects import ambient
from objects import level
from objects.terrain import Terrain
from objects.ui import draw_shard_icon, draw_text, fill_rect, nine

W, H = config.SCREEN_W, config.SCREEN_H

ROOMS = [
    {'name': '구름 정원', 'map': 'cloud_b', 'art': 'cloud_garden', 'width': 3200, 'bg': 'cloud', 'sky': (131, 155, 243), 'floor': (235, 240, 255),
     'edge': (200, 210, 240), 'floor_y': 120, 'deco': 'cloud',
     'block': (205, 215, 245), 'plat': (255, 255, 255)},
    {'name': '별빛 도서관', 'map': 'star_b', 'art': 'star_b', 'width': 3800, 'bg': 'star', 'sky': (32, 45, 93), 'floor': (95, 65, 55),
     'edge': (140, 100, 80), 'floor_y': 140, 'deco': 'star',
     'block': (110, 75, 60), 'plat': (165, 115, 75)},
    {'name': '시계탑 복도', 'map': 'clock_b', 'art': 'clock_b', 'width': 3500, 'bg': 'clock', 'sky': (98, 94, 136), 'floor': (70, 60, 85),
     'edge': (150, 130, 170), 'floor_y': 100, 'deco': 'pillar',
     'block': (95, 80, 115), 'plat': (180, 160, 205)},
    {'name': '물 위의 침실', 'map': 'water_b', 'art': 'water_b', 'width': 4000, 'bg': 'water', 'sky': (32, 51, 87), 'floor': (40, 80, 120),
     'edge': (120, 190, 220), 'floor_y': 130, 'deco': 'wave',
     'block': (70, 110, 150), 'plat': (235, 235, 250)},
]

FAR_PARALLAX = 0.25     # 먼 배경 스크롤 비율
RIFT_STAGES = 8         # 먼 하늘의 최종 보스 흔적 단계 수 (resource/effects/sky/rift_<n>)
RIFT_IN_GAME = False    # 게임 배경에 그 흔적을 그릴지 (2026-12-04 일단 끔, 나중에 쓸 수도 있어 코드·그림은 남김)
RIFT_PARALLAX = 0.05    # 그 흔적은 먼 배경보다도 느리게 (아주 먼 하늘)
MID_PARALLAX = 0.45     # 중간 장식 스크롤 비율
FAR_PARALLAX_Y = 0.06   # 위아래로는 먼 배경이 아주 조금만 움직인다 (배경 그림이 화면 한 장 높이라)
MID_PARALLAX_Y = 0.15
MID_SCALE = 1.0         # 중간 장식은 빌드 단계에서 먼 배경 속 오브젝트와 같은 크기·도트(2px)로 맞춤
MID_OPACITY = 0.85      # 먼 배경에 살짝 섞여 뒤로 물러나 보이게
MID_GAP = (120, 360)    # 중간 장식 사이 간격 (떠 있는 오브젝트라 듬성듬성)

# 중간 장식이 놓이는 높이: 소품 아래쪽 y 의 범위 (화면 바닥 기준 px). 먼 배경 속 같은 오브젝트가 있는 높이에 맞춤.
#   구름 정원: 섬은 구름바다 위 하늘에, 구름은 그보다 위
#   별빛 도서관: 섬은 구름층 위, 책·등불은 하늘 여기저기
#   시계탑 복도: 탑 섬은 구름층 위, 톱니바퀴·매달린 시계는 하늘 높이
#   물 위의 침실: 수평선(406) 아래 물 위. 큰 것일수록 가까우니 아래쪽에
PROP_Y = {
    'cloud_0': (240, 380), 'cloud_1': (260, 400), 'cloud_2': (300, 450), 'cloud_3': (390, 540), 'cloud_4': (420, 580),
    'star_0': (220, 340), 'star_1': (250, 400), 'star_2': (280, 520), 'star_3': (260, 500),
    'star_4': (350, 580), 'star_5': (380, 600),
    'clock_0': (180, 280), 'clock_1': (220, 330), 'clock_2': (400, 520), 'clock_3': (430, 560), 'clock_4': (420, 460),
    'water_0': (150, 230), 'water_1': (230, 320), 'water_2': (200, 330), 'water_3': (180, 340), 'water_4': (170, 260),
}
FAR_SCALE = 1.0         # 먼 배경 표시 배율
SAFE_START = 650        # 입구 근처에는 적을 두지 않음
SPAWN_GAP = 160         # 적 사이 최소 간격

BG_DIR = os.path.join(config.RESOURCE_DIR, 'backgrounds')
TILE_DIR = os.path.join(config.RESOURCE_DIR, 'tiles')
_images = {}
_kits = {}
_land_meta = {}


_ldtk_sheets = {}


def ldtk_sheet(folder, name):
    """LDtk 맵 타일 시트 (resource/tiles/<folder>/<name>.png), 없으면 None"""
    key = (folder, name)
    if key not in _ldtk_sheets:
        path = os.path.join(TILE_DIR, folder, name + '.png')
        _ldtk_sheets[key] = load_image(path) if os.path.exists(path) else None
    return _ldtk_sheets[key]


def bg_image(name, folder=BG_DIR):
    key = (folder, name)
    if key not in _images:
        _images[key] = load_image(os.path.join(folder, name + '.png'))
    return _images[key]


def tile_image(name):
    return bg_image(name, TILE_DIR)


_piece_tops = {}


def piece_tops(folder):
    """고정 방 발판 그림마다 밟는 면이 그림 위에서 몇 px 아래인지 (resource/tiles/<폴더>/garden.json)"""
    if folder not in _piece_tops:
        import json
        p = os.path.join(folder, 'garden.json')
        _piece_tops[folder] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    return _piece_tops[folder]


def prop_names(bg):
    d = os.path.join(BG_DIR, 'props')
    return sorted(f[:-4] for f in os.listdir(d) if f.startswith(bg + '_') and f.endswith('.png'))


class Room:
    def __init__(self):
        self.index = 0
        self.data = ROOMS[0]
        self.exit_open = False
        self.sealed = False
        self.ambient = None
        self.mids = []                    # (소품 이미지 이름, 중간 레이어 좌표 x, 아래쪽 y)
        self.terrain = Terrain(W, 120)
        self.level = None
        self.doors = []                   # [{'dir', 'x', 'y', 'label', 'color'}] 층 지도의 이웃 방으로 가는 문 (dream_mode 가 정함)
        self.rift_stage = 0               # 먼 하늘의 최종 보스 흔적 단계 (몇 층인지, dream_mode 가 정함. 0 = 없음)
        self.t = 0.0

    def load(self, index, arena=False, layout_seed=None, mirror=False):
        """index 번 방을 새로 만든다. arena: 보스 싸움터 (같은 테마, 넓고 평평한 한 층).
        layout_seed: 숫자면 고정 지도 대신 그 시드의 무작위 지형 (같은 테마 배경·발판)"""
        self.index = index
        self.data = ROOMS[index]
        self.exit_open = False
        self.arena = arena
        if arena:
            self.level = level.arena(random.random())
        elif config.MAP_TEST:                          # 시험용: 맵 제작 툴로 만든 맵 (resource/maps/<이름>.json)
            self.level = level.load_json_map(config.MAP_TEST, mirror)
        elif config.LDTK_TEST:                         # 시험용: LDtk 로 칠한 맵
            self.level = level.load_ldtk(config.LDTK_TEST, mirror)
        elif layout_seed is not None:
            self.level = level.generate(layout_seed)
        elif self.data.get('map'):                      # 고정 방 (Codex 참고 그림을 따라 만든 칸 지도)
            self.level = level.load_map(self.data['map'], mirror)
        else:
            self.level = level.generate(random.random())
        self.terrain = self.level.terrain
        from objects import structures                   # 큰 구조물 (고정 지도에만)
        fixed = None if arena or layout_seed is not None else self.data.get('map')
        self.structures = structures.place(fixed, self.terrain, mirror) if fixed else []
        self.giants = structures.giants(fixed, mirror, self.width) if fixed else []
        far = bg_image(self.data['bg'] + '_far')
        self.ambient = ambient.Ambient(self.data['bg'], int(far.w * FAR_SCALE), int(far.h * FAR_SCALE))
        # 중간 장식: 이 레이어가 실제로 스크롤되는 길이만큼 소품을 섞어서 늘어놓는다
        rnd = random.Random()
        names = prop_names(self.data['bg'])
        mid_len = W + (self.width - W) * MID_PARALLAX
        self.mids, x = [], rnd.uniform(40, 200)
        bag = []                                  # 섞은 목록을 한 바퀴씩 돌려서 같은 소품이 연달아 오지 않게
        while x < mid_len + 200:
            if not bag:
                last = self.mids[-1][0] if self.mids else None
                bag = names[:]
                rnd.shuffle(bag)
                if len(bag) > 1 and 'props/' + bag[-1] == last:
                    bag[0], bag[-1] = bag[-1], bag[0]
            name = 'props/' + bag.pop()
            w = int(bg_image(name).w * MID_SCALE)
            y0, y1 = PROP_Y.get(name[len('props/'):], (120, 120))
            self.mids.append((name, x + w / 2, ambient.even(rnd.uniform(y0, y1))))
            x += w + rnd.uniform(*MID_GAP)

    @property
    def name(self):
        return self.data['name']

    @property
    def width(self):
        return self.terrain.width

    @property
    def height(self):
        return self.terrain.height

    @property
    def floor_y(self):
        return self.terrain.floor_y

    @property
    def start(self):
        return self.level.start

    @property
    def door_x(self):
        return self.level.door[0]

    @property
    def door_y(self):
        return self.level.door[1]

    def at_exit(self, x, y):
        return abs(x - self.door_x) < 50 and abs(y - self.door_y) < 10

    def door_spots(self, dirs, seed):
        """층 지도 방향(W/E/N/S)마다 이 방의 문 자리 (x, 발 y).
        W = 입구(왼쪽), E = 원래 출구(오른쪽 끝), N = 가장 높은 면, S = 가장 낮은 면 — N·S 는 다른 문과 떨어진 곳에서"""
        rnd = random.Random(seed)
        spots = {}
        if 'W' in dirs:
            spots['W'] = (self.start[0] + 30, self.start[1])
        if 'E' in dirs:
            spots['E'] = (self.door_x, self.door_y)
        surfs = [s for s in self.terrain.surfaces(160)]
        used = list(spots.values()) + [self.start, (self.door_x, self.door_y)]

        def far(x, y):
            return all(abs(x - ux) > 420 or abs(y - uy) > 200 for ux, uy in used)
        for d in ('N', 'S'):
            if d not in dirs:
                continue
            cands = []
            for x1, x2, y in surfs:
                for k in range(6):
                    x = rnd.uniform(x1 + 70, x2 - 70)
                    if far(x, y):
                        cands.append((x, y))
            if not cands:
                cands = [((x1 + x2) / 2, y) for x1, x2, y in surfs] or [(self.width / 2, self.floor_y)]
            pick = max(cands, key=lambda c: (c[1], rnd.random())) if d == 'N' else min(cands, key=lambda c: (c[1], rnd.random()))
            spots[d] = (round(pick[0] / 2) * 2, pick[1])
            used.append(spots[d])
        return spots

    def at_door(self, x, y):
        for d in self.doors:
            if abs(x - d['x']) < 50 and abs(y - d['y']) < 12:
                return d
        return None

    def pick_spawns(self, count, enemy_w):
        """적을 세울 (x, 면) 을 count 개: 고정된 면(땅·발판) 중 입구 칸을 빼고 길이에 비례해 고른다"""
        safe_x, safe_y = level.CHUNK_W, level.CHUNK_H
        surfs = []
        for x1, x2, y in self.terrain.surfaces(enemy_w + 40):
            if y < safe_y and x1 < safe_x:              # 입구 칸 (왼쪽 아래)
                x1 = max(x1, safe_x)
            if x2 - x1 >= enemy_w + 40:
                surfs.append((x1, x2, y))
        out = []
        for _ in range(count):
            if not surfs:
                break
            s = random.choices(surfs, weights=[b - a for a, b, _ in surfs])[0]
            out.append((random.uniform(s[0] + enemy_w / 2, s[1] - enemy_w / 2), s))
        return out

    def update(self):
        import game_framework
        self.t += game_framework.frame_time
        self.terrain.update(game_framework.frame_time)

    def draw(self):
        d = self.data
        with camera.screen_space():
            fill_rect(0, 0, W, H, d['sky'])        # 먼 배경보다 화면이 높을 때 위쪽
            self.draw_far()
            self.draw_rift()
        # 거대 배경 구조물: 거의 배경 급으로 뒤. 먼 하늘(0.25, 세로 0.06) 앞, 떠 있는 섬(0.45, 세로 0.15) 뒤.
        # 움직임도 그 사이로 맞춰 가로·세로가 어긋나 하늘 위를 미끄러지지 않게
        for g in getattr(self, 'giants', []):
            g.draw()
        with camera.screen_space():
            self.draw_mid()
        for s in getattr(self, 'structures', []):        # 큰 구조물: 땅 뒤에 서 있게 땅보다 먼저
            s.draw()
        self.draw_terrain()
        self.draw_door()

    def draw_far(self):
        img = bg_image(self.data['bg'] + '_far')
        w, h = int(img.w * FAR_SCALE), int(img.h * FAR_SCALE)
        amb = self.ambient
        shift = ambient.even(camera.x * FAR_PARALLAX)     # 짝수 px 로 맞춰 2px 도트 격자 유지
        lift = ambient.even(camera.y * FAR_PARALLAX_Y)    # 위로 올라가면 배경은 아주 조금만 내려간다
        x = -(shift % w)
        while x < W:
            amb.draw_tile(img, x, w, h, -lift)
            amb.draw_sprites(x, -lift)              # 반짝이는 별, 반딧불 (먼 배경에 붙어서 함께 흘러감)
            x += w

    def draw_rift(self):
        """최종 보스(꼭대기의 거대한 눈)의 흔적: 먼 하늘의 금·틈·별 룬·촉수 그림자 (pixelfx arcane/sky-rift, 층마다 1~8 단계).
        층이 오를수록 커진다. 먼 하늘에 붙어 아주 느리게 움직인다"""
        stage = min(RIFT_STAGES, self.rift_stage)
        if stage <= 0 or not RIFT_IN_GAME:
            return
        from objects.fx_sprite import draw_frame, load
        s = load(f'effects/sky/rift_{stage}')
        x = ambient.even(W / 2 - 40 - camera.x * RIFT_PARALLAX)          # 미니맵(오른쪽 위)에 안 가리게 가운데 쪽
        y = ambient.even(H - 150 - camera.y * FAR_PARALLAX_Y)
        draw_frame(s, int(self.t * s.fps) % len(s.frames), x, y, 1, 0, 2)

    def draw_mid(self):
        shift = camera.x * MID_PARALLAX
        lift = camera.y * MID_PARALLAX_Y
        for name, mx, my in self.mids:
            img = bg_image(name)
            w, h = int(img.w * MID_SCALE), int(img.h * MID_SCALE)
            sx = ambient.even(mx - shift - w / 2)
            sy = ambient.even(my - lift)
            if sx + w < 0 or sx > W or sy > H or sy + h < 0:
                continue
            img.opacify(MID_OPACITY)
            img.draw_to_origin(sx, sy, w, h)
            img.opacify(1.0)

    # ---------- 지형 (1단계: 임시 그림. 3단계에서 방 테마 사물 그림으로 바꾼다) ----------
    def draw_solid(self, x1, y1, x2, y2):
        kit = self.kit()
        if kit is not None and 'ground' in kit:
            if y2 - y1 <= level.TILE:                         # 한 칸 두께 땅 (위층 바닥 등): 두툼한 발판 그림
                self.draw_piece('plat', x1, x2, y2)
            else:
                self.draw_ground_tiles(x1, y1, x2, y2)
            return
        self.draw_solid_old(x1, y1, x2, y2)

    def draw_ground_tiles(self, x1, y1, x2, y2):
        """땅 덩어리: 3x3 타일(한 칸 40px)로. 모서리는 모서리 타일, 변은 변 타일, 안쪽은 가운데 타일을 반복"""
        img = bg_image('ground', os.path.join(TILE_DIR, self.data['bg'] + '_kit'))
        T = level.TILE
        tw, th = img.w // 3, img.h // 3
        o, oy = camera.offset, camera.offset_y
        nx, ny = int(round((x2 - x1) / T)), int(round((y2 - y1) / T))
        for j in range(ny):                       # j = 0 이 맨 위 줄
            if not camera.visible(x1, x2, bottom=y2 - (j + 1) * T, top=y2 - j * T, margin=40):
                continue
            row = 0 if j == 0 else 2 if j == ny - 1 else 1
            for i in range(nx):
                col = 0 if i == 0 else 2 if i == nx - 1 else 1
                if nx == 1:
                    col = 1
                img.clip_draw_to_origin(col * tw, (2 - row) * th, tw, th,
                                        int(x1 + i * T - o), int(y2 - (j + 1) * T - oy), T, T)

    def draw_solid_old(self, x1, y1, x2, y2):
        """땅 칸 (예전 타일): 지면 타일의 윗부분(윗면 포함)을 칸 높이만큼 잘라 가로로 반복"""
        img = tile_image(self.data['bg'] + '_ground')
        tw, th = img.w, img.h
        o, oy = camera.offset, camera.offset_y
        h = int(min(y2 - y1, th))
        x = x1 - (x1 % tw)
        while x < x2:
            a, b = max(x, x1), min(x + tw, x2)
            if b > a:
                img.clip_draw_to_origin(int(a - x), th - h, int(b - a), h, int(a - o), int(y2 - h - oy))
            x += tw
        if y2 - y1 > th:                                  # 타일보다 긴 벽: 아래는 어둡게 채움
            fill_rect(x1, y1, x2, y2 - th, d_color(self.data['block'], 0.6))

    def kit(self):
        """방 테마 발판 그림 (resource/tiles/<방>_kit, tools/plat_kit.py). 없으면 None (예전 발판 타일)"""
        bg = self.data['bg']
        if bg not in _kits:
            path = os.path.join(TILE_DIR, bg + '_kit', 'kit.json')
            if os.path.exists(path):
                import json
                with open(path, encoding='utf-8') as f:
                    _kits[bg] = json.load(f)
            else:
                _kits[bg] = None
        return _kits[bg]

    def draw_piece(self, name, x1, x2, y, alpha=1.0, dx=0):
        """테마 발판 그림을 [x1, x2] 길이로: 양 끝은 그대로, 가운데 무늬(한 주기)를 반복. 밟는 윗면 = y"""
        meta = self.kit()[name]
        img = bg_image(name, os.path.join(TILE_DIR, self.data['bg'] + '_kit'))
        D = 2
        o, oy = camera.offset - dx, camera.offset_y
        bottom = int(y + meta['top'] * D - img.h - oy)
        width = int(x2 - x1)
        L = min(meta['cap_l'] * D, width // 2 // D * D)
        R = min(meta['cap_r'] * D, width - L)
        M = meta['mid'] * D
        if alpha < 1.0:
            img.opacify(alpha)
        img.clip_draw_to_origin(0, 0, L, img.h, int(x1 - o), bottom)
        img.clip_draw_to_origin(img.w - R, 0, R, img.h, int(x2 - R - o), bottom)
        x, end = x1 + L, x2 - R
        while x < end:
            w = int(min(M, end - x))
            img.clip_draw_to_origin(meta['cap_l'] * D, 0, w, img.h, int(x - o), bottom)
            x += M
        if alpha < 1.0:
            img.opacify(1.0)

    def draw_platform(self, x1, x2, y, alpha=1.0, dx=0, name='plat'):
        if self.cloud_garden:
            self.draw_garden_piece(name, x1, x2, y, alpha, dx)
            return
        if self.kit() is not None:
            self.draw_piece(name, x1, x2, y, alpha, dx)
            return
        bg = self.data['bg']
        l, m, r = tile_image(bg + '_plat_l'), tile_image(bg + '_plat_m'), tile_image(bg + '_plat_r')
        o, oy = camera.offset - dx, camera.offset_y
        top = int(y - l.h - oy)                       # 이미지 윗면 = 발판 윗면(y)
        for img in (l, m, r):
            img.opacify(alpha)
        l.draw_to_origin(int(x1 - o), top)
        r.draw_to_origin(int(x2 - r.w - o), top)
        x, end = x1 + l.w, x2 - r.w
        while x < end:
            w = int(min(m.w, end - x))
            m.clip_draw_to_origin(0, 0, w, m.h, int(x - o), top)
            x += m.w
        for img in (l, m, r):
            img.opacify(1.0)

    def draw_bouncer(self, x1, x2, y):
        if self.cloud_garden:
            self.draw_garden_piece('bounce', x1, x2, y)
            return
        kit = self.kit()
        if kit is not None:                            # 테마 튕김 발판: 가운데 맞춰, 숨 쉬듯 살짝 눌림
            meta = kit['bounce']
            img = bg_image('bounce', os.path.join(TILE_DIR, self.data['bg'] + '_kit'))
            squish = 2 if int(get_time() * 3) % 2 else 0
            cx = int((x1 + x2) / 2 - img.w / 2 - camera.offset) // 2 * 2
            img.draw_to_origin(cx, int(y + meta['top'] * 2 - img.h - squish - camera.offset_y))
            return
        squish = 2 if int(get_time() * 3) % 2 else 0
        fill_rect(x1 + 2, y - 26, x2 - 2, y - 2 - squish, (255, 170, 205))
        fill_rect(x1 + 6, y - 2 - squish, x2 - 6, y + 4 - squish, (255, 215, 235))
        fill_rect(x1 + 2, y - 28, x2 - 2, y - 26, (120, 60, 100))

    # ---------- 칸 단위 자동 타일 (땅·비탈) ----------
    BASE_ROWS = level.FLOOR_DEPTH // level.TILE          # 맨 아래 바닥 밑으로 이어지는 땅 줄 수

    GROUND = '#escESC'                                     # 땅 칸 글자 ('#' = 무작위 방의 흙, 고정 방은 재질별)
    SLOPES = '/' + chr(92)

    def tile_at(self, i, j):
        tiles = self.level.tiles
        if j < 0:                                          # 맨 아래 바닥 밑: 바닥 칸 아래로 땅이 이어진다
            ch = tiles.get((i, 0), '.')
            return ch if j >= -self.BASE_ROWS and ch in self.GROUND else '.'
        return tiles.get((i, j), '.')

    def is_ground(self, i, j):
        return self.tile_at(i, j) in self.GROUND + self.SLOPES

    def ground_image(self, ch):
        """재질별 땅 타일 (흙 e = ground.png, 돌 s = ground_s.png, 구름 c = ground_c.png). 없으면 흙"""
        m = 'e' if ch == '#' else ch.lower()
        d = os.path.join(TILE_DIR, self.data['bg'] + '_kit')
        name = 'ground' if m == 'e' else 'ground_' + m
        if not os.path.exists(os.path.join(d, name + '.png')):
            name = 'ground'
        return bg_image(name, d)

    def draw_tiles(self):
        """땅 칸: 위·아래·옆에 땅이 있는지 보고 3x3 타일(모서리·변·안쪽) 중 하나. 비탈: 대각선을 따라 윗면을 2px 기둥씩.
        위아래가 모두 트인 한 칸 두께 땅(위층 바닥 등)은 두툼한 발판 그림으로 이어 그린다"""
        img = bg_image('ground', os.path.join(TILE_DIR, self.data['bg'] + '_kit'))
        T = level.TILE
        tw, th = img.w // 3, img.h // 3
        o, oy = camera.offset, camera.offset_y
        i1, i2 = int(camera.x // T) - 1, int((camera.x + W) // T) + 1
        j1, j2 = int(camera.y // T) - 1, int((camera.y + H) // T) + 1
        # 따로 떠 있는 땅 (한 방향 발판): 두 칸 두께는 떠 있는 섬 그림, 한 칸 두께는 발판 그림
        for x1, x2, y, thick in self.terrain.islands:
            if camera.visible(x1, x2, bottom=y - thick, top=y):
                self.draw_piece('island' if thick > T and 'island' in self.kit() else 'plat', x1, x2, y)
        skip = set()
        for j in range(j1, j2 + 1):
            i = i1
            while i <= i2:
                if (i, j) in skip:
                    i += 1
                    continue
                ch = self.tile_at(i, j)
                x, y = i * T, j * T
                if ch in self.GROUND:
                    up, down = self.is_ground(i, j + 1), self.is_ground(i, j - 1)
                    if not up and not down:                # 한 칸 두께: 같은 줄로 이어진 만큼 발판 그림 한 번에
                        k = i
                        while self.tile_at(k + 1, j) == ch and not self.is_ground(k + 1, j + 1) \
                                and not self.is_ground(k + 1, j - 1):
                            k += 1
                        while self.tile_at(i - 1, j) == ch and not self.is_ground(i - 1, j + 1) \
                                and not self.is_ground(i - 1, j - 1) and i - 1 >= i1 - 40:
                            i -= 1
                        # 구름 재질은 솜구름 그림, 나머지는 두툼한 발판 그림
                        self.draw_piece('crumble' if ch in 'cC' else 'plat', i * T, (k + 1) * T, y + T)
                        i = k + 1
                        continue
                    img = self.ground_image(ch)
                    tw, th = img.w // 3, img.h // 3
                    row = 1 if up and down else 0 if not up else 2
                    left, right = self.is_ground(i - 1, j), self.is_ground(i + 1, j)
                    col = 1 if left and right else 0 if not left else 2
                    if not left and not right:
                        col = 1
                    img.clip_draw_to_origin(col * tw, (2 - row) * th, tw, th, int(x - o), int(y - oy), T, T)
                elif ch in self.SLOPES:
                    below = self.tile_at(i, j - 1)          # 비탈 재질 = 바로 아래 칸
                    img = self.ground_image(below if below in self.GROUND else '#')
                    tw, th = img.w // 3, img.h // 3
                    for c in range(0, T, 2):               # 대각선 아래를 윗면 타일로 (기둥마다 높이만 다르게)
                        h = (c + 2) if ch == '/' else (T - c)
                        img.clip_draw_to_origin(tw + c * tw // T, img.h - h * th // T, 2, h * th // T,
                                                int(x + c - o), int(y - oy), 2, h)
                i += 1

    @property
    def art_folder(self):
        """PixelLab 으로 그린 고정 방 그림 폴더 (resource/tiles/<ROOMS 의 art>/land.json 이 있을 때). 없으면 None"""
        art = self.data.get('art')
        if not art or getattr(self.level, 'fixed', None) != self.data.get('map'):
            return None
        folder = os.path.join(TILE_DIR, art)
        return folder if os.path.exists(os.path.join(folder, 'land.json')) else None

    @property
    def cloud_garden(self):                                  # 예전 이름 (다른 코드 호환)
        return self.art_folder is not None

    def draw_fixed_land(self):
        """땅 그림 조각(land_<줄>_<칸>.png, 방 맨 위부터 CHUNK px 씩) + 움직이는 발판 길 + 구름 땅(C)"""
        import json
        folder = self.art_folder
        if folder not in _land_meta:
            _land_meta[folder] = json.load(open(os.path.join(folder, 'land.json'), encoding='utf-8'))
        meta = _land_meta[folder]
        ch = meta['chunk']
        ox, oy = ambient.even(camera.offset), ambient.even(camera.offset_y)
        for row in range(meta['rows']):
            top = self.height - row * ch
            for col in range(meta['cols']):
                x = col * ch
                name = f'land_{row}_{col}'
                if not os.path.exists(os.path.join(folder, name + '.png')):
                    continue                                 # 빈 하늘 조각은 저장하지 않았다
                img = bg_image(name, folder)
                if getattr(self.level, 'mirror', False):       # 좌우를 뒤집은 방: 조각을 거울 자리에 뒤집어 그린다
                    mx = self.width - x - img.w
                    if camera.visible(mx, mx + img.w, bottom=top - ch, top=top):
                        img.clip_composite_draw(0, 0, img.w, img.h, 0, 'h', mx - ox + img.w / 2,
                                                top - img.h / 2 - oy, img.w, img.h)
                elif camera.visible(x, x + ch, bottom=top - ch, top=top):
                    img.draw_to_origin(x - ox, top - img.h - oy)
        if os.path.exists(os.path.join(folder, 'track.png')):
            track = bg_image('track', folder)
            for m in self.terrain.movers:
                start, end = int(m.lo + m.w / 2), int(m.hi + m.w / 2)
                for x in range(start, end + 1, 16):
                    track.draw_to_origin(x - ox, m.y - 20 - oy)
        tile = level.TILE
        for x1, x2, y in sorted(self.terrain.tile_tops):
            if not camera.visible(x1, x2, bottom=y - 80, top=y):
                continue
            row = ''.join(self.level.tiles.get((i, y // tile - 1), '.')
                          for i in range(x1 // tile, x2 // tile))
            for first, end in level._runs(row, 'C'):
                self.draw_garden_piece('cloud', x1 + first * tile, x1 + end * tile, y)

    # LDtk 맵 그리기 (2026-12-04): 칸이 만나는 꼭짓점마다 둘레 4칸이 땅인지 보고 wang 타일 (모서리 맞춤, tools/ldtk_tiles.py).
    # 타일 16px 를 2배로. 땅 e 는 흙(earth), 떠 있는 땅 E 는 돌(stone), 비탈 / \ 은 비탈 타일
    LDTK_MATS = (('e', 'earth'), ('E', 'earth'))          # 떠 있는 땅도 흙·풀 띠 (구름처럼 보이던 크림 돌은 안 씀)
    LDTK_INNER = {'e': (14, 11, 22), 'E': (14, 11, 22)}   # 땅 속은 거의 검은색 한 가지 (참고 그림·던그리드처럼).
    LDTK_EDGE = 0                                         #   테두리는 지표면을 따라 얇은 띠만 (tools/ldtk_tiles.py BAND 도트)

    @staticmethod
    def ldtk_depth(rows, ch):
        """재질 ch 칸마다 가장 가까운 다른 칸(하늘 등)까지의 거리 (8방향, 칸). 맵 바깥은 같은 재질로 본다"""
        from collections import deque
        nr, nc = len(rows), len(rows[0])
        INF = 99
        d = [[INF if rows[r][i] == ch else 0 for i in range(nc)] for r in range(nr)]
        q = deque((r, i) for r in range(nr) for i in range(nc) if d[r][i] == 0)
        while q:
            r, i = q.popleft()
            for dr in (-1, 0, 1):
                for di in (-1, 0, 1):
                    rr, ii = r + dr, i + di
                    if 0 <= rr < nr and 0 <= ii < nc and d[rr][ii] > d[r][i] + 1:
                        d[rr][ii] = d[r][i] + 1
                        q.append((rr, ii))
        return d

    def draw_land(self):
        """맵 제작 툴 맵의 땅: 불러올 때 땅 전체를 한 장으로 미리 그린 조각들 (objects/land_art.py). 맵 아래는 화면 끝까지 흙 속 색"""
        from objects import land_art
        L = self.level.land
        if 'chunks' not in L:
            L['chunks'] = land_art.chunks(L['cells'], L['theme'])
        ox, oy = camera.offset, camera.offset_y
        for x, y, img in L['chunks']:
            if x + img.w < ox or x > ox + W or y + img.h < oy or y > oy + H:
                continue
            img.draw_to_origin(ambient.even(x - ox), ambient.even(y - oy))
        if oy < 0:
            rows, T = L['cells'], L['tile']
            bottom = rows[-1]
            col = land_art.THEMES[L['theme']]['dirt']
            i = 0
            while i < len(bottom):
                if bottom[i] not in 'eE':
                    i += 1
                    continue
                j = i
                while j < len(bottom) and bottom[j] in 'eE':
                    j += 1
                fill_rect(i * T, oy - 10, j * T, 0, col)
                i = j

    def draw_ldtk(self):
        """LDtk 맵 땅: 불러올 때 땅 전체 모양을 한 장으로 미리 그린 조각들 (objects/ldtk_art.py). 맵 아래는 화면 끝까지 속 색"""
        from objects import ldtk_art
        L = self.level.ldtk
        if 'chunks' not in L:
            L['chunks'] = ldtk_art.chunks(L['cells'], L['folder'])
        ox, oy = camera.offset, camera.offset_y
        for x, y, img in L['chunks']:
            if x + img.w < ox or x > ox + W or y + img.h < oy or y > oy + H:
                continue
            img.draw_to_origin(ambient.even(x - ox), ambient.even(y - oy))
        if oy < 0:                                       # 맵 맨 아래 줄이 땅이면 그 밑도 화면 끝까지 속 색
            rows, T = L['cells'], L['tile']
            bottom = rows[-1]
            inner = ldtk_art.PALETTES.get(L['folder'], ldtk_art.PALETTES['ldtk_cloud'])['inner']
            i = 0
            while i < len(bottom):
                if bottom[i] not in 'eE':
                    i += 1
                    continue
                j = i
                while j < len(bottom) and bottom[j] in 'eE':
                    j += 1
                fill_rect(i * T, oy - 10, j * T, 0, inner)
                i = j

    def draw_ldtk_tiles(self):
        """(예전) 칸마다 wang 타일을 붙이던 방식. 비탈·모서리가 부자연스러워 draw_ldtk 로 바꿈"""
        L = self.level.ldtk
        rows, T, folder = L['cells'], L['tile'], L['folder']
        nr, nc = len(rows), len(rows[0]) if rows else 0
        ox, oy = camera.offset, camera.offset_y
        c0, c1 = max(0, int(ox // T) - 1), min(nc, int((ox + W) // T) + 2)
        # 화면 줄 범위 (위 줄부터 번호): 월드 y = (nr - r) * T 가 줄 r 의 위
        r0, r1 = max(0, nr - int((oy + H) // T) - 2), min(nr, nr - int(oy // T) + 2)

        def cell(i, r):
            return rows[r][i] if 0 <= r < nr and 0 <= i < nc else '.'
        depths = L.setdefault('depth', {})
        for ch, mat in self.LDTK_MATS:
            sheet = ldtk_sheet(folder, mat + '_wang')
            if sheet is None:
                sheet = ldtk_sheet(folder, 'earth_wang')
            if ch not in depths:
                depths[ch] = self.ldtk_depth(rows, ch)
            dep = depths[ch]

            def deep(i, r):                              # 맵 바깥(아래·옆)은 같은 재질 속으로 본다
                if 0 <= r < nr and 0 <= i < nc:
                    return dep[r][i]
                return 99 if cell(min(max(i, 0), nc - 1), min(max(r, 0), nr - 1)) == ch else 0

            def mat_at(i, r):
                if 0 <= r < nr and 0 <= i < nc:
                    return rows[r][i] == ch
                return cell(min(max(i, 0), nc - 1), min(max(r, 0), nr - 1)) == ch
            inner = self.LDTK_INNER[ch]
            inner_sheet = ldtk_sheet(folder, mat + '_inner_wang')   # 속 경계도 둥글게 (tools/ldtk_tiles.py inner)
            E = self.LDTK_EDGE

            def din(i, r):                               # 속(어두운 곳) 칸인가
                return deep(i, r) > E
            for r in range(r0, r1 + 1):                 # 꼭짓점 (i, r): 왼쪽 위 칸 (i-1, r-1)
                run = None                               # 속(어두운 색) 가로 묶음 시작 x
                for i in range(c0, c1 + 2):
                    if i <= c1:
                        idx = (not mat_at(i, r)) * 1 + (not mat_at(i - 1, r)) * 2 + (not mat_at(i, r - 1)) * 4                             + (not mat_at(i - 1, r - 1)) * 8
                        didx = (not din(i, r)) * 1 + (not din(i - 1, r)) * 2 + (not din(i, r - 1)) * 4                             + (not din(i - 1, r - 1)) * 8
                        is_inner = didx == 0
                    else:
                        idx, didx, is_inner = 15, 15, False
                    sx = ambient.even(i * T - ox)                       # 타일 가운데 = 꼭짓점
                    sy = ambient.even((nr - r) * T - oy)
                    wx, wy = i * T, (nr - r) * T                    # 꼭짓점 월드 좌표 (fill_rect 는 월드 좌표)
                    if is_inner:
                        if run is None:
                            run = wx - T // 2
                        continue
                    if run is not None:                  # 모아 둔 속을 한 번에
                        fill_rect(run, wy - T // 2, wx - T // 2, wy + T // 2, inner)
                        run = None
                    if idx == 15:
                        continue
                    sheet.clip_draw((idx % 4) * 16, (3 - idx // 4) * 16, 16, 16, sx, sy, T, T)
                    if didx != 15 and inner_sheet is not None:   # 속 경계: 둥근 어두운 타일을 위에
                        inner_sheet.clip_draw((didx % 4) * 16, (3 - didx // 4) * 16, 16, 16, sx, sy, T, T)
            if oy < 0:                                   # 맵 맨 아래 줄이 이 재질이면 그 밑도 화면 끝까지 속 색
                bottom = rows[nr - 1]
                i = c0
                while i < c1:
                    if bottom[i] != ch:
                        i += 1
                        continue
                    j = i
                    while j < c1 and bottom[j] == ch:
                        j += 1
                    fill_rect(i * T if i == 0 or bottom[i - 1] == ch else i * T + T // 2, oy - 10,
                              j * T if j >= nc or bottom[j] == ch else j * T - T // 2, -T // 2 + 1, inner)
                    i = j
        slope = ldtk_sheet(folder, 'earth_slope')
        if slope is not None:
            for r in range(r0, r1):
                for i in range(c0, c1):
                    ch = cell(i, r)
                    if ch in '/' + chr(92):
                        sx = ambient.even(i * T + T / 2 - ox)
                        sy = ambient.even((nr - r) * T - T / 2 - oy)
                        slope.clip_draw(0 if ch == '/' else 16, 0, 16, 16, sx, sy, T, T)

    def draw_garden_piece(self, name, x1, x2, y, alpha=1.0, dx=0):
        folder = self.art_folder
        width = int(x2 - x1)
        img = bg_image(f'{name}_{width}', folder)
        above = piece_tops(folder).get(f'{name}_{width}', 0)   # 그림의 밟는 면이 충돌 윗면에 오게 (풀·이끼는 위로 삐져나옴)
        x = ambient.even(x1 + dx - camera.offset)
        bottom = ambient.even(y + above - img.h - camera.offset_y)
        img.opacify(alpha)
        img.draw_to_origin(x, bottom)
        img.opacify(1.0)

    def arena_folder(self):
        """누르미 싸움터 바닥 그림 폴더 (tools/arena_floor.py 가 만든 arena_floor.png 가 있을 때)"""
        art = self.data.get('art')
        if not getattr(self, 'arena', False) or not art:
            return None
        folder = os.path.join(TILE_DIR, art)
        return folder if os.path.exists(os.path.join(folder, 'arena_floor.png')) else None

    def draw_arena(self, folder):
        """싸움터: 테마 지도에서 잘라 온 평평한 땅 띠를 바닥 전체에 이어 붙이고, 발판은 테마 발판 그림으로"""
        import json
        img = bg_image('arena_floor', folder)
        top = json.load(open(os.path.join(folder, 'arena_floor.json')))['top']
        fy = self.terrain.floor_y
        ox, oy = ambient.even(camera.offset), ambient.even(camera.offset_y)
        x = 0
        while x < self.width:
            if camera.visible(x, x + img.w, bottom=fy - img.h, top=fy + top):
                img.draw_to_origin(x - ox, fy + top - img.h - oy)
            x += img.w
        tops = piece_tops(folder)
        for x1, x2, y in self.terrain.platforms:
            w = int(x2 - x1)
            name = next((f'{k}_{w}' for k in ('cloud', 'mover', 'crumble') if f'{k}_{w}' in tops), None)
            if name is None or not camera.visible(x1, x2, bottom=y - 80, top=y):
                continue
            pimg = bg_image(name, folder)
            pimg.draw_to_origin(ambient.even(x1 - camera.offset), ambient.even(y + tops[name] - pimg.h - camera.offset_y))

    def draw_terrain(self):
        t = self.terrain
        af = self.arena_folder()
        if af:
            self.draw_arena(af)
            return
        if getattr(self.level, 'land', None):
            self.draw_land()
        elif getattr(self.level, 'ldtk', None):
            self.draw_ldtk()
        elif self.cloud_garden:
            self.draw_fixed_land()
        elif self.level is not None and self.level.tiles and self.kit() is not None and 'ground' in self.kit():
            self.draw_tiles()
        else:
            for x1, y1, x2, y2 in t.solids:
                if camera.visible(x1, x2, bottom=y1, top=y2):
                    self.draw_solid(x1, y1, x2, y2)
        for x1, x2, y in t.platforms:
            if (x1, x2, y) in t.tile_tops or (x1, x2, y) in t.structure_tops:   # 땅 덩어리 윗면·구조물 밟는 면: 그림에 이미 있다
                continue
            if camera.visible(x1, x2, bottom=y - 40, top=y):
                self.draw_platform(x1, x2, y)
        for c in t.crumbles:
            if not camera.visible(c.x1, c.x2, bottom=c.y - 40, top=c.y):
                continue
            if c.solid:
                shake = (2 if int(c.timer * 40) % 2 else -2) if c.shaking else 0
                self.draw_platform(c.x1, c.x2, c.y, 1.0 if self.kit() else 0.75, shake, 'crumble')
            else:                                           # 사라진 동안: 다시 생길 자리만 희미하게
                self.draw_platform(c.x1, c.x2, c.y, 0.15, 0, 'crumble')
        for m in t.movers:
            if camera.visible(m.x1, m.x2, bottom=m.y - 40, top=m.y):
                self.draw_platform(m.x1, m.x2, m.y, name='mover')
        for x1, x2, y in t.bouncers:
            if camera.visible(x1, x2, bottom=y - 40, top=y):
                self.draw_bouncer(x1, x2, y)

    def draw_door(self):
        state = 'sealed' if self.sealed else 'open' if self.exit_open else 'closed'
        img = tile_image('door_' + state)
        bob = math.sin(get_time() * 5) * 4
        for d in self.doors:
            fy = d['y']
            img.draw_to_origin(int(d['x'] - img.w / 2 - camera.offset), int(fy - 2 - camera.offset_y))
            if self.exit_open:
                draw_text('↑', d['x'], fy + img.h + 24 + bob, 26, (255, 250, 210), 'center')
            if d.get('label'):
                draw_text(d['label'], d['x'], fy + img.h + (52 if self.exit_open else 20), 16, d.get('color', (230, 225, 245)), 'center')


def d_color(c, k):
    return tuple(int(v * k) for v in c)


# ---------- 현실 (한 화면, 카메라 고정) ----------
# 배경: reality_house.png = 단면 등대 집 (resource/concept/house_redesign/L_village7, 640x360 도트를 2배)
#   1층: 문·계단 아래 끝·노점(교환소)·창, 2층(오른쪽): 침대. 왼쪽은 지붕까지 트인 두 층 높이.
#   좌표는 그림에서 잰 값 (화면 아래 기준, 발 높이)
REALITY_FLOOR = 106                 # 1층: 마루 들보 아래 풀밭 선에 발이 닿게 (사용자 확인으로 맞춤)
REALITY_UPPER = 360                 # 2층 마루 윗면 (발이 마루에 조금 묻히게, 사용자 확인으로 맞춤)
UPPER_BOTTOM = 336                  # 2층 마루(들보) 아랫면 = 그 아래 1층 천장
UPPER_X = (589, 936)                # 2층 마루: 계단 꼭대기 ~ 오른쪽 벽
WALL_X = (248, 936)                 # 집 안쪽 벽 (돌기둥 안쪽 면)
# 계단: 아래 끝 (x, y), 위 끝 (x, y), 디딤판 [(왼쪽 x, 윗면 y), ...]. 1층에선 앞을 지나간다.
#   디딤판은 그림에서 잰 자리: 한 칸 폭 약 26px, 높이 약 25px. 발은 지금 밟는 디딤판 위에 선다 (비탈처럼 미끄러지지 않게)
STEPS = [(358, 134), (384, 159), (408, 185), (433, 208), (459, 232), (486, 257), (511, 284), (539, 310), (565, 336), (591, REALITY_UPPER)]
STAIR = (350, REALITY_FLOOR, 600, REALITY_UPPER, STEPS)
# 천장: 둥근 지붕 안쪽을 계단 모양 칸으로 (x1, x2, 천장 아랫면 y). 2층 벽 쪽은 서 있는 머리(362+118)보다 조금 위
ROOF = [(248, 300, 470), (300, 360, 520), (360, 880, 560), (880, 912, 500), (912, 936, 486)]
BED_X = 823                         # 2층 침대
SHOP_X = 702                        # 1층 노점
INTERACT_RANGE = 110
HINT_COLOR = (250, 236, 210)
# 주인공 조명: 밤의 어두운 청보라 바탕빛 + 가까운 불빛(등불·창)의 따뜻한 빛. 색을 곱해 그린다 (sprite_sheet.tint)
AMBIENT = (136, 138, 182)
LIGHTS = [  # (x, y, 닿는 거리, 더하는 빛) — 그림 속 불빛 자리
    (572, 505, 300, (115, 82, 30)),     # 2층 가운데 매단 등불
    (708, 290, 260, (115, 82, 30)),     # 1층 노점 위 등불
    (865, 210, 170, (70, 48, 14)),      # 1층 창
]


def reality_light(x, y):
    c = list(AMBIENT)
    for lx, ly, r, add in LIGHTS:
        d = math.hypot(x - lx, y - ly)
        if d < r:
            k = (1 - d / r) ** 1.5
            for i in range(3):
                c[i] += add[i] * k
    return tuple(min(255, int(v)) for v in c)


class RealityRoom:
    def __init__(self, player):
        self.player = player
        t = Terrain(W, REALITY_FLOOR)
        top = config.SCREEN_H
        t.solids += [(0, 0, WALL_X[0], top), (WALL_X[1], 0, W, top),                           # 좌우 벽
                     (UPPER_X[0], UPPER_BOTTOM, UPPER_X[1], REALITY_UPPER)]                     # 2층 마루
        t.solids += [(x1, y1, x2, top) for x1, x2, y1 in ROOF]                                 # 지붕
        self.terrain = t
        from objects.reality_ambient import RealityAmbient
        self.ambient = RealityAmbient()

    def _near(self, x, floor):
        p = self.player
        return not p.on_stair and abs(p.y - floor) < 2 and abs(p.x - x) < INTERACT_RANGE

    @property
    def near_bed(self):
        return self._near(BED_X, REALITY_UPPER)

    @property
    def near_shop(self):
        return self._near(SHOP_X, REALITY_FLOOR)

    def update(self):
        pass

    def draw(self):
        # 층으로 나눈 배경 (tools/reality_layers.py): 하늘 -> 별 -> 흘러가는 구름 -> 빛줄기 -> 집·마을·땅 -> 반딧불·불빛
        bg_image('reality_sky').draw_to_origin(0, 0)
        self.ambient.draw_sky()
        self.ambient.draw_clouds()
        self.ambient.draw_beam()
        bg_image('reality_fg').draw_to_origin(0, 0)
        self.ambient.draw_sea()                   # 바다 물결
        self.ambient.draw_front()

        # 상호작용 안내
        if self.near_bed:
            draw_text('SPACE: 잠들기', BED_X, REALITY_UPPER + 160, 22, HINT_COLOR, 'center')
        if self.near_shop:
            draw_text('Z: 교환소 (능력치·스킬·장비)', SHOP_X, REALITY_FLOOR + 180, 22, HINT_COLOR, 'center')

        # 상태
        nine('info', 16, H - 98, 330, H - 18, 0.9)
        draw_shard_icon(38, H - 40)
        draw_text(f'꿈 조각 {progress.shards}', 54, H - 40, 24, (240, 235, 255))
        draw_text(f'최대 체력 {progress.max_hp()}   공격력 {progress.attack()}', 32, H - 76, 18, (220, 210, 240))
