# 꿈 방 만들기: 손으로 설계한 구간 조각(640x720)을 격자로 이어 붙인다 (2026-12-01 맵 개편)
#
# 구간 조각 글자 (한 칸 = 40px, 16칸 x 18줄, 맨 아랫줄은 바닥):
#   .  빈 곳            #  땅·벽 (사방이 막힘)        =  발판 (아래에서 통과, ↓+점프로 내려감)
#   P  튕김 발판         ~  밟으면 꺼지는 발판
#   H  좌우로 움직이는 발판, h 는 그 길 (같은 줄의 H·h 를 이은 범위를 오간다)
#   V  위아래로 움직이는 발판, v 는 그 길 (V 의 첫 칸과 같은 열에 위아래로 적는다)
#
# 방: 가로 C칸 x 세로 R칸. 입구는 왼쪽 아래 칸, 출구는 오른쪽 끝 열의 한 칸.
#   입구에서 출구까지 길을 먼저 정하고(오른쪽으로 가다가 정한 열에서 위·아래로), 모든 층을 지나게 한다.
#   위로 이어지는 곳: 아래 칸은 오르는 길이 있는 조각('U'), 위 칸은 바닥 가운데(4칸)가 발판으로 뚫린 조각.
#   같은 층의 칸은 옆이 늘 트여 있어 서로 오갈 수 있다. 떨어져 죽는 곳은 없다.
import random

from objects.terrain import Crumble, Mover, Terrain

TILE = 40
CW, CH = 16, 18                       # 조각 크기 (칸)
CHUNK_W, CHUNK_H = CW * TILE, CH * TILE
FLOOR_DEPTH = 240                     # 맨 아래 바닥 밑 땅 두께 (px)
HOLE = range(6, 10)                   # 위로 이어지는 바닥 구멍 열 (좌우 뒤집어도 같은 자리)

# ---------- 구간 조각 만들기 도우미 (손으로 글자를 맞추다 한 칸 어긋나지 않게) ----------
def _blank():
    rows = [['.'] * CW for _ in range(CH)]
    rows[CH - 1] = ['#'] * CW                      # 맨 아랫줄 = 바닥
    return rows


def _hill(rows, left, right, height):
    """바닥 위 언덕: 아랫줄 [left, right] 에서 한 줄 오를 때마다 양쪽이 한 칸씩 좁아진다. 양 끝은 45도 비탈"""
    for k in range(height):
        r, a, b = CH - 2 - k, left + k, right - k
        rows[r][a], rows[r][b] = '/', '\\'
        for c in range(a + 1, b):
            rows[r][c] = '#'


def _ramp(rows, col, bottom_row, height, d):
    """한쪽 비탈 + 그 뒤를 땅으로 채움. d=1: 오른쪽으로 오름 (비탈 오른쪽이 땅), d=-1: 반대"""
    for k in range(height):
        r = bottom_row - k
        c = col + k * d
        rows[r][c] = '/' if d > 0 else '\\'


def _fill(rows, r1, r2, c1, c2, ch='#'):
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            rows[r][c] = ch


def _chunk(name, props, build):
    rows = _blank()
    build(rows)
    return name, props, [''.join(r) for r in rows]


