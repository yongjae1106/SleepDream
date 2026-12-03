# 꿈 조각 교환소 (현실 위에 push): 탭 3개
#   [강화] 최대 체력·공격력 영구 강화
#   [스킬] 꿈 조각으로 스킬 해금, A·S 칸에 장착
#   [장비] 꿈에서 가져온 장비 장착 (오른쪽에 장착한 모습 미리보기)
# ←→ 탭, ↑↓ 선택, Z/ENTER 구매·해금·장착, A·S 스킬 칸 지정, X/ESC 닫기
from pico2d import clear_canvas, get_events, get_time, update_canvas
from sdl2 import (SDL_KEYDOWN, SDL_QUIT, SDLK_DOWN, SDLK_ESCAPE, SDLK_LEFT, SDLK_RETURN, SDLK_RIGHT, SDLK_UP,
                  SDLK_a, SDLK_s, SDLK_x, SDLK_z)

import config
import game_framework
import game_world
import items
import progress
import sound
from objects import sprite_sheet
from objects.player import SHEET
from objects.ui import draw_icon, draw_shard_icon, draw_text, fill_rect, nine

W, H = config.SCREEN_W, config.SCREEN_H
TABS = ['강화', '스킬', '장비']
UPGRADE_KEYS = ['hp', 'atk']
tab = 0
cursor = 0
notice = ''

# 패널
X1, Y1, X2, Y2 = W / 2 - 400, H / 2 - 250, W / 2 + 400, H / 2 + 250


def init():
    global tab, cursor, notice
    tab, cursor, notice = 0, 0, ''


def finish():
    pass


def pause():
    pass


def resume():
    pass


def equip_list():
    """가진 장비를 슬롯 순서대로"""
    return [i for s in items.SLOTS for i, it in items.ITEMS.items() if it['slot'] == s and i in progress.owned]


def rows():
    return [UPGRADE_KEYS, items.SKILL_ORDER, equip_list()][tab]


def handle_events():
    global tab, cursor, notice
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type != SDL_KEYDOWN:
            continue
        k = event.key
        if k in (SDLK_ESCAPE, SDLK_x):
            game_framework.pop_mode()
            return
        if k in (SDLK_LEFT, SDLK_RIGHT, SDLK_UP, SDLK_DOWN):
            sound.play('select')
        if k in (SDLK_LEFT, SDLK_RIGHT):
            tab = (tab + (1 if k == SDLK_RIGHT else -1)) % len(TABS)
            cursor, notice = 0, ''
        elif k in (SDLK_UP, SDLK_DOWN):
            n = len(rows())
            if n:
                cursor = (cursor + (1 if k == SDLK_DOWN else -1)) % n
        elif k in (SDLK_z, SDLK_RETURN):
            notice = act()
        elif k in (SDLK_a, SDLK_s) and tab == 1:
            sid = items.SKILL_ORDER[cursor]
            if sid not in progress.skills_unlocked:
                notice = '먼저 Z 로 해금하세요'
            else:
                slot = 0 if k == SDLK_a else 1
                progress.set_skill_slot(slot, sid)
                notice = f'{items.SKILLS[sid]["name"]} -> {"AS"[slot]} 칸'


def act():
    if tab == 0:
        key = UPGRADE_KEYS[cursor]
        name = config.UPGRADES[key]['name']
        if progress.is_maxed(key):
            sound.play('fail')
            return f'{name}은(는) 이미 최대 레벨입니다'
        if progress.buy(key):
            sound.play('confirm')
            return f'{name} 강화 완료! (Lv.{progress.levels[key]})'
        sound.play('fail')
        return '꿈 조각이 부족합니다'
    if tab == 1:
        sid = items.SKILL_ORDER[cursor]
        sk = items.SKILLS[sid]
        if sid in progress.skills_unlocked:
            return 'A·S 키로 장착할 칸을 고르세요'
        if progress.unlock_skill(sid):
            sound.play('confirm')
            return f'{sk["name"]} 해금!'
        sound.play('fail')
        return '꿈 조각이 부족합니다'
    lst = equip_list()
    if not lst:
        return ''
    item_id = lst[cursor]
    progress.equip(item_id)
    sound.play('equip')                         # 골라 입는 소리
    return f'{items.ITEMS[item_id]["name"]} 장착'


def update():
    pass


