# 꿈 모드: 방 돌파, 악몽 게이지, 가위눌림 보스전
import random

from pico2d import clear_canvas, get_events, update_canvas
from sdl2 import SDL_KEYDOWN, SDL_KEYUP, SDL_MOUSEMOTION, SDL_QUIT, SDLK_ESCAPE, SDLK_TAB, SDLK_UP

import camera
import config
import game_framework
import game_world
import items
import progress
import sound
import sys
from objects import skills
from objects.effect import FloatText, Ring
from objects.item_drop import ItemDrop
from objects.nightmare import Nightmare, NightmareFilter
from objects.nurumi import Nurumi
from objects.player import AttackBox, Player
from objects.room import ROOMS, Room
from objects.shadow import Shadow
from objects.floor import Floor
from objects.chest import Chest
from objects.cutscene import Cutscene
import trinkets
import stats_tree
from objects.shard import Shard
from objects.sheep import Sheep
from objects.jelly import Jelly
from objects.ui import HUD

player = None
attack_box = None
room = None
nightmare = None
hud = None
enemies = []
boss = None

run_shards = 0.0
rooms_cleared = 0
max_stage = 0
floor = None                   # 지금 층 지도 (objects/floor.py)
node = None                    # 지금 있는 방 (층 지도의 칸)
floor_no = 1                   # 몇 층
FLOOR_THEMES = [0, 3, 1, 2]    # 층마다 배경 테마 고정 (ROOMS 번호): 1층 구름 정원, 2층 물 위의 침실, 3층 별빛 도서관, 4층 시계탑 복도
                               #   5층부터는 다시 처음부터 (층 안의 방 배치는 무작위)
cutscene = None                # 눈 감기·층 카드 컷신 (도는 동안 게임은 멈춤)
room_shadows = 0               # 이 방에 그림자가 어느 단계까지 나왔나 (단계가 오르는 순간 더 생긴다)
locked = False          # 가위눌림 (출구 봉쇄, 깨어나기 불가)
boss_timer = 0.0
end_reason = None       # 'wake' / 'boss' / 'dead'
end_timer = 0.0
hitstop = 0.0          # 남은 히트스톱 시간: 이 동안 게임 전체가 멈춘다
run_items = []          # 이번 꿈에서 주운 장비 id (깨어나거나 보스를 잡으면 가져감, 죽으면 잃음)
skill_cd = [0.0] * items.SKILL_SLOTS


# ---------- 모드 인터페이스 ----------
def init():
    global player, attack_box, room, nightmare, hud, enemies, boss
    global run_shards, rooms_cleared, max_stage, locked, boss_timer, end_reason, end_timer, hitstop, run_items, skill_cd
    global floor, node, floor_no

    game_world.clear()
    enemies = []
    boss = None
    run_shards, rooms_cleared, max_stage = 0.0, 0, 0
    locked, boss_timer = False, 0.0
    end_reason, end_timer = None, 0.0
    hitstop = 0.0
    run_items = []
    skill_cd = [0.0] * items.SKILL_SLOTS

    nightmare = Nightmare()
    room = Room()
    player = Player(combat=True)
    player.max_hp = player.hp = progress.max_hp()
    player.atk = progress.attack()
    player.can_wake = lambda: not locked and end_reason is None
    player.on_wake = lambda: request_end('wake')
    player.on_dead = lambda: request_end('dead')
    player.on_skill = cast_skill
    player.on_shield_pop = shield_pop
    player.on_hurt = on_hurt
    player.on_guard = on_guard
    player.on_finisher = on_finisher
    player.on_revive = lambda: (hud.show('양털 베개솜 덕분에 다시 일어났다!', 1.6),
                                game_world.add_object(Ring(player.x, player.y + 60, (255, 250, 220), 90, 0.5), game_world.EFFECT))
    progress.trinkets.clear()                      # 장신구는 한 판에서만
    attack_box = AttackBox(player, on_attack_hit)
    hud = HUD(player, nightmare)

    game_world.add_object(room, game_world.BACKGROUND)
    from objects.structures import Front
    game_world.add_object(Front(room), game_world.EFFECT)     # 큰 구조물 난간을 주인공 앞에
    game_world.add_object(player, game_world.OBJECT)
    game_world.add_object(attack_box, game_world.EFFECT)
    game_world.add_object(NightmareFilter(nightmare), game_world.EFFECT)
    game_world.add_object(hud, game_world.UI)

    game_world.add_collision_pair('player:enemy', player, None)
    game_world.add_collision_pair('attack:enemy', attack_box, None)
    game_world.add_collision_pair('player:shard', player, None)
    game_world.add_collision_pair('player:item', player, None)
    game_world.add_collision_pair('player:chest', player, None)

    global cutscene
    floor_no = config.START_FLOOR
    new_floor()
    cutscene = Cutscene(card=floor_card(), close=False, on_done=end_cutscene)   # 잠든 눈으로 시작 -> 카드 -> 눈을 뜸