# 성질: 'U' 위 칸으로 오르는 길, 'D' 바닥 구멍을 뚫어도 됨 (구멍 위 3줄에 땅 없음),
#       'S' 입구 칸이 돼도 됨 (왼쪽 아래 0~2열 13~16줄이 비어 있음), 'E' 출구 칸이 돼도 됨 (오른쪽 아래 12~15열 12~16줄이 빔)
CHUNKS = [
    # 가운데 언덕 + 왼쪽 위에 떠 있는 땅
    _chunk('언덕', 'SE', lambda r: (_hill(r, 4, 11, 3), _fill(r, 10, 11, 1, 3))),
    # 큰 언덕 (높이 4) + 꼭대기 위 떠 있는 땅
    _chunk('큰 언덕', 'S', lambda r: (_hill(r, 3, 12, 4), _fill(r, 8, 8, 6, 9, '='))),
    # 떠 있는 두꺼운 땅 두 덩어리 + 디딤 발판
    _chunk('떠 있는 땅', 'DSE', lambda r: (_fill(r, 9, 10, 3, 6), _fill(r, 5, 6, 9, 11), _fill(r, 13, 13, 9, 10, '='))),
    # 왼쪽 비탈로 오르는 고원, 오른쪽은 벽(200px, 점프로 오름) + 위에 떠 있는 땅
    _chunk('고원', 'E', lambda r: (_ramp(r, 1, 16, 5, 1), [_fill(r, 16 - k, 16 - k, 2 + k, 10) for k in range(5)],
                                  _fill(r, 7, 8, 11, 13))),
    # 두꺼운 지붕 + 양쪽 디딤 발판
    _chunk('지붕 길', 'D', lambda r: (_fill(r, 11, 12, 3, 12), _fill(r, 14, 14, 0, 1, '='), _fill(r, 14, 14, 14, 15, '='))),
    # 꺼지는 다리 + 양쪽 디딤 발판
    _chunk('꺼지는 다리', 'DSE', lambda r: (_fill(r, 12, 12, 2, 4, '='), _fill(r, 12, 12, 10, 11, '='),
                                         _fill(r, 9, 9, 5, 9, '~'))),
    # 양쪽 두꺼운 턱 사이를 오가는 발판
    _chunk('떠도는 발판', 'D', lambda r: (_fill(r, 12, 13, 0, 2), _fill(r, 12, 13, 13, 15),
                                       _fill(r, 9, 9, 3, 12, 'h'), _fill(r, 9, 9, 5, 7, 'H'))),
    # 작은 언덕 둘
    _chunk('작은 언덕들', 'S', lambda r: (_hill(r, 3, 7, 2), _hill(r, 9, 13, 2))),
    # ---- 위층으로 오르는 조각 (U) ----
    # 두꺼운 땅을 지그재그로 밟고 올라 가운데 꼭대기로
    _chunk('계단 탑', 'UDS', lambda r: (_fill(r, 14, 14, 10, 13), _fill(r, 10, 11, 2, 5), _fill(r, 6, 7, 10, 13),
                                     _fill(r, 2, 3, 5, 10))),
    # 바닥 튕김 -> 가운데 발판 -> 발판 위 튕김으로 위층
    _chunk('튕김 굴뚝', 'UDS', lambda r: (_fill(r, 5, 5, 3, 12, '='), _fill(r, 5, 5, 7, 8, 'P'), _fill(r, 16, 16, 10, 11, 'P'))),
    # 꺼지는 발판 지그재그
    _chunk('꺼지는 계단', 'UDS', lambda r: (_fill(r, 14, 14, 5, 8, '='), _fill(r, 11, 11, 10, 13, '~'),
                                       _fill(r, 8, 8, 2, 5, '~'), _fill(r, 5, 5, 10, 13, '~'), _fill(r, 2, 2, 5, 10, '='))),
    # 위아래로 움직이는 발판 (승강기)
    _chunk('승강기', 'UDS', lambda r: (_fill(r, 3, 14, 6, 6, 'v'), _fill(r, 15, 15, 6, 9, 'V'),
                                     _fill(r, 8, 8, 12, 14, '='), _fill(r, 12, 12, 1, 2, '='))),
]
for _n, _p, _rows in CHUNKS:
    assert len(_rows) == CH and all(len(x) == CW for x in _rows), _n


# 보스(누르미) 싸움터: 넓고 평평한 바닥 + 낮은 발판 몇 개 (누르미는 발판을 뚫고 바닥에 찍는다)
ARENA = [
    '................',
    '................',
    '................',
    '................',
    '................',
    '................',
    '................',
    '................',
    '................',
    '................',
    '................',
    '................',
    '..====....====..',
    '................',
    '................',
    '................',
    '................',
    '################',
]


def _flip(rows):
    swap = {'/': '\\', '\\': '/'}
    return [''.join(swap.get(ch, ch) for ch in r[::-1]) for r in rows]


