"""방 생성 점검: 입구에서 출구 문과 적이 서는 모든 면까지 갈 수 있는지 (대략적인 점프 거리로 면 사이를 잇는다).
    python tools/level_check.py [방 개수=500]
가정: 점프로 오르는 높이 JUMP_UP, 튕김 발판은 BOUNCE_UP, 가로로 건너는 거리 REACH_X. 떨어지는 건 언제나 가능.
벽(땅 칸)에 가로막히는 것은 따지지 않는다 (구간 조각을 설계할 때 따로 확인).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from objects import level  # noqa: E402
from objects.terrain import Crumble, Mover  # noqa: E402

JUMP_UP = 215
BOUNCE_UP = 440
REACH_X = 200


def surfaces(t):
    """(x1, x2, y, 튕김?) — 움직이는 발판은 오가는 범위 전체"""
    out = [(x1, x2, y, False) for x1, x2, y in t.surfaces(0)]
    out += [(x1, x2, y, True) for x1, x2, y in t.bouncers]
    out += [(c.x1, c.x2, c.y, False) for c in t.crumbles]
    out += [(x1, x2, yb + 20, False) for x1, x2, yb, d in t.slopes]      # 비탈 한 칸: 가운데 높이로
    for m in t.movers:
        if m.axis == 'h':
            out.append((m.lo, m.hi + m.w, m.y, False))
        else:                                     # 위아래: 아래 끝과 위 끝 두 면으로
            out.append((m.x1, m.x2, m.lo, False))
            out.append((m.x1, m.x2, m.hi, False))
            out.append((m.x1, m.x2, (m.lo + m.hi) / 2, False))
    return out


def reach(a, b):
    ax1, ax2, ay, abounce = a
    bx1, bx2, by, _ = b
    gap = max(0, bx1 - ax2, ax1 - bx2)
    up = by - ay
    # 같은 수직 엘리베이터의 아래·위 끝은 이어져 있다
    if ax1 == bx1 and ax2 == bx2 and abs(up) <= 720:
        return True
    if up <= 0:
        return gap <= REACH_X + (-up) * 0.6        # 떨어지면서 더 멀리 간다
    lim = BOUNCE_UP if abounce else JUMP_UP
    return up <= lim and gap <= REACH_X


def check(lv):
    s = surfaces(lv.terrain)
    sx, sy = lv.start
    start = [i for i, (x1, x2, y, _) in enumerate(s) if abs(y - sy) < 1 and x1 <= sx <= x2]
    seen, todo = set(start), list(start)
    while todo:
        i = todo.pop()
        for j in range(len(s)):
            if j not in seen and reach(s[i], s[j]):
                seen.add(j)
                todo.append(j)
    dx, dy = lv.door
    door_ok = any(abs(s[i][2] - dy) < 1 and s[i][0] <= dx <= s[i][1] for i in seen)
    lost = [s[j] for j in range(len(s)) if j not in seen]
    return door_ok, lost


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    bad_door = bad_any = 0
    worst = {}
    for seed in range(n):
        lv = level.generate(seed)
        ok, lost = check(lv)
        bad_door += not ok
        if lost:
            bad_any += 1
            for x1, x2, y, _ in lost:
                key = (int(x1 // level.CHUNK_W), int(y // level.CHUNK_H))
                name = lv.cells.get(key, '?')
                worst[name] = worst.get(name, 0) + 1
    print(f'{n}개 방: 출구에 못 가는 방 {bad_door}, 못 가는 면이 있는 방 {bad_any}')
    for k, v in sorted(worst.items(), key=lambda kv: -kv[1]):
        print(f'  {k}: 못 가는 면 {v}')
