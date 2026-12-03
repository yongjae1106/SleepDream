"""능력치 카드 (2026-12-03): PixelLab create_ui_asset 카드 5장의 영어 이름표 글자를 지우고 resource/ui/tree/<id>_card.png 로.
원본: resource/concept/tree_cards/<id>.png (192x344). 이름표 글자 칸은 손으로 잡은 상자, 밝은 글자 점을 이름표 바탕색으로 메움.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'resource/concept/tree_cards'
OUT = ROOT / 'resource/concept/tree_cards/clean'   # (예전 PixelLab 판, 게임은 tree_cards_codex.py 결과를 씀)
# 글자 상자 (x0, y0, x1, y1) — 이름표 판 안쪽
BOX = {'atk': (64, 97, 128, 114), 'agi': (64, 89, 128, 104), 'spd': (60, 71, 131, 89),
       'mag': (68, 67, 124, 83), 'def': (79, 52, 113, 62)}
SIDE = 5   # 줄마다 상자 양옆 SIDE 점에서 가장 흔한 색으로 그 줄을 메움


def clean(tid):
    a = np.asarray(Image.open(SRC / f'{tid}.png').convert('RGBA')).copy()
    x0, y0, x1, y1 = BOX[tid]
    for y in range(y0, y1):
        side = np.concatenate([a[y, x0 - SIDE:x0, :3], a[y, x1:x1 + SIDE, :3]])
        cols, cnt = np.unique(side, axis=0, return_counts=True)
        a[y, x0:x1, :3] = cols[cnt.argmax()]
    Image.fromarray(a).save(OUT / f'{tid}_card.png')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for t in BOX:
        clean(t)
    ims = [Image.open(OUT / f'{t}_card.png') for t in BOX]
    W = Image.new('RGBA', (196 * 5, 344), (40, 40, 40, 255))
    for i, im in enumerate(ims):
        W.paste(im, (i * 196, 0), im)
    W.resize((W.width * 2, W.height * 2), Image.NEAREST).save(SRC / 'clean_preview.png')
