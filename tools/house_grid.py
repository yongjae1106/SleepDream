"""집 배경 시안을 게임 도트 격자(640x360 칸, 1 칸 = 2px)로 읽고, 주인공을 세워 크기를 본다 (2026-12-03).

    <sprite-gen venv python> tools/house_grid.py <시안.png> [바닥 y(1280x720 기준) ...]

결과: <이름>_dots.png (640x360), <이름>_grid.png (1280x720, 격자 맞춤), <이름>_check.png (주인공 세워 본 것)
"""
import json
import sys
from pathlib import Path

from PIL import Image
from sprite_gen.frames import extract as ex

ROOT = Path(__file__).resolve().parent.parent


def main(path, floors):
    p = Path(path)
    src = Image.open(p).convert('RGBA')
    pitch = (src.width / 640, src.height / 360)
    lg = ex.grid_snap_downscale(src, pitch, phase=ex._best_phase(src, pitch)).convert('RGB')
    lg = lg.crop((0, 0, 640, 360))                       # 위상 때문에 한 칸 더 나오면 잘라냄
    lg.save(p.with_name(p.stem + '_dots.png'))
    big = lg.resize((1280, 720), Image.NEAREST)
    big.save(p.with_name(p.stem + '_grid.png'))
    L = json.loads((ROOT / 'resource/player/player.json').read_text(encoding='utf-8'))
    sh = Image.open(ROOT / 'resource/player/player.png').convert('RGBA')
    x, y, w, h = L['states']['idle']['cells'][0]
    f = sh.crop((x, y, x + w, y + h))
    chk = big.convert('RGBA')
    for k, fy in enumerate(floors):
        for cx in (420 + 260 * (k % 2), 820 - 200 * (k % 2)):
            chk.alpha_composite(f, (cx - w // 2, fy - (h - L['baseline'])))
    chk.save(p.with_name(p.stem + '_check.png'))
    print(lg.size)


if __name__ == '__main__':
    main(sys.argv[1], [int(v) for v in sys.argv[2:]])
