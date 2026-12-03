# 실행 중에만 유지되는 진행 데이터 (저장 파일 없음)
import config
import items

shards = 999            # 테스트용 시작 조각 (원래 0)
levels = {'hp': 0, 'atk': 0}
last_result = None

# 장비: 가진 장비 id, 슬롯별 장착 id
owned = set(items.ITEMS)              # 테스트용: 장비 전부 보유 (원래 set(items.DEFAULT_EQUIP.values()))
equipped = dict(items.DEFAULT_EQUIP)   # 기본 장비 (테스트로 악몽 베개를 끼워 두던 것은 뺐다: 새 그림이 아직 없다)
# 스킬: 해금한 스킬 id, A·S 칸에 장착한 스킬 (None = 비어 있음)
skills_unlocked = set()
skill_slots = [None] * items.SKILL_SLOTS
# 장신구: 이번 꿈에서 주운 장신구 id (같은 것도 여러 번, 효과가 쌓인다). 꿈에 들어갈 때 비운다 (trinkets.py)
trinkets = []


# ---------- 장비 능력치 ----------
def stat(key):
    """장착한 장비들의 능력치 합. 더하는 값(atk, hp, invuln_add)은 합, 배율(*_mul)은 곱"""
    mul = key.endswith('_mul')
    total = 1.0 if mul else 0
    from trinkets import TRINKETS
    for st in [items.ITEMS[i]['stats'] for i in equipped.values()] + [TRINKETS[t]['stats'] for t in trinkets]:
        v = st.get(key)
        if v is not None:
            total = total * v if mul else total + v
    return total


def max_hp():
    return config.BASE_HP + levels['hp'] * config.UPGRADES['hp']['step'] + stat('hp')


def attack():
    return config.BASE_ATK + levels['atk'] * config.UPGRADES['atk']['step'] + stat('atk')


def outfit():
    return tuple(equipped[s] for s in items.SLOTS)


def equip(item_id):
    if item_id in owned:
        equipped[items.ITEMS[item_id]['slot']] = item_id


def add_items(item_ids):
    """꿈에서 가져온 장비를 가방에 넣는다. 이미 있으면 꿈 조각으로 바꾼다. (새 장비 목록, 바꾼 조각) 반환"""
    global shards
    new, converted = [], 0
    for item_id in item_ids:
        if item_id in owned:
            converted += items.DUPLICATE_SHARDS[items.ITEMS[item_id]['rarity']]
        else:
            owned.add(item_id)
            new.append(item_id)
    shards += converted
    return new, converted


# ---------- 스킬 ----------
def unlock_skill(skill_id):
    global shards
    cost = items.SKILLS[skill_id]['cost']
    if skill_id in skills_unlocked or shards < cost:
        return False
    shards -= cost
    skills_unlocked.add(skill_id)
    if None in skill_slots:                       # 빈 칸이 있으면 바로 장착
        skill_slots[skill_slots.index(None)] = skill_id
    return True


def set_skill_slot(slot, skill_id):
    if skill_id not in skills_unlocked:
        return
    if skill_id in skill_slots:                   # 다른 칸에 있던 것은 자리를 바꾼다
        other = skill_slots.index(skill_id)
        skill_slots[other] = skill_slots[slot]
    skill_slots[slot] = skill_id


# ---------- 영구 강화 ----------
def is_maxed(key):
    return levels[key] >= config.UPGRADES[key]['max']


def upgrade_cost(key):
    return config.UPGRADES[key]['cost'] * (levels[key] + 1)


def buy(key):
    global shards
    if is_maxed(key) or shards < upgrade_cost(key):
        return False
    shards -= upgrade_cost(key)
    levels[key] += 1
    return True