# ---------- 층 ----------
def new_floor():
    """새 층 지도를 만들고 시작 방으로. 악몽 게이지는 층마다 처음부터"""
    global floor, locked, boss, boss_timer
    theme = config.ONLY_ROOM if config.ONLY_ROOM is not None else FLOOR_THEMES[(floor_no - 1) % len(FLOOR_THEMES)]
    floor = Floor(floor_no, theme)
    room.rift_stage = floor_no                            # 먼 하늘의 최종 보스 흔적: 층이 오를수록 커진다
    player.floor_guard = progress.has('def_20')             # 방어 20점: 층마다 한 번 버팀
    sound.music(sound.ROOM_BGM[theme])
    nightmare.value = 0.0
    locked, boss, boss_timer = False, None, 0.0
    enter_node(floor.start)


def enter_node(target, came=None):
    """층 지도의 방 target 으로. came: 이 방으로 들어온 방향 (그 반대쪽 문에서 나타난다)"""
    global node, locked, boss_timer
    from objects.floor import OPPOSITE
    node = target
    node.visited = True
    floor.reveal(node)
    if node.kind == 'boss' and not node.cleared:
        enter_room(node.theme, arena=True)
        locked = True                                   # 보스 방: 문이 닫히고 깨어날 수도 없다
        room.sealed = True
        boss_timer = config.NURUMI['spawn_delay']
        room.doors = []
        hud.show(f'{floor_no}층 · 누르미의 방', 2.0)
        return
    enter_room(node.theme, spawn=not node.cleared, layout_seed=node.layout_seed, mirror=node.mirror)
    spots = room.door_spots(list(node.doors), node.seed)
    room.doors = []
    for d, (x, y) in spots.items():
        nb = node.doors[d]
        label, color = ('보스', (255, 140, 140)) if nb.kind == 'boss' else ('?', (230, 225, 245)) if not nb.visited else ('', None)
        room.doors.append({'dir': d, 'x': x, 'y': y, 'label': label, 'color': color or (255, 240, 160)})
    if came is not None and OPPOSITE[came] in spots:      # 들어온 문 앞에서
        player.x, player.y = spots[OPPOSITE[came]]
        camera.snap(player.x, player.face_dir, player.y)
    player.invincible = max(player.invincible, 0.8)       # 들어오자마자 맞지 않게
    player.room_guard = progress.has('def_10')          # 방어 10점: 방마다 첫 피격 무시
    if node.cleared:
        room.exit_open = True
    if node.chest and not node.chest['opened']:          # 열지 않고 나간 상자는 그대로
        add_chest(node.chest)


def travel(door):
    if door['dir'] == 'next':
        next_floor()
        return
    enter_node(node.doors[door['dir']], door['dir'])


def next_floor():
    """눈이 감기고 -> 새 층을 만들고 -> 층 카드 -> 눈을 뜬다"""
    global cutscene

    def swap():
        global floor_no
        floor_no += 1
        new_floor()
        cutscene.card = floor_card()
    player.reset_input()
    cutscene = Cutscene(card=None, on_closed=swap, on_done=end_cutscene)


def floor_card(sub=None):
    return {'title': f'{floor_no}층', 'sub': sub or ROOMS[floor.theme]['name'], 'theme': floor.theme, 'floor': floor_no}


def end_cutscene():
    global cutscene
    cutscene = None
    player.reset_input()


def floor_scale():
    """층이 오를수록 적이 세진다: 체력 배율"""
    return 1 + config.FLOOR_HP_STEP * (floor_no - 1)


