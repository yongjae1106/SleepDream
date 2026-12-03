# 꿈 조각 교환소 (현실 위에 push): 탭 3개
#   [능력치] 공격·민첩·신속·마법·방어 트리에 포인트 찍기 (포인트는 꿈 조각으로 산다, stats_tree.py)
#   [스킬 칸] 트리로 열린 스킬을 A·S(·D) 칸에 넣기
#   [장비] 꿈에서 가져온 장비 장착 (오른쪽에 장착한 모습 미리보기)
# Q·E 탭 (능력치가 아닌 탭에서는 ←→ 도), [능력치] ←→ 트리·Z 찍기·R 초기화(두 번)·마우스 클릭 찍기·마우스 올리면 설명,
# [스킬 칸] ↑↓·A·S·D, [장비] ↑↓·Z, X/ESC 닫기
from pico2d import clear_canvas, get_events, get_time, update_canvas
from sdl2 import (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_QUIT, SDLK_DOWN, SDLK_ESCAPE, SDLK_LEFT,
                  SDLK_RETURN, SDLK_RIGHT, SDLK_UP, SDLK_a, SDLK_d, SDLK_e, SDLK_q, SDLK_r, SDLK_s, SDLK_x, SDLK_z)

import config
import game_framework
import game_world
import items
import progress
import sound
import stats_tree
from objects import sprite_sheet
from objects.player import SHEET
from objects.ui import draw_icon, draw_shard_icon, draw_text, fill_rect, line_rect, nine, text_width

W, H = config.SCREEN_W, config.SCREEN_H
TABS = ['능력치', '스킬 칸', '장비']
tab = 0
cursor = 0
notice = ''
mouse = (-1, -1)          # 마우스 화면 좌표 (아래가 0)
reset_armed = 0.0         # R 을 한 번 누른 시각 (2초 안에 한 번 더 누르면 초기화)
hits = []                 # 이번 화면에서 마우스가 닿을 수 있는 곳: (x1, y1, x2, y2, 제목, 색, 설명, 트리 id)

# 패널 ([능력치] 탭은 카드 5장이 들어가게 크게)
PANEL = (W / 2 - 400, H / 2 - 250, W / 2 + 400, H / 2 + 250)
PANEL_TREE = (W / 2 - 530, H / 2 - 336, W / 2 + 530, H / 2 + 336)
X1, Y1, X2, Y2 = PANEL

# [능력치] 카드 (PixelLab, tools/tree_cards.py): 192x344, 그림 속 좌표 (위가 0)
CARD_W, CARD_H, CARD_GAP = 192, 344, 16
CARD_LABEL = {'atk': 105, 'agi': 96, 'spd': 80, 'mag': 75, 'def': 57}           # 이름표 가운데 y
CARD_INNER = {'atk': (118, 298), 'agi': (109, 277), 'spd': (94, 288), 'mag': (102, 287), 'def': (81, 300)}
_cards = {}


def card_image(tid):
    if tid not in _cards:
        from pico2d import load_image
        import os
        _cards[tid] = load_image(os.path.join(config.RESOURCE_DIR, 'ui', 'tree', f'{tid}_card.png'))
    return _cards[tid]


def stat_lines(tid, n):
    """카드에 쓰는 지금 능력치 (찍은 점수 n)"""
    return {'atk': [f'공격력 +{n}'],
            'agi': [f'치명 +{n}%', f'치명피해 +{3 * n}%'],
            'spd': [f'이동 +{1.5 * n:g}%', f'대시 쿨 -{1.5 * n:g}%'],
            'mag': [f'스킬 쿨 -{1.5 * n:g}%', f'스킬피해 +{2 * n}%'],
            'def': [f'체력 +{n // 5}', f'무적 +{0.02 * n:.2f}초']}[tid]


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
    return [stats_tree.TREE_IDS, items.SKILL_ORDER, equip_list()][tab]


