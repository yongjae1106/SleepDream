# 스크롤 카메라 (가로 + 세로, 2026-12-01 맵 개편) + 화면 흔들림
# world 레이어(배경/오브젝트/효과)는 offset(+흔들림) 만큼 밀려서 그려지고, UI 레이어는 offset 0
import random
from contextlib import contextmanager

import config

x = 0.0             # 카메라 왼쪽 끝의 월드 좌표
y = 0.0             # 카메라 아래 끝의 월드 좌표
world_w = config.SCREEN_W
world_h = config.SCREEN_H
offset = 0.0        # 지금 그리는 중인 레이어에 적용되는 가로 오프셋 (ui 헬퍼가 사용)
offset_y = 0.0      # 세로 오프셋 (흔들림 전용)

shake_x = shake_y = 0.0
_shake_amp = 0.0
_shake_time = 0.0
_shake_total = 0.0

FOLLOW_SPEED = 8.0  # 클수록 빨리 따라감
LOOK_AHEAD = 120    # 바라보는 방향으로 조금 더 보여줌
FOLLOW_SPEED_Y = 5.0
FEET_ON_SCREEN = 210   # 주인공 발이 화면 아래에서 이만큼 위에 오게 (발 아래가 조금 더 보이게)
BELOW_FLOOR = 180      # 맨 아래 바닥 밑 땅도 이만큼 보이게 (카메라가 0 아래로 내려간다)


def reset(width=config.SCREEN_W, height=config.SCREEN_H):
    global x, y, world_w, world_h, offset, offset_y, shake_x, shake_y, _shake_time
    world_w, world_h = width, height
    x = y = offset = offset_y = shake_x = shake_y = 0.0
    _shake_time = 0.0


def shake(amp, duration):
    """화면 흔들림. 진행 중인 흔들림보다 약하면 무시 (강한 쪽이 이김)"""
    global _shake_amp, _shake_time, _shake_total
    remaining = _shake_amp * (_shake_time / _shake_total) if _shake_time > 0 else 0.0
    if amp >= remaining:
        _shake_amp, _shake_time, _shake_total = amp, duration, duration


def update_shake(dt):
    global _shake_time, shake_x, shake_y
    if _shake_time <= 0:
        shake_x = shake_y = 0.0
        return
    _shake_time = max(0.0, _shake_time - dt)
    a = _shake_amp * (_shake_time / _shake_total)          # 점점 잦아듦
    shake_x = round(random.uniform(-a, a))                   # 정수 픽셀로 (도트가 번지지 않게)
    shake_y = round(random.uniform(-a, a))


def _target(px, face_dir):
    t = px - config.SCREEN_W / 2 + face_dir * LOOK_AHEAD
    return max(0.0, min(world_w - config.SCREEN_W, t))


def _target_y(py):
    return max(-BELOW_FLOOR, min(world_h - config.SCREEN_H, py - FEET_ON_SCREEN))


def snap(px, face_dir=1, py=None):
    global x, y
    x = _target(px, face_dir)
    if py is not None:
        y = _target_y(py)


def follow(px, face_dir, dt, py=None):
    global x, y
    x += (_target(px, face_dir) - x) * min(1.0, FOLLOW_SPEED * dt)
    if py is not None:
        y += (_target_y(py) - y) * min(1.0, FOLLOW_SPEED_Y * dt)


def visible(left, right, margin=100, bottom=None, top=None):
    if bottom is not None and (top < y - margin or bottom > y + config.SCREEN_H + margin):
        return False
    return right >= x - margin and left <= x + config.SCREEN_W + margin


@contextmanager
def screen_space():
    """화면 고정 좌표로 그릴 때 (하늘, 필터 등)"""
    global offset, offset_y
    saved, offset, offset_y = (offset, offset_y), 0.0, 0.0
    try:
        yield
    finally:
        offset, offset_y = saved
