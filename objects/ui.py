# 도형/텍스트 그리기 헬퍼 + 꿈속 HUD (글씨는 도트 글씨체 갈무리)
import ctypes
import math
import os

from pico2d import draw_circle, draw_line, draw_rectangle, get_time, load_font, load_image
from sdl2.sdlttf import TTF_SizeUTF8

import camera
import config
import game_framework

_fonts = {}


def get_font(size):
    """도트 글씨체: 요청 크기에 가장 가까운 '또렷한 크기'의 갈무리 (config.PIXEL_FONTS)"""
    if size not in _fonts:
        name, real = next((n, r) for upto, n, r in config.PIXEL_FONTS if size <= upto)
        _fonts[size] = load_font(os.path.join(config.FONT_DIR, name), real)
    return _fonts[size]


def text_width(text, size):
    w, h = ctypes.c_int(), ctypes.c_int()
    TTF_SizeUTF8(get_font(size).font, text.encode('utf-8'), ctypes.byref(w), ctypes.byref(h))
    return w.value


TEXT_SHADOW = (20, 14, 36)      # 글씨 아래 2px 그림자 (도트 1칸): 밤하늘·무늬 위에서도 읽히게


def draw_text(text, x, y, size=20, color=(255, 255, 255), align='left', shadow=True):
    """y는 글자 세로 중앙. align: left / center / right. shadow: 오른쪽 아래로 도트 1칸 그림자"""
    if not text:
        return
    if align == 'center':
        x -= text_width(text, size) / 2
    elif align == 'right':
        x -= text_width(text, size)
    # 도트가 반 칸씩 어긋나지 않게 정수 좌표로
    x, y = int(round(x - camera.offset)), int(round(y - camera.offset_y))
    font = get_font(size)
    if shadow and sum(color) > 200:           # 어두운 글씨(밝은 바탕 위)에는 그림자를 넣지 않는다
        font.draw(x + 2, y - 2, text, TEXT_SHADOW)
    font.draw(x, y, text, color)


KEY_COLOR = (186, 148, 202)     # 스킬·대시 칸의 키 글자: UI 테두리 연보라 (tools/ui_kit_simple.py LILAC)


# ---------- 도형: 모두 camera.offset / offset_y 를 빼서 그린다 ----------
def line(x1, y1, x2, y2, color, a=255):
    o, oy = camera.offset, camera.offset_y
    draw_line(x1 - o, y1 - oy, x2 - o, y2 - oy, *color, a)


def fill_rect(x1, y1, x2, y2, color, a=255):
    o, oy = camera.offset, camera.offset_y
    draw_rectangle(x1 - o, y1 - oy, x2 - o, y2 - oy, *color, a, filled=True)


def line_rect(x1, y1, x2, y2, color, a=255):
    o, oy = camera.offset, camera.offset_y
    draw_rectangle(x1 - o, y1 - oy, x2 - o, y2 - oy, *color, a)


def fill_circle(x, y, r, color, a=255):
    draw_circle(x - camera.offset, y - camera.offset_y, int(r), *color, a, filled=True)


def circle(x, y, r, color, a=255):
    draw_circle(x - camera.offset, y - camera.offset_y, max(1, int(r)), *color, a)


def fill_ellipse(cx, cy, rx, ry, color, a=255):
    ry = max(1, int(ry))
    for dy in range(-ry, ry + 1):
        dx = rx * math.sqrt(max(0.0, 1 - (dy / ry) ** 2))
        line(cx - dx, cy + dy, cx + dx, cy + dy, color, a)


# ---------- 도트 UI 조각 (resource/ui/kit, tools/ui_kit*.py: Codex 가 도트 격자 위에 그린 것, 1도트 = 2px) ----------
KIT_DIR = os.path.join(config.RESOURCE_DIR, 'ui', 'kit')
_kit = {}
_kit_meta = None
UI_DOT = 2


def kit(name):
    if name not in _kit:
        _kit[name] = load_image(os.path.join(KIT_DIR, name + '.png'))
    return _kit[name]


def kit_slice(name):
    global _kit_meta
    if _kit_meta is None:
        import json
        with open(os.path.join(KIT_DIR, 'kit.json'), encoding='utf-8') as f:
            _kit_meta = json.load(f)
    return _kit_meta['_slice'][name]


