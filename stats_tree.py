# 능력치 트리 (2026-12-03, docs/능력치_트리_기획.md v3): 공격·민첩·신속·마법·방어
#   꿈 조각으로 포인트를 사서 트리에 찍는다. 한 점마다 기본 능력치, 5·10·20·30점에 특수 능력.
#   수치는 모두 여기서 조정. pico2d 를 import 하지 않는다.

TREE_MAX = 30           # 트리 하나 최대
TOTAL_MAX = 60          # 전체 최대
RESET_COST = 30         # 초기화 비용 (찍은 포인트는 모두 돌려받는다)
CRIT_BASE_DMG = 1.5     # 치명타 기본 대미지 배율


def point_price(n):
    """n 번째로 사는 포인트 가격 (1 부터)"""
    return min(100, 10 + 2 * (n - 1))


# per: 한 점마다 더해지는 능력치. 키 뒤에 _mul 이 붙으면 (1 + 값 × 점수) 를 곱하고, 아니면 값 × 점수 를 더한다.
#   hp_per5: 5 점마다 하트 1 (정수)
# tiers: 점수 -> (특수 능력 id, 이름, 설명)
TREES = [
    {'id': 'atk', 'name': '공격', 'color': (240, 130, 120),
     'per_desc': '공격력 +1',
     'per': {'atk': 1},
     'tiers': {5: ('atk_5', '마무리 일격', '3타 마무리 대미지 +30%'),
               10: ('atk_10', '벼랑 끝', '체력이 35% 이하일 때 대미지 +15%'),
               20: ('atk_20', '충격파', '3타 때 앞으로 쭉 나가는 충격파 (공격력 × 1)'),
               30: ('atk_30', '사냥 본능', '적을 쓰러뜨리면 3초 동안 대미지 +25%')}},
    {'id': 'agi', 'name': '민첩', 'color': (250, 210, 110),
     'per_desc': '치명타 확률 +1%, 치명타 대미지 +3%',
     'per': {'crit_chance': 0.01, 'crit_dmg': 0.03},
     'tiers': {5: ('agi_5', '날랜 손', '공격 속도 +10%'),
               10: ('agi_10', '급소', '치명타가 나면 그 적이 0.5초 기절'),
               20: ('agi_20', '연타', '공격 속도 +15% (모두 +25%)'),
               30: ('agi_30', '필살', '3타 마무리는 항상 치명타')}},
    {'id': 'spd', 'name': '신속', 'color': (140, 220, 200),
     'per_desc': '이동 속도 +1.5%, 대시 재사용 -1.5%',
     'per': {'speed_mul': 0.015, 'dash_cd_mul': -0.015},
     'tiers': {5: ('spd_5', '스치는 바람', '대시로 지나간 적에게 대미지 (공격력 × 0.8)'),
               10: ('spd_10', '구름 딛기', '공중 점프 1번'),
               20: ('spd_20', '먼 대시', '대시 거리 +30%'),
               30: ('spd_30', '연속 대시', '대시를 2번 연달아 (충전 2칸)')}},
    {'id': 'mag', 'name': '마법', 'color': (180, 150, 250),
     'per_desc': '스킬 재사용 -1.5%, 스킬 대미지 +2%',
     'per': {'skill_cd_mul': -0.015, 'skill_dmg_mul': 0.02},
     'tiers': {5: ('mag_5', '꿈빛 화살', '스킬 꿈빛 화살 해금'),
               10: ('mag_10', '자장가', '스킬 자장가 해금'),
               20: ('mag_20', '별똥별', '스킬 별똥별 해금'),
               30: ('mag_30', '세 번째 칸', '스킬 칸 하나 더 (D 키)')}},
    {'id': 'def', 'name': '방어', 'color': (130, 180, 250),
     'per_desc': '5점마다 최대 체력 +1, 맞은 뒤 무적 +0.02초',
     'per': {'hp_per5': 1, 'invuln_add': 0.02},
     'tiers': {5: ('def_5', '꿈 방울', '스킬 꿈 방울 해금'),
               10: ('def_10', '첫 방어', '방마다 첫 피격 무시'),
               20: ('def_20', '버티기', '층마다 한 번 쓰러질 때 체력 1로 버팀'),
               30: ('def_30', '밀쳐내기', '맞으면 주변 적을 밀쳐내고 0.5초 기절')}},
]
TREE_IDS = [t['id'] for t in TREES]
BY_ID = {t['id']: t for t in TREES}

# 스킬을 여는 특수 능력
SKILL_UNLOCK = {'lance': 'mag_5', 'lullaby': 'mag_10', 'starfall': 'mag_20', 'bubble': 'def_5'}

# 특수 능력 효과 수치
FINISHER_BONUS = 1.3      # atk_5
LOW_HP_RATIO = 0.35       # atk_10
LOW_HP_BONUS = 1.15
SHOCKWAVE_SPEED = 900     # atk_20: 3타 때 앞으로 쭉 나가는 충격파 (px/s)
SHOCKWAVE_TIME = 0.7      #   날아가는 시간 (약 630px)
SHOCKWAVE_DMG = 1.0
FRENZY_TIME = 3.0         # atk_30
FRENZY_BONUS = 1.25
ATTACK_SPEED = {'agi_5': 0.10, 'agi_20': 0.15}
CRIT_STUN = 0.5           # agi_10
DASH_HIT_DMG = 0.8        # spd_5
DASH_DIST_BONUS = 0.30    # spd_20
DASH_CHARGES = 2          # spd_30
PUSH_RANGE = 220          # def_30
PUSH_STUN = 0.5
PUSH_DIST = 120


# 특수 능력이 주는 능력치 (progress.stat 이 합친다)
TIER_STATS = {
    'atk_5': {'finisher_mul': FINISHER_BONUS},
    'agi_5': {'attack_speed': ATTACK_SPEED['agi_5']},
    'agi_20': {'attack_speed': ATTACK_SPEED['agi_20']},
    'spd_10': {'air_jumps': 1},
    'spd_20': {'dash_dist_mul': 1 + DASH_DIST_BONUS},
}


def tree_stats(points):
    """찍은 점수 -> 능력치 기여 (progress.stat 이 합친다). _mul 은 배율 그대로 돌려준다"""
    out = {}
    for t in TREES:
        n = points.get(t['id'], 0)
        if not n:
            continue
        for key, v in t['per'].items():
            if key == 'hp_per5':
                out['hp'] = out.get('hp', 0) + (n // 5) * v
            elif key.endswith('_mul'):
                out[key] = out.get(key, 1.0) * max(0.3, 1.0 + v * n)
            else:
                out[key] = out.get(key, 0) + v * n
    for tid in unlocked(points):
        for key, v in TIER_STATS.get(tid, {}).items():
            out[key] = out.get(key, 1.0) * v if key.endswith('_mul') else out.get(key, 0) + v
    return out


def unlocked(points):
    """열린 특수 능력 id 집합"""
    return {tid for t in TREES for need, (tid, _, _) in t['tiers'].items() if points.get(t['id'], 0) >= need}
