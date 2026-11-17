"""장비별 주인공 시트 만들기 — 원본 주인공 시트와 같은 파이프라인.

    (sprite-gen 패키지가 import 되는 파이썬)  python tools/build_outfit_sheets.py [item ...]

1. 생성(이미 끝난 것): ai-image-creator(gpt-sunburst)로 원본 상태 줄(resource/sprites/player/run/raw_gen/<state>.png)을
   참조 이미지로 넣고 그 장비 부위만 바꿔 다시 그린 줄 -> resource/sprites/player/outfits/<item>/raw_gen/<state>.png
   (프롬프트 resource/sprites/player/outfits/prompts/<item>.txt, 자세·위치·다른 부위는 그대로 두라고 지시)
2. 정규화: tools/normalize_rows.py 와 같은 방식으로 8px 블록 격자에 맞춘다. 단, 블록 크기는 모자 면적으로 재지 않고
   원본 줄에서 잰 값을 그대로 쓴다 (모자 색이 바뀐 줄은 노란 면적으로 잴 수 없고, 편집은 크기를 바꾸지 않으므로)
3. sprite-gen extract -> compose-atlas (원본 run 의 sprite-request.json 을 그대로 복사해 같은 설정)
4. resource/player/variants/<item>.png 로 내보냄 (칸 배치가 원본과 같은지 확인)
그 다음 tools/build_outfits.py 가 원본과 비교해 부위 레이어를 만든다.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from normalize_rows import BLOCK, PITCH, cap_size, ex, load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import items  # noqa: E402

PLAYER_RUN = ROOT / 'resource' / 'sprites' / 'player' / 'run'
OUTFITS = ROOT / 'resource' / 'sprites' / 'player' / 'outfits'
VARIANTS = ROOT / 'resource' / 'player' / 'variants'
SPRITE_GEN = Path(r'C:\Users\82108\sprite-gen\.venv\Scripts\sprite-gen.exe')
STATES = ['idle', 'run', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']


def original_pitch(state, nframes, ref_cap):
    """원본 줄을 정규화할 때 쓴 블록 크기 (normalize_rows 의 주인공 방식: 모자 면적 비례)"""
    im = load(PLAYER_RUN / 'raw_gen' / f'{state}.png')
    return PITCH['player'] * cap_size(im, nframes) / ref_cap, im.size


def build(item_id):
    run = OUTFITS / item_id
    for name in ('sprite-request.json', 'base-source.png'):
        shutil.copy(PLAYER_RUN / name, run / name)
    if not (run / 'references').exists():
        shutil.copytree(PLAYER_RUN / 'references', run / 'references')
    (run / 'raw').mkdir(exist_ok=True)
    req = json.loads((PLAYER_RUN / 'sprite-request.json').read_text(encoding='utf-8'))
    nframes = {s: v['frames'] for s, v in req['states'].items()}
    ref_cap = cap_size(load(PLAYER_RUN / 'raw_gen' / 'idle.png'), nframes['idle'])
    for s in STATES:
        pitch, orig_size = original_pitch(s, nframes[s], ref_cap)
        im = load(run / 'raw_gen' / f'{s}.png')
        pitch *= im.width / orig_size[0]                 # 생성 결과 캔버스가 원본과 다르면 비율만큼
        logical = ex.grid_snap_downscale(im, (pitch, pitch), phase=ex._best_phase(im, (pitch, pitch)))
        logical.resize((logical.width * BLOCK, logical.height * BLOCK), Image.NEAREST).save(run / 'raw' / f'{s}.png')
    for cmd in ('extract', 'compose-atlas'):
        r = subprocess.run([str(SPRITE_GEN), cmd, '--run-dir', str(run)], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        if r.returncode != 0:
            raise RuntimeError(f'{item_id} {cmd} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}')
    man = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
    orig = json.loads((ROOT / 'resource' / 'player' / 'player.json').read_text(encoding='utf-8'))
    lay = man['frame_layout']
    counts = {k: len(v) for k, v in lay['rows'].items()}
    want = {k: len(v['cells']) for k, v in orig['states'].items()}
    if (lay['sheetWidth'], lay['sheetHeight']) != (orig['sheet_w'], orig['sheet_h']) or counts != want:
        print(f'  ! {item_id}: 칸 배치가 원본과 다름 {counts} vs {want}')
    VARIANTS.mkdir(parents=True, exist_ok=True)
    shutil.copy(run / 'sprite-sheet-alpha.png', VARIANTS / f'{item_id}.png')
    (VARIANTS / f'{item_id}.json').write_text(json.dumps({k: [[c['x'], c['y'], c['w'], c['h']] for c in v]
                                                          for k, v in lay['rows'].items()}), encoding='utf-8')
    print(f'{item_id}: ok {counts}')


if __name__ == '__main__':
    todo = sys.argv[1:] or [i for i, it in items.ITEMS.items() if it['rarity'] != 'basic']
    for item_id in todo:
        build(item_id)
