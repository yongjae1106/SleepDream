# 장비·스킬 데이터 (게임과 tools/outfit_parts.py 가 함께 쓴다 — pico2d 를 import 하지 않는다)
#
# 장비: 꿈에서 드롭 -> 깨어나면(또는 보스 처치) 가져옴, 죽으면 그 판에 주운 장비는 잃는다 -> 현실 상점 [장비] 탭에서 장착
#   잠옷 세트(모자+잠옷) 칸과 베개 칸, 어느 조합이든 된다. 장착하면 주인공 외형이 바뀐다
#   (조합마다 통째로 그린 시트 resource/player/sets/<세트>_<베개>.png, tools/export_combo_sheets.py)
# 스킬: 현실 상점 [스킬] 탭에서 꿈 조각으로 해금, 2칸(A·S 키)에 장착

SLOTS = ['set', 'pillow']
SLOT_NAMES = {'set': '세트', 'pillow': '베개'}
RARITY_NAMES = {'basic': '기본', 'common': '일반', 'rare': '희귀', 'epic': '전설'}
RARITY_COLORS = {'basic': (200, 195, 215), 'common': (170, 225, 170), 'rare': (140, 190, 255), 'epic': (255, 170, 110)}

# stats 키: atk(+), hp(+), speed_mul, dash_cd_mul, skill_cd_mul, shard_mul, invuln_add(초), finisher_mul, nightmare_mul
ITEMS = {
    # ---- 잠옷 세트 (모자 + 잠옷 한 벌, 능력치는 예전 모자·잠옷을 합친 것) ----
    'set_basic': {'slot': 'set', 'name': '줄무늬 세트', 'rarity': 'basic', 'desc': '노란 모자 + 줄무늬 잠옷',
                  'stats': {}, 'icon': 'hat_nightcap'},
    'set_mint': {'slot': 'set', 'name': '박하 세트', 'rarity': 'common', 'desc': '대시 재사용 -30%',
                 'stats': {'dash_cd_mul': 0.7}, 'icon': 'hat_mint'},
    'set_wool': {'slot': 'set', 'name': '양털 세트', 'rarity': 'common', 'desc': '체력 +1, 피격 무적 +0.2초',
                 'stats': {'hp': 1, 'invuln_add': 0.2}, 'icon': 'pj_wool'},
    'set_fruit': {'slot': 'set', 'name': '과일 세트', 'rarity': 'common', 'desc': '조각 +20%, 이동 속도 +10%',
                  'stats': {'shard_mul': 1.2, 'speed_mul': 1.1}, 'icon': 'hat_berry'},
    'set_night': {'slot': 'set', 'name': '밤하늘 세트', 'rarity': 'rare', 'desc': '스킬 -20%, 피격 무적 +0.5초',
                  'stats': {'skill_cd_mul': 0.8, 'invuln_add': 0.5}, 'icon': 'hat_moon'},
    # ---- 베개 (원래 흰색) ----
    'pillow_feather': {'slot': 'pillow', 'name': '깃털 베개', 'rarity': 'basic', 'desc': '가볍고 푹신한 베개', 'stats': {}},
    'pillow_buckwheat': {'slot': 'pillow', 'name': '메밀 베개', 'rarity': 'common', 'desc': '공격력 +3',
                         'stats': {'atk': 3}},
    'pillow_cloud': {'slot': 'pillow', 'name': '구름 베개', 'rarity': 'rare', 'desc': '3타 마무리 대미지 +50%',
                     'stats': {'finisher_mul': 1.5}},
    'pillow_monster': {'slot': 'pillow', 'name': '괴물 베개', 'rarity': 'rare', 'desc': '공격력 +5',
                       'stats': {'atk': 5}},
    'pillow_nightmare': {'slot': 'pillow', 'name': '악몽 베개', 'rarity': 'epic', 'desc': '공격력 +7, 악몽 게이지 +30% 빨리',
                         'stats': {'atk': 7, 'nightmare_mul': 1.3}},
}
DEFAULT_EQUIP = {'set': 'set_basic', 'pillow': 'pillow_feather'}

# 드롭: 적 처치 시 확률 (악몽 단계별), 보스는 확정 1개 (희귀 이상 우선)
DROP_CHANCE = [0.03, 0.05, 0.08, 0.0]          # 단꿈, 뒤척임, 악몽, 가위눌림(보스만)
RARITY_WEIGHT = {'common': 70, 'rare': 25, 'epic': 5}
DUPLICATE_SHARDS = {'common': 10, 'rare': 25, 'epic': 50}   # 이미 가진 장비를 주우면 꿈 조각으로

# 스킬: 해금 비용(꿈 조각), 재사용 대기(초). 2칸 장착, A·S 키
SKILLS = {
    'lance': {'name': '꿈빛 화살', 'cost': 30, 'cd': 1.8, 'desc': '앞으로 빛의 화살을 쏜다 (공격력 x1.2, 첫 적에 명중)'},
    'lullaby': {'name': '자장가', 'cost': 40, 'cd': 9.0, 'desc': '주변 적을 2.5초 동안 재운다 (보스는 0.8초)'},
    'bubble': {'name': '꿈 방울', 'cost': 45, 'cd': 12.0, 'desc': '6초 동안 다음 공격 한 번을 막는다'},
    'starfall': {'name': '별똥별', 'cost': 60, 'cd': 50.0, 'desc': '큰 별이 쏟아져 화면 안 적을 세 번 (공격력 x1.5 씩)'},
}
SKILL_ORDER = ['lance', 'lullaby', 'bubble', 'starfall']
SKILL_SLOTS = 2


def icon(item_or_skill_id):
    if item_or_skill_id in SKILLS:
        return 'ui/icons/skill_' + item_or_skill_id
    # 세트 아이콘은 아직 따로 없다: 그 세트 모자(양털은 잠옷) 아이콘을 쓴다
    return 'ui/icons/' + ITEMS[item_or_skill_id].get('icon', item_or_skill_id)