def handle_events():
    global tab, cursor, notice, mouse, reset_armed
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type == SDL_MOUSEMOTION:
            mouse = (event.x, H - 1 - event.y)
            continue
        if event.type == SDL_MOUSEBUTTONDOWN and tab == 0:      # 트리 막대를 누르면 한 점 찍기
            mx, my = event.x, H - 1 - event.y
            for x1, y1, x2, y2, *_, tid in hits:
                if tid and x1 <= mx < x2 and y1 <= my < y2:
                    cursor = stats_tree.TREE_IDS.index(tid)
                    notice = invest()
                    break
            continue
        if event.type != SDL_KEYDOWN:
            continue
        k = event.key
        if k in (SDLK_ESCAPE, SDLK_x):
            game_framework.pop_mode()
            return
        if k in (SDLK_LEFT, SDLK_RIGHT, SDLK_UP, SDLK_DOWN, SDLK_q, SDLK_e):
            sound.play('select')
        if k in (SDLK_q, SDLK_e) or (k in (SDLK_LEFT, SDLK_RIGHT) and tab != 0):
            tab = (tab + (1 if k in (SDLK_e, SDLK_RIGHT) else -1)) % len(TABS)
            cursor, notice = 0, ''
        elif k in (SDLK_LEFT, SDLK_RIGHT):                        # [능력치] 트리 고르기
            cursor = (cursor + (1 if k == SDLK_RIGHT else -1)) % len(stats_tree.TREE_IDS)
        elif k in (SDLK_UP, SDLK_DOWN):
            n = len(rows())
            if n:
                cursor = (cursor + (1 if k == SDLK_DOWN else -1)) % n
        elif k in (SDLK_z, SDLK_RETURN):
            notice = act()
        elif k == SDLK_r and tab == 0:
            if get_time() - reset_armed < 2.0:
                ok, notice = progress.reset_tree()
                sound.play('confirm' if ok else 'fail')
                reset_armed = 0.0
            else:
                reset_armed = get_time()
                notice = f'R 을 한 번 더 누르면 초기화 ({stats_tree.RESET_COST} 조각, 포인트는 모두 돌려받음)'
        elif k in (SDLK_a, SDLK_s, SDLK_d) and tab == 1:
            sid = items.SKILL_ORDER[cursor]
            slot = {SDLK_a: 0, SDLK_s: 1, SDLK_d: 2}[k]
            if sid not in progress.skills_unlocked:
                notice = f'잠김 - {lock_text(sid)}'
                sound.play('fail')
            elif slot >= progress.skill_slot_count():
                notice = 'D 칸은 마법 30점부터'
                sound.play('fail')
            else:
                progress.set_skill_slot(slot, sid)
                sound.play('confirm')
                notice = f'{items.SKILLS[sid]["name"]} -> {"ASD"[slot]} 칸'


def lock_text(sid):
    aid = stats_tree.SKILL_UNLOCK[sid]
    tid, need = aid.split('_')
    return f'{stats_tree.BY_ID[tid]["name"]} {need}점 필요'


def invest():
    ok, msg = progress.invest(stats_tree.TREE_IDS[cursor])
    sound.play('confirm' if ok else 'fail')
    return msg


def act():
    if tab == 0:
        return invest()
    if tab == 1:
        sid = items.SKILL_ORDER[cursor]
        if sid not in progress.skills_unlocked:
            return f'잠김 - {lock_text(sid)}'
        return 'A·S·D 키로 넣을 칸을 고르세요'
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
    global X1, Y1, X2, Y2
    X1, Y1, X2, Y2 = PANEL_TREE if tab == 0 else PANEL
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
    hits.clear()
    [draw_tree, draw_skills, draw_equipment][tab]()

    draw_text(notice, W / 2, Y1 + 50, 18, (255, 230, 150), 'center')
    hints = ['Q·E 탭   ←→ 트리   Z·클릭 한 점 찍기   R 초기화   X 닫기',
             'Q·E 탭   ↑↓ 선택   A·S·D 칸에 넣기   X 닫기',
             'Q·E 탭   ↑↓ 선택   Z 장착   X 닫기']
    draw_text(hints[tab], W / 2, Y1 + 20, 16, (200, 190, 220), 'center')
    draw_tooltip()
    update_canvas()


def row_box(i, y, h=56, x2=None):
    selected = i == cursor
    if selected:
        nine('row', X1 + 24, y - h / 2, (x2 or X2) - 24, y + h / 2)
    return (255, 255, 255) if selected else (190, 180, 210)