def next_room(current=None):
    """다음 방 번호: config.ONLY_ROOM 이 있으면 늘 그 방, 아니면 지금 방이 아닌 무작위 방"""
    if config.ONLY_ROOM is not None:
        return config.ONLY_ROOM
    return random.choice([i for i in range(len(ROOMS)) if i != current])


def finish():
    global player, attack_box, room, nightmare, hud, boss, cutscene
    cutscene = None
    game_world.clear()
    enemies.clear()
    player = attack_box = room = nightmare = hud = boss = None


def pause():
    player.reset_input()
    hud.show_bag = False


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if cutscene is not None:                      # 컷신 동안 입력 무시
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            from modes import pause_mode
            game_framework.push_mode(pause_mode)
            return
        if event.type == SDL_MOUSEMOTION:                     # 장비 창 설명 상자용 (화면 아래가 0)
            hud.mouse = (event.x, config.SCREEN_H - 1 - event.y)
            continue
        if event.type in (SDL_KEYDOWN, SDL_KEYUP) and event.key == SDLK_TAB:
            hud.show_bag = event.type == SDL_KEYDOWN          # 누르고 있는 동안 장비·장신구 창
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_UP and room.exit_open and end_reason is None \
                and player.on_ground and not player.is_dead:
            door = room.at_door(player.x, player.y)
            if door:                                    # 문 앞에서 ↑ = 그 문으로 (점프하지 않는다)
                player.reset_input()
                travel(door)
                return
        player.handle_event(event)


def update():
    global max_stage, end_timer, rooms_cleared, hitstop

    dt = game_framework.frame_time
    if cutscene is not None:                       # 컷신 동안 게임은 멈춤
        cutscene.update()
        return
    camera.update_shake(dt)
    for i in range(len(skill_cd)):
        skill_cd[i] = max(0.0, skill_cd[i] - dt)
    hud.skill_cd = skill_cd
    if hitstop > 0:                       # 히트스톱: 주인공·적·이펙트 모두 멈춤 (흔들림만 진행)
        hitstop -= dt
        return

    game_world.update()
    game_world.handle_collisions()
    dash_hits()

    if end_reason is None and not player.is_dead:
        nightmare.add(config.NIGHTMARE_PER_SEC * progress.stat('nightmare_mul') * dt)
    max_stage = max(max_stage, nightmare.stage)

    if nightmare.stage == 3 and not locked and not floor.boss.cleared:   # 이 층 누르미를 이미 잡았으면 다시 안 부른다
        start_sleep_paralysis()
    if not locked and end_reason is None and nightmare.stage >= config.SHADOW_STAGE and room_shadows < min(nightmare.stage, 2):
        spawn_shadows()
    update_boss_spawn(dt)

    if not locked and not room.exit_open and not enemies:
        room.exit_open = True
        if not node.cleared:
            node.cleared = True
            rooms_cleared += 1
            on_room_cleared()
        hud.show('문이 열렸다  (문 앞에서 ↑)', 1.4)

    hud.shards = run_shards
    hud.room_name = f'{floor_no}층 · {room.name}'
    hud.floor, hud.node = floor, node
    hud.rooms_cleared = rooms_cleared
    hud.boss = boss
    hud.enemies = enemies
    hud.world_w = room.width
    hud.room = room
    hud.exit_open = room.exit_open

    camera.follow(player.x, player.face_dir, dt, player.y)

    if end_reason is not None:
        end_timer -= dt
        if end_timer <= 0:
            finish_run()


def render():
    clear_canvas()
    game_world.render()
    if cutscene is not None:
        cutscene.draw()
    update_canvas()


# ---------- 방 ----------
def on_room_cleared():
    """방을 처음 깼을 때: 보상 상자 (주인공 가까운 바닥), 장신구 효과 (따뜻한 우유)"""
    heal = int(progress.stat('heal_on_clear'))
    if heal and player.hp < player.max_hp:
        player.hp = min(player.max_hp, player.hp + heal)
        game_world.add_object(FloatText(player.x, player.y + 150, f'+{heal} ♥', (255, 160, 170), 20, 0.9), game_world.EFFECT)
    if node is None or node.kind == 'boss':           # 시작 방도 깨면 상자
        return
    # 주인공 옆, 같은 높이 근처의 바닥 (양쪽 160·100px 을 차례로 본다)
    t = room.terrain
    x, y = player.x + 160, player.y
    for dx in (160, -160, 100, -100, 60, -60):
        cx = max(120, min(room.width - 120, player.x + dx))
        top = t.snap(cx - 30, cx + 30, player.y, up=40, down=120)
        if top is not None:
            x, y = cx, top
            break
    node.chest = {'x': x, 'y': y, 'opened': False}
    add_chest(node.chest)


