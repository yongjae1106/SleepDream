# 꿈 모드: 방 돌파, 악몽 게이지, 가위눌림 보스전
import random

from pico2d import clear_canvas, get_events, update_canvas
from sdl2 import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE

import camera
import config
import game_framework
import game_world
import progress
from objects.effect import FloatText, Ring
from objects.nightmare import Nightmare, NightmareFilter
from objects.nurumi import Nurumi
from objects.player import AttackBox, Player
from objects.room import ROOMS, Room
from objects.shadow import Shadow
from objects.shard import Shard
from objects.sheep import Sheep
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
locked = False          # 가위눌림 (출구 봉쇄, 깨어나기 불가)
boss_timer = 0.0
end_reason = None       # 'wake' / 'boss' / 'dead'
end_timer = 0.0
hitstop = 0.0          # 남은 히트스톱 시간: 이 동안 게임 전체가 멈춘다


# ---------- 모드 인터페이스 ----------
def init():
    global player, attack_box, room, nightmare, hud, enemies, boss
    global run_shards, rooms_cleared, max_stage, locked, boss_timer, end_reason, end_timer, hitstop

    game_world.clear()
    enemies = []
    boss = None
    run_shards, rooms_cleared, max_stage = 0.0, 0, 0
    locked, boss_timer = False, 0.0
    end_reason, end_timer = None, 0.0
    hitstop = 0.0

    nightmare = Nightmare()
    room = Room()
    player = Player(combat=True)
    player.max_hp = player.hp = progress.max_hp()
    player.atk = progress.attack()
    player.can_wake = lambda: not locked and end_reason is None
    player.on_wake = lambda: request_end('wake')
    player.on_dead = lambda: request_end('dead')
    attack_box = AttackBox(player, on_attack_hit)
    hud = HUD(player, nightmare)

    game_world.add_object(room, game_world.BACKGROUND)
    game_world.add_object(player, game_world.OBJECT)
    game_world.add_object(attack_box, game_world.EFFECT)
    game_world.add_object(NightmareFilter(nightmare), game_world.EFFECT)
    game_world.add_object(hud, game_world.UI)

    game_world.add_collision_pair('player:enemy', player, None)
    game_world.add_collision_pair('attack:enemy', attack_box, None)
    game_world.add_collision_pair('player:shard', player, None)

    enter_room(random.randrange(len(ROOMS)))
    hud.show('꿈속으로...', 1.5)


def finish():
    global player, attack_box, room, nightmare, hud, boss
    game_world.clear()
    enemies.clear()
    player = attack_box = room = nightmare = hud = boss = None


def pause():
    player.reset_input()


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            from modes import pause_mode
            game_framework.push_mode(pause_mode)
            return
        player.handle_event(event)


def update():
    global max_stage, end_timer, rooms_cleared, hitstop

    dt = game_framework.frame_time
    camera.update_shake(dt)
    if hitstop > 0:                       # 히트스톱: 주인공·적·이펙트 모두 멈춤 (흔들림만 진행)
        hitstop -= dt
        return

    game_world.update()
    game_world.handle_collisions()

    if end_reason is None and not player.is_dead:
        nightmare.add(config.NIGHTMARE_PER_SEC * dt)
    max_stage = max(max_stage, nightmare.stage)

    if nightmare.stage == 3 and not locked:
        start_sleep_paralysis()
    update_boss_spawn(dt)

    if not locked and not room.exit_open and not enemies:
        room.exit_open = True
        hud.show('출구가 열렸다 →', 1.2)
    if room.exit_open and not locked and player.x >= room.exit_trigger_x:
        rooms_cleared += 1
        enter_room(random.choice([i for i in range(len(ROOMS)) if i != room.index]))

    hud.shards = run_shards
    hud.room_name = room.name
    hud.rooms_cleared = rooms_cleared
    hud.boss = boss
    hud.enemies = enemies
    hud.world_w = room.width
    hud.exit_open = room.exit_open

    camera.follow(player.x, player.face_dir, dt)

    if end_reason is not None:
        end_timer -= dt
        if end_timer <= 0:
            finish_run()


def render():
    clear_canvas()
    game_world.render()
    update_canvas()


