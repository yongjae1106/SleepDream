# 소리 (2026-12-03): 배경음악·효과음을 한곳에서. 파일은 resource/sound (사용자가 넣은 것)
#   music('bed')  : 배경음악 바꾸기 (같은 곡이면 그대로 계속)
#   play('swing') : 효과음 (같은 이름에 파일이 여럿이면 번갈아)
# 파일을 바꾸려면 아래 BGM / SFX 의 파일 이름만 고치면 된다. 없는 파일은 조용히 건너뛴다.
import os
import random

import config

DIR = os.path.join(config.RESOURCE_DIR, 'sound')

BGM = {
    'title': '[free] liminal space type beat nostalgic place.mp3',      # (임시 배정)
    'bed': 'bed.mp3',                                                    # 현실 집
    'cloud': 'cloudgarden.mp3',                                          # 구름 정원
    'star': 'Star Library.mp3',                                          # 별빛 도서관
    'clock': '✦ free ambient yung lean x no drums type beat castle.mp3',  # 시계탑 복도 (임시 배정)
    'water': '✦ free sad ambient indie type beat dreams of memories.mp3',  # 물 위의 침실 (임시 배정)
    'boss': 'nurumi.mp3',                                                # 누르미
}
# 꿈 방 테마 (objects/room.py ROOMS 순서) -> 배경음악
ROOM_BGM = ['cloud', 'star', 'clock', 'water']

SFX = {
    'swing': ['swosch 1.wav'],                       # 베개 휘두르기 1·2타
    'swing3': ['swosch 2.wav'],                      # 3타 마무리 (악몽 베개 3타는 press)
    'press': ['nightmare attack thump.wav'],          # 악몽 베개 3타 짓누르기
    'jump': ['jump1.wav'],                           # 뛰어오를 때
    'land': ['jump2.wav'],                           # 착지할 때
    'dash': ['dash.wav'],                            # 대시
    'bounce': ['Jump set.wav'],                      # 점프대(튕김 발판)
    'hurt': ['hurt.wav'],                            # 주인공이 맞음
    'hit': ['hit.wav'],                              # 적을 맞힘
    'shard': ['Shared.wav'],                         # 꿈 조각 줍기, 보상 상자 열리는 순간
    'pickup': ['Pick Up.wav'],                       # 장신구·장비 획득 (상자에서 장신구가 떠오를 때, 떨어진 장비 줍기)
    'fail': ['fail.wav'],                            # 교환소: 조각 부족·최대 레벨
    'sheep_attack': ['monster/sheep attack.wav'],    # 양 돌진 준비
    'sheep_die': ['monster/sheep death2.wav'],       # 양이 쓰러짐
    'step': ['Step 1.wav', 'Step 2.wav'],             # 발소리
    'lance': ['Lasers.wav'],                          # 꿈빛 화살
    'star_fall': ['Skill Starfall attack.wav'],       # 별똥별: 별 하나가 위에서 떨어지기 시작
    'star_land': ['Skill Starfall Drop.wav'],         # 별똥별: 별이 바닥에 닿음
    'star_hit': ['Skill Star hit.wav'],               # 별똥별: 적이 맞음
    'equip': ['cloth6.wav'],                          # 교환소에서 장비를 골라 입음
    'select': ['Select 1.wav'],                       # 메뉴 이동
    'confirm': ['Select 2.wav'],                      # 메뉴 결정 (구매·해금·시작)
    'pause': ['Pause.wav'],
    'jelly_shoot': ['Skill Starfall attack.wav'],      # 별 해파리가 별 탄을 쏨 (임시: 별똥별 소리를 작게)
}
# 효과음 크기 (0~128)
VOLUME = {'step': 40, 'star_fall': 70, 'star_land': 80, 'star_hit': 90, 'swing': 90, 'swing3': 90, 'jump': 70, 'land': 70, 'shard': 60, 'hit': 90, 'sheep_attack': 70, 'jelly_shoot': 40}
MUSIC_VOLUME = 64

_wav = {}
_turn = {}
_music = None
_music_name = None


def _load_wav(fname, vol):
    from pico2d import load_wav
    key = (fname, vol)
    if key not in _wav:
        path = os.path.join(DIR, fname)
        if not os.path.exists(path):
            _wav[key] = None
        else:
            w = load_wav(path)
            w.set_volume(vol)
            _wav[key] = w
    return _wav[key]


def play(name, volume=None):
    files = SFX.get(name)
    if not files:
        return
    i = _turn.get(name, random.randrange(len(files)))
    _turn[name] = (i + 1) % len(files)
    try:
        w = _load_wav(files[i], volume if volume is not None else VOLUME.get(name, 100))
        if w is not None:
            w.play()
    except Exception:
        pass                                    # 소리 장치가 없어도 게임은 계속


def music(name):
    """배경음악 바꾸기. 같은 곡이 이미 나오고 있으면 그대로. None 이면 멈춤"""
    global _music, _music_name
    if name == _music_name:
        return
    _music_name = name
    try:
        if _music is not None:
            _music.stop()
        _music = None
        fname = BGM.get(name) if name else None
        if not fname or not os.path.exists(os.path.join(DIR, 'BGM', fname)):
            return
        from pico2d import load_music
        _music = load_music(os.path.join(DIR, 'BGM', fname))
        _music.set_volume(MUSIC_VOLUME)
        _music.repeat_play()
    except Exception:
        _music = None
