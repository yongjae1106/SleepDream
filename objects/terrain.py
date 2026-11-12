# 지형: 바닥 + 블록(옆이 막힘, 위에 설 수 있음) + 한 방향 발판(아래에서 통과, ↓+점프로 내려감)
# 모든 y 는 '윗면' 높이. 오브젝트의 y 는 발 위치.
import random

PLATFORM_THICK = 14


class Terrain:
    def __init__(self, width, floor_y, blocks=(), platforms=()):
        self.width = width
        self.floor_y = floor_y
        self.blocks = list(blocks)          # (x1, x2, top)  바닥에서 top 까지 꽉 찬 블록
        self.platforms = list(platforms)    # (x1, x2, y)    한 방향 발판

    # ---------- 질의 ----------
    def ground_top(self, x1, x2):
        """[x1, x2] 아래의 가장 높은 단단한 면 (바닥/블록, 발판 제외)"""
        top = self.floor_y
        for bx1, bx2, bt in self.blocks:
            if x2 > bx1 and x1 < bx2:
                top = max(top, bt)
        return top

    def land(self, x1, x2, old_y, new_y, platforms=True):
        """old_y -> new_y 로 내려가는 동안 밟게 되는 가장 높은 면. 없으면 None"""
        if new_y > old_y:
            return None
        best = None
        tops = [(self.floor_y, True)]
        tops += [(bt, x2 > bx1 and x1 < bx2) for bx1, bx2, bt in self.blocks]
        if platforms:
            tops += [(py, x2 > px1 and x1 < px2) for px1, px2, py in self.platforms]
        for top, overlap in tops:
            if overlap and new_y <= top <= old_y + 0.5:
                best = top if best is None else max(best, top)
        return best

    def on_platform(self, x1, x2, y):
        return any(abs(y - py) < 0.5 and x2 > px1 and x1 < px2 for px1, px2, py in self.platforms)

    def move_x(self, x, dx, hw, y):
        """블록 옆면과 맵 끝에 막히는 가로 이동"""
        nx = x + dx
        for bx1, bx2, bt in self.blocks:
            if y >= bt - 0.5:               # 블록 위(또는 더 높이)에 있으면 막히지 않음
                continue
            if dx > 0 and x + hw <= bx1 + 0.5 < nx + hw:
                nx = bx1 - hw
            elif dx < 0 and x - hw >= bx2 - 0.5 > nx - hw:
                nx = bx2 + hw
        return max(hw, min(self.width - hw, nx))

    def surfaces(self, min_w=0):
        """적을 세울 수 있는 면 목록 (x1, x2, y): 바닥 구간, 블록 윗면, 발판"""
        segs = [(0, self.width)]
        for bx1, bx2, _ in self.blocks:      # 바닥에서 블록 자리 빼기
            nxt = []
            for s1, s2 in segs:
                if bx2 <= s1 or bx1 >= s2:
                    nxt.append((s1, s2))
                    continue
                if bx1 > s1:
                    nxt.append((s1, bx1))
                if bx2 < s2:
                    nxt.append((bx2, s2))
            segs = nxt
        out = [(s1, s2, self.floor_y) for s1, s2 in segs]
        out +=[(bx1, bx2, bt) for bx1, bx2, bt in self.blocks]
        out += [(px1, px2, py) for px1, px2, py in self.platforms]
        return [s for s in out if s[1] - s[0] >= min_w]


HEIGHT_SCALE = 1.3          # 주인공(약 124px)·점프(약 235px)에 맞춘 지형 높이 배율. 가장 높은 발판 약 300px


def generate(width, floor_y, seed):
    """방 지형 생성 (seed 가 같으면 같은 모양). 점프 높이 약 170px 기준으로 오를 수 있게 배치."""
    rnd = random.Random(seed)
    blocks, plats = [], []
    x = 600
    end = width - 450                        # 출구 앞은 평지
    while True:
        kind = rnd.choice(['flat', 'block', 'steps', 'plats', 'plats', 'tower'])
        if kind == 'flat':
            x += rnd.randint(200, 380)
        elif kind == 'block':
            w, h = rnd.randint(220, 400), round(rnd.choice([60, 80, 100]) * HEIGHT_SCALE)
            if x + w > end:
                break
            blocks.append((x, x + w, floor_y + h))
            if rnd.random() < 0.5:           # 블록 위 발판
                pw = rnd.randint(160, 220)
                px = x + rnd.randint(0, max(0, w - pw))
                plats.append((px, px + pw, floor_y + h + round(130 * HEIGHT_SCALE)))
            x += w + rnd.randint(220, 360)
        elif kind == 'steps':                # 계단: 70 -> 140 -> 70
            w1, w2, w3 = 150, rnd.randint(200, 300), 150
            if x + w1 + w2 + w3 > end:
                break
            lo, hi = round(70 * HEIGHT_SCALE), round(140 * HEIGHT_SCALE)
            blocks.append((x, x + w1, floor_y + lo))
            blocks.append((x + w1, x + w1 + w2, floor_y + hi))
            blocks.append((x + w1 + w2, x + w1 + w2 + w3, floor_y + lo))
            x += w1 + w2 + w3 + rnd.randint(220, 360)
        elif kind == 'plats':                # 계단식 발판 2~3개
            n = rnd.randint(2, 3)
            px, total = x, 0
            for i in range(n):
                pw = rnd.randint(180, 260)
                h = 120 if i % 2 == 0 else 240
                if px + pw > end:
                    break
                plats.append((px, px + pw, floor_y + round(h * HEIGHT_SCALE)))
                step = pw + rnd.randint(40, 120)
                px += step
                total += step
            x += total + rnd.randint(200, 320)
        elif kind == 'tower':                # 낮은 발판 -> 높은 발판 (보스가 떠 있는 높이보다 낮게)
            pw = rnd.randint(200, 260)
            if x + 150 + pw > end:
                break
            plats.append((x, x + pw, floor_y + round(115 * HEIGHT_SCALE)))
            plats.append((x + 150, x + 150 + pw, floor_y + round(230 * HEIGHT_SCALE)))
            x += pw + 450
        if x >= end:
            break
    return Terrain(width, floor_y, blocks, plats)
