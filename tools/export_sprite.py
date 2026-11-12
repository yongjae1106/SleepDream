"""sprite-gen 실행 결과(run 폴더)에서 게임이 쓰는 파일만 내보낸다.

사용법 (레포 루트에서):
    python tools/export_sprite.py resource/sprites/player/run resource/player/player
    python tools/export_sprite.py resource/sprites/nurumi/run resource/enemies/nurumi_rage variants/rage.png
      (세 번째 인자: sprite-gen recolor 로 구운 변형 시트. 칸 배치는 원본과 같다)

결과:
    <out>.png   스프라이트 시트 (sprite-gen compose-atlas 결과 그대로)
    <out>.json  상태별 칸 위치, fps, loop, 발바닥 기준선(baseline)
"""
import json
import shutil
import sys
from pathlib import Path


def export(run_dir, out_prefix, atlas='sprite-sheet-alpha.png'):
    run_dir, out_prefix = Path(run_dir), Path(out_prefix)
    manifest = json.loads((run_dir / 'manifest.json').read_text(encoding='utf-8'))
    request = json.loads((run_dir / 'sprite-request.json').read_text(encoding='utf-8'))
    layout = manifest['frame_layout']
    anim = manifest['animation']['rows']

    states = {}
    for name, cells in layout['rows'].items():
        states[name] = {
            'cells': [[c['x'], c['y'], c['w'], c['h']] for c in cells],
            'fps': anim[name]['fps'],
            'loop': anim[name]['loop'],
        }
    data = {
        'sheet': out_prefix.name + '.png',
        'sheet_w': layout['sheetWidth'],
        'sheet_h': layout['sheetHeight'],
        'cell_w': layout['cellWidth'],
        'cell_h': layout['cellHeight'],
        'baseline': request['cell']['safe_margin_y'],   # 칸 아래에서 발바닥까지 (align_y=bottom)
        'facing': 'right',
        'states': states,
    }
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(run_dir / atlas, out_prefix.with_suffix('.png'))
    out_prefix.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    print('exported', out_prefix.with_suffix('.png'), out_prefix.with_suffix('.json'))


if __name__ == '__main__':
    export(*sys.argv[1:4])