def _runs(row, chars):
    """한 줄에서 chars 가 이어진 구간들 [(시작 열, 끝 열+1)]"""
    out, j = [], 0
    while j < len(row):
        if row[j] in chars:
            k = j
            while k < len(row) and row[k] in chars:
                k += 1
            out.append((j, k))
            j = k
        else:
            j += 1
    return out


class Level:
    """생성된 방 하나: 지형 + 입구·출구 위치 + 조각 배치(미니맵용)"""
    def __init__(self, terrain, start, door, cells, path, tiles=None):
        self.terrain = terrain
        self.tiles = tiles or {}      # {(열, 줄): 글자} 칸 격자 (그리기: 자동 타일). 줄 0 이 맨 아래
        self.start = start            # (x, y) 입구에서 주인공 발 위치
        self.door = door              # (x, y) 출구 문 가운데 아래
        self.cells = cells            # {(c, r): 조각 이름}
        self.path = path              # 입구 -> 출구 칸 순서


def _plan_path(cols, rows, rnd):
    """입구(0, 0) -> 오른쪽 끝 열까지. 모든 층을 지나고, 마지막 층은 무작위 (내려오기도 한다)"""
    exit_row = rnd.randrange(rows)
    ups = rows - 1
    downs = rows - 1 - exit_row
    need = ups + downs
    turn_cols = sorted(rnd.sample(range(cols - 1), need)) if need else []
    moves = ['U'] * ups + ['D'] * downs
    path, r = [(0, 0)], 0
    for c in range(cols):
        if c > 0:
            path.append((c, r))
        while turn_cols and turn_cols[0] == c:
            turn_cols.pop(0)
            r += 1 if moves.pop(0) == 'U' else -1
            path.append((c, r))
    return path


def _place(grid, cell, rows_text, terrain_parts):
    """조각 글자를 월드 좌표의 칸 목록으로"""
    c, r = cell
    x0, y0 = c * CHUNK_W, r * CHUNK_H
    for i, row in enumerate(rows_text):
        for j, ch in enumerate(row):
            if ch != '.':
                grid[(c * CW + j, r * CH + (CH - 1 - i))] = ch


def build(grid, cols, rows):
    """칸 격자 -> Terrain (가로로 이어진 칸을 묶어 사각형으로)"""
    width, height = cols * CHUNK_W, rows * CHUNK_H
    t = Terrain(width, TILE, height=height)
    max_i, max_j = cols * CW, rows * CH
    lines = {}
    for (i, j), ch in grid.items():
        lines.setdefault(j, {})[i] = ch
    solids = []
    for j in range(max_j):
        row = ''.join(lines.get(j, {}).get(i, '.') for i in range(max_i))
        y = j * TILE
        for a, b in _runs(row, '#'):
            solids.append([a * TILE, y, b * TILE, y + TILE])
        for a, b in _runs(row, '='):
            t.platforms.append((a * TILE, b * TILE, y + TILE))
        for k, ch in enumerate(row):                        # 45도 비탈 한 칸씩
            if ch in '/\\':
                t.slopes.append((k * TILE, (k + 1) * TILE, y, 1 if ch == '/' else -1))
        for a, b in _runs(row, 'P'):
            t.bouncers.append((a * TILE, b * TILE, y + TILE))
        for a, b in _runs(row, '~'):
            t.crumbles.append(Crumble(a * TILE, b * TILE, y + TILE))
        for a, b in _runs(row, 'Hh'):                       # 좌우 길: 그 안의 H 가 발판
            hs = [k for k in range(a, b) if row[k] == 'H']
            if hs:
                w = (hs[-1] + 1 - hs[0]) * TILE
                t.movers.append(Mover(hs[0] * TILE, hs[0] * TILE + w, y + TILE, 'h', a * TILE, b * TILE - w))
        for a, b in _runs(row, 'V'):                        # 위아래 길: 발판 폭 안의 v 를 위아래로 따라간다 (뒤집어도)
            def is_track(jj):
                return any(lines.get(jj, {}).get(k) == 'v' for k in range(a, b))
            lo = hi = j
            while is_track(lo - 1):
                lo -= 1
            while is_track(hi + 1):
                hi += 1
            t.movers.append(Mover(a * TILE, b * TILE, y + TILE, 'v', lo * TILE + TILE, hi * TILE + TILE))
    # 위아래로 같은 폭인 땅 칸은 하나로 합친다 (그리기·충돌 개수 줄이기)
    solids.sort(key=lambda s: (s[0], s[2], s[1]))
    merged = []
    for s in solids:
        if merged and merged[-1][0] == s[0] and merged[-1][2] == s[2] and merged[-1][3] == s[1]:
            merged[-1][3] = s[3]
        else:
            merged.append(s)
    # 따로 떠 있는 땅(두께 두 칸 이하, 아래·위·옆에 다른 땅이 붙어 있지 않음)은 한 방향 발판으로:
    # 아래·옆으로는 통과하고 위에 설 수만 있다 (사용자: "발판은 좌우·밑은 충돌할 필요 없고 올라가 서 있을 수만")
    def ground(i, j):
        return grid.get((i, j), '.') in '#/\\'
    keep = []
    for x1, y1, x2, y2 in merged:
        a, b, jb, jt = x1 // TILE, x2 // TILE, y1 // TILE, y2 // TILE
        floating = (y1 >= TILE and y2 - y1 <= 2 * TILE
                    and not any(ground(k, jb - 1) or ground(k, jt) for k in range(a, b))
                    and not ground(a - 1, jb) and not ground(b, jb)
                    and not (jt - jb == 2 and (ground(a - 1, jb + 1) or ground(b, jb + 1))))
        if floating:
            t.islands.append((x1, x2, y2, y2 - y1))
            t.platforms.append((x1, x2, y2))
            for k in range(a, b):                          # 그리기: 자동 타일 땅이 아니라 떠 있는 발판 그림
                for jj in range(jb, jt):
                    grid[(k, jj)] = 'I'
        else:
            keep.append([x1, y1, x2, y2])
    # 맨 아래 바닥은 아래로 두껍게 (카메라가 바닥 밑까지 보여 준다)
    t.solids = [(s[0], -FLOOR_DEPTH if s[1] == 0 else s[1], s[2], s[3]) for s in keep]
    return t