def add_chest(info):
    c = Chest(info['x'], info['y'], lambda chest: open_chest(info), info['opened'])
    game_world.add_object(c, game_world.OBJECT)
    game_world.add_collision_pair('player:chest', None, c)


def open_chest(info):
    """상자를 열면 장신구 하나: 바로 효과가 붙는다. 반환: 떠오를 아이콘 이름"""
    info['opened'] = True
    sound.play('shard')                                 # 상자 열기 = 조각 줍기와 같은 소리
    tid = trinkets.roll(random)
    gain(tid)
    t = trinkets.TRINKETS[tid]
    hud.show(f'{t["name"]}  ·  {t["desc"]}', 2.2)
    game_world.add_object(FloatText(info['x'], info['y'] + 140, t['name'], items.RARITY_COLORS[t['rarity']], 22, 1.4),
                          game_world.EFFECT)
    return trinkets.icon(tid)


def gain(tid):
    """장신구를 얻어 능력치를 바로 반영 (최대 체력이 늘면 그만큼 회복, 공격력, 다시 일어나기)"""
    before = progress.max_hp()
    progress.trinkets.append(tid)
    player.atk = progress.attack()
    grow = progress.max_hp() - before
    if grow > 0:
        player.max_hp += grow
        player.hp = min(player.max_hp, player.hp + grow)
    player.revives += trinkets.TRINKETS[tid]['stats'].get('revive', 0)
    player.air_left = int(progress.stat('air_jumps')) if player.on_ground else player.air_left


def on_hurt():
    thorns()
    if progress.has('def_30'):                         # 밀쳐내기: 주변 적을 밀고 기절
        game_world.add_object(Ring(player.x, player.y + 60, (200, 220, 255), stats_tree.PUSH_RANGE, 0.35), game_world.EFFECT)
        for e in list(enemies):
            if e is boss or not e.hittable():
                continue
            if abs(e.x - player.x) <= stats_tree.PUSH_RANGE and abs(e.y - player.y) < 220:
                e.move(stats_tree.PUSH_DIST if e.x >= player.x else -stats_tree.PUSH_DIST)
                e.sleep = max(e.sleep, stats_tree.PUSH_STUN)


def thorns():
    """가시 인형: 맞으면 주변 적에게 공격력 x2 (개수만큼)"""
    n = progress.stat('thorns')
    if not n:
        return
    game_world.add_object(Ring(player.x, player.y + 60, (255, 120, 150), trinkets.THORNS_RANGE, 0.35), game_world.EFFECT)
    for e in list(enemies):
        if e.hittable() and abs(e.x - player.x) <= trinkets.THORNS_RANGE and abs(e.y - player.y) < 220:
            damage(e, round(player.atk * trinkets.THORNS_DMG * n), player.x)


def enter_room(index, arena=False, spawn=True, layout_seed=None, mirror=False):
    for o in game_world.world[game_world.OBJECT][:]:
        if o is not player:
            game_world.remove_object(o)
    enemies.clear()

    room.load(index, arena, layout_seed, mirror)
    camera.reset(room.width, room.height)
    player.terrain = room.terrain
    player.x, player.y = room.start
    player.vy = 0.0
    player.riding = None
    player.min_x, player.max_x = 30, room.width - 30
    camera.snap(player.x, player.face_dir, player.y)
    global room_shadows
    room_shadows = 0 if (not arena and spawn) else 9    # 보스 싸움터·깬 방에는 그림자가 안 나온다
    if not arena and spawn:
        spawn_enemies()
        spawn_shadows(announce=False)            # 이미 그림자 단계면 처음부터 섞여 나온다


