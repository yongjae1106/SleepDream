# 스킬 4종 (현실 상점에서 해금, A·S 칸에 장착) — 이펙트는 pixelfx 시트 (resource/effects/skills, recipe.json)
#   꿈빛 화살: 앞으로 날아가 첫 적에 명중
#   자장가:   주변 적을 재운다 (적은 멈추고, 부딪혀도 다치지 않음)
#   꿈 방울:  다음 피격 한 번을 막는다
#   별똥별:   앞쪽에 별이 두 번 쏟아진다
import camera
import config
import game_framework
import game_world
from objects.effect import FloatText, Ring
from objects.fx_sprite import FxSprite, load as load_fx

K = 2          # pixelfx 1px 도트 -> 게임 2px 도트


def draw_sheet_frame(sheet, i, x, y, face=1, k=K):
    """시트의 i 번째 프레임을 pivot 이 월드 좌표 (x, y) 에 오도록 그린다"""
    fx, fy = sheet.frames[i % len(sheet.frames)]
    left, bottom = fx, sheet.sheet_h - fy - sheet.h
    cx = x - camera.offset + face * (sheet.w / 2 - sheet.pivot[0]) * k
    cy = y + (sheet.pivot[1] - sheet.h / 2) * k - camera.offset_y
    if face >= 0:
        sheet.image.clip_draw(left, bottom, sheet.w, sheet.h, cx, cy, sheet.w * k, sheet.h * k)
    else:
        sheet.image.clip_composite_draw(left, bottom, sheet.w, sheet.h, 0, 'h', cx, cy, sheet.w * k, sheet.h * k)


class FxLoop:
    """반복 이펙트를 대상에 붙여서, alive() 가 False 가 될 때까지 그린다"""

    def __init__(self, name, target, alive, dy=0):
        self.sheet = load_fx(name)
        self.target, self.alive, self.dy = target, alive, dy
        self.t = 0.0

    def update(self):
        self.t += game_framework.frame_time
        if not self.alive():
            game_world.remove_object(self)

    def draw(self):
        s = self.sheet
        draw_sheet_frame(s, int(self.t * s.fps), self.target.x, self.target.y + self.dy)


# ---------- 꿈빛 화살 ----------
class Lance:
    def __init__(self, ctx, x, y, face):
        self.ctx, self.x, self.y, self.face = ctx, x, y, face
        self.sheet = load_fx('effects/skills/lance')
        self.t, self.travel = 0.0, 0.0

    def update(self):
        dt = game_framework.frame_time
        self.t += dt
        d = config.LANCE_SPEED * dt
        self.x += self.face * d
        self.travel += d
        tip = self.x
        for e in list(self.ctx.enemies):
            if not e.hittable():
                continue
            x1, y1, x2, y2 = e.get_bb()
            if x1 - 10 <= tip <= x2 + 10 and y1 - 20 <= self.y <= y2 + 20:
                self.ctx.damage(e, round(self.ctx.player.atk * config.LANCE_DMG), self.x - self.face * 50)
                game_world.add_object(Ring(tip, self.y, (220, 210, 255), 40, 0.25), game_world.EFFECT)
                game_world.remove_object(self)
                return
        if self.travel > config.LANCE_RANGE:
            game_world.remove_object(self)

    def draw(self):
        draw_sheet_frame(self.sheet, int(self.t * self.sheet.fps), self.x, self.y, self.face)    # pivot = 화살촉


# ---------- 별똥별 ----------
class Starfall:
    """이펙트(별이 떨어지는 그림)와 대미지 타이밍(별이 닿는 순간 두 번)"""

    def __init__(self, ctx, x):
        self.ctx, self.x = ctx, x
        self.t = 0.0
        self.hits = list(config.STARFALL_HIT_TIMES)

    def update(self):
        self.t += game_framework.frame_time
        while self.hits and self.t >= self.hits[0]:
            self.hits.pop(0)
            for e in list(self.ctx.enemies):
                if e.hittable() and abs(e.x - self.x) <= config.STARFALL_HALF_W and e.y < self.ctx.player.y + 400:
                    self.ctx.damage(e, round(self.ctx.player.atk * config.STARFALL_DMG), self.x)
        if not self.hits:
            game_world.remove_object(self)

    def draw(self):
        pass


def cast(skill_id, ctx):
    """ctx: player, enemies, boss, damage(enemy, dmg, src_x), hud"""
    p = ctx.player
    if skill_id == 'lance':
        game_world.add_object(Lance(ctx, p.x + p.face_dir * 40, p.y + 64, p.face_dir), game_world.EFFECT)
    elif skill_id == 'lullaby':
        game_world.add_object(FxSprite('effects/skills/lullaby', p.x, p.y + 10, 1, scale=K), game_world.EFFECT)
        n = 0
        for e in ctx.enemies:
            if abs(e.x - p.x) <= config.LULLABY_RANGE and abs(e.y - p.y) <= 260:
                was_awake = not e.asleep
                e.sleep = config.LULLABY_BOSS if e is ctx.boss else config.LULLABY_TIME
                if was_awake:
                    game_world.add_object(FxLoop('effects/skills/sleep', e, lambda e=e: e.asleep and e in ctx.enemies,
                                                 dy=e.H - 20), game_world.EFFECT)
                n += 1
        game_world.add_object(FloatText(p.x, p.y + 170, f'자장가 · {n}마리 잠듦' if n else '자장가',
                                        (210, 200, 255), 18, 0.8), game_world.EFFECT)
    elif skill_id == 'bubble':
        new = p.shield <= 0
        p.shield = config.BUBBLE_TIME
        if new:
            game_world.add_object(FxLoop('effects/skills/bubble', p, lambda: p.shield > 0, dy=-6), game_world.EFFECT)
    elif skill_id == 'starfall':
        x = p.x + p.face_dir * config.STARFALL_AHEAD
        game_world.add_object(FxSprite('effects/skills/starfall', x, p.y, 1, scale=K), game_world.EFFECT)
        game_world.add_object(Starfall(ctx, x), game_world.EFFECT)
