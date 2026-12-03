# 결과 화면: 깨어남 / 보스 처치 / 사망
from pico2d import clear_canvas, get_events, update_canvas
from sdl2 import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_RETURN, SDLK_SPACE, SDLK_z

import config
import items
import game_framework
import progress
from objects.ui import draw_icon, draw_shard_icon, draw_text, fill_rect, nine

W, H = config.SCREEN_W, config.SCREEN_H

TITLES = {
    'wake': ('잠에서 깨어났다', (255, 240, 180), '모은 조각을 모두 가지고 돌아왔다.'),
    'boss': ('악몽을 이겨냈다!', (255, 200, 120), '누르미를 물리치고 개운하게 일어났다.'),
    'dead': ('악몽에 삼켜졌다...', (255, 110, 120), '식은땀과 함께 깼다. 조각의 절반을 잃었다.'),
}
elapsed = 0.0


def init():
    global elapsed
    elapsed = 0.0


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type == SDL_KEYDOWN and elapsed > 0.5:
            if event.key == SDLK_ESCAPE:
                game_framework.quit()
                return
            if event.key in (SDLK_SPACE, SDLK_RETURN, SDLK_z):
                from modes import reality_mode
                game_framework.change_mode(reality_mode)
                return


def update():
    global elapsed
    elapsed += game_framework.frame_time


def render():
    clear_canvas()
    r = progress.last_result or {'reason': 'wake', 'gained': 0, 'kept': 0, 'rooms': 0, 'stage': 0, 'total': 0}
    title, color, desc = TITLES[r['reason']]
    fill_rect(0, 0, W, H, (25, 20, 45))
    draw_text(title, W / 2, H - 170, 52, color, 'center')
    draw_text(desc, W / 2, H - 235, 20, (210, 200, 230), 'center')

    nine('panel', W / 2 - 260, H / 2 - 210, W / 2 + 260, H / 2 + 80)      # 기록 칸
    lines = [
        ('도달한 층', f'{r.get("floor", 1)}층'),
        ('깬 방', f'{r["rooms"]}'),
        ('도달한 단계', config.STAGES[r['stage']][0]),
        ('꿈에서 모은 조각', f'{r["gained"]}'),
        ('가져온 조각', f'{r["kept"]}'),
        ('보유 조각 합계', f'{r["total"]}'),
    ]
    for i, (k, v) in enumerate(lines):
        y = H / 2 + 40 - i * 45
        draw_text(k, W / 2 - 200, y, 22, (200, 190, 230))
        draw_text(v, W / 2 + 200, y, 22, (255, 255, 255), 'right')
    draw_shard_icon(W / 2 + 225, H / 2 + 40 - 4 * 45, 8)

    # 이번 꿈에서 주운 장비: 깨어나거나 보스를 잡으면 가져오고, 죽으면 잃는다
    got = r.get('items', [])
    if got:
        y = H / 2 + 40 - 5 * 45 - 30
        lost = r['reason'] == 'dead'
        new = r.get('new_items', [])
        label = '잃어버린 장비' if lost else '가져온 장비'
        draw_text(label, W / 2 - 200, y, 20, (255, 150, 160) if lost else (200, 190, 230))
        for i, item_id in enumerate(got[:6]):
            x = W / 2 - 40 + i * 62
            draw_icon(items.icon(item_id), x, y, 0.35 if lost else 1.0)
            if not lost and item_id in new:
                draw_text('NEW', x, y - 34, 12, (255, 230, 120), 'center')
        if r.get('converted'):
            draw_text(f'이미 가진 장비는 꿈 조각 +{r["converted"]} 으로', W / 2, y - 56, 15, (190, 220, 255), 'center')

    if elapsed > 0.5:
        draw_text('SPACE: 현실로 돌아가기', W / 2, 80, 22, (255, 255, 255), 'center')
    update_canvas()
