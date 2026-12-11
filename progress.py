# 실행 중에만 유지되는 진행 데이터 (저장 파일 없음)
import config
import items
import stats_tree

shards = 0              # 시작 조각 (테스트할 땐 999999)
last_result = None

# 장비: 가진 장비 id, 슬롯별 장착 id
owned = set(items.ITEMS)              # 테스트용: 장비 전부 보유 (원래 set(items.DEFAULT_EQUIP.values()))
equipped = dict(items.DEFAULT_EQUIP)   # 기본 장비 (테스트로 악몽 베개를 끼워 두던 것은 뺐다: 새 그림이 아직 없다)
# 스킬: 해금한 스킬 id, A·S 칸에 장착한 스킬 (None = 비어 있음)
skills_unlocked = set()                          # 능력치 트리 점수로 열린 스킬 (update_skills 가 맞춘다)
skill_slots = [None] * items.SKILL_SLOTS          # A·S·D 칸 (D 는 마법 30점부터)
# 능력치 트리 (stats_tree.py): 트리별 찍은 점수, 지금까지 산 포인트 수 (초기화해도 남는다)
tree = {tid: 0 for tid in stats_tree.TREE_IDS}
points_bought = 0
# 장신구: 이번 꿈에서 주운 장신구 id (같은 것도 여러 번, 효과가 쌓인다). 꿈에 들어갈 때 비운다 (trinkets.py)
trinkets = []


# ---------- 장비 능력치 ----------
def stat(key):
    """장착한 장비들의 능력치 합. 더하는 값(atk, hp, invuln_add)은 합, 배율(*_mul)은 곱"""
    mul = key.endswith('_mul')
    total = 1.0 if mul else 0
    from trinkets import TRINKETS
    sources = [items.ITEMS[i]['stats'] for i in equipped.values()] + [TRINKETS[t]['stats'] for t in trinkets]
    sources.append(stats_tree.tree_stats(tree))
    for st in sources:
        v = st.get(key)
        if v is not None:
            total = total * v if mul else total + v
    return total


def max_hp():
    return int(config.BASE_HP + stat('hp'))


def attack():
    return int(config.BASE_ATK + stat('atk'))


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


# ---------- 능력치 트리 ----------
def has(ability_id):
    """특수 능력이 열렸나 (예: 'spd_10')"""
    return ability_id in stats_tree.unlocked(tree)


def points_used():
    return sum(tree.values())


def points_free():
    """사 두고 아직 안 찍은 포인트 (초기화하면 생긴다)"""
    return points_bought - points_used()


def next_price():
    return stats_tree.point_price(points_bought + 1)


def invest(tid):
    """트리 tid 에 한 점: 남은 포인트가 있으면 그걸로, 없으면 조각으로 사서. (성공, 안내 문구)"""
    global shards, points_bought
    t = stats_tree.BY_ID[tid]
    if tree[tid] >= stats_tree.TREE_MAX:
        return False, f'{t["name"]}은(는) 이미 최대 ({stats_tree.TREE_MAX}점)'
    if points_free() <= 0:
        if points_bought >= stats_tree.TOTAL_MAX:
            return False, f'포인트를 모두 샀습니다 ({stats_tree.TOTAL_MAX}점)'
        price = next_price()
        if shards < price:
            return False, f'꿈 조각이 부족합니다 ({price} 조각 필요)'
        shards -= price
        points_bought += 1
    before = stats_tree.unlocked(tree)
    tree[tid] += 1
    new = stats_tree.unlocked(tree) - before
    update_skills()
    if new:
        name = next(n for need, (i, n, d) in t['tiers'].items() if i in new)
        return True, f'{t["name"]} {tree[tid]}점 - 특수 능력 [{name}] 열림!'
    return True, f'{t["name"]} {tree[tid]}점'


def reset_tree():
    global shards
    if points_used() == 0:
        return False, '찍은 포인트가 없습니다'
    if shards < stats_tree.RESET_COST:
        return False, f'꿈 조각이 부족합니다 ({stats_tree.RESET_COST} 조각 필요)'
    shards -= stats_tree.RESET_COST
    for k in tree:
        tree[k] = 0
    update_skills()
    return True, f'초기화 완료 - 포인트 {points_bought}점을 다시 찍을 수 있습니다'


def skill_slot_count():
    return 3 if has('mag_30') else 2


def update_skills():
    """트리 점수로 열린 스킬을 맞추고, 잠긴 스킬·없는 칸은 비운다 (열린 스킬은 빈 칸에 바로 넣음)"""
    skills_unlocked.clear()
    skills_unlocked.update(sid for sid, aid in stats_tree.SKILL_UNLOCK.items() if has(aid))
    n = skill_slot_count()
    for i in range(len(skill_slots)):
        if skill_slots[i] not in skills_unlocked or i >= n:
            skill_slots[i] = None
    for sid in items.SKILL_ORDER:
        if sid in skills_unlocked and sid not in skill_slots and None in skill_slots[:n]:
            skill_slots[skill_slots[:n].index(None)] = sid


# ---------- 스킬 ----------
def set_skill_slot(slot, skill_id):
    if skill_id not in skills_unlocked:
        return
    if skill_id in skill_slots:                   # 다른 칸에 있던 것은 자리를 바꾼다
        other = skill_slots.index(skill_id)
        skill_slots[other] = skill_slots[slot]
    skill_slots[slot] = skill_id
