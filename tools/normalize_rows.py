"""캐릭터 상태 줄(생성 원본)을 캐릭터별 '기준 블록 크기'의 완전한 격자로 정규화해 sprite-gen 에 넘긴다.

sprite-gen 가상환경 파이썬으로 실행:
    %SPRITE_GEN_ROOT%/.venv/Scripts/python.exe tools/normalize_rows.py

왜 필요한가
- 생성 모델은 줄마다 도트 블록 크기를 다르게 그린다(주인공: 대기 9.4px, 달리기 6.6px, 대시 11px ...).
  기준 블록 크기 지시를 넣어 다시 생성해도 대부분 따르지 않았다.
- sprite-gen extract 의 격자 검출은 이런 불규칙한 원본에서 자주 실패(피치 1.0)하고, 그러면 칸 크기 제한에 걸려
  비정수 축소가 일어나 얼굴·외곽선이 깨진다.

처리
- raw_gen/<state>.png(생성 원본)마다 그 줄의 실제 블록 크기를 sprite-gen estimate_pixel_grid_runlen 으로 재고,
  그 피치로 sprite-gen grid_snap_downscale(+_best_phase) -> 논리 해상도(원본 블록 1개 = 1칸, 1:1)
  -> 정확히 BLOCK px 블록으로 nearest 확대 -> raw/<state>.png
- 모델이 줄마다 블록 크기를 다르게 그려도 캐릭터 키는 블록 개수로 세면 거의 일정하다(주인공 61~69블록).
  그래서 줄마다 자기 블록 크기로 복원하면 도트가 깨지지 않고 크기도 맞는다.
- 블록 크기를 잴 수 없는 줄(측정값 1.0)만 캐릭터 기본값(PITCH)을 쓴다.
- 크기 보정: 블록 수도 줄마다 조금씩 달라서(주인공 대시 46블록, 달리기 69블록) 캐릭터 크기를 한 번 더 맞춘다.
  - 주인공: 노란 수면모자 면적은 자세와 무관하게 일정 -> 줄마다 모자 면적이 대기 줄과 같아지는 블록 크기를 쓴다.
  - 그림자·누르미: 자세 변화가 커서 면적 기준이 안 맞음 -> 미리보기로 정한 줄별 배율 SCALE (원본 블록 / 배율 = 복원 피치).
    배율 > 1 이면 원본 블록 하나가 1~2칸이 되어 커진다(디테일 손실 없음).
- 이후 sprite-gen extract(pixel_unfake)는 완전한 격자를 확실히 검출해 1:1 로 복원한다.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from sprite_gen.frames import extract as ex

ROOT = Path(__file__).resolve().parent.parent
BLOCK = 8                     # 정규화한 원본의 블록 크기 (sprite-gen 이 검출하기 쉬운 정수)
# 블록 크기를 잴 수 없는 줄에 쓰는 캐릭터별 기본값 = 가장 깔끔한 줄의 실측 피치
PITCH = {'player': 9.41, 'sheep': 9.91, 'shadow': 9.08, 'nurumi': 6.13}
# 줄별 크기 배율 (그림자·누르미). 누르미는 보스다운 크기(키 약 180px, 주인공의 약 1.45배)를 위해 전체 1.6배
SCALE = {
    ('shadow', 'chase'): 1.25, ('shadow', 'hurt'): 0.74,
    ('nurumi', 'float'): 1.6, ('nurumi', 'warn'): 1.6, ('nurumi', 'fall'): 1.6 * 1.2,
    ('nurumi', 'land'): 1.6, ('nurumi', 'hurt'): 1.6 / 1.7,
}
STATES = {
    'player': ['idle', 'run', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead'],
    'sheep': ['walk', 'windup', 'charge', 'tired', 'hurt'],
    'shadow': ['hide', 'chase', 'vanish', 'hurt'],
    'nurumi': ['float', 'warn', 'fall', 'land', 'hurt'],
}


def row_pitch(im, default):
    px, py = ex.estimate_pixel_grid_runlen(im)
    vals = [v for v in (px, py) if v > 1.5]
    return (sum(vals) / len(vals), 'measured') if vals else (default, 'default')


def cap_size(im, frames):
    """주인공 노란 수면모자의 프레임당 면적의 제곱근 (= 그려진 크기에 비례)"""
    a = np.asarray(im).astype(float)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    yellow = (al > 128) & (r > 190) & (g > 140) & (b < 120) & (r - b > 90)
    return (yellow.sum() / frames) ** 0.5


def load(src):
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im).copy()
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    return Image.fromarray(a)


def normalize(src, default, name, state, frames, ref_cap):
    im = load(src)
    if name == 'player':
        pitch, how = default * cap_size(im, frames) / ref_cap, 'cap-size'
    else:
        pitch, how = row_pitch(im, default)
        if (name, state) in SCALE:
            pitch, how = pitch / SCALE[(name, state)], how + f' /{SCALE[(name, state)]:.2f}'
    phase = ex._best_phase(im, (pitch, pitch))
    logical = ex.grid_snap_downscale(im, (pitch, pitch), phase=phase)
    return logical.resize((logical.width * BLOCK, logical.height * BLOCK), Image.NEAREST), logical.size, pitch, how


if __name__ == '__main__':
    import json
    for name, states in STATES.items():
        run = ROOT / 'resource' / 'sprites' / name / 'run'
        (run / 'raw_gen').mkdir(exist_ok=True)
        req = json.loads((run / 'sprite-request.json').read_text(encoding='utf-8'))
        nframes = {s: v['frames'] for s, v in req['states'].items()}
        for s in states:
            gen = run / 'raw_gen' / f'{s}.png'
            if not gen.exists():                          # 처음 한 번: 생성 원본을 raw_gen 으로 보관
                (run / 'raw' / f'{s}.png').replace(gen)
        ref_cap = cap_size(load(run / 'raw_gen' / 'idle.png'), nframes['idle']) if name == 'player' else None
        for s in states:
            gen = run / 'raw_gen' / f'{s}.png'
            out, size, pitch, how = normalize(gen, PITCH[name], name, s, nframes[s], ref_cap)
            out.save(run / 'raw' / f'{s}.png')
            print(f'{name}/{s}: pitch {pitch:.2f} ({how}) -> logical {size}')
