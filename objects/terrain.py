# 지형: 바닥 + 단단한 칸(벽·천장·땅, 사방이 막힘) + 한 방향 발판(아래에서 통과, ↓+점프로 내려감)
#       + 장치: 튕겨 올리는 발판, 밟으면 꺼지는 발판, 움직이는 발판 (2026-12-01 맵 개편)
# 모든 y 는 아래가 0 인 월드 좌표. 오브젝트의 y 는 발 위치. 발판의 y 는 윗면.
import config

PLATFORM_THICK = 14
BOUNCE_SPEED = 1560          # 튕김 발판: 최고 높이 = v²/(2g) ≈ 470px (보통 점프의 약 2배)
CRUMBLE_DELAY = 0.5          # 밟고 이만큼 뒤 사라짐 (그동안 흔들림)
CRUMBLE_RESPAWN = 3.0        # 사라지고 이만큼 뒤 다시 생김
STEP_UP = 32                 # 걷다가 저절로 올라서는 턱 높이 (비탈을 오를 때 옆 칸 땅 모서리 포함)
STEP_DOWN = 32               # 걷다가 저절로 내려서는 높이 (비탈을 내려갈 때 붕 뜨지 않게)
FOOT = 10                    # 걸을 때 발 아래 평평한 면은 발 가운데 ±FOOT 로만 본다


class Crumble:
    """밟으면 꺼지는 발판"""
    def __init__(self, x1, x2, y):
        self.x1, self.x2, self.y = x1, x2, y
        self.timer = 0.0             # 밟힌 뒤 지난 시간 (0 = 안 밟힘)
        self.gone = 0.0              # 사라진 뒤 남은 시간

    @property
    def solid(self):
        return self.gone <= 0

    @property
    def shaking(self):
        return self.timer > 0

    def step_on(self):
        if self.solid and self.timer <= 0:
            self.timer = 1e-6

    def update(self, dt):
        if self.gone > 0:
            self.gone = max(0.0, self.gone - dt)
        elif self.timer > 0:
            self.timer += dt
            if self.timer >= CRUMBLE_DELAY:
                self.timer, self.gone = 0.0, CRUMBLE_RESPAWN


class Mover:
    """움직이는 발판: a 에서 b 까지 (가로 또는 세로) 왕복. 위에 탄 것은 같이 움직인다"""
    SPEED = 90

    def __init__(self, x1, x2, y, axis, lo, hi):
        self.w = x2 - x1
        self.x1, self.y = x1, y
        self.axis, self.lo, self.hi = axis, lo, hi      # 가로: x1 의 범위, 세로: y 의 범위
        self.dir = 1
        self.dx = self.dy = 0.0

    @property
    def x2(self):
        return self.x1 + self.w

    def update(self, dt):
        step = self.SPEED * dt * self.dir
        if self.axis == 'h':
            nx = max(self.lo, min(self.hi, self.x1 + step))
            self.dx, self.dy = nx - self.x1, 0.0
            self.x1 = nx
            if nx in (self.lo, self.hi):
                self.dir = -self.dir
        else:
            ny = max(self.lo, min(self.hi, self.y + step))
            self.dx, self.dy = 0.0, ny - self.y
            self.y = ny
            if ny in (self.lo, self.hi):
                self.dir = -self.dir