def generate(seed, cols=None, rows=None):
    rnd = random.Random(seed)
    cols = cols or rnd.randint(5, 6)
    rows = rows or rnd.randint(2, 3)
    path = _plan_path(cols, rows, rnd)
    need = {}                                     # 칸마다 필요한 성질
    for (c1, r1), (c2, r2) in zip(path, path[1:]):
        if r2 > r1:                               # 위로: 아래 칸은 오르는 길, 위 칸은 바닥 구멍
            need.setdefault((c1, r1), set()).add('U')
            need.setdefault((c2, r2), set()).add('D')
        elif r2 < r1:                             # 아래로: 위 칸 바닥 구멍으로 떨어진다
            need.setdefault((c1, r1), set()).add('D')
    grid, cells = {}, {}
    for r in range(rows):
        for c in range(cols):
            want = need.get((c, r), set())
            entrance, exit_ = (c, r) == (0, 0), (c, r) == path[-1]
            # 조각과 뒤집기 여부 후보: 입구 칸은 왼쪽 아래가(S), 출구 칸은 오른쪽 아래가(E) 비어 있어야 한다.
            # 뒤집으면 S 와 E 가 서로 바뀐다
            opts = []
            for ch in CHUNKS:
                props = set(ch[1])
                if not want <= props:
                    continue
                if exit_ and 'U' not in want and 'U' in props:      # 출구 칸: 오르는 길 조각은 빼고
                    continue
                for flip in (False, True):
                    left, right = ('E', 'S') if flip else ('S', 'E')
                    if entrance and left not in props:
                        continue
                    if exit_ and right not in props:
                        continue
                    opts.append((ch, flip))
            (name, props, rows_text), flip = rnd.choice(opts)
            rows_text = _flip(rows_text) if flip else list(rows_text)
            if 'D' in want:                       # 바닥 가운데를 발판으로: 아래층과 오르내린다
                rows_text[-1] = ''.join('=' if j in HOLE else ch for j, ch in enumerate(rows_text[-1]))
            _place(grid, (c, r), rows_text, None)
            cells[(c, r)] = name
    terrain = build(grid, cols, rows)
    ex, er = path[-1]
    start = (90, TILE)
    door = ((ex + 1) * CHUNK_W - 90, er * CHUNK_H + TILE)
    return Level(terrain, start, door, cells, path, grid)


