# 이벤트 기반 상태 머신 (LEC12 방식)
# 이벤트는 (종류, 값) 튜플: ('INPUT', sdl_event), ('MOVE', dir), ('DONE', 0) ...
from sdl2 import SDL_KEYDOWN, SDL_KEYUP, SDLK_SPACE, SDLK_x, SDLK_z


def _key(type_, key):
    def check(e):
        return e[0] == 'INPUT' and e[1].type == type_ and e[1].key == key
    return check


def signal(name):
    def check(e):
        return e[0] == name
    return check


z_down = _key(SDL_KEYDOWN, SDLK_z)
x_down = _key(SDL_KEYDOWN, SDLK_x)
space_down = _key(SDL_KEYDOWN, SDLK_SPACE)
space_up = _key(SDL_KEYUP, SDLK_SPACE)


def move_start(e):
    return e[0] == 'MOVE' and e[1] != 0


def move_stop(e):
    return e[0] == 'MOVE' and e[1] == 0


done = signal('DONE')        # 공격/대시/경직 종료
hit = signal('HIT')
hp_zero = signal('HP_ZERO')
reset = signal('RESET')      # 일시정지 등으로 입력 초기화


class StateMachine:
    def __init__(self, owner, start, rules):
        self.owner = owner
        self.cur = start
        self.rules = rules
        self.cur.enter(owner, ('START', 0))

    def handle_event(self, e):
        for check, next_state in self.rules.get(self.cur, {}).items():
            if check(e):
                self.cur.exit(self.owner, e)
                self.cur = next_state
                self.cur.enter(self.owner, e)
                return True
        return False

    def update(self):
        self.cur.do(self.owner)

    def draw(self):
        self.cur.draw(self.owner)
