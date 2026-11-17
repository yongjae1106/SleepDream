"""타이틀 로고(resource/title/Title.png)를 게임 도트(2px)로 맞춘다.

    (sprite-gen 패키지가 import 되는 파이썬)  python tools/build_title.py

원본은 약 3.7px 블록의 도트 그림이라, 실측 격자(560x202, 복원 오차가 가장 낮음)로 1:1 복원 후 2배 nearest
-> resource/title/logo.png (약 1120x404). 다른 리소스와 같은 2px 도트.
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_tools import snap_declared  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GRID = (560, 202)

if __name__ == '__main__':
    out = snap_declared(Image.open(ROOT / 'resource' / 'title' / 'Title.png'), *GRID)
    out.save(ROOT / 'resource' / 'title' / 'logo.png')
    print('logo', out.size)
