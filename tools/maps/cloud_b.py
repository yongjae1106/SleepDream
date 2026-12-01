r"""구름 정원 고정 방 'cloud_b': Codex 참고 그림(resource/concept/levels/cloud/layout_b.png, 사용자가 B안 선택)을 따라 칸 지도로.
    python tools/maps/cloud_b.py     -> resource/levels/cloud_b.txt (맨 윗줄이 맨 위, 한 칸 = 40px)

참고 그림 한 칸 19.6px = 게임 한 칸 40px, 방 80 x 51 칸 (3200 x 2040px). 그림의 생김새·배치를 따르되,
그림 그대로는 오를 수 없는 곳(점프로 오르는 높이 약 5칸)에 디딤 구름·기둥·튕김 베개를 보충했다.

글자: .  빈 곳
      e s c   흙·돌·구름 땅 (사방이 막힘)          E S C   흙·돌·구름 떠 있는 땅 (한 방향: 위에만 선다)
      / \     45도 비탈 (재질은 바로 아래 칸)        P 튕김 베개   ~ 꺼지는 구름   H h 좌우로 움직이는 섬과 그 길
      @ 입구(주인공 시작)   D 출구 문(가운데 아래 칸)   w 양   g 그림자
좌표: (열 i, 줄 j), j = 0 이 맨 아래 줄. 칸의 윗면 높이 = (j + 1) * 40px
"""
from pathlib import Path

W, H = 80, 51
g = [['.'] * W for _ in range(H)]


def put(i, j, ch):
    if 0 <= i < W and 0 <= j < H:
        g[j][i] = ch


def rect(i1, i2, j1, j2, ch):
    """열 i1~i2, 줄 j1~j2 (양 끝 포함)"""
    for j in range(j1, j2 + 1):
        for i in range(i1, i2 + 1):
            put(i, j, ch)


def slope_up(i, j, n, ch, fill_to):
    """(i, j) 부터 오른쪽으로 n 칸 오르는 비탈 '/' + 그 아래를 fill_to 줄까지 채움"""
    for k in range(n):
        put(i + k, j + k, '/')
        rect(i + k, i + k, fill_to, j + k - 1, ch)


def slope_down(i, j, n, ch, fill_to):
    """(i, j) 부터 오른쪽으로 n 칸 내려가는 비탈 '\\' (j 가 가장 높은 칸) + 아래 채움"""
    for k in range(n):
        put(i + k, j - k, '\\')
        rect(i + k, i + k, fill_to, j - k - 1, ch)


