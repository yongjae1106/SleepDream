# 가로 스크롤 카메라
# world 레이어(배경/오브젝트/효과)는 offset 만큼 밀려서 그려지고, UI 레이어는 offset 0
from contextlib import contextmanager

import config

x = 0.0             # 카메라 왼쪽 끝의 월드 좌표
world_w = config.SCREEN_W
offset = 0.0        # 지금 그리는 중인 레이어에 적용되는 오프셋 (ui 헬퍼가 사용)

FOLLOW_SPEED = 8.0  # 클수록 빨리 따라감
LOOK_AHEAD = 120    # 바라보는 방향으로 조금 더 보여줌


def reset(width=config.SCREEN_W):
    global x, world_w, offset
    world_w = width
    x = offset = 0.0


def _target(px, face_dir):
    t = px - config.SCREEN_W / 2 + face_dir * LOOK_AHEAD
    return max(0.0, min(world_w - config.SCREEN_W, t))


def snap(px, face_dir=1):
    global x
    x = _target(px, face_dir)


def follow(px, face_dir, dt):
    global x
    x += (_target(px, face_dir) - x) * min(1.0, FOLLOW_SPEED * dt)


def visible(left, right, margin=100):
    return right >= x - margin and left <= x + config.SCREEN_W + margin


@contextmanager
def screen_space():
    """화면 고정 좌표로 그릴 때 (하늘, 필터 등)"""
    global offset
    saved, offset = offset, 0.0
    try:
        yield
    finally:
        offset = saved
