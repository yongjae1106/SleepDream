"""장비 레이어를 sprite-gen 정식 도트 경로로 만든다 (2026-11-27, 사용자: "sprite-gen 에서 처음부터 도트 형식으로").

    PYTHONPATH=<sprite-gen> python tools/outfit_sg.py <장비 id> [...]      (먼저 tools/outfit_codex.py gen <id>)

주인공 원본 시트를 만든 것과 같은 순서 (resource/sprites/player/run):
  생성 줄 -> 원래 그 동작 줄의 격자 크기로 정규화(8배 블록) -> sprite-gen extract(도트 복원, 32색, 발 기준 정렬, 논리 키 85)
  -> sprite-gen compose-atlas (원본과 같은 칸 배치)
장비마다 실행 폴더 두 개를 같은 설정으로:
  full : 장비를 입은 캐릭터 (tools/outfit_codex.py 의 full_gen)
  mask : 같은 그림에서 장비만 남기고 나머지는 마젠타 (raw_gen). 마젠타는 배경 키(초록)가 아니라서 불투명하게 남는다
         -> 실루엣이 full 과 같아 위치가 똑같이 맞춰진다.
레이어 = full 칸에서 mask 가 마젠타가 아닌 곳 -> resource/player/parts_sg/<id>.png (맨몸 'body' 는 full 전체)
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_parts as op  # noqa: E402

SG = Path.home() / '.claude' / 'skills' / 'sprite-gen' / '.venv' / 'Scripts' / 'sprite-gen.exe'
REQUEST = ROOT / 'resource' / 'sprites' / 'player' / 'run' / 'sprite-request.json'
RUNS = ROOT / 'resource' / 'sprites' / 'player' / 'items'
OUT = ROOT / 'resource' / 'player' / 'parts_sg'
BLOCK = 8
MAGENTA_DIST = 120


def sg(*args):
    r = subprocess.run([str(SG), *map(str, args)], capture_output=True, text=True, encoding='utf-8', errors='replace',
                       cwd=ROOT)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit(f'sprite-gen {args[0]} 실패')
    return r.stdout


def normalize(src, pitch):
    """원래 그 동작 줄의 격자 크기로 1도트 = 1칸 -> 8배 블록 (tools/normalize_rows.py 와 같은 방식)"""
    from normalize_rows import ex, load
    im = load(src)
    phase = ex._best_phase(im, (pitch, pitch))
    logical = ex.grid_snap_downscale(im, (pitch, pitch), phase=phase)
    return logical.resize((logical.width * BLOCK, logical.height * BLOCK), Image.NEAREST)


def mask_strip(item, s):
    """마스크 줄을 입은 줄과 같은 실루엣으로: 생성할 때 투명 처리가 마젠타까지 지워서 장비만 남아 있다
    -> 입은 줄에서 불투명한 곳 중 마스크에 장비가 없는 곳을 마젠타로 칠한다"""
    d = op.PARTS / item
    full = Image.open(d / 'full_gen' / f'{s}.png').convert('RGBA')
    mask = Image.open(d / 'raw_gen' / f'{s}.png').convert('RGBA')
    if mask.size != full.size:
        mask = mask.resize(full.size, Image.NEAREST)
    f, m = np.asarray(full), np.asarray(mask)
    r, g, b = (m[..., c].astype(int) for c in range(3))
    item_px = (m[..., 3] >= 128) & ~((np.abs(r - 255) + g + np.abs(b - 255)) < MAGENTA_DIST)
    out = np.zeros_like(f)
    body = (f[..., 3] >= 128) & ~item_px
    out[body] = (255, 0, 255, 255)
    out[item_px] = m[item_px]
    out[item_px, 3] = 255
    p = RUNS / item / f'mask_src_{s}.png'
    Image.fromarray(out).save(p)
    return p


def run(item, kind, src_dir):
    rd = RUNS / item / kind
    if rd.exists():
        shutil.rmtree(rd)
    rd.mkdir(parents=True)
    maps = json.loads((op.PARTS / 'mapping.json').read_text(encoding='utf-8'))
    base = src_dir / 'idle.png'
    sg('prepare', '--out-dir', rd, '--character-id', f'{item}_{kind}', '--base-image', base, '--request', REQUEST, '--force')
    (rd / 'raw').mkdir(exist_ok=True)
    for s in op.STATES:
        src = mask_strip(item, s) if kind == 'mask' else src_dir / f'{s}.png'
        k = Image.open(src).width / maps[s]['size'][0]
        normalize(src, maps[s]['pitch'] * k).save(rd / 'raw' / f'{s}.png')
    sg('extract', '--run-dir', rd)
    sg('compose-atlas', '--run-dir', rd)
    return rd


def atlas(rd):
    """compose-atlas 결과를 게임 시트(resource/player/player.json)와 같은 칸 배치로"""
    man = json.loads((rd / 'manifest.json').read_text(encoding='utf-8'))
    sheet = np.asarray(Image.open(rd / 'sprite-sheet-alpha.png').convert('RGBA'))
    lay = json.loads(op.SHEET_JSON.read_text(encoding='utf-8'))
    out = np.zeros((lay['sheet_h'], lay['sheet_w'], 4), np.uint8)
    for st, cells in man['frame_layout']['rows'].items():
        for c, (x, y, w, h) in zip(cells, lay['states'][st]['cells']):
            out[y:y + h, x:x + w] = sheet[c['y']:c['y'] + h, c['x']:c['x'] + w]
    return out


def _shift_or(m, r):
    out = m.copy()
    for dy in range(-r, r + 1, 2):
        for dx in range(-r, r + 1, 2):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def _shift_and(m, r):
    out = m.copy()
    for dy in range(-r, r + 1, 2):
        for dx in range(-r, r + 1, 2):
            out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


MIN_PIECE = 40          # 이보다 작은 조각(px)은 버린다 (잠옷 줄무늬 조각 등)


def clean_keep(keep):
    """Codex 마스크가 마젠타로 다 칠하지 않고 남긴 가는 선(모자 윤곽선 등)과 작은 조각을 걸러낸다.
    1도트(2px) 두께 선은 열림(깎았다 되살림)으로 없애고, 장비 몸통에 붙은 테두리는 남긴다."""
    from scipy_free import components
    solid = _shift_or(_shift_and(keep, 2), 2)          # 1도트 두께 선은 사라지고 두꺼운 몸통만
    keep = keep & _shift_or(solid, 2)                  # 몸통에 붙은 테두리(1도트)는 되살린다
    for comp in components(keep):
        if len(comp) < MIN_PIECE:
            keep[comp[:, 0], comp[:, 1]] = False
    return keep


def main(item):
    d = op.PARTS / item
    full = atlas(run(item, 'full', d / 'full_gen'))
    OUT.mkdir(parents=True, exist_ok=True)
    if item == 'body':
        layer = full
    else:
        mask = atlas(run(item, 'mask', d / 'raw_gen'))
        r, g, b = (mask[..., c].astype(int) for c in range(3))
        magenta = (np.abs(r - 255) + g + np.abs(b - 255)) < MAGENTA_DIST
        keep = (mask[..., 3] > 0) & ~magenta & (full[..., 3] > 0)
        keep = clean_keep(keep)
        layer = np.zeros_like(full)
        layer[keep] = full[keep]
    Image.fromarray(layer).save(OUT / f'{item}.png')
    Image.fromarray(full).save(RUNS / item / 'full_sheet.png')
    print(item, '->', OUT / f'{item}.png')


if __name__ == '__main__':
    for it in sys.argv[1:]:
        main(it)