def lump(i1, i2, top_row, depth, ch, seed=0, left_wall=False, right_wall=False):
    """떠 있는 덩어리: 윗줄(top_row)은 평평하고, 아래는 양 끝으로 갈수록 얕아지며 들쭉날쭉 (참고 그림처럼).
    left_wall/right_wall: 그쪽이 방 끝·벽에 붙어 있어 얕아지지 않음"""
    import random
    rnd = random.Random(seed)
    bump = {}                                      # 3칸마다 한 번씩만 깊이를 흔든다 (매 칸 바뀌면 너무 자글자글)
    for i in range(i1, i2 + 1):
        dl = 99 if left_wall else i - i1
        dr = 99 if right_wall else i2 - i
        edge = min(dl, dr)
        k = (i - i1) // 3
        if k not in bump:
            bump[k] = rnd.choice((0, 0, -1, 1))
        d = min(depth + bump[k], 1 + edge // 1)
        d = max(1, min(depth + 1, d))
        rect(i, i, top_row - d + 1, top_row, ch)


# ---------------- 1층 (바닥 윗면 5) ----------------
rect(0, 79, 0, 4, 'e')                       # 바닥 흙
slope_up(21, 5, 3, 'e', 5)                   # 작은 언덕: 오르막
rect(24, 29, 5, 7, 'e')                      #   꼭대기 (윗면 8)
slope_down(30, 7, 3, 'e', 5)                 #   내리막
slope_up(45, 5, 5, 'e', 5)                   # 고원 오르막
rect(50, 60, 5, 9, 'e')                      #   고원 (윗면 10), 61열에서 절벽
rect(73, 79, 5, 11, 'e')                     # 오른쪽 높은 턱 (윗면 12)
rect(66, 67, 5, 5, 'P')                      # 튕김 베개 -> 오른쪽 턱
rect(57, 58, 10, 10, 'P')                    # 고원 위 튕김 베개 -> 돌다리 위로 (돌다리는 한 방향이라 뚫고 올라간다)
# 1~2층 사이 움직이는 섬 (그림의 점선)
rect(25, 48, 12, 12, 'h')
rect(30, 33, 12, 12, 'H')

# ---------------- 2층: 왼쪽 돌 턱 + 구름 계단 + 긴 돌다리 (윗면 21) ----------------
rect(12, 15, 8, 8, 'C')                      # 디딤 구름 (윗면 9)
rect(7, 10, 13, 13, 'C')                     # 디딤 구름 (윗면 14)
lump(0, 6, 18, 5, 'S', 1, left_wall=True)    # 왼쪽 돌 턱 (윗면 19, 떠 있음)
rect(7, 12, 17, 17, 'C')                     # 구름 계단 1 (윗면 18)
rect(12, 16, 19, 19, '~')                    # 구름 계단 2: 꺼지는 구름 (윗면 20)
rect(17, 21, 21, 21, 'C')                    # 구름 계단 3 (윗면 22)
lump(21, 79, 20, 5, 'S', 2, right_wall=True) # 긴 돌다리 (윗면 21, 떠 있음 -> 아래에서 뚫고 오를 수 있다)
rect(74, 79, 21, 30, 's')                    # 오른쪽 유적 (돌다리 위로 솟은 돌, 윗면 31)

# ---------------- 2층 -> 3층 ----------------
rect(47, 48, 21, 25, 's')                    # 돌다리 위 돌기둥 (윗면 26)
lump(43, 49, 30, 3, 'E', 3)                  # 작은 섬 (윗면 31)

# ---------------- 3층 (위층 섬들) ----------------
lump(0, 19, 37, 5, 'E', 4, left_wall=True)   # 왼쪽 위 큰 섬 (윗면 38, 벚나무 자리)
slope_down(20, 37, 6, 'E', 29)               # 섬에서 내려가는 비탈 (38 -> 32), 아래는 가운데 위 땅 바닥까지 채움
lump(26, 42, 31, 4, 'E', 5)                  # 가운데 위 땅 (윗면 32)
lump(44, 58, 36, 5, 'E', 6)                  # 오른쪽 위 큰 섬 (윗면 37)
rect(52, 53, 37, 37, 'P')                    #   그 위 튕김 베개
rect(21, 40, 40, 40, 'h')                    # 위층 움직이는 섬 (그림의 점선)
rect(30, 34, 40, 40, 'H')
rect(59, 63, 34, 34, 'C')                    # 구름 계단 (윗면 35)
rect(64, 69, 32, 32, '~')                    # 꺼지는 구름 (윗면 33)
rect(70, 73, 30, 30, 'C')                    # 구름 (윗면 31) -> 오른쪽 유적 꼭대기

# ---------------- 입구·출구·몬스터 (그림 위치) ----------------
put(2, 5, '@')
put(71, 21, 'D')
for i, j in [(13, 5), (36, 5), (55, 10), (76, 12), (30, 21), (56, 21), (8, 38), (34, 32), (50, 37)]:
    put(i, j, 'w')
for i, j in [(20, 13), (66, 40)]:
    put(i, j, 'g')

out = Path(__file__).resolve().parents[2] / 'resource' / 'levels' / 'cloud_b.txt'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text('\n'.join(''.join(row) for row in reversed(g)) + '\n', encoding='utf-8')
print(out)
print('\n'.join(''.join(row) for row in reversed(g)))