class Terrain:
    def __init__(self, width, floor_y, blocks=(), platforms=(), height=None):
        self.width = width
        self.height = height or config.SCREEN_H
        self.floor_y = floor_y               # 맨 아래 바닥 윗면 (그 아래는 늘 땅)
        self.solids = [(x1, 0, x2, top) for x1, x2, top in blocks]   # (x1, y1, x2, y2) 사방이 막힌 칸
        self.platforms = list(platforms)     # (x1, x2, y) 한 방향 발판
        self.bouncers = []                   # (x1, x2, y) 튕김 발판 (윗면)
        self.crumbles = []                   # Crumble
        self.movers = []                     # Mover
        self.structure_tops = set()          # 큰 구조물(objects/structures.py)의 밟는 면: 구조물 그림에 있으므로 발판 그림을 안 그림
        self.tile_tops = set()               # 떠 있는 땅 덩어리의 윗면 발판: 칸 그림으로 그리므로 발판 그림은 따로 안 그림
        self.islands = []                    # (x1, x2, 윗면 y, 두께) 따로 떠 있는 땅 -> 한 방향 발판 (그리기용)
        self.slopes = []                     # (x1, x2, 아래 y, 방향) 45도 비탈 한 칸: 방향 1 = 오른쪽으로 오름 '/', -1 = '\'
        self.last = None                     # 마지막으로 착지한 면의 종류: None / 'bounce' / Crumble / Mover

    # ---------- 예전 코드와의 호환: 바닥에서 솟은 블록 ----------
    @property
    def blocks(self):
        return [(x1, x2, y2) for x1, y1, x2, y2 in self.solids if y1 <= self.floor_y]

    # ---------- 갱신 ----------
    def update(self, dt):
        for c in self.crumbles:
            c.update(dt)
        for m in self.movers:
            m.update(dt)

    # ---------- 질의 ----------
    def _tops(self, platforms=True):
        """밟을 수 있는 윗면들: (x1, x2, top, 종류)"""
        out = [(0, self.width, self.floor_y, None)]
        out += [(x1, x2, y2, None) for x1, y1, x2, y2 in self.solids]
        out += [(x1, x2, y, 'bounce') for x1, x2, y in self.bouncers]
        if platforms:
            out += [(x1, x2, y, None) for x1, x2, y in self.platforms]
            out += [(c.x1, c.x2, c.y, c) for c in self.crumbles if c.solid]
            out += [(m.x1, m.x2, m.y, m) for m in self.movers]
        return out

    def blocked(self, x, y):
        """점 (x, y) 가 땅·벽 안이거나 비탈 면 아래인가 (날아가는 공격이 벽을 못 뚫게)"""
        for sx1, sy1, sx2, sy2 in self.solids:
            if sx1 <= x <= sx2 and sy1 <= y <= sy2:
                return True
        return any(top > y + 2 for top in self._slope_tops(x))

    def ground_top(self, x1, x2, below=None):
        """[x1, x2] 아래의 가장 높은 단단한 면 (바닥/칸 윗면, 발판 제외). below: 이 높이 이하만"""
        top = self.floor_y
        for sx1, sy1, sx2, sy2 in self.solids:
            if x2 > sx1 and x1 < sx2 and (below is None or sy2 <= below + 0.5):
                top = max(top, sy2)
        return top

    # ---------- 비탈 (45도, 한 칸 40px) ----------
    @staticmethod
    def slope_top(s, x):
        x1, x2, yb, d = s
        x = max(x1, min(x2, x))
        return yb + (x - x1) if d > 0 else yb + (x2 - x)

    def _slope_tops(self, cx):
        """발 가운데 x 아래의 비탈 윗면들"""
        return [self.slope_top(s, cx) for s in self.slopes if s[0] <= cx <= s[1]]

    def land(self, x1, x2, old_y, new_y, platforms=True):
        """old_y -> new_y 로 내려가는 동안 밟게 되는 가장 높은 면. 없으면 None. 밟은 면 종류는 self.last"""
        if new_y > old_y:
            return None
        best, kind = None, None
        for tx1, tx2, top, k in self._tops(platforms):
            # 움직이는 발판은 이번 프레임에 올라간 만큼(dy) 여유를 준다
            slack = max(0.0, k.dy) if isinstance(k, Mover) else 0.0
            if x2 > tx1 and x1 < tx2 and new_y <= top <= old_y + 0.5 + slack:
                if best is None or top > best:
                    best, kind = top, k
        for top in self._slope_tops((x1 + x2) / 2):          # 비탈은 발 가운데로
            if new_y <= top <= old_y + 0.5 and (best is None or top > best):
                best, kind = top, None
        self.last = kind
        return best

    def snap(self, x1, x2, y, up=STEP_UP, down=STEP_DOWN, platforms=True):
        """서서 걷는 중: 발 높이 y 근처(아래 down, 위 up)에서 발 아래 면. 비탈을 오르내리고 낮은 턱에 올라선다.
        평평한 면은 발 가운데 쪽(좁은 폭)으로만 본다 (비탈 끝에서 옆 칸 땅 모서리에 떠 있지 않게)"""
        cx = (x1 + x2) / 2
        nx1, nx2 = max(x1, cx - FOOT), min(x2, cx + FOOT)
        best, kind = None, None
        for tx1, tx2, top, k in self._tops(platforms):
            if nx2 > tx1 and nx1 < tx2 and y - down <= top <= y + up and (best is None or top > best):
                best, kind = top, k
        for top in self._slope_tops(cx):
            if y - down <= top <= y + up and (best is None or top > best):
                best, kind = top, None
        self.last = kind
        return best

    def ceiling(self, x1, x2, old_head, new_head):
        """머리가 old_head -> new_head 로 올라가는 동안 부딪히는 천장(칸 아랫면). 없으면 None"""
        best = None
        for sx1, sy1, sx2, sy2 in self.solids:
            if x2 > sx1 and x1 < sx2 and old_head - 0.5 <= sy1 <= new_head:
                best = sy1 if best is None else min(best, sy1)
        if new_head > self.height:
            best = self.height if best is None else min(best, self.height)
        return best

    def on_platform(self, x1, x2, y):
        """한 방향 발판(일반·꺼짐·움직임) 위에 서 있나 (↓+점프로 내려갈 수 있나)"""
        for tx1, tx2, top, k in self._tops():
            if abs(y - top) < 0.5 and x2 > tx1 and x1 < tx2:
                if k is None and any(abs(y - sy2) < 0.5 and x2 > sx1 and x1 < sx2
                                     for sx1, sy1, sx2, sy2 in self.solids):
                    continue
                if abs(y - self.floor_y) < 0.5 and k is None:
                    continue
                if k == 'bounce':
                    continue
                return True
        return False

    def move_x(self, x, dx, hw, y, h=None, step=0.0):
        """칸 옆면(벽)과 맵 끝에 막히는 가로 이동. h: 몸 높이 (발 y ~ y+h 가 겹치는 칸만 막는다)
        step: 이 높이 이하의 턱은 막지 않는다 (서서 걸을 때 비탈 끝·낮은 턱에 올라서게)"""
        h = config.PLAYER_H if h is None else h
        nx = x + dx
        for sx1, sy1, sx2, sy2 in self.solids:
            if y >= sy2 - 0.5 - step or y + h <= sy1 + 0.5:  # 칸보다 위(또는 낮은 턱)에 있거나 아래를 지나감
                continue
            if dx > 0 and x + hw <= sx1 + 0.5 < nx + hw:
                nx = sx1 - hw
            elif dx < 0 and x - hw >= sx2 - 0.5 > nx - hw:
                nx = sx2 + hw
        return max(hw, min(self.width - hw, nx))

    def surfaces(self, min_w=0):
        """적을 세울 수 있는 고정된 면 목록 (x1, x2, y): 바닥 구간, 칸 윗면, 발판 (움직이거나 꺼지는 발판 제외)"""
        out = []
        for x1, x2, top, k in self._tops():
            if k is not None:
                continue
            segs = [(x1, x2)]
            covers = list(self.solids) + [(a, yb, b, yb + 40) for a, b, yb, d in self.slopes]
            for sx1, sy1, sx2, sy2 in covers:               # 바로 위가 칸·비탈로 막힌 부분은 뺀다
                if sy1 < top + 40 and sy2 > top + 0.5:
                    segs = [p for a, b in segs for p in ((a, min(b, sx1)), (max(a, sx2), b)) if p[1] - p[0] > 0]
            out += [(a, b, top) for a, b in segs]
        return [s for s in out if s[1] - s[0] >= min_w]