def spawn_enemies():
    marks = getattr(room.level, 'spawns', None)
    if marks:                                     # 고정 방: 지도에 표시한 자리
        surfs = room.terrain.surfaces(0)
        for x, y, kind in marks:
            if kind == 'shadow':                      # 그림자 자리: 단꿈이면 양, 그림자 단계면 비워 두고 spawn_shadows 가 그림자로
                if nightmare.stage >= config.SHADOW_STAGE:
                    continue
                kind = 'sheep'
            cls = Shadow if kind == 'shadow' else Sheep
            # 표시한 자리 바로 아래(같은 높이 포함)의 가장 높은 면: 공중의 그림자 자리가 양으로 바뀌어도 허공에 뜨지 않게
            below = [s for s in surfs if s[0] <= x <= s[1] and s[2] <= y + 1]
            if below:
                surface = max(below, key=lambda s: s[2])
                if cls is Sheep:
                    y = surface[2]
            else:
                surface = (x - 60, x + 60, y)
            if cls is Sheep and jelly_here():         # 2층부터: 양 자리 몇 곳은 별 해파리 (그 위 공중)
                cls, y = Jelly, y + config.JELLY['hover'] * 0.7
            e = cls(x, surface, room.terrain, nightmare, player)
            e.y = y                                   # 그림자·해파리는 표시한 높이(공중)에 그대로
            add_enemy(e)
        return
    count = random.randint(*config.ROOM_ENEMY_COUNT)
    for _ in range(count):
        kind = Jelly if jelly_here() else Sheep
        for x, surface in room.pick_spawns(1, kind.W):
            e = kind(x, surface, room.terrain, nightmare, player)
            if kind is Jelly:
                e.y += config.JELLY['hover'] * 0.7
            add_enemy(e)


def jelly_here():
    """이 자리를 별 해파리로 할까 (JELLY_FROM_FLOOR 층부터, JELLY_SHARE 확률)"""
    return floor_no >= config.JELLY_FROM_FLOOR and random.random() < config.JELLY_SHARE


def spawn_shadows(announce=True):
    """그림자 단계(뒤척임·악몽)가 되면 그 방에 바로: 지도에 표시한 그림자 자리(처음 한 번) + 단계마다 무작위 자리 몇 마리.
    새 방에 들어갈 때도 이걸로 (지금 단계까지 한꺼번에)"""
    global room_shadows
    n = 0
    while room_shadows < min(nightmare.stage, 2):
        room_shadows += 1
        if room_shadows < config.SHADOW_STAGE:
            continue
        if room_shadows == config.SHADOW_STAGE:          # 지도에 표시한 자리 (단꿈 땐 양이 서 있던 곳)
            surfs = room.terrain.surfaces(0)
            for x, y, kind in (getattr(room.level, 'spawns', None) or []):
                if kind != 'shadow':
                    continue
                below = [sf for sf in surfs if sf[0] <= x <= sf[1] and sf[2] <= y + 1]
                surface = max(below, key=lambda sf: sf[2]) if below else (x - 60, x + 60, y)
                e = Shadow(x, surface, room.terrain, nightmare, player)
                e.y = y
                add_enemy(e)
                n += 1
        want = config.SHADOW_EXTRA.get(room_shadows, 0)
        tries = 0
        while want > 0 and tries < 40:
            tries += 1
            for x, surface in room.pick_spawns(1, Shadow.W):
                if abs(x - player.x) < config.SHADOW_SAFE_DIST and abs(surface[2] - player.y) < 300:
                    continue
                add_enemy(Shadow(x, surface, room.terrain, nightmare, player))
                n += 1
                want -= 1
    if n and announce:
        hud.show('그림자가 나타났다', 1.2)


def add_enemy(e):
    if floor_no > 1:                                   # 층이 오를수록 체력이 많다
        e.MAX_HP = e.hp = round(e.MAX_HP * floor_scale() * (config.FLOOR_BOSS_EXTRA if e is boss else 1))
    if isinstance(e, Jelly):
        e.floor_no = floor_no
    enemies.append(e)
    game_world.add_object(e, game_world.OBJECT)
    game_world.add_collision_pair('player:enemy', None, e)
    game_world.add_collision_pair('attack:enemy', None, e)


# ---------- 전투 ----------
def power_mul():
    """주인공 대미지 공통 배율 (능력치 공격 10점: 체력 낮을 때, 공격 30점: 처치 뒤)"""
    m = 1.0
    if progress.has('atk_10') and player.hp <= player.max_hp * stats_tree.LOW_HP_RATIO:
        m *= stats_tree.LOW_HP_BONUS
    if player.frenzy > 0:
        m *= stats_tree.FRENZY_BONUS
    return m


