"""생성 이미지를 게임 도트 밀도(논리 1px = 화면 2px)로 맞추는 공통 함수.

AI 가 그린 '도트풍' 이미지는 블록 크기가 일정하지 않아서, 단순 축소(평균/nearest)는
작은 디테일을 회색으로 뭉개거나 블록 폭을 들쭉날쭉하게 만든다.
여기서는 kCentroid 와 같은 원리로, 원본을 팔레트로 정리한 뒤 논리 칸마다 '가장 많이 쓰인 색'을 고르고
2배 nearest 로 키운다. 결과 크기가 얼마든 도트는 항상 2px 이다.
"""
import numpy as np
from PIL import Image

ALPHA_CUT = 128
DOT = 2                      # 화면 px / 논리 px (캐릭터 스프라이트와 동일)


def pixel_down(im, scale, colors=64):
    im = im.convert('RGBA')
    lw = max(1, round(im.width * scale / DOT))
    lh = max(1, round(im.height * scale / DOT))
    a = np.asarray(im)
    pal_img = Image.fromarray(a[..., :3]).quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    idx = np.asarray(pal_img).astype(np.int32)
    palette = np.array(pal_img.getpalette()[:colors * 3], dtype=np.uint8).reshape(-1, 3)
    solid = a[..., 3] >= ALPHA_CUT
    xs = np.linspace(0, im.width, lw + 1).astype(int)
    ys = np.linspace(0, im.height, lh + 1).astype(int)
    out = np.zeros((lh, lw, 4), dtype=np.uint8)
    for j in range(lh):
        for i in range(lw):
            cell_solid = solid[ys[j]:ys[j + 1], xs[i]:xs[i + 1]]
            if cell_solid.size == 0 or cell_solid.mean() < 0.5:
                continue
            cell = idx[ys[j]:ys[j + 1], xs[i]:xs[i + 1]][cell_solid]
            out[j, i, :3] = palette[np.bincount(cell, minlength=colors).argmax()]
            out[j, i, 3] = 255
    return Image.fromarray(out).resize((lw * DOT, lh * DOT), Image.NEAREST)


def snap_declared(im, grid_w, grid_h):
    """생성할 때 'TRUE grid_w x grid_h pixel grid' 로 선언한 이미지를 그 격자대로 1:1 복원 -> 2배 nearest.

    피치 = 캔버스 크기 / 선언 격자. 위상은 sprite-gen 의 셀 균일도 실측(_best_phase)으로 잡고,
    sprite-gen grid_snap_downscale 로 칸마다 주된 색을 고른다. 비정수 축소가 없어서 도트가 깨지지 않는다.
    (sprite-gen 가상환경에서 실행해야 한다)
    """
    from sprite_gen.frames import extract as ex
    im = im.convert('RGBA')
    pitch = (im.width / grid_w, im.height / grid_h)
    phase = ex._best_phase(im, pitch)
    logical = ex.grid_snap_downscale(im, pitch, phase=phase)
    logical = crop_alpha(logical)
    return logical.resize((logical.width * DOT, logical.height * DOT), Image.NEAREST)


def crop_alpha(im):
    im = im.convert('RGBA')
    return im.crop(im.getchannel('A').point(lambda v: 255 if v >= ALPHA_CUT else 0).getbbox())


def pixel_to_width(im, target_w):
    im = crop_alpha(im)
    return pixel_down(im, target_w / im.width)


def pixel_to_height(im, target_h):
    im = crop_alpha(im)
    return pixel_down(im, target_h / im.height)
