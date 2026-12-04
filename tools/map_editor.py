"""SleepDream 맵 제작 툴 (2026-12-04, docs/맵_개편_기획.md: 층 하나 = 이어진 큰 맵, 직접 만든 툴로 설계)

    python tools/map_editor.py [맵 이름]          예) python tools/map_editor.py floor1
맵 파일: resource/maps/<이름>.json (없으면 새로 만든다). 게임이 그대로 읽는다 (objects/level.py load_json_map).

조작
  왼쪽 클릭·끌기   고른 도구로 칠하기 / 놓기          오른쪽 클릭·끌기  지우기 (칸, 그 자리 물건)
  가운데 끌기 / 스페이스+끌기 / 방향키   화면 옮기기   휠  확대·축소 (마우스 자리 기준)
  1~9, 왼쪽 도구 칸 클릭   도구 고르기               틀(왼쪽 아래) 클릭 -> 맵에 클릭해 놓기
  맵 크기: 위 단추 (+열 -열 +줄 -줄, 열은 오른쪽, 줄은 위쪽에서 늘고 줆) 또는 [ ] ; '
  G 칸 선 보이기   Ctrl+S 저장   Ctrl+Z 되돌리기   R 땅 그림 다시 그리기   Esc 끄기
칸 = 32px (게임과 같음, 1 도트 = 2px). 땅 그림은 objects/land_art.py (게임과 같은 그림).
"""
import ctypes
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pico2d  # noqa: E402
from pico2d import (clear_canvas, close_canvas, draw_rectangle, get_events, load_font, load_image,  # noqa: E402
                    open_canvas, update_canvas)
import sdl2  # noqa: E402
from sdl2 import (KMOD_CTRL, SDL_BUTTON_LEFT, SDL_BUTTON_MIDDLE, SDL_BUTTON_RIGHT, SDL_KEYDOWN, SDL_KEYUP,  # noqa: E402
                  SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_MOUSEMOTION, SDL_MOUSEWHEEL, SDL_QUIT, SDLK_DOWN,
                  SDLK_ESCAPE, SDLK_LEFT, SDLK_RIGHT, SDLK_SPACE, SDLK_UP, SDLK_g, SDLK_r, SDLK_s, SDLK_z,
                  SDLK_LEFTBRACKET, SDLK_RIGHTBRACKET, SDLK_SEMICOLON, SDLK_QUOTE)

import config  # noqa: E402
from objects import land_art  # noqa: E402

W, H = 1280, 760
PANEL = 210                    # 왼쪽 도구 칸 폭
TOP = 44                       # 위 단추 줄 높이
CELL = 32                      # 칸 크기 (게임 px)
MAP_DIR = os.path.join(config.RESOURCE_DIR, 'maps')

# 칠하는 도구 (칸 글자) / 놓는 물건
TOOLS = [
    ('e', '땅', (90, 120, 80)),
    ('E', '떠 있는 땅', (120, 150, 110)),
    ('/', '비탈 ↗', (110, 140, 90)),
    (chr(92), '비탈 ↘', (110, 140, 90)),
    ('P', '튕김 발판', (230, 120, 170)),
    ('~', '꺼지는 발판', (190, 190, 220)),
    ('@', '시작 위치', (100, 220, 100)),
    ('D', '문 (다음 층)', (90, 200, 230)),
    ('w', '적 스폰 (땅)', (230, 80, 80)),
    ('g', '적 스폰 (공중)', (180, 90, 230)),
    ('C', '상자 자리', (230, 190, 70)),
]
OBJECTS = '@DwgC'              # 칸이 아니라 물건으로 놓는 것 (한 칸에 하나, @·D 는 맵에 하나만)
TILE_CHARS = 'eE/' + chr(92) + 'P~'
B = chr(92)
# 틀 (미리 정한 칸 모양, 위 줄부터). 놓을 때 왼쪽 아래가 마우스 칸
STAMPS = [
    ('발판 4칸', ['EEEE']),
    ('발판 8칸', ['EEEEEEEE']),
    ('언덕', ['..eeee..', './eeee' + B + '.', '/eeeeee' + B]),
    ('큰 언덕', ['...eeeeee...', '../eeeeee' + B + '..', './eeeeeeee' + B + '.', '/eeeeeeeeee' + B]),
    ('계단 발판', ['......EEE', '...EEE...', 'EEE......']),
    ('기둥', ['ee', 'ee', 'ee', 'ee', 'ee']),
    ('구덩이', ['e....e', 'e....e', 'eeeeee']),
    ('떠 있는 섬', ['.EEEEEE.', '..EEEE..']),
]