# ---------- 그리기 ----------
def render():
    clear_canvas()
    game_world.render()
    fill_rect(0, 0, W, H, (0, 0, 0), 150)
    nine('panel', X1, Y1, X2, Y2)
    draw_text('꿈 조각 교환소', X1 + 30, Y2 - 34, 28, (255, 240, 255))
    draw_shard_icon(X2 - 190, Y2 - 34, 8)
    draw_text(f'보유 조각 {progress.shards}', X2 - 172, Y2 - 34, 20, (200, 230, 255))

    # 탭
    for i, name in enumerate(TABS):
        tx1 = X1 + 30 + i * 130
        on = i == tab
        nine('tab_on' if on else 'tab_off', tx1, Y2 - 92, tx1 + 118, Y2 - 60)
        draw_text(name, tx1 + 59, Y2 - 76, 18, (255, 255, 255) if on else (190, 180, 210), 'center')
    [draw_upgrades, draw_skills, draw_equipment][tab]()

    draw_text(notice, W / 2, Y1 + 50, 18, (255, 230, 150), 'center')
    hints = ['←→ 탭   ↑↓ 선택   Z 강화   X 닫기',
             '←→ 탭   ↑↓ 선택   Z 해금   A·S 칸에 장착   X 닫기',
             '←→ 탭   ↑↓ 선택   Z 장착   X 닫기']
    draw_text(hints[tab], W / 2, Y1 + 20, 16, (200, 190, 220), 'center')
    update_canvas()


def row_box(i, y, h=56, x2=None):
    selected = i == cursor
    if selected:
        nine('row', X1 + 24, y - h / 2, (x2 or X2) - 24, y + h / 2)
    return (255, 255, 255) if selected else (190, 180, 210)


def draw_upgrades():
    for i, key in enumerate(UPGRADE_KEYS):
        u = config.UPGRADES[key]
        y = Y2 - 150 - i * 72
        color = row_box(i, y)
        cost = '최대' if progress.is_maxed(key) else f'{progress.upgrade_cost(key)} 조각'
        draw_text(f'{u["name"]} +{u["step"]}', X1 + 50, y, 22, color)
        draw_text(f'Lv.{progress.levels[key]}/{u["max"]}', W / 2 + 40, y, 20, color, 'center')
        draw_text(cost, X2 - 50, y, 20, color, 'right')
    draw_text(f'지금 능력치  최대 체력 {progress.max_hp()}   공격력 {progress.attack()}  (장비 포함)',
              W / 2, Y2 - 320, 18, (220, 210, 240), 'center')


def draw_skills():
    for i, sid in enumerate(items.SKILL_ORDER):
        sk = items.SKILLS[sid]
        y = Y2 - 140 - i * 74
        color = row_box(i, y, 66)
        unlocked = sid in progress.skills_unlocked
        draw_icon(items.icon(sid), X1 + 64, y, 1.0 if unlocked else 0.45)
        draw_text(sk['name'], X1 + 104, y + 12, 21, color)
        draw_text(f'{sk["desc"]}  ·  재사용 {sk["cd"]:g}초', X1 + 104, y - 14, 15, (200, 195, 220))
        if unlocked:
            slot = progress.skill_slots.index(sid) if sid in progress.skill_slots else None
            draw_text(f'{"AS"[slot]} 칸 장착' if slot is not None else '해금됨', X2 - 50, y, 18,
                      (170, 230, 170) if slot is not None else color, 'right')
        else:
            draw_text(f'{sk["cost"]} 조각', X2 - 50, y, 18, color, 'right')


def draw_equipment():
    lst = equip_list()
    list_x2 = W / 2 + 120
    for i, item_id in enumerate(lst):
        it = items.ITEMS[item_id]
        # 줄 간격: 장비 12개까지 들어가게 두 줄 단(슬롯 이름은 아이콘 옆)
        y = Y2 - 124 - i * 28
        color = row_box(i, y, 26, list_x2)
        worn = progress.equipped[it['slot']] == item_id
        draw_text(f'[{items.SLOT_NAMES[it["slot"]]}]', X1 + 40, y, 15, (180, 170, 205))
        draw_text(it['name'], X1 + 100, y, 18, items.RARITY_COLORS[it['rarity']] if i != cursor else color)
        draw_text(it['desc'], X1 + 230, y, 14, (205, 200, 225))
        if worn:
            draw_text('장착중', list_x2 - 34, y, 14, (170, 230, 170), 'right')
    if not lst:
        return
    # 미리보기: 고른 장비를 입혀 본 모습 + 아이콘 + 설명
    sel = lst[min(cursor, len(lst) - 1)]
    it = items.ITEMS[sel]
    outfit = dict(progress.equipped)
    outfit[it['slot']] = sel
    px = (list_x2 + X2) / 2
    nine('info', list_x2 + 16, Y1 + 90, X2 - 24, Y2 - 110)
    sheet = sprite_sheet.load_outfit(SHEET, tuple(outfit[s] for s in items.SLOTS))
    draw_icon(items.icon(sel), px, Y2 - 146)
    draw_text(it['name'], px, Y2 - 186, 20, items.RARITY_COLORS[it['rarity']], 'center')
    draw_text(f'{items.RARITY_NAMES[it["rarity"]]} {items.SLOT_NAMES[it["slot"]]}', px, Y2 - 208, 14,
              (200, 195, 220), 'center')
    sheet.draw('idle', sheet.frame_at('idle', get_time()), px, Y1 + 136, 1)     # 머리 끝 약 Y1+260
    draw_text(it['desc'], px, Y1 + 110, 15, (230, 225, 245), 'center')
