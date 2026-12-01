r"""구름 정원 고정 방 'cloud_b': 1층 → 2층 → 3층으로 지그재그로 오르는 길을 먼저 정하고 땅을 얹은 칸 지도.
    python tools/maps/cloud_b.py     -> resource/levels/cloud_b.txt (맨 윗줄이 맨 위, 한 칸 = 40px)

방 80 x 51 칸 (3200 x 2040px). 이전 배치(참고 그림 layout_b 를 칸으로 옮긴 것)는
resource/concept/levels/cloud/cloud_b_v2.txt 에 남겨 두었다.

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


# 설계 (2026-12-02, 사용자: "맵 자체 설계에 의도가 없어" -> 길부터 정하고 땅을 얹음)
#   1층 오른쪽으로 -> 끝의 베개로 2층 -> 2층 왼쪽으로 -> 구름 계단으로 3층 -> 3층 오른쪽으로 -> 베개로 정상 유적의 문.
#   장치는 층마다 하나씩 처음 소개: 1층 베개, 2층 꺼지는 구름, 3층 움직이는 섬 (+ 마지막 베개).
#   점프 한계(level_check: 오르기 215px, 가로 200px, 베개 440px)에 여유를 두고 오르기 4칸·틈 4칸·베개 10칸 이하.
#   위층은 모두 떠 있는 땅(한 방향)이라 아래에서 뚫고 오를 수 있지만, 층 사이가 10칸 넘게 떨어져 있어 장치 없이는 못 오른다.

# ---------------- 1층: 시작 들판 (윗면 5), 오른쪽으로 ----------------
rect(0, 79, 0, 4, 'e')                       # 바닥 흙
slope_up(13, 5, 3, 'e', 5)                   # 작은 언덕: 비탈 연습
rect(16, 21, 5, 7, 'e')                      #   꼭대기 (윗면 8)
slope_down(22, 7, 3, 'e', 5)
slope_up(35, 5, 4, 'e', 5)                   # 큰 언덕
rect(39, 49, 5, 8, 'e')                      #   언덕 꼭대기 (윗면 9), 50열에서 절벽으로 내려선다
rect(74, 75, 5, 5, 'P')                      # 1층 끝 튕김 베개 -> 2층 돌다리 (윗면 6 -> 16)

# ---------------- 2층: 돌다리 (윗면 16), 왼쪽으로 ----------------
lump(52, 79, 15, 3, 'S', 2, right_wall=True)  # 오른쪽 돌다리: 베개로 뛰어올라 착지
rect(47, 50, 15, 15, '~')                    # 무너진 다리 사이: 꺼지는 구름 두 개
rect(41, 44, 15, 15, '~')
lump(20, 39, 15, 3, 'S', 3)                  # 왼쪽 돌다리 (그림자가 지키는 길목)

# ---------------- 2층 -> 3층: 구름 계단 (왼쪽 끝에서 위로) ----------------
rect(13, 17, 19, 19, 'C')                    # 윗면 20
rect(6, 10, 23, 23, 'C')                     # 윗면 24
rect(13, 17, 27, 27, 'C')                    # 윗면 28

# ---------------- 3층: 하늘 섬들 (윗면 31~34), 오른쪽으로 ----------------
lump(20, 36, 30, 4, 'E', 4)                  # 첫 섬 (윗면 31)
slope_up(28, 31, 3, 'E', 27)                 #   섬 위 오르막 (31 -> 34)
rect(31, 36, 31, 33, 'E')                    #   섬 오른쪽 언덕 (윗면 34)
rect(38, 52, 33, 33, 'h')                    # 큰 틈: 움직이는 섬 (윗면 34)
rect(38, 41, 33, 33, 'H')
lump(54, 65, 33, 4, 'E', 5)                  # 둘째 섬 (윗면 34)
rect(62, 63, 34, 34, 'P')                    #   마지막 튕김 베개 -> 정상 (윗면 35 -> 44)

# ---------------- 정상: 하늘 유적 (윗면 44) ----------------
lump(66, 79, 43, 5, 'S', 6, right_wall=True)

# ---------------- 입구·출구·몬스터 ----------------
put(2, 5, '@')
put(74, 44, 'D')
for i, j in [(29, 5), (19, 8), (44, 9), (60, 5), (65, 16), (24, 31), (58, 34)]:
    put(i, j, 'w')                           # 양: 넓은 평지마다
for i, j in [(30, 18), (46, 37)]:
    put(i, j, 'g')                           # 그림자: 2층 길목, 3층 움직이는 섬 위

out = Path(__file__).resolve().parents[2] / 'resource' / 'levels' / 'cloud_b.txt'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text('\n'.join(''.join(row) for row in reversed(g)) + '\n', encoding='utf-8')
print(out)
print('\n'.join(''.join(row) for row in reversed(g)))