class Map:
    def __init__(self, name):
        self.name = name
        self.path = os.path.join(MAP_DIR, name + '.json')
        if os.path.exists(self.path):
            d = json.load(open(self.path, encoding='utf-8'))
            self.cols, self.rows = d['cols'], d['rows']
            self.tiles = [list(r.ljust(self.cols, '.')[:self.cols]) for r in d['tiles']]
            self.objects = [tuple(o) for o in d.get('objects', [])]      # (글자, 열, 줄) 줄은 위에서부터
            self.theme = d.get('theme', 'grass')
        else:
            self.cols, self.rows, self.theme = 80, 24, 'grass'
            self.tiles = [['.'] * self.cols for _ in range(self.rows)]
            for r in range(self.rows - 3, self.rows):
                self.tiles[r] = ['e'] * self.cols
            self.objects = [('@', 3, self.rows - 4)]
        self.history = []

    def snapshot(self):
        self.history.append(([r[:] for r in self.tiles], list(self.objects), self.cols, self.rows))
        self.history = self.history[-60:]

    def undo(self):
        if self.history:
            self.tiles, self.objects, self.cols, self.rows = self.history.pop()

    def save(self):
        os.makedirs(MAP_DIR, exist_ok=True)
        d = {'cols': self.cols, 'rows': self.rows, 'theme': self.theme,
             'tiles': [''.join(r) for r in self.tiles],
             'objects': [list(o) for o in self.objects]}
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=0)

    def set(self, c, r, ch):
        if 0 <= c < self.cols and 0 <= r < self.rows:
            self.tiles[r][c] = ch

    def place(self, c, r, ch):
        if not (0 <= c < self.cols and 0 <= r < self.rows):
            return
        self.objects = [o for o in self.objects if (o[1], o[2]) != (c, r) and not (ch in '@D' and o[0] == ch)]
        self.objects.append((ch, c, r))

    def erase(self, c, r):
        if any((o[1], o[2]) == (c, r) for o in self.objects):
            self.objects = [o for o in self.objects if (o[1], o[2]) != (c, r)]
        else:
            self.set(c, r, '.')

    def resize(self, dc, dr):
        """열은 오른쪽에서, 줄은 위쪽에서 늘고 줆 (바닥이 그대로 남게)"""
        nc, nr = max(10, self.cols + dc), max(8, self.rows + dr)
        if nc > self.cols:
            for row in self.tiles:
                row.extend(['.'] * (nc - self.cols))
        elif nc < self.cols:
            self.tiles = [row[:nc] for row in self.tiles]
        if nr > self.rows:
            self.tiles = [['.'] * nc for _ in range(nr - self.rows)] + self.tiles
            self.objects = [(ch, c, r + nr - self.rows) for ch, c, r in self.objects]
        elif nr < self.rows:
            cut = self.rows - nr
            self.tiles = self.tiles[cut:]
            self.objects = [(ch, c, r - cut) for ch, c, r in self.objects if r - cut >= 0]
        self.cols, self.rows = nc, nr
        self.objects = [o for o in self.objects if o[1] < nc]