def arena(seed, cols=3):
    """보스 싸움터: 한 층, 평평한 바닥"""
    grid = {}
    for c in range(cols):
        _place(grid, (c, 0), ARENA, None)
    terrain = build(grid, cols, 1)
    return Level(terrain, (cols * CHUNK_W / 2 - 200, TILE), (cols * CHUNK_W - 90, TILE),
                 {(c, 0): '싸움터' for c in range(cols)}, [(c, 0) for c in range(cols)], grid)


# ---------------- 고정 방: Codex 참고 그림을 따라 만든 칸 지도 (resource/levels/<이름>.txt, tools/maps/) ----------------
SOLID_CH = 'esc'              # 흙·돌·구름 땅 (사방이 막힘)
ONEWAY_CH = 'ESC'             # 흙·돌·구름 떠 있는 땅 (위에만 선다)
SLOPE_CH = '/' + chr(92)      # 비탈 두 가지


def load_map(name, mirror=False):
    """mirror: 좌우를 뒤집은 방 (같은 지도·그림으로 다른 방처럼: 층 안의 방마다 반반)"""
    import os
    import config
    path = os.path.join(config.RESOURCE_DIR, 'levels', name + '.txt')
    with open(path, encoding='utf-8') as f:
        lines = [ln.rstrip('\n') for ln in f if ln.strip('\n')]
    return build_fixed(lines, name, mirror)


def build_fixed(lines, name, mirror=False, tile=None):
    """칸 지도 글자 줄(위 줄부터) -> Level. 텍스트 지도와 LDtk 맵이 함께 쓴다. tile: 칸 크기 (기본 TILE 40px)"""
    TILE = tile or globals()['TILE']
    rows, cols = len(lines), max(len(ln) for ln in lines)
    if mirror:                                    # 글자를 거꾸로, 비탈 방향도 바꿔서
        swap = {'/': chr(92), chr(92): '/'}
        lines = [''.join(swap.get(c, c) for c in ln.ljust(cols, '.')[::-1]) for ln in lines]
    grid, spawns, start, door = {}, [], (90, TILE), None
    for r, ln in enumerate(lines):
        j = rows - 1 - r
        for i, ch in enumerate(ln):
            x, y = i * TILE, j * TILE
            if ch == '@':
                start = (x + TILE / 2, y)
            elif ch == 'D':
                door = (x + TILE / 2, y)
            elif ch in 'wg':
                spawns.append((x + TILE / 2, y, 'sheep' if ch == 'w' else 'shadow'))
            elif ch != '.':
                grid[(i, j)] = ch
    width, height = cols * TILE, rows * TILE
    t = Terrain(width, TILE, height=height)

    def at(i, j):
        return grid.get((i, j), '.')
    solids = []
    for j in range(rows):
        row = ''.join(at(i, j) for i in range(cols))
        y = j * TILE
        for a, b in _runs(row, SOLID_CH):
            solids.append([a * TILE, y, b * TILE, y + TILE])
        # 떠 있는 땅·꺼지는 구름·튕김: 위 칸이 비어 있는 곳만 윗면
        top_row = ''.join(ch if ch in ONEWAY_CH and at(i, j + 1) not in ONEWAY_CH + SOLID_CH + SLOPE_CH else '.'
                          for i, ch in enumerate(row))
        for a, b in _runs(top_row, ONEWAY_CH):
            t.platforms.append((a * TILE, b * TILE, y + TILE))
            t.tile_tops.add((a * TILE, b * TILE, y + TILE))
        for k, ch in enumerate(row):
            if ch in SLOPE_CH:
                t.slopes.append((k * TILE, (k + 1) * TILE, y, 1 if ch == '/' else -1))
        for a, b in _runs(row, 'P'):
            t.bouncers.append((a * TILE, b * TILE, y + TILE))
        for a, b in _runs(row, '~'):
            t.crumbles.append(Crumble(a * TILE, b * TILE, y + TILE))
        for a, b in _runs(row, 'Hh'):
            hs = [k for k in range(a, b) if row[k] == 'H']
            if hs:
                w = (hs[-1] + 1 - hs[0]) * TILE
                t.movers.append(Mover(hs[0] * TILE, hs[0] * TILE + w, y + TILE, 'h', a * TILE, b * TILE - w))
    solids.sort(key=lambda s: (s[0], s[2], s[1]))
    merged = []
    for s in solids:
        if merged and merged[-1][0] == s[0] and merged[-1][2] == s[2] and merged[-1][3] == s[1]:
            merged[-1][3] = s[3]
        else:
            merged.append(s)
    t.solids = [(s[0], -FLOOR_DEPTH if s[1] == 0 else s[1], s[2], s[3]) for s in merged]
    door = door or (width - 90, TILE)
    lv = Level(t, start, door, {}, [], grid)
    lv.spawns = spawns
    lv.fixed = name
    lv.mirror = mirror
    return lv