def _snap(v):
    return int(round(v / UI_DOT)) * UI_DOT


def _blit(img, sx, sy, sw, sh, x1, y1, x2, y2):
    """그림의 (sx, sy) 왼쪽 위에서 sw x sh 를 화면 (x1, y1)~(x2, y2) 에 늘려 그린다 (도형과 같이 카메라 보정)"""
    if x2 <= x1 or y2 <= y1 or sw <= 0 or sh <= 0:
        return
    o, oy = camera.offset, camera.offset_y
    img.clip_draw(sx, img.h - sy - sh, sw, sh, (x1 + x2) / 2 - o, (y1 + y2) / 2 - oy, x2 - x1, y2 - y1)


def nine(name, x1, y1, x2, y2, opacity=1.0):
    """9칸 늘리기: 모서리는 그대로, 변과 안쪽만 늘린다 (패널·탭·줄·칸)"""
    img = kit(name)
    c = kit_slice(name)['corner'] * UI_DOT
    w, h = img.w, img.h
    mx, my = (w // 2) // UI_DOT * UI_DOT, (h // 2) // UI_DOT * UI_DOT
    x1, y1, x2, y2 = _snap(x1), _snap(y1), _snap(x2), _snap(y2)
    if opacity < 1.0:
        img.opacify(opacity)
    _blit(img, 0, 0, c, c, x1, y2 - c, x1 + c, y2)                      # 모서리
    _blit(img, w - c, 0, c, c, x2 - c, y2 - c, x2, y2)
    _blit(img, 0, h - c, c, c, x1, y1, x1 + c, y1 + c)
    _blit(img, w - c, h - c, c, c, x2 - c, y1, x2, y1 + c)
    _blit(img, mx, 0, UI_DOT, c, x1 + c, y2 - c, x2 - c, y2)            # 변
    _blit(img, mx, h - c, UI_DOT, c, x1 + c, y1, x2 - c, y1 + c)
    _blit(img, 0, my, c, UI_DOT, x1, y1 + c, x1 + c, y2 - c)
    _blit(img, w - c, my, c, UI_DOT, x2 - c, y1 + c, x2, y2 - c)
    _blit(img, mx, my, UI_DOT, UI_DOT, x1 + c, y1 + c, x2 - c, y2 - c)  # 안쪽
    if opacity < 1.0:
        img.opacify(1.0)


def three(name, x1, y, x2):
    """가로 3칸 늘리기: 왼쪽·오른쪽 끝은 그대로, 가운데 한 줄만 늘린다 (게이지·보스 바). y 는 아래 끝"""
    img = kit(name)
    sl = kit_slice(name)
    L, R = sl['left'] * UI_DOT, sl['right'] * UI_DOT
    w, h = img.w, img.h
    x1, x2, y = _snap(x1), _snap(x2), _snap(y)
    _blit(img, 0, 0, L, h, x1, y, x1 + L, y + h)
    _blit(img, w - R, 0, R, h, x2 - R, y, x2, y + h)
    mx = (w // 2) // UI_DOT * UI_DOT
    _blit(img, mx, 0, UI_DOT, h, x1 + L, y, x2 - R, y + h)


def meter(name, x1, y, x2, ratio, color):
    """게이지·바 틀 + 안쪽을 ratio 만큼 채움. 게이지 왼쪽 달은 채움 위에 다시 그린다"""
    img = kit(name)
    sl = kit_slice(name)
    three(name, x1, y, x2)
    x1, x2, y = _snap(x1), _snap(x2), _snap(y)
    wd, hd = img.w // UI_DOT, img.h // UI_DOT
    ix1, it, ix2, ib = sl['inner']                                      # 안쪽 칸 (도트, 위에서부터)
    fx1 = x1 + ix1 * UI_DOT
    fx2 = x2 - (wd - 1 - ix2) * UI_DOT
    fy1 = y + (hd - 1 - ib) * UI_DOT
    fy2 = y + (hd - it) * UI_DOT
    ratio = max(0.0, min(1.0, ratio))
    if ratio > 0:
        fill_rect(fx1, fy1, _snap(fx1 + (fx2 - fx1) * ratio), fy2, color)
    if name == 'gauge':
        L = sl['left'] * UI_DOT
        _blit(img, 0, 0, L, img.h, x1, y, x1 + L, y + img.h)
    return fx1, fy1, fx2, fy2


def bar(x, y, w, h, ratio, fg, bg=(30, 30, 40), border=(230, 230, 240)):
    """작은 바 (적 체력·깨어나기): 도트 2px 격자에 맞춘 도형"""
    x, y, w, h = _snap(x), _snap(y), _snap(w), max(UI_DOT * 2, _snap(h))
    ratio = max(0.0, min(1.0, ratio))
    fill_rect(x, y, x + w, y + h, (20, 18, 40))
    fill_rect(x + UI_DOT, y + UI_DOT, x + w - UI_DOT, y + h - UI_DOT, bg, 220)
    if ratio > 0:
        fill_rect(x + UI_DOT, y + UI_DOT, _snap(x + UI_DOT + (w - 2 * UI_DOT) * ratio), y + h - UI_DOT, fg)


def draw_heart(x, y, filled):
    img = kit('heart_full' if filled else 'heart_empty')
    img.draw(_snap(x - camera.offset), _snap(y - camera.offset_y))


def draw_shard_icon(x, y, size=8, color=None):
    kit('shard').draw(_snap(x - camera.offset), _snap(y - camera.offset_y))


STAGE_COLORS = [(140, 200, 255), (170, 170, 190), (220, 70, 70), (255, 30, 30)]


class HUD:
    """체력, 악몽 게이지, 조각 수, 방 이름, 보스 체력, 중앙 메시지"""

    def __init__(self, player, nightmare):
        self.player = player
        self.nightmare = nightmare
        self.shards = 0.0
        self.room_name = ''
        self.rooms_cleared = 0
        self.boss = None
        self.enemies = []
        self.world_w = config.SCREEN_W
        self.room = None
        self.exit_open = False
        self.message = ''
        self.message_time = 0.0
        self.skill_cd = [0.0, 0.0]
        self.floor = None                 # 층 지도 (objects/floor.py), 지금 방
        self.node = None
        self.show_bag = False             # TAB 을 누르고 있는 동안: 장비·장신구 창
        self.mouse = (-1, -1)             # 마우스 화면 좌표 (아래가 0) — 장비 창에서 아이콘 위에 올리면 설명

    def show(self, text, duration=1.5):
        self.message = text
        self.message_time = duration

    def update(self):
        if self.message_time > 0:
            self.message_time -= game_framework.frame_time

    def draw(self):
        W, H = config.SCREEN_W, config.SCREEN_H
        p, nm = self.player, self.nightmare

        # 체력
        for i in range(p.max_hp):
            draw_heart(36 + i * 28, H - 36, i < p.hp)
        # 조각
        draw_shard_icon(36, H - 70)
        draw_text(f'{int(self.shards)}', 52, H - 70, 22, (220, 240, 255))

        # 악몽 게이지
        gx, gw = W / 2 - 220, 440
        color = STAGE_COLORS[nm.stage]
        if nm.stage == 3 and int(get_time() * 4) % 2:
            color = (255, 120, 120)
        fx1, fy1, fx2, fy2 = meter('gauge', gx, H - 58, gx + gw, nm.value / 100.0, color)
        for th in (34, 67):                                  # 단계 경계: 도트 1칸 굵기 눈금
            x = _snap(fx1 + (fx2 - fx1) * th / 100.0)
            fill_rect(x, fy1, x + UI_DOT, fy2, (185, 155, 214))
        draw_text(f'{nm.name}  {nm.value:4.1f}%   조각 ×{nm.shard_mult:.1f}',
                  W / 2, H - 16, 16, (240, 240, 250), 'center')

        # 방 정보
        draw_text(self.room_name, W - 30, H - 35, 20, (240, 240, 250), 'right')
        draw_text(f'깬 방 {self.rooms_cleared}', W - 30, H - 62, 16, (200, 200, 220), 'right')
        n = len(self.enemies)
        draw_text(f'남은 적 {n}' if n else '적 없음', W - 30, H - 86, 16,
                  (255, 190, 190) if n else (200, 255, 200), 'right')
        self.draw_minimap()
        self.draw_floor_map()

        # 보스 체력
        if self.boss is not None:
            b = self.boss
            name = '누르미' + ('  [RAGE]' if b.rage else '')
            # 커진 누르미(위로 약 650px 까지)에 가리지 않게 화면 아래쪽 띠 위에 표시
            draw_text(name, W / 2, 100, 20, (255, 200, 200), 'center')
            meter('boss_bar', W / 2 - 300, 68, W / 2 + 300, b.hp / b.MAX_HP, (200, 40, 60))

        # 메시지
        if self.message_time > 0:
            draw_text(self.message, W / 2, H / 2 + 120, 32, (255, 255, 255), 'center')

        self.draw_skills()

        if self.show_bag:
            self.draw_bag()

    def draw_skills(self):
        """왼쪽 아래 스킬 칸(A·S, 능력치 마법 30점이면 D 까지): 아이콘, 키, 재사용 대기(어둡게 덮고 남은 초)"""
        import items
        import progress
        n = progress.skill_slot_count()
        for i, key in enumerate('ASD'[:n]):
            x1, y1 = 24 + i * 78, 22
            x2, y2 = x1 + 66, y1 + 66
            nine('slot', x1, y1, x2, y2)
            sid = progress.skill_slots[i]
            if sid is not None:
                draw_icon(items.icon(sid), (x1 + x2) / 2, (y1 + y2) / 2)
                cd = self.skill_cd[i]
                if cd > 0:
                    full = items.SKILLS[sid]['cd'] * progress.stat('skill_cd_mul')
                    fill_rect(x1, y1, x2, y1 + (y2 - y1) * min(1.0, cd / full), (10, 8, 20), 170)
                    draw_text(f'{cd:.1f}', (x1 + x2) / 2, (y1 + y2) / 2, 18, (255, 255, 255), 'center')
            draw_text(key, x1 + 12, y2 - 12, 16, KEY_COLOR, 'center')      # 칸 왼쪽 위에 키 (테두리 연보라 + 그림자)
        # X: 대시 (resource/ui/icons/skill_dash.png, tools/dash_icon.py), 재사용 대기
        p = self.player
        x1, y1 = 24 + n * 78, 22
        x2, y2 = x1 + 66, y1 + 66
        nine('slot', x1, y1, x2, y2)
        draw_icon('ui/icons/skill_dash', (x1 + x2) / 2, (y1 + y2) / 2)
        if not p.can_dash():
            full = config.DASH_COOLDOWN * progress.stat('dash_cd_mul')
            fill_rect(x1, y1, x2, y1 + (y2 - y1) * min(1.0, p.dash_cd / full), (10, 8, 20), 170)
            draw_text(f'{p.dash_cd:.1f}', (x1 + x2) / 2, (y1 + y2) / 2, 18, (255, 255, 255), 'center')
        if p.dash_charges_max() > 1:                      # 대시 충전 칸 (능력치 신속 30점)
            for c in range(p.dash_charges_max()):
                cx = x2 - 14 - c * 12
                fill_rect(cx, y1 + 6, cx + 8, y1 + 14, (255, 240, 180) if c < p.dash_charges else (60, 55, 95))
        draw_text('X', x1 + 12, y2 - 12, 16, KEY_COLOR, 'center')

    def draw_bag(self):
        """TAB 을 누르고 있는 동안: 장착한 잠옷 세트·베개 + 이번 꿈의 장신구를 아이콘 칸으로만.
        마우스를 아이콘 위에 올리면 이름·효과 설명 상자. 반투명 작은 창"""
        import items
        import progress
        import trinkets
        W, H = config.SCREEN_W, config.SCREEN_H
        S, G = 64, 10                                    # 칸 크기, 칸 사이
        COLS = 7
        counts = {}
        for t in progress.trinkets:
            counts[t] = counts.get(t, 0) + 1
        rows = max(1, (len(counts) + COLS - 1) // COLS)
        PW = 40 + COLS * (S + G) - G
        PH = 60 + S + 54 + rows * (S + G) - G + 30
        x1, y1 = (W - PW) // 2, (H - PH) // 2 + 20
        x2, y2 = x1 + PW, y1 + PH
        fill_rect(0, 0, W, H, (8, 6, 20), 60)
        nine('panel', x1, y1, x2, y2, 0.8)
        hits = []                                        # (x1, y1, x2, y2, 제목, 색, 설명)

        def slot(x, y, icon_name, title, color, desc, n=1):
            nine('slot', x, y, x + S, y + S, 0.9)
            draw_icon(icon_name, x + S / 2, y + S / 2)
            if n > 1:
                draw_text(f'x{n}', x + S - 6, y + 10, 14, (255, 255, 255), 'right')
            hits.append((x, y, x + S, y + S, title, color, desc))

        # 장비: 세트·베개 두 칸 + 능력치
        draw_text('장비', x1 + 20, y2 - 26, 18, (255, 240, 200))
        ey = y2 - 50 - S
        for k, sl in enumerate(items.SLOTS):
            iid = progress.equipped[sl]
            it = items.ITEMS[iid]
            slot(x1 + 20 + k * (S + G), ey, items.icon(iid), f'{items.SLOT_NAMES[sl]} · {it["name"]}',
                 items.RARITY_COLORS[it['rarity']], it['desc'])
        draw_text(f'공격력 {self.player.atk}   최대 체력 {self.player.max_hp}', x1 + 20 + 2 * (S + G) + 10, ey + S / 2,
                  16, (240, 235, 255))

        # 장신구
        ty = ey - 34
        draw_text(f'장신구 {len(progress.trinkets)}', x1 + 20, ty, 18, (255, 240, 200))
        if not counts:
            draw_text('아직 없다 — 방을 깨면 나오는 상자에서', x1 + 120, ty, 14, (190, 185, 215))
        for i, (t, n) in enumerate(counts.items()):
            info = trinkets.TRINKETS[t]
            x = x1 + 20 + (i % COLS) * (S + G)
            y = ty - 22 - S - (i // COLS) * (S + G)
            slot(x, y, trinkets.icon(t), info['name'], items.RARITY_COLORS[info['rarity']], info['desc'], n)

        # 마우스를 올린 칸: 테두리 + 설명 상자
        mx, my = self.mouse
        for hx1, hy1, hx2, hy2, title, color, desc in hits:
            if hx1 <= mx < hx2 and hy1 <= my < hy2:
                line_rect(hx1 - 2, hy1 - 2, hx2 + 2, hy2 + 2, (255, 240, 180))
                self.tooltip(mx, my, title, color, desc)
                break

    def tooltip(self, mx, my, title, color, desc):
        W = config.SCREEN_W
        tw = max(len(title) * 17, len(desc) * 13) + 30
        th = 64
        tx = min(W - tw - 8, mx + 18)
        ty = my - th - 12 if my - th - 12 > 8 else my + 18
        nine('info', tx, ty, tx + tw, ty + th, 0.95)
        draw_text(title, tx + 14, ty + th - 20, 18, color)
        draw_text(desc, tx + 14, ty + 20, 14, (235, 230, 250))

    def draw_floor_map(self):
        """층 지도 (방 지도 왼쪽): 가 본 방(밝게)·보이는 방(테두리)·지금 방(하늘색)·보스 방(빨강)·문으로 이어진 길"""
        fl = self.floor
        if fl is None:
            return
        cw, ch, gap = 22, 14, 6
        x0, y0, x1, y1 = fl.bounds
        w, h = (x1 - x0 + 1) * (cw + gap) - gap, (y1 - y0 + 1) * (ch + gap) - gap
        rx = config.SCREEN_W - 28 - 230 - 30 - w           # 방 지도(가로 약 230) 왼쪽
        ry = config.SCREEN_H - 104 - h
        nine('info', rx - 8, ry - 8, rx + w + 8, ry + h + 8, 0.85)

        def cell(pos):
            cx = rx + (pos[0] - x0) * (cw + gap)
            cy = ry + (pos[1] - y0) * (ch + gap)
            return cx, cy
        for nd in fl.nodes.values():
            if not nd.seen:
                continue
            cx, cy = cell(nd.pos)
            for d, nb in nd.doors.items():                  # 길 (한 번만: 오른쪽·위쪽으로)
                if d in ('E', 'N') and nb.seen:
                    if d == 'E':
                        fill_rect(cx + cw, cy + ch / 2 - 1, cx + cw + gap, cy + ch / 2 + 1, (150, 140, 180))
                    else:
                        fill_rect(cx + cw / 2 - 1, cy + ch, cx + cw / 2 + 1, cy + ch + gap, (150, 140, 180))
        for nd in fl.nodes.values():
            if not nd.seen:
                continue
            cx, cy = cell(nd.pos)
            if nd is self.node:
                col = (140, 210, 255)
            elif nd.kind == 'boss':
                col = (230, 90, 100) if not nd.cleared else (150, 90, 100)
            elif nd.visited:
                col = (190, 180, 220)
            else:
                col = (70, 62, 96)
            fill_rect(cx, cy, cx + cw, cy + ch, col)
            if not nd.visited:
                line_rect(cx, cy, cx + cw, cy + ch, (190, 180, 220), 200)

    def draw_minimap(self, *_):
        """방 전체 지도 (오른쪽 위): 땅, 출구 문, 적(빨강), 보스(크게), 주인공(하늘색), 지금 보이는 화면"""
        room = getattr(self, 'room', None)
        if room is None or room.level is None:
            return
        t = room.terrain
        k = min(230 / t.width, 120 / t.height)
        w, h = t.width * k, t.height * k
        x1, y1 = config.SCREEN_W - 28 - w, config.SCREEN_H - 104 - h       # 오른쪽 위 (방 이름 아래): 출구 문을 가리지 않게
        nine('info', x1 - 8, y1 - 8, x1 + w + 8, y1 + h + 8, 0.85)
        for sx1, sy1, sx2, sy2 in t.solids:
            fill_rect(x1 + sx1 * k, y1 + sy1 * k, x1 + max(sx2 * k, sx1 * k + 1), y1 + max(sy2 * k, sy1 * k + 1),
                      (120, 105, 160))
        for px1, px2, py in t.platforms:
            fill_rect(x1 + px1 * k, y1 + py * k - 1, x1 + px2 * k, y1 + py * k, (170, 155, 205))
        cx, cy = x1 + camera.x * k, y1 + camera.y * k            # 지금 보이는 화면
        line_rect(cx, cy, cx + config.SCREEN_W * k, cy + config.SCREEN_H * k, (255, 255, 255), 90)
        door = (255, 240, 160) if self.exit_open else (110, 100, 130)
        for d in room.doors:
            fill_rect(x1 + d['x'] * k - 2, y1 + d['y'] * k, x1 + d['x'] * k + 2, y1 + d['y'] * k + 6, d.get('color', door) if self.exit_open else door)
        for e in self.enemies:
            r = 4 if e is self.boss else 2
            fill_rect(x1 + e.x * k - r, y1 + e.y * k, x1 + e.x * k + r, y1 + e.y * k + 2 * r, (255, 80, 90))
        px, py = x1 + self.player.x * k, y1 + self.player.y * k
        fill_rect(px - 2, py, px + 2, py + 6, (140, 210, 255))


# ---------- 장비·스킬 아이콘 (resource/ui/icons, tools/build_icons.py) ----------
_icons = {}


def icon_image(name):
    """name: items.icon(id) 가 돌려주는 'ui/icons/...'"""
    if name not in _icons:
        _icons[name] = load_image(os.path.join(config.RESOURCE_DIR, name + '.png'))
    return _icons[name]


def draw_icon(name, x, y, opacity=1.0, scale=1.0):
    """화면 좌표 (x, y) 를 가운데로 아이콘(56px)을 그린다. 아이콘 그림이 아직 없으면 건너뛴다. scale 0.5 = 작은 아이콘"""
    if not os.path.exists(os.path.join(config.RESOURCE_DIR, name + '.png')):
        return
    img = icon_image(name)
    if opacity < 1.0:
        img.opacify(opacity)
    if scale == 1.0:
        img.draw(int(x) // 2 * 2, int(y) // 2 * 2)
    else:
        img.draw(int(x) // 2 * 2, int(y) // 2 * 2, int(img.w * scale), int(img.h * scale))
    if opacity < 1.0:
        img.opacify(1.0)
