# 꿈의 층(스테이지): 아이작처럼 방 개수·배치가 무작위인 격자 지도 (2026-12-03)
#
# 시작 방에서 이웃 칸으로 방을 하나씩 붙여 나간다. 이미 방이 둘 이상 붙어 있는 칸에는 붙이지 않아서 갈래가 많은 나무 모양이 된다.
# 보스 방은 시작 방에서 가장 먼 막다른 방. 방마다 문은 이웃 방 수만큼 (W 왼쪽, E 오른쪽, N 위쪽, S 아래쪽 이웃).
# 한 층 = 꿈 방 테마 하나 (objects/room.py ROOMS): 층을 넘어가야 배경이 바뀐다.
# 방 지형: 시작 방은 그 테마의 고정 지도, 나머지는 고정 지도(MAP_SHARE) 또는 무작위 지형(방마다 시드 고정).
import random
from collections import deque

MAP_SHARE = 1.0               # 고정 지도 확률 (1.0 = 모든 방이 그 테마의 고정 지도: 우리가 만든 비탈·땅 그림 그대로)
MIRROR_SHARE = 0.5            # 시작 방이 아닌 방이 좌우를 뒤집은 지도일 확률 (같은 방만 반복되지 않게)

DIRS = {'W': (-1, 0), 'E': (1, 0), 'N': (0, 1), 'S': (0, -1)}
OPPOSITE = {'W': 'E', 'E': 'W', 'N': 'S', 'S': 'N'}


class Node:
    def __init__(self, pos, theme, kind='normal'):
        self.pos = pos
        self.theme = theme            # objects.room.ROOMS 번호
        self.kind = kind              # 'start' / 'normal' / 'boss'
        self.doors = {}               # 방향 -> 이웃 Node
        self.visited = False          # 들어가 봤나
        self.seen = False             # 미니맵에 보이나 (가 본 방과 그 이웃)
        self.cleared = False           # 시작 방에도 적이 있다
        self.layout_seed = None        # None = 고정 지도, 숫자 = 그 시드의 무작위 지형
        self.mirror = False            # 고정 지도를 좌우로 뒤집어 쓰나
        self.chest = None             # 보상 상자: None(아직) / 'closed' / 'opened'
        self.seed = random.random()

    def __repr__(self):
        return f'Node({self.pos}, {self.kind}, {sorted(self.doors)})'


class Floor:
    def __init__(self, number, theme, count=None):
        """number: 몇 층 (1부터). theme: 이 층의 방 테마 번호 (모든 방이 같은 배경)"""
        self.number = number
        self.theme = theme
        themes = [theme]
        n = count or random.randint(5, 8) + min(4, number - 1)
        for _ in range(200):                      # 막다른 방이 생길 때까지 다시
            if self._grow(n, themes):
                break
        for nd in self.nodes.values():
            if nd.kind == 'normal' and random.random() >= MAP_SHARE:
                nd.layout_seed = random.random()
            if nd.kind != 'start' and random.random() < MIRROR_SHARE:
                nd.mirror = True
        self.start = self.nodes[(0, 0)]
        self.start.visited = True
        self.reveal(self.start)

    def _grow(self, n, themes):
        self.nodes = {(0, 0): Node((0, 0), random.choice(themes), 'start')}
        parent = {}
        cells = [(0, 0)]
        while len(self.nodes) < n:
            base = random.choice(cells)
            d = random.choice(list(DIRS))
            pos = (base[0] + DIRS[d][0], base[1] + DIRS[d][1])
            if pos in self.nodes:
                continue
            around = sum((pos[0] + dx, pos[1] + dy) in self.nodes for dx, dy in DIRS.values())
            if around > 1:                        # 이미 방 둘 이상과 맞닿으면 고리가 생긴다 -> 건너뜀
                continue
            prev = self.nodes[base]
            choices = [t for t in themes if t != prev.theme] or themes
            node = Node(pos, random.choice(choices))
            self.nodes[pos] = node
            prev.doors[d] = node
            node.doors[OPPOSITE[d]] = prev
            parent[pos] = base
            cells.append(pos)
        # 보스 방: 시작에서 가장 먼 막다른 방
        dist = self._distances()
        ends = [p for p, nd in self.nodes.items() if len(nd.doors) == 1 and p != (0, 0)]
        if not ends:
            return False
        far = max(ends, key=lambda p: (dist[p], random.random()))
        self.nodes[far].kind = 'boss'
        self.boss = self.nodes[far]
        return True

    def _distances(self):
        dist, q = {(0, 0): 0}, deque([(0, 0)])
        while q:
            p = q.popleft()
            for nd in self.nodes[p].doors.values():
                if nd.pos not in dist:
                    dist[nd.pos] = dist[p] + 1
                    q.append(nd.pos)
        return dist

    def reveal(self, node):
        node.seen = True
        for nd in node.doors.values():
            nd.seen = True

    @property
    def bounds(self):
        xs = [p[0] for p in self.nodes]
        ys = [p[1] for p in self.nodes]
        return min(xs), min(ys), max(xs), max(ys)
