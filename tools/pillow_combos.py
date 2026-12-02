"""세트 x 베개 전 조합을 차례로 만든다 (2026-12-02). 잠옷 세트와 베개를 따로 골라도 어느 조합이든 그림이 있게.

    python tools/pillow_combos.py            # 남은 조합 전부 (이미 된 동작은 건너뜀), 조합 하나 끝날 때마다 커밋
    python tools/pillow_combos.py basic      # 기본 세트 프레임 폴더만 만들기

조합 하나 = 달리기(first_pillow_test.py WHOLE=1) + 나머지 7 동작(first_pillow_all.py).
기본 세트(basic)는 처음 그림(player.png)을 다른 세트와 같은 자리·크기로 잘라 resource/concept/first_set_test/basic/ 에 둔다.
Codex 사용 한도 등으로 실패하면 30 분 기다렸다가 다시 (최대 12 번).
깃털 베개 = 지금 그림의 흰 베개라 따로 안 만든다.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / 'tools'
SETS = ['mint', 'night', 'wool', 'fruit', 'basic']
PILLOWS = ['buckwheat', 'cloud', 'monster', 'nightmare']
STATES = ['idle', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']
PT = ROOT / 'resource/concept/first_pillow_test'


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def make_basic():
    """처음 그림을 세트 결과와 같은 자리·크기로 잘라 basic 세트 폴더로"""
    os.environ['SET'] = 'basic'
    sys.path.insert(0, str(TOOLS))
    import first_outfit_test as fo
    import first_set_test as fs  # noqa: F401  (격자 크기 바꿈)
    import first_set_all as fa
    d = ROOT / 'resource/concept/first_set_test/basic'
    d.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(fo.frames()):
        Image.fromarray(f).save(d / f'run{i}.png')
    for st in STATES:
        g = fa.geom(st)
        (d / st).mkdir(exist_ok=True)
        for k, f in enumerate(fa.frames(st, g)):
            Image.fromarray(f).save(d / st / f'{st}{k}.png')
    log('basic 세트 프레임', d)


def design(pillow):
    if not (PT / pillow / 'design.png').exists():
        env = dict(os.environ, PILLOW=pillow, PYTHONIOENCODING='utf-8')
        subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "tools"); import first_pillow_test as t; '
                        't.WORK.mkdir(parents=True, exist_ok=True); t.design()'], cwd=ROOT, env=env, check=True)


def run(args, env):
    for attempt in range(12):
        r = subprocess.run([sys.executable] + args, cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        out = (r.stdout + r.stderr).strip()
        if r.returncode == 0:
            if out:
                log('  ', out.splitlines()[-1][:160])
            return
        log('  실패', r.returncode, out[-300:].replace('\n', ' | '))
        log('  30 분 뒤 다시', attempt + 1)
        time.sleep(1800)
    raise SystemExit('계속 실패해서 멈춤')


def combo(st, pillow):
    w = PT / pillow / f'whole_{st}'
    done = (w / 'compare.png').exists() and all((w / m / 'compare.png').exists() for m in STATES)
    if done:
        return False
    log(f'== {st} + {pillow}')
    design(pillow)
    env = dict(os.environ, SET=st, BASE=st, PILLOW=pillow, WHOLE='1', PYTHONIOENCODING='utf-8')
    if not (w / 'compare.png').exists():
        run([str(TOOLS / 'first_pillow_test.py'), 'ref', 'gen', 'read'], env)
    for m in STATES:
        if (w / m / 'compare.png').exists():
            continue
        if not (w / m / 'ref.png').exists():
            run([str(TOOLS / 'first_pillow_all.py'), 'ref', m], env)
        run([str(TOOLS / 'first_pillow_all.py'), 'gen', m], env)
        run([str(TOOLS / 'first_pillow_all.py'), 'read', m], env)
        log('  ', m, '끝')
    return True


def commit(st, pillow):
    paths = [str(PT / pillow / f'whole_{st}'), str(PT / pillow / 'design.png')]
    if st == 'basic':
        paths.append(str(ROOT / 'resource/concept/first_set_test/basic'))
    subprocess.run(['git', 'add'] + paths, cwd=ROOT)
    msg = f'베개 조합: {st} 세트 + {pillow} 베개 8 동작 (세트 프레임 위에 Codex 로 베개만 바꿔 통째로)\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'
    r = subprocess.run(['git', 'commit', '-q', '-m', msg], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    log('  커밋', 'ok' if r.returncode == 0 else r.stdout + r.stderr)


if __name__ == '__main__':
    if not (ROOT / 'resource/concept/first_set_test/basic/dead/dead3.png').exists():
        make_basic()
    if sys.argv[1:] == ['basic']:
        raise SystemExit
    for st in SETS:
        for pillow in PILLOWS:
            if combo(st, pillow):
                commit(st, pillow)
    log('전 조합 끝')
