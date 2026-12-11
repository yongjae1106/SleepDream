# 꿈속 던전 — 밸런스/설정 값 (PRD v0.3 초기값)

import os

import sys

# exe(PyInstaller 한 파일)로 실행하면 그림·소리는 압축이 풀린 임시 폴더(sys._MEIPASS)에 있다
_BASE = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
RESOURCE_DIR = os.path.join(_BASE, 'resource')

# ---------- 화면 ----------
SCREEN_W, SCREEN_H = 1280, 720
WINDOW_TITLE = 'SleepDream - 꿈속 던전 (prototype)'
FONT_DIR = os.path.join(RESOURCE_DIR, 'fonts')   # 도트 글씨체: 갈무리 (SIL OFL, resource/fonts/Galmuri-OFL.txt)
# 요청한 글씨 크기 -> (글꼴, 실제 크기). 모두 도트 1칸 = 2px 이 되는 크기만 써서 주인공 도트와 같은 굵기로 또렷하게.
PIXEL_FONTS = [(16, 'Galmuri7.ttf', 16), (20, 'Galmuri9.ttf', 20), (26, 'Galmuri11.ttf', 24),
               (40, 'Galmuri14.ttf', 30), (999, 'Galmuri11.ttf', 48)]
MAX_FRAME_TIME = 0.05                      # 창 드래그 등으로 프레임이 튈 때 상한

# ---------- 단위 변환 (LEC16 방식) ----------
PIXEL_PER_METER = 60.0                     # 60 px = 1 m (주인공 키 약 1.5 m)


def kmph_to_pps(kmph):
    return kmph * 1000.0 / 3600.0 * PIXEL_PER_METER


# ---------- 플레이어 ----------
# 주인공 스프라이트 약 90x124 px (도트 2px, 격자 그대로 복원한 크기). 수치는 이전(88px)의 약 1.4배
PLAYER_W, PLAYER_H = 56, 118
RUN_SPEED_PPS = kmph_to_pps(24.0)          # 약 400 px/s

# 점프 / 중력 (최고 높이 = JUMP_SPEED² / (2·GRAVITY) ≈ 235 px)
GRAVITY = 2600
JUMP_SPEED = 1105
JUMP_CUT = 0.45                            # 점프 키를 일찍 떼면 상승 속도에 곱함 (낮은 점프)
MAX_FALL_SPEED = 1300
COYOTE_TIME = 0.1                          # 발판에서 떨어진 직후에도 점프 허용
JUMP_BUFFER = 0.12                         # 착지 직전에 누른 점프도 인정
DROP_THROUGH_TIME = 0.25
STAIR_SPEED = 220                          # 계단을 걷는 가로 속도 (px/s, 현실 집). 한 칸 26px -> 초당 약 8.5칸
STEP_LIFT = 10                             # 새 디딤판에 들어설 때 이 가로 거리 동안 한 칸 높이를 올라선다
STAIR_REACH = 40                           # 계단 끝에서 이만큼 안이면 ↑(아래 끝)·↓(위 끝)로 올라탄다                   # ↓+점프로 발판 아래로 내려가는 동안 발판 무시

ATTACK_DURATION = 0.3
ATTACK_ACTIVE = (0.10, 0.22)               # 히트박스가 켜지는 구간 (중간 프레임)
# 판정이 끝난 뒤(ATTACK_ACTIVE[1]~)는 후딜: 이동/점프/대시/재공격 입력으로 바로 캔슬된다
ATTACK_RANGE = 120
SLASH_FX_DELAY = 0.06                      # 공격 시작 후 베기 이펙트(pixelfx) 생성 시점
SLASH_FX_OFFSET = 30                       # 이펙트를 바라보는 방향으로 밀어내는 거리 (베개 앞)
SLASH_FX_SCALE = 2                         # pixelfx 시트(1px 도트)를 게임 도트(2px)에 맞춰 2배로