def on_attack_hit(enemy):
    combo = player.attack_spec()                       # 베개별 콤보 값 (악몽 베개 3타는 훨씬 세다)
    finisher = player.combo_step == len(config.COMBO) - 1
    mul = combo['dmg'] * (progress.stat('finisher_mul') if finisher else 1.0) * power_mul()
    # 치명타 (능력치 민첩: 확률·대미지, 30점이면 3타는 늘)
    crit = random.random() < progress.stat('crit_chance') or (finisher and progress.has('agi_30'))
    if crit:
        mul *= stats_tree.CRIT_BASE_DMG + progress.stat('crit_dmg')
    damage(enemy, round(player.atk * mul), player.x, finisher, combo['knock'], crit)
    if crit and progress.has('agi_10') and enemy is not boss and enemy in enemies:   # 급소: 기절
        enemy.sleep = max(enemy.sleep, stats_tree.CRIT_STUN)


def on_finisher():
    """3타가 나갈 때 (능력치 공격 20점: 앞으로 쭉 나가는 충격파)"""
    if not progress.has('atk_20'):
        return
    game_world.add_object(Shockwave(player.x + player.face_dir * 40, player.y, player.face_dir), game_world.EFFECT)


class Shockwave:
    """바닥을 따라 앞으로 미끄러져 나가는 충격파 (pixelfx projectiles/shock-crescent). 닿는 적마다 한 번씩"""

    def __init__(self, x, y, face):
        from objects.fx_sprite import load
        self.sheet = load('effects/skills/shock_crescent')
        self.x, self.y, self.face = x, y, face
        self.t, self.hit = 0.0, set()

    def update(self):
        dt = game_framework.frame_time
        self.t += dt
        self.x += self.face * stats_tree.SHOCKWAVE_SPEED * dt
        for e in list(enemies):
            if e in self.hit or not e.hittable():
                continue
            x1, y1, x2, y2 = e.get_bb()
            if x1 - 20 <= self.x <= x2 + 20 and y1 < self.y + 110 and y2 > self.y:
                self.hit.add(e)
                damage(e, round(player.atk * stats_tree.SHOCKWAVE_DMG * power_mul()), self.x - self.face * 40)
        if room.terrain.blocked(self.x, self.y + 24):              # 벽·턱에 막히면 흩어진다
            game_world.add_object(Ring(self.x, self.y + 40, (230, 220, 255), 50, 0.25), game_world.EFFECT)
            game_world.remove_object(self)
            return
        if self.t >= stats_tree.SHOCKWAVE_TIME or not (0 < self.x < room.width):
            game_world.remove_object(self)

    def draw(self):
        from objects.fx_sprite import draw_frame
        s = self.sheet
        fade = min(1.0, (stats_tree.SHOCKWAVE_TIME - self.t) / 0.12)
        if fade < 1.0:
            s.image.opacify(max(0.0, fade))
        draw_frame(s, int(self.t * s.fps) % len(s.frames), self.x, self.y, self.face, k=2)
        if fade < 1.0:
            s.image.opacify(1.0)


def dash_hits():
    """능력치 신속 5점: 대시로 지나간 적에게 한 번씩"""
    if not progress.has('spd_5') or player.sm.cur.__name__ != 'Dash':
        return
    x1, y1, x2, y2 = player.get_bb()
    for e in list(enemies):
        if e in player.dash_hits or not e.hittable():
            continue
        ex1, ey1, ex2, ey2 = e.get_bb()
        if ex1 < x2 and ex2 > x1 and ey1 < y2 and ey2 > y1:
            player.dash_hits.add(e)
            damage(e, round(player.atk * stats_tree.DASH_HIT_DMG * power_mul()), player.x)


def on_guard(kind):
    """능력치 방어 10점(방 첫 피격 무시)·20점(층마다 버팀) 연출"""
    text = '막았다!' if kind == 'room' else '버텼다!'
    game_world.add_object(Ring(player.x, player.y + 60, (170, 210, 255), 90, 0.4), game_world.EFFECT)
    game_world.add_object(FloatText(player.x, player.y + 160, text, (170, 210, 255), 22, 0.9), game_world.EFFECT)