# ---------- 방 ----------
def enter_room(index):
    for o in game_world.world[game_world.OBJECT][:]:
        if o is not player:
            game_world.remove_object(o)
    enemies.clear()

    room.load(index)
    camera.reset(room.width)
    player.terrain = room.terrain
    player.x, player.y, player.vy = 90, room.floor_y, 0.0
    player.min_x, player.max_x = 30, room.width - 30
    camera.snap(player.x, player.face_dir)
    spawn_enemies()


def spawn_enemies():
    count = random.randint(*config.ROOM_ENEMY_COUNT)
    for x in room.spawn_points(count):
        kind = Sheep
        if nightmare.stage >= 2 and random.random() < config.SHADOW_RATIO:
            kind = Shadow
        surface = room.spawn_surface(x, kind.W)
        add_enemy(kind(x, surface, room.terrain, nightmare, player))


def add_enemy(e):
    enemies.append(e)
    game_world.add_object(e, game_world.OBJECT)
    game_world.add_collision_pair('player:enemy', None, e)
    game_world.add_collision_pair('attack:enemy', None, e)


# ---------- 전투 ----------
def on_attack_hit(enemy):
    global hitstop
    combo = config.COMBO[player.combo_step]
    finisher = player.combo_step == len(config.COMBO) - 1
    dmg = round(player.atk * combo['dmg'])
    killed = enemy.take_hit(dmg, player.x)
    if not killed and combo['knock'] and enemy is not boss:      # 보스는 밀리지 않는다
        enemy.move(combo['knock'] if enemy.x >= player.x else -combo['knock'])
    if finisher:
        hitstop = max(hitstop, config.HITSTOP_FINISHER)
        camera.shake(*config.SHAKE_FINISHER)
    else:
        hitstop = max(hitstop, config.HITSTOP_KILL if killed else config.HITSTOP_HIT)
        camera.shake(*(config.SHAKE_KILL if killed else config.SHAKE_HIT))
    game_world.add_object(Ring(enemy.x, enemy.y + enemy.H / 2), game_world.EFFECT)
    game_world.add_object(FloatText(enemy.x, enemy.y + enemy.H + 30, f'-{dmg}',
                                    (255, 170, 120) if finisher else (255, 220, 120)), game_world.EFFECT)
    if killed:
        kill_enemy(enemy)


def kill_enemy(enemy):
    global boss, run_shards
    game_world.remove_object(enemy)
    if enemy in enemies:
        enemies.remove(enemy)
    game_world.add_object(Ring(enemy.x, enemy.y + enemy.H / 2, (255, 255, 255), 60, 0.3), game_world.EFFECT)

    if enemy is boss:
        reward = config.NURUMI['reward'] * config.STAGES[3][2]
        run_shards += reward
        boss = None
        hud.show(f'누르미를 물리쳤다!  조각 +{int(reward)}', 2.5)
        request_end('boss', 2.5)
        return

    nightmare.add(config.NIGHTMARE_PER_KILL)
    for _ in range(enemy.SHARDS):
        s = Shard(enemy.x, enemy.y + enemy.H / 2, room.terrain, player, collect_shard)
        game_world.add_object(s, game_world.OBJECT)
        game_world.add_collision_pair('player:shard', None, s)


def collect_shard(shard):
    global run_shards
    value = nightmare.shard_mult      # 획득 시점의 단계 배율
    run_shards += value
    game_world.remove_object(shard)
    game_world.add_object(FloatText(shard.x, shard.y + 20, f'+{value:g}', (170, 220, 255), 16, 0.5),
                          game_world.EFFECT)


# ---------- 가위눌림 / 보스 ----------
def start_sleep_paralysis():
    global locked, boss_timer
    locked = True
    room.sealed = True
    room.exit_open = False
    player.cancel_waking()
    for e in enemies[:]:
        game_world.add_object(Ring(e.x, e.y + e.H / 2, (120, 0, 0), 50, 0.4), game_world.EFFECT)
        game_world.remove_object(e)
    enemies.clear()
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
    progress.last_result = {
        'reason': end_reason, 'gained': gained, 'kept': kept,
        'rooms': rooms_cleared, 'stage': max_stage, 'total': progress.shards,
    }
    from modes import result_mode
    game_framework.change_mode(result_mode)