# 3단 콤보: 공격이 끝난 뒤 COMBO_WINDOW 초 안에 다시 공격하면 다음 단계, 아니면 1타로 돌아간다
# fx: pixelfx 시트 (resource/effects, 만든 방법은 pillow_swing.recipe.json — 공격 동작의 베개 궤적·타이밍에 맞춤)
COMBO_WINDOW = 0.45
COMBO = [
    {'fx': 'effects/pillow_swing_1', 'dmg': 1.0, 'knock': 0},     # 1타: 베개 수평 휘두르기 (pixelfx melee/pillow-swing hit 1)
    {'fx': 'effects/pillow_swing_2', 'dmg': 1.0, 'knock': 0},     # 2타: + 깃털·별
    {'fx': 'effects/pillow_swing_3', 'dmg': 1.5, 'knock': 40},    # 3타 마무리: 더 크게 + 솜 '퐁' — 더 세고 멀리 밀어냄
]
# 베개마다 다른 콤보 (COMBO 각 단계에 덮어쓰는 값). 없는 키는 기본값:
#   fx_delay(SLASH_FX_DELAY), active(ATTACK_ACTIVE), anim(공격 동작 재생 시간), duration(ATTACK_DURATION),
#   reach(ATTACK_RANGE, 몸 앞 14px 부터), behind(몸 뒤로도 닿는 거리), lock(후딜을 이동·공격으로 끊을 수 없음, 대시로는 끊김),
#   fixed(이펙트가 캐릭터를 따라가지 않고 나온 자리에 남음), top(타격 범위 위쪽 끝: 발에서 이만큼, 기본 PLAYER_H)
# 악몽 베개: 1·2타 악몽 색 휘두르기, 3타 누르미처럼 위에서 떨어져 짓누르기 (늦게 떨어지고, 넓고, 세고, 후딜 있음)
PILLOW_COMBO = {
    'pillow_nightmare': [
        {'fx': 'effects/nightmare/swing_1'},
        {'fx': 'effects/nightmare/swing_2'},
        {'fx': 'effects/nightmare/press_3', 'dmg': 4.0, 'knock': 90, 'fx_delay': 0.16, 'active': (0.24, 0.34),
         'anim': 0.36, 'duration': 0.72, 'reach': 210, 'behind': 30, 'lock': True, 'fixed': True, 'top': 250},
    ],
}
# 장착하면 몸 주변에 따로 그리는 이펙트 (스프라이트와 별개, 발 기준 루프): (캐릭터 뒤 시트, 앞 시트)
PILLOW_AURA = {
    'pillow_nightmare': ('effects/outfit/nightmare_aura_back', 'effects/outfit/nightmare_aura_front'),
}
HITSTOP_FINISHER = 0.11                    # 3타 명중 시 히트스톱
SHAKE_FINISHER = (8, 0.25)

# 타격감: 히트스톱(게임 전체 정지) + 화면 흔들림 (진폭 px, 시간 s)
HITSTOP_HIT = 0.05
HITSTOP_KILL = 0.09                        # (pixelfx 권장 0.14 는 공격이 길게 느껴져서 줄임)
SHAKE_HIT = (4, 0.18)
SHAKE_KILL = (6, 0.22)
SHAKE_PLAYER_HURT = (6, 0.25)
SHAKE_BOSS_SLAM = (10, 0.35)

DASH_DURATION = 0.25
DASH_SPEED_MULT = 3.0
DASH_COOLDOWN = 1.0

WAKE_HOLD_TIME = 2.0
HIT_STUN = 0.3
HIT_INVINCIBLE = 1.0
KNOCKBACK_PPS = 550
DEAD_DELAY = 1.5                           # 쓰러진 뒤 결과 화면까지

BASE_HP = 3
BASE_ATK = 10

# 영구 성장은 능력치 트리 (stats_tree.py)

# ---------- 악몽 게이지 ----------
NIGHTMARE_PER_SEC = 0.2                    # 층마다 0 부터, 100 이면 누르미가 강제로 (층 끝 보스 방보다 먼저)
NIGHTMARE_PER_KILL = 1.0
# (이름, 시작값, 조각 배율)
STAGES = [
    ('단꿈', 0, 1.0),
    ('뒤척임', 34, 1.5),
    ('악몽', 67, 2.0),
    ('가위눌림', 100, 3.0),
]
STAGE_SPEED_MULT = 1.2                     # 뒤척임 이상: 적 속도 +20%
SHADOW_STAGE = 1                           # 이 단계(뒤척임)부터 그림자(유령)가 나온다. 그 단계가 되는 순간 지금 방에도 바로 생긴다
# 단계가 될 때마다(그 방에 있든 새 방에 들어가든) 지도 자리 말고 무작위 자리에 더 나오는 그림자 수: {단계: 수}
SHADOW_EXTRA = {1: 3, 2: 4}
SHADOW_SAFE_DIST = 320                     # 주인공에게서 이만큼 떨어진 곳에만 새 그림자

# ---------- 방 ----------
# 층(스테이지): 방 수·배치는 objects/floor.py 에서 무작위. 층이 오를수록 적 체력 배율 +FLOOR_HP_STEP
FLOOR_HP_STEP = 0.35
FLOOR_BOSS_EXTRA = 1.0             # 보스는 여기에 더 곱한다
ROOM_ENEMY_COUNT = (6, 9)           # 방 폭은 objects/room.py 의 ROOMS[width]
ONLY_ROOM = None                    # 시험용: 이 번호의 방(ROOMS, 0 = 구름 정원)으로만 들어간다. None 이면 무작위
START_FLOOR = 1                     # 시험용: 꿈을 이 층부터 시작 (원래 1)
LDTK_TEST = None                    # 시험용: LDtk 맵 이름 (예: 'Test'). 정하면 꿈의 모든 방이 그 LDtk 맵 (resource/ldtk/SleepDream.ldtk)
MAP_TEST = None                     # 시험용: 맵 제작 툴 맵 이름 (resource/maps/<이름>.json). 정하면 꿈의 모든 방이 그 맵
DEATH_KEEP_RATIO = 0.5