def damage(enemy, dmg, src_x, finisher=False, knock=0, crit=False):
    """공격·스킬 공통: 대미지, 히트스톱, 흔들림, 숫자, 처치"""
    global hitstop
    if enemy not in enemies:
        return
    enemy.sleep = 0.0                                  # 맞으면 깬다
    killed = enemy.take_hit(dmg, src_x)
    sound.play('hit')
    if killed and isinstance(enemy, Sheep):
        sound.play('sheep_die')
    if not killed and knock and enemy is not boss:      # 보스는 밀리지 않는다
        enemy.move(knock if enemy.x >= src_x else -knock)
    if finisher:
        hitstop = max(hitstop, config.HITSTOP_FINISHER)
        camera.shake(*config.SHAKE_FINISHER)
    else:
        hitstop = max(hitstop, config.HITSTOP_KILL if killed else config.HITSTOP_HIT)
        camera.shake(*(config.SHAKE_KILL if killed else config.SHAKE_HIT))
    game_world.add_object(Ring(enemy.x, enemy.y + enemy.H / 2), game_world.EFFECT)
    game_world.add_object(FloatText(enemy.x, enemy.y + enemy.H + 30, f'-{dmg}!' if crit else f'-{dmg}',
                                    (255, 240, 90) if crit else (255, 170, 120) if finisher else (255, 220, 120),
                                    26 if crit else 20), game_world.EFFECT)
    if killed:
        kill_enemy(enemy)


def kill_enemy(enemy):
    global boss, run_shards
    game_world.remove_object(enemy)
    if enemy in enemies:
        enemies.remove(enemy)
    game_world.add_object(Ring(enemy.x, enemy.y + enemy.H / 2, (255, 255, 255), 60, 0.3), game_world.EFFECT)

    if enemy is boss:
        prize = roll_item(min_rarity='rare')          # 보스는 희귀 이상 확정, 곧 깨어나니 바로 가방에
        run_items.append(prize)
        reward = config.NURUMI['reward'] * config.STAGES[3][2]
        run_shards += reward
        boss = None
        hud.show(f'누르미를 물리쳤다!  조각 +{int(reward)}  ·  {items.ITEMS[prize]["name"]} 획득', 2.5)
        boss_cleared(enemy.x)
        return

    nightmare.add(config.NIGHTMARE_PER_KILL * progress.stat('nightmare_mul'))
    if progress.has('atk_30'):                         # 사냥 본능: 처치 뒤 대미지 증가
        player.frenzy = stats_tree.FRENZY_TIME
    if player.hp < player.max_hp and random.random() < progress.stat('kill_heal_chance'):     # 장신구 (반딧불 병)
        player.hp += 1
        game_world.add_object(FloatText(player.x, player.y + 150, '+1 ♥', (255, 160, 170), 18, 0.8), game_world.EFFECT)
    if random.random() < items.DROP_CHANCE[min(nightmare.stage, 3)]:
        drop_item(roll_item(), enemy.x, enemy.y + enemy.H / 2)
    for _ in range(enemy.SHARDS):
        s = Shard(enemy.x, enemy.y + enemy.H / 2, room.terrain, player, collect_shard)
        game_world.add_object(s, game_world.OBJECT)
        game_world.add_collision_pair('player:shard', None, s)


def collect_shard(shard):
    global run_shards
    value = nightmare.shard_mult * progress.stat('shard_mul')      # 획득 시점의 단계 배율 x 장비
    sound.play('shard')
    run_shards += value
    game_world.remove_object(shard)
    game_world.add_object(FloatText(shard.x, shard.y + 20, f'+{value:.3g}', (170, 220, 255), 16, 0.5),
                          game_world.EFFECT)


# ---------- 가위눌림 / 보스 ----------
def boss_cleared(x):
    """누르미를 잡으면: 그 자리에 다음 층으로 가는 문 (보스 방이든, 게이지 100 으로 끌려온 싸움터든)"""
    global locked
    locked = False
    if node is not None:
        node.cleared = True
    floor.boss.cleared = True
    for e in enemies[:]:
        kill_enemy(e)
    room.sealed = False
    room.exit_open = True
    sound.music(sound.ROOM_BGM[floor.theme])
    x = max(200, min(room.width - 200, x))
    y = room.terrain.ground_top(x - 10, x + 10)
    room.doors = [{'dir': 'next', 'x': x, 'y': y, 'label': '다음 층', 'color': (255, 220, 140)}]



