"""현실 집 배경을 층으로 나눈다 (2026-12-03): 하늘(구름 뺀) / 구름 / 그 밖(집·등대·마을·바다·땅)
구름을 흘러가게 하려고. 원본: resource/concept/house_redesign/L_village7_dots.png (640x360 도트)

    python tools/reality_layers.py
결과 (2배, 1 도트 = 2px): resource/backgrounds/reality_sky.png, reality_clouds.png, reality_beam.png, reality_fg.png
작업 확인: resource/concept/house_redesign/layers_check.png

하늘 영역 = 그림 위쪽(SKY_BOTTOM 줄 위)에서, 맨 윗줄·양옆에서 시작해 어두운 외곽선(밝기 < OUTLINE)을 넘지 않고 닿는 곳.
  등대·지붕은 짙은 외곽선으로 닫혀 있어서 안 들어간다.
구름 = 하늘 영역 중 붉은 기(r >= g - 4)가 있는 도트. 하늘은 청회색이라 g 가 r 보다 크다.
"""
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'resource/concept/house_redesign/L_village7_dots.png'
OUT = ROOT / 'resource/backgrounds'
SKY_BOTTOM = 136          # 이 줄(도트) 아래는 하늘로 보지 않는다 (먼 언덕·마을 띠는 집 쪽 층이 덮는다: 흐르는 구름 아랫단이 일자로 잘려 보이지 않게)
OUTLINE = 42              # 이보다 어두우면 외곽선 (하늘 영역이 넘지 못함)
# 집·등대 (하늘이 아닌 곳): 그림(1280x720)에서 따라 그린 윤곽. 지붕 기와·등대 돌은 외곽선이 옅어 색으로는 못 나눈다
HOUSE = [(180, 300), (180, 145), (196, 140), (196, 112), (205, 90), (210, 50), (225, 30), (252, 22), (255, 0), (272, 0), (275, 22), (300, 30),
         (312, 50), (326, 92), (326, 150), (300, 175), (350, 150), (400, 128), (450, 113), (500, 100), (560, 88),
         (575, 76), (600, 84), (650, 98), (700, 113), (750, 130), (800, 147), (850, 165), (900, 190), (950, 222),
         (978, 240), (984, 300)]
BEAM = [(310, 66), (696, 38), (696, 70), (310, 100)]      # 등대 빛줄기 (구름 위에 따로 그린다)
SEA = (966, 394, 1280, 506)                               # 바다 (그림 좌표 x1, y1, x2, y2): 물 도트만 떼어 줄마다 일렁이게


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).astype(int)
    H, W, _ = a.shape
    lum = a @ np.array([0.3, 0.59, 0.11])
    from PIL import ImageDraw
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(x / 2, y / 2) for x, y in HOUSE], fill=255)
    house = np.asarray(m) > 0
    bm = Image.new('L', (W, H), 0)
    ImageDraw.Draw(bm).polygon([(x / 2, y / 2) for x, y in BEAM], fill=255)
    beam_area = np.asarray(bm) > 0
    passable = (lum >= OUTLINE) & ~house
    passable[SKY_BOTTOM:] = False
    sky = np.zeros((H, W), bool)
    q = deque()
    for x in range(W):
        if passable[0, x]:
            q.append((0, x))
    for y in range(SKY_BOTTOM):
        for x in (0, W - 1):
            if passable[y, x]:
                q.append((y, x))
    for y, x in q:
        sky[y, x] = True
    while q:
        y, x = q.popleft()
        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= yy < H and 0 <= xx < W and passable[yy, xx] and not sky[yy, xx]:
                sky[yy, xx] = True
                q.append((yy, xx))
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    beam = sky & beam_area & (r >= g - 4)                # 빛줄기 도트 (따뜻한 색 ~ 끝으로 갈수록 흐려지는 보라)
    cloud = sky & (r >= g - 4) & ~beam
    # 구름을 뺀 하늘: 같은 줄에서 양옆 하늘색을 이어 채운다
    clean = a.copy()
    for y in range(SKY_BOTTOM):
        row_sky = sky[y] & ~cloud[y] & ~beam[y]
        xs = np.nonzero(row_sky)[0]
        if len(xs) < 2:
            continue
        holes = np.nonzero(cloud[y] | beam[y])[0]
        for c in range(3):
            clean[y, holes, c] = np.interp(holes, xs, a[y, xs, c]).round().astype(int)
    # 층 그림
    sky_img = np.zeros((H, W, 4), np.uint8)
    sky_img[..., :3] = clean
    sky_img[..., 3] = 255
    clouds = np.zeros((H, W, 4), np.uint8)
    clouds[cloud, :3] = a[cloud]
    clouds[cloud, 3] = 255
    # 좌우로 거울처럼 이어 붙여 2배 폭: 되감을 때 이음매에서 구름이 잘려 보이지 않는다
    clouds = np.concatenate([clouds, clouds[:, ::-1]], axis=1)
    beam_img = np.zeros((H, W, 4), np.uint8)
    beam_img[beam, :3] = a[beam]
    beam_img[beam, 3] = 255
    fg = np.zeros((H, W, 4), np.uint8)
    fg[..., :3] = a
    fg[..., 3] = np.where(sky, 0, 255)
    # 바다: 사각형 안의 물 도트 (청회색, 섬·나무보다 밝음). 게임이 줄마다 좌우로 조금씩 밀어 일렁이게 그린다
    x1, y1, x2, y2 = [v // 2 for v in SEA]
    box = a[y1:y2, x1:x2]
    bl = lum[y1:y2, x1:x2]
    water = (box[..., 1] >= box[..., 0] + 6) & (bl >= 58)
    sea = np.zeros(box.shape[:2] + (4,), np.uint8)
    sea[water, :3] = box[water]
    sea[water, 3] = 255
    Image.fromarray(sea).resize((sea.shape[1] * 2, sea.shape[0] * 2), Image.NEAREST).save(OUT / 'reality_sea.png')
    for name, im in (('reality_sky', sky_img), ('reality_clouds', clouds), ('reality_beam', beam_img), ('reality_fg', fg)):
        Image.fromarray(im).resize((im.shape[1] * 2, H * 2), Image.NEAREST).save(OUT / f'{name}.png')
    # 확인: 하늘 영역(파랑)·구름(분홍)을 원본 위에
    chk = a.copy()
    chk[sky & ~cloud] = (chk[sky & ~cloud] * 0.4 + np.array([60, 120, 255]) * 0.6).astype(int)
    chk[cloud] = (255, 120, 200)
    chk[beam] = (255, 230, 60)
    Image.fromarray(chk.astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST).save(
        ROOT / 'resource/concept/house_redesign/layers_check.png')
    print('하늘', int(sky.sum()), '구름', int(cloud.sum()))


if __name__ == '__main__':
    main()