# ---------- 적: 졸린 양 ----------
SHEEP = {
    'hp': 30, 'shards': 2, 'w': 84, 'h': 72,          # 스프라이트 약 93x80 (140px 칸)
    'wander_speed': 85, 'charge_speed': 560,
    'detect': 360, 'windup': 0.45, 'charge_time': 0.9, 'tired': 2.0,
}

# ---------- 적: 그림자 ----------
SHADOW = {
    'hp': 40, 'shards': 4, 'w': 70, 'h': 100,         # 스프라이트 약 100x104 (170px 칸)
    'chase_speed': 180, 'detect': 400,
    'hide_min': 0.8, 'chase_time': 5.0, 'vanish_time': 1.2,
}

# ---------- 적: 별 해파리 (2층부터, objects/jelly.py) ----------
JELLY = {
    'hp': 36, 'shards': 4, 'w': 70, 'h': 86,          # 스프라이트 약 88x104 (128px 칸)
    'speed': 90, 'hover': 190, 'keep_x': 220,         # 주인공 머리 위 한쪽 (옆 keep_x, 위 hover) 으로 다가감
    'detect': 750, 'shoot_cd': 2.8, 'windup': 0.45, 'recover': 0.4,
    'ring': 8, 'spread': 0.28, 'extra_per_floor': 2,  # 원형 탄 수 (층마다 +2), 세 갈래 사이 각
    'bullet_speed': 200, 'bullet_life': 4.0, 'bullet_r': 2,   # 탄 판정: 주인공 몸 상자 + 이만큼 (구슬 지름 약 18px)
}
JELLY_FROM_FLOOR = 2                # 이 층부터 나온다
JELLY_SHARE = 0.35                  # 양 자리 중 이만큼이 별 해파리로

# ---------- 보스: 누르미 ----------
NURUMI = {
    'hp': 400, 'reward': 30, 'w': 250, 'h': 165,     # 스프라이트 약 275x180 (420x300 칸)
    'hover': 330, 'move_speed': 300, 'follow_time': 1.6,      # hover: 가장 높은 발판(약 300)보다 위
    'warn': 0.8, 'fall_speed': 1700, 'ground_time': 1.3, 'rise_speed': 400,
    'rage_ratio': 0.5, 'rage_mult': 1.5, 'spawn_delay': 2.0,
    # 쓸기: 부들부들 예고 -> U자로 내려와 바닥을 쓱 긁고 반대편으로 올라감
    'sweep_chance': 0.35, 'sweep_chance_rage': 0.55, 'sweep_warn': 0.9, 'sweep_time': 1.25,
    'sweep_dist': 950, 'sweep_low': 150,         # 쓸고 지나가는 가로 거리, 바닥에서 이만큼 아래면 닿으면 다친다
}

# ---------- 스킬 (이름·해금 비용·재사용 대기는 items.SKILLS) ----------
LANCE_SPEED = 950           # 꿈빛 화살 px/s
LANCE_RANGE = 760
LANCE_DMG = 1.2             # 공격력 배율
LULLABY_RANGE = 320         # 자장가 가로 범위 (양쪽)
LULLABY_TIME = 2.5
LULLABY_BOSS = 0.8
BUBBLE_TIME = 6.0           # 꿈 방울 유지 시간
SHIELD_POP_INVINCIBLE = 0.6 # 방울이 막은 뒤 잠깐 무적
# 별똥별: 화면 곳곳에 큰 별이 시간차로 떨어지고, 그때 화면 안에 있는 적을 STARFALL_HIT_TIMES 마다 한 번씩 때린다
STARFALL_STARS = 12         # 떨어지는 큰 별 수 (화면 가로에 고르게 흩뿌림)
STARFALL_SPAN = 1.3         # 별이 나오기 시작하는 시간 폭 (초)
STARFALL_FALL = 0.36        # 별 하나가 떨어져 닿기까지 (effects/skills/big_star 시트와 같게)
STARFALL_HIT_TIMES = (0.6, 1.1, 1.6)
STARFALL_DMG = 1.5          # 한 번에 공격력 x1.5 -> 세 번 x4.5
STARFALL_SHAKE = (5, 0.18)

# ---------- 장비 드롭 (확률·희귀도는 items.py) ----------
ITEM_PICKUP_DELAY = 0.4     # 떨어진 직후 잠깐은 줍지 않는다