def start_sleep_paralysis():
    global locked, boss_timer
    locked = True
    player.cancel_waking()
    for e in enemies[:]:
        game_world.add_object(Ring(e.x, e.y + e.H / 2, (120, 0, 0), 50, 0.4), game_world.EFFECT)
        game_world.remove_object(e)
    enemies.clear()
    enter_room(room.index, arena=True)           # 꿈이 일그러지며 같은 테마의 넓은 싸움터로
    room.doors = []
    room.sealed = True
    room.exit_open = False
    boss_timer = config.NURUMI['spawn_delay']
    hud.show('가위눌림! 몸이 움직이지 않는다...', 2.0)


def update_boss_spawn(dt):
    global boss_timer, boss
    if not locked or boss is not None or boss_timer <= 0 or end_reason is not None:
        return
    boss_timer -= dt
    if boss_timer <= 0:
        # 플레이어 앞쪽(갈 수 있는 쪽)으로 500px 떨어진 곳에서 등장
        side = player.face_dir if 600 < player.x + player.face_dir * 500 < room.width - 600 else -player.face_dir
        x = max(300, min(room.width - 300, player.x + side * 500))
        boss = Nurumi(x, room.terrain, nightmare, player)
        sound.music('boss')
        add_enemy(boss)
        hud.show('누르미가 나타났다', 1.5)


# ---------- 종료 ----------
def request_end(reason, delay=0.0):
    global end_reason, end_timer
    if end_reason is not None:
        return
    end_reason, end_timer = reason, delay


def finish_run():
    gained = int(run_shards)
    kept = int(gained * config.DEATH_KEEP_RATIO) if end_reason == 'dead' else gained
    progress.shards += kept
    brought = [] if end_reason == 'dead' else run_items
    new_items, converted = progress.add_items(brought)
    progress.last_result = {
        'reason': end_reason, 'gained': gained, 'kept': kept,
        'rooms': rooms_cleared, 'stage': max_stage, 'total': progress.shards, 'floor': floor_no,
        'items': list(run_items), 'new_items': new_items, 'converted': converted,
    }
    from modes import result_mode
    game_framework.change_mode(result_mode)


# ---------- 장비 드롭 ----------
def roll_item(min_rarity='common'):
    order = ['common', 'rare', 'epic']
    pool = [(i, items.RARITY_WEIGHT[it['rarity']]) for i, it in items.ITEMS.items()
            if it['rarity'] != 'basic' and order.index(it['rarity']) >= order.index(min_rarity)]
    r = random.uniform(0, sum(w for _, w in pool))
    for item_id, w in pool:
        r -= w
        if r <= 0:
            return item_id
    return pool[-1][0]


def drop_item(item_id, x, y):
    d = ItemDrop(item_id, x, y, room.terrain, collect_item)
    game_world.add_object(d, game_world.OBJECT)
    game_world.add_collision_pair('player:item', None, d)


def collect_item(drop):
    sound.play('pickup')
    run_items.append(drop.item_id)
    game_world.remove_object(drop)
    it = items.ITEMS[drop.item_id]
    game_world.add_object(FloatText(drop.x, drop.y + 70, f'{it["name"]} 획득!', items.RARITY_COLORS[it['rarity']], 20, 1.2),
                          game_world.EFFECT)


# ---------- 스킬 ----------
def cast_skill(slot):
    if slot >= progress.skill_slot_count():
        return
    sid = progress.skill_slots[slot]
    if sid is None:
        hud.show('스킬이 없다 (교환소 능력치에서 해금)', 1.0)
        return
    if skill_cd[slot] > 0 or end_reason is not None:
        return
    skill_cd[slot] = items.SKILLS[sid]['cd'] * progress.stat('skill_cd_mul')
    skills.cast(sid, sys.modules[__name__])


def shield_pop():
    game_world.add_object(Ring(player.x, player.y + 60, (220, 210, 255), 70, 0.35), game_world.EFFECT)
    game_world.add_object(FloatText(player.x, player.y + 150, '꿈 방울이 막았다!', (220, 210, 255), 18, 0.9),
                          game_world.EFFECT)