class Editor:
    def __init__(self, name):
        self.map = Map(name)
        self.tool = 0
        self.stamp = None
        self.zoom = 1.0
        self.cx, self.cy = 0.0, 0.0            # 화면 왼쪽 아래가 보는 맵 좌표 (px)
        self.mouse = (0, 0)
        self.drag = None                       # 'paint' / 'erase' / 'pan'
        self.space = False
        self.grid = True
        self.art = None
        self.art_dirty = True
        self.msg = '맵: ' + name
        self.font = load_font(os.path.join(config.FONT_DIR, 'Galmuri11.ttf'), 14)
        self.font_s = load_font(os.path.join(config.FONT_DIR, 'Galmuri9.ttf'), 12)
        self.cy = 0
        self.cx = -40

    # ---------- 좌표 ----------
    def to_map(self, sx, sy):
        """화면 (pico2d, 아래가 0) -> 맵 px (아래가 0)"""
        return self.cx + (sx - PANEL) / self.zoom, self.cy + sy / self.zoom

    def cell_at(self, sx, sy):
        mx, my = self.to_map(sx, sy)
        c = int(mx // CELL)
        r = self.map.rows - 1 - int(my // CELL)
        return c, r

    def to_screen(self, mx, my):
        return PANEL + (mx - self.cx) * self.zoom, (my - self.cy) * self.zoom

    # ---------- 땅 그림 ----------
    def rebuild_art(self):
        from PIL import Image
        rows = [''.join(r) for r in self.map.tiles]
        dots = land_art.render(rows, self.map.theme)
        path = os.path.join(tempfile.gettempdir(), 'sleepdream_editor_land.png')
        Image.fromarray(dots).save(path, compress_level=1)
        self.art = load_image(path)
        self.art_dirty = False

    # ---------- 입력 ----------
    def handle(self):
        for e in get_events():
            if e.type == SDL_QUIT:
                return False
            if e.type == SDL_MOUSEMOTION:
                x, y = e.x, H - 1 - e.y
                if self.drag == 'pan':
                    self.cx -= (x - self.mouse[0]) / self.zoom
                    self.cy -= (y - self.mouse[1]) / self.zoom
                self.mouse = (x, y)
                if self.drag in ('paint', 'erase'):
                    self.apply(x, y, self.drag == 'erase')
            elif e.type == SDL_MOUSEWHEEL:
                old = self.zoom
                self.zoom = max(0.25, min(3.0, self.zoom * (1.15 if e.y > 0 else 1 / 1.15)))
                mx, my = self.mouse                    # 마우스 자리를 기준으로
                if mx > PANEL:
                    wx, wy = self.cx + (mx - PANEL) / old, self.cy + my / old
                    self.cx, self.cy = wx - (mx - PANEL) / self.zoom, wy - my / self.zoom
            elif e.type == SDL_MOUSEBUTTONDOWN:
                x, y = e.x, H - 1 - e.y
                self.mouse = (x, y)
                if e.button == SDL_BUTTON_MIDDLE or (e.button == SDL_BUTTON_LEFT and self.space):
                    self.drag = 'pan'
                elif x < PANEL or y > H - TOP:
                    if e.button == SDL_BUTTON_LEFT:
                        self.click_ui(x, y)
                elif e.button == SDL_BUTTON_LEFT:
                    self.map.snapshot()
                    if self.stamp is not None:
                        self.put_stamp(x, y)
                    else:
                        self.drag = 'paint'
                        self.apply(x, y, False)
                elif e.button == SDL_BUTTON_RIGHT:
                    self.map.snapshot()
                    self.drag = 'erase'
                    self.apply(x, y, True)
            elif e.type == SDL_MOUSEBUTTONUP:
                if self.drag in ('paint', 'erase'):
                    self.art_dirty = True
                self.drag = None
            elif e.type == SDL_KEYDOWN:
                ctrl = sdl2.SDL_GetModState() & KMOD_CTRL
                k = e.key
                if k == SDLK_ESCAPE:
                    if self.stamp is not None:
                        self.stamp = None
                    else:
                        return False
                elif ctrl and k == SDLK_s:
                    self.map.save()
                    self.msg = '저장했어요: resource/maps/' + self.map.name + '.json'
                elif ctrl and k == SDLK_z:
                    self.map.undo()
                    self.art_dirty = True
                elif k == SDLK_g:
                    self.grid = not self.grid
                elif k == SDLK_r:
                    self.art_dirty = True
                elif k == SDLK_SPACE:
                    self.space = True
                elif k in (SDLK_LEFT, SDLK_RIGHT, SDLK_UP, SDLK_DOWN):
                    step = 200 / self.zoom
                    self.cx += {SDLK_LEFT: -step, SDLK_RIGHT: step}.get(k, 0)
                    self.cy += {SDLK_DOWN: -step, SDLK_UP: step}.get(k, 0)
                elif k in (SDLK_LEFTBRACKET, SDLK_RIGHTBRACKET, SDLK_SEMICOLON, SDLK_QUOTE):
                    self.map.snapshot()
                    self.map.resize(*{SDLK_LEFTBRACKET: (-1, 0), SDLK_RIGHTBRACKET: (1, 0),
                                      SDLK_SEMICOLON: (0, -1), SDLK_QUOTE: (0, 1)}[k])
                    self.art_dirty = True
                elif ord('1') <= k <= ord('9'):
                    i = k - ord('1')
                    if i < len(TOOLS):
                        self.tool, self.stamp = i, None
            elif e.type == SDL_KEYUP and e.key == SDLK_SPACE:
                self.space = False
        return True

    def apply(self, x, y, erase):
        if x < PANEL or y > H - TOP:
            return
        c, r = self.cell_at(x, y)
        if erase:
            self.map.erase(c, r)
            return
        ch = TOOLS[self.tool][0]
        if ch in OBJECTS:
            self.map.place(c, r, ch)
        else:
            self.map.set(c, r, ch)

    def put_stamp(self, x, y):
        c, r = self.cell_at(x, y)
        _, rows = STAMPS[self.stamp]
        for k, line in enumerate(reversed(rows)):     # 왼쪽 아래 = 마우스 칸
            for i, ch in enumerate(line):
                if ch != '.':
                    self.map.set(c + i, r - k, ch)
        self.art_dirty = True

    # ---------- 화면 왼쪽·위 단추 ----------
    def tool_rects(self):
        out = []
        y = H - TOP - 34
        for i, (ch, name, col) in enumerate(TOOLS):
            out.append(('tool', i, 8, y - 26, PANEL - 8, y))
            y -= 30
        y -= 26
        for i, (name, rows) in enumerate(STAMPS):
            out.append(('stamp', i, 8, y - 24, PANEL - 8, y))
            y -= 28
        return out

    def top_buttons(self):
        labels = [('+열', (1, 0)), ('-열', (-1, 0)), ('+줄', (0, 1)), ('-줄', (0, -1)),
                  ('+10열', (10, 0)), ('-10열', (-10, 0)), ('+5줄', (0, 5)), ('-5줄', (0, -5))]
        out, x = [], PANEL + 10
        for lab, d in labels:
            w = 16 + 10 * len(lab)
            out.append((lab, d, x, H - TOP + 8, x + w, H - 8))
            x += w + 6
        out.append(('저장', None, x + 20, H - TOP + 8, x + 80, H - 8))
        return out

    def click_ui(self, x, y):
        for kind, i, x1, y1, x2, y2 in self.tool_rects():
            if x1 <= x <= x2 and y1 <= y <= y2:
                if kind == 'tool':
                    self.tool, self.stamp = i, None
                else:
                    self.stamp = i
                return
        for lab, d, x1, y1, x2, y2 in self.top_buttons():
            if x1 <= x <= x2 and y1 <= y <= y2:
                if d is None:
                    self.map.save()
                    self.msg = '저장했어요: resource/maps/' + self.map.name + '.json'
                else:
                    self.map.snapshot()
                    self.map.resize(*d)
                    self.art_dirty = True
                return

    # ---------- 그리기 ----------
    def draw(self):
        clear_canvas()
        draw_rectangle(PANEL, 0, W, H, 96, 120, 170, 255, filled=True)       # 하늘
        m = self.map
        mw, mh = m.cols * CELL, m.rows * CELL
        x0, y0 = self.to_screen(0, 0)
        x1, y1 = self.to_screen(mw, mh)
        draw_rectangle(x0, y0, x1, y1, 120, 150, 205, 255, filled=True)        # 맵 영역
        if self.art_dirty and self.drag is None:
            self.rebuild_art()
        if self.art is not None:
            # 땅 그림 (1 도트 = 2px). 화면에 보이는 만큼만 잘라 그린다
            z = self.zoom * 2
            vx0, vx1 = max(0, (self.cx) / 2), min(self.art.w, (self.cx + (W - PANEL) / self.zoom) / 2)
            vy0, vy1 = max(0, self.cy / 2), min(self.art.h, (self.cy + H / self.zoom) / 2)
            if vx1 > vx0 and vy1 > vy0:
                ix0, iy0, ix1, iy1 = int(vx0), int(vy0), int(vx1) + 1, int(vy1) + 1
                ix1, iy1 = min(ix1, self.art.w), min(iy1, self.art.h)
                sx, sy = self.to_screen(ix0 * 2, iy0 * 2)
                self.art.clip_draw_to_origin(ix0, iy0, ix1 - ix0, iy1 - iy0, sx, sy, (ix1 - ix0) * z, (iy1 - iy0) * z)
        # 아직 다시 그리지 않은 칸 (칠하는 중): 색칸으로
        if self.art_dirty:
            for r in range(m.rows):
                for c in range(m.cols):
                    ch = m.tiles[r][c]
                    if ch != '.':
                        col = next((t[2] for t in TOOLS if t[0] == ch), (200, 200, 200))
                        a, b = self.to_screen(c * CELL, (m.rows - 1 - r) * CELL)
                        draw_rectangle(a + 1, b + 1, a + CELL * self.zoom - 1, b + CELL * self.zoom - 1, *col, 150, filled=True)
        # 특수 발판 (땅 그림에 안 들어가는 것): 색칸 + 글자
        for r in range(m.rows):
            for c in range(m.cols):
                ch = m.tiles[r][c]
                if ch in 'P~':
                    col = next(t[2] for t in TOOLS if t[0] == ch)
                    a, b = self.to_screen(c * CELL, (m.rows - 1 - r) * CELL)
                    draw_rectangle(a, b + CELL * self.zoom * 0.6, a + CELL * self.zoom, b + CELL * self.zoom, *col, 255, filled=True)
        if self.grid and self.zoom >= 0.5:
            step = CELL * self.zoom
            gx = x0
            while gx <= x1:
                if PANEL <= gx <= W:
                    draw_rectangle(gx, y0, gx, y1, 255, 255, 255, 40)
                gx += step
            gy = y0
            while gy <= y1:
                draw_rectangle(max(PANEL, x0), gy, x1, gy, 255, 255, 255, 40)
                gy += step
        draw_rectangle(x0, y0, x1, y1, 255, 240, 160, 200)                    # 맵 테두리
        # 물건
        for ch, c, r in m.objects:
            a, b = self.to_screen(c * CELL, (m.rows - 1 - r) * CELL)
            s = CELL * self.zoom
            col = next(t[2] for t in TOOLS if t[0] == ch)
            tall = 3 if ch in '@D' else 1
            draw_rectangle(a + 2, b + 2, a + s - 2, b + s * tall - 2, *col, 200, filled=True)
            draw_rectangle(a + 2, b + 2, a + s - 2, b + s * tall - 2, 20, 20, 30, 255)
            self.font_s.draw(a + 4, b + s * tall / 2, {'@': '시작', 'D': '문', 'w': '적', 'g': '공중', 'C': '상자'}[ch], (20, 20, 30))
        # 마우스 칸 / 틀 미리보기
        mx, my = self.mouse
        if mx > PANEL and my < H - TOP:
            c, r = self.cell_at(mx, my)
            s = CELL * self.zoom
            if self.stamp is not None:
                _, rows = STAMPS[self.stamp]
                for k, line in enumerate(reversed(rows)):
                    for i, ch in enumerate(line):
                        if ch != '.':
                            a, b = self.to_screen((c + i) * CELL, (m.rows - 1 - (r - k)) * CELL)
                            draw_rectangle(a, b, a + s, b + s, 255, 240, 160, 110, filled=True)
            else:
                a, b = self.to_screen(c * CELL, (m.rows - 1 - r) * CELL)
                draw_rectangle(a, b, a + s, b + s, 255, 255, 255, 220)
        self.draw_ui()
        update_canvas()

    def draw_ui(self):
        draw_rectangle(0, 0, PANEL, H, 24, 26, 46, 255, filled=True)
        draw_rectangle(PANEL, H - TOP, W, H, 24, 26, 46, 255, filled=True)
        self.font.draw(12, H - TOP - 16, '도구 (1~9)', (220, 215, 240))
        for kind, i, x1, y1, x2, y2 in self.tool_rects():
            on = (kind == 'tool' and self.stamp is None and i == self.tool) or (kind == 'stamp' and i == self.stamp)
            draw_rectangle(x1, y1, x2, y2, *((70, 66, 120) if on else (38, 40, 66)), 255, filled=True)
            if kind == 'tool':
                ch, name, col = TOOLS[i]
                draw_rectangle(x1 + 4, y1 + 5, x1 + 20, y2 - 5, *col, 255, filled=True)
                self.font.draw(x1 + 28, (y1 + y2) / 2, f'{i + 1 if i < 9 else " "} {name}', (235, 230, 250))
            else:
                self.font.draw(x1 + 8, (y1 + y2) / 2, STAMPS[i][0], (255, 236, 170))
        first_stamp = next(r for r in self.tool_rects() if r[0] == 'stamp')
        self.font.draw(12, first_stamp[5] + 14, '틀 (클릭해서 놓기, Esc 취소)', (220, 215, 240))
        for lab, d, x1, y1, x2, y2 in self.top_buttons():
            draw_rectangle(x1, y1, x2, y2, 58, 56, 100, 255, filled=True)
            self.font.draw(x1 + 8, (y1 + y2) / 2, lab, (240, 235, 255))
        m = self.map
        info = f'{m.cols}x{m.rows}칸 ({m.cols * CELL}x{m.rows * CELL}px)  확대 {self.zoom:.2f}  {self.msg}'
        self.font.draw(PANEL + 560, H - TOP / 2, info, (200, 210, 240))
        self.font_s.draw(10, 14, 'Ctrl+S 저장  Ctrl+Z 되돌리기  G 칸 선  휠 확대', (170, 165, 200))


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'floor1'
    open_canvas(W, H, sync=True)
    sdl2.SDL_SetRenderDrawBlendMode(pico2d.pico2d.renderer, sdl2.SDL_BLENDMODE_BLEND)   # 칸 선 투명하게
    ed = Editor(name)
    while ed.handle():
        ed.draw()
    close_canvas()


if __name__ == '__main__':
    main()
