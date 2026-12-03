# 장신구: 꿈 한 판에서만 쓰는 아이템 (2026-12-03). 방을 깨면 나오는 보상 상자에서 무작위 1개.
# 주우면 바로 효과가 붙고, 같은 것을 또 주우면 효과가 쌓인다. 깨어나거나 쓰러지면 모두 사라진다.
# stats 는 progress.stat 이 장비 능력치와 합친다 (더하는 값은 합, *_mul 은 곱). pico2d 를 import 하지 않는다.
#
# 장신구만의 능력치 키 (dream_mode·player 가 씀):
#   heal_on_clear     방을 깰 때 체력 회복
#   kill_heal_chance  적을 쓰러뜨리면 이 확률로 체력 1 회복
#   thorns            맞으면 주변 적에게 공격력 x2 대미지 (쌓이면 그만큼 곱)
#   air_jumps         공중에서 더 뛸 수 있는 횟수
#   revive            쓰러지면 체력 2 로 다시 일어나는 횟수 (쓰면 줄어든다)

TRINKETS = {
    'candy_necklace': {'name': '별사탕 목걸이', 'rarity': 'common', 'desc': '공격력 +3', 'stats': {'atk': 3}},
    'cotton_brooch': {'name': '솜뭉치 브로치', 'rarity': 'common', 'desc': '최대 체력 +1', 'stats': {'hp': 1}},
    'feather_anklet': {'name': '깃털 발찌', 'rarity': 'common', 'desc': '이동 속도 +12%', 'stats': {'speed_mul': 1.12}},
    'wind_clock': {'name': '태엽 시계', 'rarity': 'common', 'desc': '대시 재사용 -25%', 'stats': {'dash_cd_mul': 0.75}},
    'dream_candy': {'name': '꿈 사탕', 'rarity': 'common', 'desc': '스킬 재사용 -20%', 'stats': {'skill_cd_mul': 0.8}},
    'sleep_mask': {'name': '수면 안대', 'rarity': 'common', 'desc': '맞은 뒤 무적 +0.4초', 'stats': {'invuln_add': 0.4}},
    'shard_pouch': {'name': '별 조각 주머니', 'rarity': 'common', 'desc': '꿈 조각 +30%', 'stats': {'shard_mul': 1.3}},
    'warm_milk': {'name': '따뜻한 우유', 'rarity': 'common', 'desc': '방을 깰 때마다 체력 1 회복', 'stats': {'heal_on_clear': 1}},
    'moon_ring': {'name': '달빛 반지', 'rarity': 'rare', 'desc': '3타 마무리 대미지 +40%', 'stats': {'finisher_mul': 1.4}},
    'firefly_jar': {'name': '반딧불 병', 'rarity': 'rare', 'desc': '적을 쓰러뜨리면 10% 확률로 체력 1 회복', 'stats': {'kill_heal_chance': 0.1}},
    'thorn_doll': {'name': '가시 인형', 'rarity': 'rare', 'desc': '맞으면 주변 적에게 공격력 x2 대미지', 'stats': {'thorns': 1}},
    'nightmare_charm': {'name': '악몽 부적', 'rarity': 'rare', 'desc': '공격력 +6, 악몽 게이지 +30% 빨리', 'stats': {'atk': 6, 'nightmare_mul': 1.3}},
    'cloud_shoes': {'name': '구름 신발', 'rarity': 'epic', 'desc': '공중에서 한 번 더 점프', 'stats': {'air_jumps': 1}},
    'sheep_fluff': {'name': '양털 베개솜', 'rarity': 'epic', 'desc': '쓰러지면 한 번, 체력 2 로 다시 일어난다', 'stats': {'revive': 1}},
}

RARITY_WEIGHT = {'common': 64, 'rare': 28, 'epic': 8}
THORNS_RANGE = 230           # 가시 인형: 주인공 중심 가로 거리
THORNS_DMG = 2.0             # 공격력 배율
REVIVE_HP = 2


def icon(trinket_id):
    return 'ui/icons/trinket_' + trinket_id


def roll(rng):
    """rng: random 모듈 또는 random.Random. 희귀도 가중치로 하나"""
    pool = [(k, RARITY_WEIGHT[v['rarity']]) for k, v in TRINKETS.items()]
    r = rng.uniform(0, sum(w for _, w in pool))
    for k, w in pool:
        r -= w
        if r <= 0:
            return k
    return pool[-1][0]
