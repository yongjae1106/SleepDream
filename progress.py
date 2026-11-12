# 실행 중에만 유지되는 진행 데이터 (저장 파일 없음)
import config

shards = 0
levels = {'hp': 0, 'atk': 0}
last_result = None


def max_hp():
    return config.BASE_HP + levels['hp'] * config.UPGRADES['hp']['step']


def attack():
    return config.BASE_ATK + levels['atk'] * config.UPGRADES['atk']['step']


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