def draw_tree():
    """트리 카드 5장 (던그리드 능력치 창처럼): 이름·점수·지금 능력치·특수 능력 아이콘 4개 (마우스 올리면 설명), 아래 [+] 찍기"""
    used, bought = progress.points_used(), progress.points_bought
    price = '-' if bought >= stats_tree.TOTAL_MAX else f'{progress.next_price()} 조각'
    draw_text(f'포인트 {used}/{stats_tree.TOTAL_MAX}   남은 포인트 {progress.points_free()}   다음 포인트 {price}',
              X1 + 40, Y2 - 118, 17, (235, 230, 250))
    draw_text(f'공격력 {progress.attack()}   최대 체력 {progress.max_hp()}', X2 - 40, Y2 - 118, 17, (220, 210, 240), 'right')
    n = len(stats_tree.TREES)
    left = W / 2 - (n * CARD_W + (n - 1) * CARD_GAP) / 2
    top = Y2 - 140                                           # 카드 위 끝
    for i, t in enumerate(stats_tree.TREES):
        tid, pts = t['id'], progress.tree[t['id']]
        x0 = left + i * (CARD_W + CARD_GAP)
        cx = x0 + CARD_W / 2
        sel = i == cursor
        if sel:                                              # 고른 카드: 아래에 트리 색 화살표
            ay = top - CARD_H - 50
            for d in range(7):
                fill_rect(cx - d - 1, ay - d * 2 - 2, cx + d + 1, ay - d * 2, t['color'])
        card_image(tid).draw(int(cx), int(top - CARD_H / 2))
        draw_text(t['name'], cx, top - CARD_LABEL[tid], 15 if tid == 'def' else 18, (255, 250, 235), 'center')
        iy0, iy1 = (top - v for v in CARD_INNER[tid])        # 안쪽 칸 위·아래 (화면 좌표)
        full = pts >= stats_tree.TREE_MAX
        draw_text(f'{pts}', cx - 4, iy0 - 22, 26, t['color'] if pts else (150, 140, 180), 'right')
        draw_text(f'/{stats_tree.TREE_MAX}', cx - 2, iy0 - 26, 15, (190, 180, 215))
        for j, ln in enumerate(stat_lines(tid, pts)):
            size = 13
            while size > 9 and text_width(ln, size) > 88:          # 안쪽 칸을 넘지 않게
                size -= 1
            draw_text(ln, cx, iy0 - 50 - j * 16, size, (235, 230, 250) if pts else (150, 140, 180), 'center')
        hits.append((x0 + 40, iy0 - 80, x0 + CARD_W - 40, iy0, f'{t["name"]} ({pts}/{stats_tree.TREE_MAX})', t['color'],
                     f'한 점마다 {t["per_desc"]}', None))
        # 특수 능력 아이콘 2x2 (5·10 / 20·30)
        for k, (need, (aid, name, desc)) in enumerate(t['tiers'].items()):
            ix = cx + (-24 if k % 2 == 0 else 24)
            iy = iy1 + 72 - (k // 2) * 48
            on = pts >= need
            fill_rect(ix - 20, iy - 20, ix + 20, iy + 20, (10, 12, 43))
            line_rect(ix - 20, iy - 20, ix + 20, iy + 20, t['color'] if on else (70, 66, 110))
            draw_icon(f'ui/icons/ability_{aid}', ix, iy, 1.0 if on else 0.3, 0.5)
            draw_text(f'{need}', ix + 19, iy - 13, 11, (255, 250, 235) if on else (130, 120, 165), 'right')
            hits.append((ix - 20, iy - 20, ix + 20, iy + 20, f'{name} ({t["name"]} {need}점{"" if on else " 필요"})',
                         t['color'] if on else (170, 160, 200), desc, None))
        # [+] 찍기 버튼
        by = top - CARD_H - 24
        nine('tab_off' if full else 'tab_on', cx - 52, by - 16, cx + 52, by + 16)
        draw_text('최대' if full else '+ 찍기', cx, by, 17, (150, 140, 180) if full else (255, 255, 255), 'center')
        hits.append((cx - 52, by - 16, cx + 52, by + 16, f'{t["name"]} 한 점 찍기', t['color'],
                     f'다음 포인트 {price}  ·  한 점마다 {t["per_desc"]}', tid))


def draw_tooltip():
    mx, my = mouse
    for x1, y1, x2, y2, title, color, desc, _ in hits:
        if x1 <= mx < x2 and y1 <= my < y2:
            tw = max(len(title) * 16, len(desc) * 13) + 30
            tx = min(W - tw - 8, mx + 18)
            ty = my - 76 if my - 76 > 8 else my + 18
            nine('info', tx, ty, tx + tw, ty + 64, 0.95)
            draw_text(title, tx + 14, ty + 44, 17, color)
            draw_text(desc, tx + 14, ty + 20, 14, (235, 230, 250))
            break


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
            draw_text(f'{"ASD"[slot]} 칸' if slot is not None else '열림', X2 - 50, y, 18,
                      (170, 230, 170) if slot is not None else color, 'right')
        else:
            draw_text(f'잠김 · {lock_text(sid)}', X2 - 50, y, 16, (170, 150, 190), 'right')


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
