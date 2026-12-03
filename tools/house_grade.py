"""집 그림 색을 사용자 색감 참고(color_ref1-3: 어둡고 탁한 청회·보라, 주황 불빛만 밝게)에 맞춰 누른다 (2026-12-03).
모양은 그대로 두고 색만 바꾼다 (판정 좌표가 그림과 어긋나지 않게).
    python tools/house_grade.py <in_dots.png> <out.png>   (out = 1280x720, 2배)
"""
import sys

import numpy as np
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert('RGB')).astype(float) / 255
hsv = np.asarray(Image.open(src).convert('RGB').convert('HSV')).astype(float) / 255
h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]

# 불빛: 아주 밝고 진한 주황~노랑 (창·등불 심지·등대) -> 그대로. 둘레 번짐은 함께 눌러 끊김 없게
glow = ((h > 18) & (h < 55) & (v > 0.78) & (s > 0.5)).astype(float)

lum = (im @ np.array([0.299, 0.587, 0.114]))[..., None]
tint = np.array([0.86, 0.92, 1.06])                  # 청보라 쪽으로 (빨강 줄이고 파랑 올림)
g = lum + (im - lum) * 0.88                          # 채도 조금만 낮춤 (보라 구름은 살린다)
g = np.power(g, 1.30) * tint                         # 밝은 곳(실내 벽·돌·풀)을 더 많이 누른다
g = np.clip(g, 0, 1)
w = glow[..., None]
res = g * (1 - w) + im * w
Image.fromarray((res * 255 + 0.5).astype(np.uint8)).resize((1280, 720), Image.NEAREST).save(out)
