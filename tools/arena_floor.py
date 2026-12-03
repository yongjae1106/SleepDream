"""누르미 싸움터 바닥 그림 (2026-12-03): 각 테마 고정 지도 그림(land_*.png)에서 평평한 바닥 구간을 잘라
싸움터 바닥으로 이어 붙일 띠를 만든다. 싸움터도 우리가 만든 땅 그림으로 보이게.

    python tools/arena_floor.py
결과: resource/tiles/<art>/arena_floor.png (+ arena_floor.json: 윗면이 띠 맨 위에서 몇 px 아래인지)
"""
import json
import os
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TILE = 40
SOLID = set('esc')
GRASS = 24            # 풀·이끼가 윗면 위로 삐져나온 만큼 같이 자른다
DEPTH = 260           # 윗면 아래로 이만큼 (싸움터 바닥 밑까지 덮게, 모자라면 아랫부분을 되풀이)
THEMES = [('cloud_garden', 'cloud_b'), ('star_b', 'star_b'), ('clock_b', 'clock_b'), ('water_b', 'water_b')]


def flat_run(lines):
    """위 4 줄이 비어 있고 땅 윗면 높이가 같은 가장 긴 열 구간 (c0, c1, 윗면 높이 px)"""
    rows, cols = len(lines), max(len(l) for l in lines)
    at = lambda r, c: lines[r][c] if c < len(lines[r]) else '.'   # noqa: E731
    tops = []
    for c in range(cols):
        top = None
        for r in range(rows):
            if at(r, c) in SOLID:
                top = r
                break
        ok = top is not None and top >= 4 and all(at(r, c) == '.' for r in range(top - 4, top))
        tops.append((rows - top) * TILE if ok else None)
    best = (0, 0, 0)
    c = 0
    while c < cols:
        if tops[c] is None:
            c += 1
            continue
        d = c
        while d + 1 < cols and tops[d + 1] == tops[c]:
            d += 1
        if d - c > best[1] - best[0]:
            best = (c, d, tops[c])
        c = d + 1
    return best


def main():
    for art, mp in THEMES:
        d = ROOT / 'resource/tiles' / art
        meta = json.load(open(d / 'land.json'))
        ch = meta['chunk']
        full = Image.new('RGBA', (meta['cols'] * ch, meta['rows'] * ch))
        for r in range(meta['rows']):
            for c in range(meta['cols']):
                p = d / f'land_{r}_{c}.png'
                if p.exists():
                    full.alpha_composite(Image.open(p).convert('RGBA'), (c * ch, r * ch))
        lines = [l for l in (ROOT / 'resource/levels' / f'{mp}.txt').read_text(encoding='utf-8').split('\n') if l.strip()]
        H = len(lines) * TILE
        c0, c1, surf = flat_run(lines)
        x0, x1 = (c0 + 1) * TILE, c1 * TILE                    # 양 끝 한 칸씩 빼고 (비탈·모서리 그림이 끼지 않게)
        y0 = H - surf - GRASS
        strip = full.crop((x0, y0, x1, H))
        # 아래로 DEPTH 까지: 윗면 아래 40px 밑의 땅 부분을 되풀이
        need = GRASS + DEPTH
        if strip.height < need:
            body = strip.crop((0, GRASS + TILE, strip.width, strip.height))
            out = Image.new('RGBA', (strip.width, need))
            out.paste(strip, (0, 0))
            y = strip.height
            while y < need:
                out.paste(body, (0, y))
                y += body.height
            strip = out
        else:
            strip = strip.crop((0, 0, strip.width, need))
        strip.save(d / 'arena_floor.png')
        json.dump({'top': GRASS}, open(d / 'arena_floor.json', 'w'))
        print(art, '평평한 구간', x0, x1, '윗면', surf, '띠', strip.size)


if __name__ == '__main__':
    main()