# ---------------- LDtk 맵 (2026-12-04, docs/맵_개편_기획.md v4: 층 하나 = 이어진 큰 맵, 사용자가 LDtk로 설계) ----------------
# resource/ldtk/SleepDream.ldtk. LDtk 칸 16px (타일 그림 원래 크기) -> 게임에서 2배 = 32px 칸 (LDTK_TILE, 2px 도트).
#   Terrain (IntGrid) 값 -> 칸 지도 글자: 1 땅 e, 2 떠 있는 땅 E, 3 비탈 ↗ /, 4 비탈 ↘, 5 튕김 P, 6 꺼짐 ~, 7 움직이는 발판 H, 8 그 길 h
#   Entities: Start(@), EnemySpot(땅 위 적 후보 w), FlyerSpot(공중 적 후보 g), ChestSpot, Stairs, BossZone
LDTK_FILE = 'SleepDream.ldtk'
LDTK_SCALE = 2                      # LDtk 1px = 게임 2px
LDTK_TILES = 'ldtk_cloud'           # 타일 그림 폴더 (resource/tiles/, tools/ldtk_tiles.py). 테마마다 바꿀 예정
LDTK_TILE = 16 * LDTK_SCALE         # 새 맵의 칸 (32px). 텍스트 지도는 그대로 TILE(40px)
LDTK_CHARS = {1: 'e', 2: 'E', 3: '/', 4: chr(92), 5: 'P', 6: '~', 7: 'H', 8: 'h'}


def _ldtk():
    import json
    import os
    import config
    with open(os.path.join(config.RESOURCE_DIR, 'ldtk', LDTK_FILE), encoding='utf-8') as f:
        return json.load(f)


def ldtk_levels():
    """LDtk 파일의 맵 이름 목록"""
    return [lv['identifier'] for lv in _ldtk()['levels']]


