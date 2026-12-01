# 4 레이어 게임 월드 + 충돌 그룹 (LEC14 방식)
import camera

BACKGROUND, OBJECT, EFFECT, UI = range(4)

world = [[] for _ in range(4)]   # 0: 배경, 1: 오브젝트, 2: 효과, 3: UI
collision_pairs = {}             # 'a:b' -> [a 리스트, b 리스트]


def add_object(o, depth=OBJECT):
    world[depth].append(o)


def add_objects(ol, depth=OBJECT):
    world[depth] += ol


def remove_object(o):
    for layer in world:
        if o in layer:
            layer.remove(o)
            remove_collision_object(o)
            return


def update():
    for layer in world:
        for o in layer[:]:
            o.update()


def render():
    for depth, layer in enumerate(world):
        if depth == UI:
            camera.offset = camera.offset_y = 0.0
        else:
            camera.offset = camera.x + camera.shake_x
            camera.offset_y = camera.y + camera.shake_y
        for o in layer:
            o.draw()
    camera.offset = camera.offset_y = 0.0


def clear():
    for layer in world:
        layer.clear()
    collision_pairs.clear()


# ---------- 충돌 ----------
def collide(a, b):
    ba, bb = a.get_bb(), b.get_bb()
    if ba is None or bb is None:
        return False
    la, bta, ra, ta = ba
    lb, btb, rb, tb = bb
    return not (la > rb or ra < lb or ta < btb or bta > tb)


def add_collision_pair(group, a, b):
    if group not in collision_pairs:
        collision_pairs[group] = [[], []]
    if a is not None:
        collision_pairs[group][0].append(a)
    if b is not None:
        collision_pairs[group][1].append(b)


def remove_collision_object(o):
    for pairs in collision_pairs.values():
        if o in pairs[0]:
            pairs[0].remove(o)
        if o in pairs[1]:
            pairs[1].remove(o)


def handle_collisions():
    for group, (la, lb) in list(collision_pairs.items()):
        for a in la[:]:
            for b in lb[:]:
                if collide(a, b):
                    a.handle_collision(group, b)
                    b.handle_collision(group, a)
