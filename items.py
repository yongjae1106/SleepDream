# 장비·스킬 데이터 (게임과 tools/build_outfits.py 가 함께 쓴다 — pico2d 를 import 하지 않는다)
#
# 장비: 꿈에서 드롭 -> 깨어나면(또는 보스 처치) 가져옴, 죽으면 그 판에 주운 장비는 잃는다 -> 현실 상점 [장비] 탭에서 장착
#   슬롯마다 기본 1 + 드롭 3. 장착하면 주인공의 그 부위 색이 바뀐다 (tint, tools/build_outfits.py 가 레이어 시트로 미리 만든다)
# 스킬: 현실 상점 [스킬] 탭에서 꿈 조각으로 해금, 2칸(A·S 키)에 장착

SLOTS = ['hat', 'pj', 'pillow']
SLOT_NAMES = {'hat': '모자', 'pj': '잠옷', 'pillow': '베개'}
RARITY_NAMES = {'basic': '기본', 'common': '일반', 'rare': '희귀', 'epic': '전설'}
RARITY_COLORS = {'basic': (200, 195, 215), 'common': (170, 225, 170), 'rare': (140, 190, 255), 'epic': (255, 170, 110)}

# stats 키: atk(+), hp(+), speed_mul, dash_cd_mul, skill_cd_mul, shard_mul, invuln_add(초), finisher_mul, nightmare_mul
# tint: 이 부위 색을 바꾸는 방법 (HSV) — hue 로 색상을 바꾸고 sat_mul/sat_add 로 채도, val_mul 로 밝기. None 이면 원래 색
ITEMS = {
    # ---- 모자 (원래 노란색) ----
    'hat_nightcap': {'slot': 'hat', 'name': '수면 모자', 'rarity': 'basic', 'desc': '포근한 노란 수면 모자', 'stats': {}, 'tint': None},
    'hat_berry': {'slot': 'hat', 'name': '딸기 모자', 'rarity': 'common', 'desc': '꿈 조각 획득 +20%',
                  'stats': {'shard_mul': 1.2}, 'tint': {'hue': 350, 'sat_mul': 0.85, 'val_mul': 0.97}},
    'hat_mint': {'slot': 'hat', 'name': '박하 모자', 'rarity': 'common', 'desc': '대시 재사용 -30%',
                 'stats': {'dash_cd_mul': 0.7}, 'tint': {'hue': 150, 'sat_mul': 0.55, 'val_mul': 0.95}},
    'hat_moon': {'slot': 'hat', 'name': '달빛 모자', 'rarity': 'rare', 'desc': '스킬 재사용 -20%',
                 'stats': {'skill_cd_mul': 0.8}, 'tint': {'hue': 228, 'sat_mul': 0.95, 'val_mul': 0.55}},
    # ---- 잠옷 (원래 하늘색 줄무늬) ----
    'pj_stripe': {'slot': 'pj', 'name': '줄무늬 잠옷', 'rarity': 'basic', 'desc': '하늘색 줄무늬 잠옷', 'stats': {}, 'tint': None},
    'pj_wool': {'slot': 'pj', 'name': '양털 잠옷', 'rarity': 'common', 'desc': '최대 체력 +1',
                'stats': {'hp': 1}, 'tint': {'hue': 38, 'sat_mul': 0.4, 'val_mul': 1.04}},
    'pj_peach': {'slot': 'pj', 'name': '복숭아 잠옷', 'rarity': 'common', 'desc': '이동 속도 +10%',
                 'stats': {'speed_mul': 1.1}, 'tint': {'hue': 10, 'sat_mul': 0.85, 'val_mul': 1.0}},
    'pj_starry': {'slot': 'pj', 'name': '별밤 잠옷', 'rarity': 'rare', 'desc': '피격 후 무적 +0.5초',
                  'stats': {'invuln_add': 0.5}, 'tint': {'hue': 262, 'sat_mul': 1.1, 'val_mul': 0.62}},
    # ---- 베개 (원래 흰색, 모자 방울도 같은 색이라 함께 바뀐다) ----
    'pillow_feather': {'slot': 'pillow', 'name': '깃털 베개', 'rarity': 'basic', 'desc': '가볍고 푹신한 베개', 'stats': {}, 'tint': None},
    'pillow_buckwheat': {'slot': 'pillow', 'name': '메밀 베개', 'rarity': 'common', 'desc': '공격력 +3',
                         'stats': {'atk': 3}, 'tint': {'hue': 32, 'sat_add': 0.38, 'val_mul': 0.86}},
    'pillow_cloud': {'slot': 'pillow', 'name': '구름 베개', 'rarity': 'rare', 'desc': '3타 마무리 대미지 +50%',
                     'stats': {'finisher_mul': 1.5}, 'tint': {'hue': 205, 'sat_add': 0.3, 'val_mul': 1.0}},
    'pillow_nightmare': {'slot': 'pillow', 'name': '악몽 베개', 'rarity': 'epic', 'desc': '공격력 +7, 악몽 게이지 +30% 빨리',
                         'stats': {'atk': 7, 'nightmare_mul': 1.3}, 'tint': {'hue': 285, 'sat_add': 0.45, 'val_mul': 0.5}},
}
DEFAULT_EQUIP = {'hat': 'hat_nightcap', 'pj': 'pj_stripe', 'pillow': 'pillow_feather'}

# 드롭: 적 처치 시 확률 (악몽 단계별), 보스는 확정 1개 (희귀 이상 우선)
DROP_CHANCE = [0.03, 0.05, 0.08, 0.0]          # 단꿈, 뒤척임, 악몽, 가위눌림(보스만)
RARITY_WEIGHT = {'common': 70, 'rare': 25, 'epic': 5}
DUPLICATE_SHARDS = {'common': 10, 'rare': 25, 'epic': 50}   # 이미 가진 장비를 주우면 꿈 조각으로

# 스킬: 해금 비용(꿈 조각), 재사용 대기(초). 2칸 장착, A·S 키
SKILLS = {
    'lance': {'name': '꿈빛 화살', 'cost': 30, 'cd': 1.8, 'desc': '앞으로 빛의 화살을 쏜다 (공격력 x1.2, 첫 적에 명중)'},
    'lullaby': {'name': '자장가', 'cost': 40, 'cd': 9.0, 'desc': '주변 적을 2.5초 동안 재운다 (보스는 0.8초)'},
    'bubble': {'name': '꿈 방울', 'cost': 45, 'cd': 12.0, 'desc': '6초 동안 다음 공격 한 번을 막는다'},
    'starfall': {'name': '별똥별', 'cost': 60, 'cd': 10.0, 'desc': '앞쪽에 별이 두 번 쏟아진다 (공격력 x1 씩)'},
}
SKILL_ORDER = ['lance', 'lullaby', 'bubble', 'starfall']
SKILL_SLOTS = 2


def icon(item_or_skill_id):
    return ('ui/icons/skill_' + item_or_skill_id) if item_or_skill_id in SKILLS else ('ui/icons/' + item_or_skill_id)