def load_ldtk(level_id, mirror=False):
    """LDtk 맵 하나 -> Level. 칸은 칸 지도 글자로 바꿔 build_fixed 로 (텍스트 지도와 같은 지형 코드).
    lv.chests (상자 후보 자리), lv.stairs (다음 층 계단 자리), lv.boss_zone (x1, y1, x2, y2) 도 붙인다. 좌표는 아래가 0"""
    data = _ldtk()
    lv_json = next(lv for lv in data['levels'] if lv['identifier'] == level_id)
    layers = {li['__identifier']: li for li in (lv_json.get('layerInstances') or [])}
    S = LDTK_SCALE
    g = LDTK_TILE
    cw, ch = lv_json['pxWid'] * S // g, lv_json['pxHei'] * S // g
    rows = [['.'] * cw for _ in range(ch)]                 # 위 줄부터 (LDtk 와 같은 순서)
    terrain = layers.get('Terrain')
    if terrain:
        for k, v in enumerate(terrain['intGridCsv']):
            if v in LDTK_CHARS:
                rows[k // cw][k % cw] = LDTK_CHARS[v]
    chests, stairs, boss = [], None, None
    H = ch * g
    for e in (layers.get('Entities') or {}).get('entityInstances', []):
        kind = e['__identifier']
        w, h = e['width'] * S, e['height'] * S
        left = e['px'][0] * S - w * e['__pivot'][0]
        top = e['px'][1] * S - h * e['__pivot'][1]
        cx, cy = int((left + w / 2) // g), int((top + h - 1) // g)   # 발(아래 가운데) 칸
        if kind == 'BossZone':
            boss = (left, H - (top + h), left + w, H - top)
            continue
        if not (0 <= cx < cw and 0 <= cy < ch):
            continue
        x, y = cx * g + g / 2, (ch - 1 - cy) * g          # 아래가 0 (그 칸 바닥 = 서는 높이)
        if kind == 'Start':
            rows[cy][cx] = '@'
        elif kind == 'EnemySpot':
            rows[cy][cx] = 'w'
        elif kind == 'FlyerSpot':
            rows[cy][cx] = 'g'
        elif kind == 'ChestSpot':
            chests.append((x, y))
        elif kind == 'Stairs':
            stairs = (x, y)
    lines = [''.join(r) for r in rows]
    lv = build_fixed(lines, 'ldtk:' + level_id, mirror, tile=g)
    if mirror:                                             # 그리기용 칸도 좌우를 뒤집어 (비탈 방향도)
        swap = {'/': chr(92), chr(92): '/'}
        lines = [''.join(swap.get(c, c) for c in ln[::-1]) for ln in lines]
    lv.ldtk = {'cells': lines, 'tile': g, 'folder': LDTK_TILES}   # 그리기: 칸 지도 (위 줄부터), objects/room.py draw_ldtk
    if mirror:
        W = cw * g
        chests = [(W - x, y) for x, y in chests]
        stairs = (W - stairs[0], stairs[1]) if stairs else None
        boss = (W - boss[2], boss[1], W - boss[0], boss[3]) if boss else None
    lv.chests, lv.stairs, lv.boss_zone = chests, stairs, boss
    if stairs:
        lv.door = stairs
    return lv


# ---------------- 맵 제작 툴로 만든 맵 (2026-12-04, tools/map_editor.py -> resource/maps/<이름>.json) ----------------
MAP_TILE = 32                       # 칸 32px (1 도트 = 2px, 땅 그림 objects/land_art.py)


def load_json_map(name, mirror=False):
    """맵 제작 툴 맵 -> Level. 칸은 칸 지도 글자 그대로 (e 땅, E 떠 있는 땅, 비탈 두 가지, P 튕김, ~ 꺼짐),
    물건: @ 시작, D 문(다음 층), w 적 스폰(땅), g 적 스폰(공중), C 상자 자리.
    lv.chests (상자 자리), lv.land (그리기: 칸 지도·칸 크기·테마)"""
    import json
    import os
    import config
    with open(os.path.join(config.RESOURCE_DIR, 'maps', name + '.json'), encoding='utf-8') as f:
        d = json.load(f)
    rows = [list(r.ljust(d['cols'], '.')[:d['cols']]) for r in d['tiles']]
    nr = len(rows)
    chests = []
    for ch, c, r in d.get('objects', []):
        if not (0 <= r < nr and 0 <= c < d['cols']):
            continue
        if ch == 'C':
            chests.append((c * MAP_TILE + MAP_TILE / 2, (nr - 1 - r) * MAP_TILE))
        else:
            rows[r][c] = ch                              # 칸 지도 글자: 물건 칸은 빈 칸이어야 한다 (그 칸 바닥 = 서는 높이)
    lines = [''.join(r) for r in rows]
    lv = build_fixed(lines, 'map:' + name, mirror, tile=MAP_TILE)
    draw_lines = [''.join(ch if ch in 'eE/' + chr(92) else '.' for ch in ln) for ln in lines]
    if mirror:
        W = d['cols'] * MAP_TILE
        chests = [(W - x, y) for x, y in chests]
        swap = {'/': chr(92), chr(92): '/'}
        draw_lines = [''.join(swap.get(c, c) for c in ln[::-1]) for ln in draw_lines]
    lv.chests = chests
    lv.land = {'cells': draw_lines, 'tile': MAP_TILE, 'theme': d.get('theme', 'grass')}
    return lv
