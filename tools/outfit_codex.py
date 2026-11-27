"""장비 외형을 sprite-gen(Codex)으로 처음부터 다시 생성한다 (2026-11-27, 사용자: "베개, 잠옷, 모자 전부 다시 생성하자").

    python tools/outfit_codex.py gen <장비 id> [state ...]     # Codex 로 생성 (동작마다 2장)
    그다음 장비 레이어로: PYTHONPATH=<sprite-gen> python tools/outfit_full.py own <장비 id> -> python tools/outfit_fit.py

동작마다:
1. full : 원래 주인공 동작 줄(resource/sprites/player/run/raw_gen/<state>.png)을 Codex 로 수정해 그 장비만 바꾼다.
          모든 장비가 같은 동작 줄 위에 그려져서 겹쳐도 자세가 맞는다. 두 번째 참고 그림 = 장비 디자인.
          악몽 베개의 대기·달리기는 빈손 자세 줄(resource/sprites/player/free/raw_gen)에 등에 매단다.
2. mask : 그 그림을 Codex 로 한 번 더 수정해 장비만 남기고 나머지는 마젠타 (구름 베개 때 가장 깔끔했던 방식)
결과: resource/sprites/player/parts/<id>/full_gen/<state>.png, raw_gen/<state>.png
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SG = Path.home() / '.claude' / 'skills' / 'sprite-gen' / '.venv' / 'Scripts' / 'sprite-gen.exe'
RUN = ROOT / 'resource' / 'sprites' / 'player' / 'run' / 'raw_gen'
FREE = ROOT / 'resource' / 'sprites' / 'player' / 'free' / 'raw_gen'
PARTS = ROOT / 'resource' / 'sprites' / 'player' / 'parts'
CONCEPT = ROOT / 'resource' / 'concept' / 'nightmare_codex3'
ICONS = ROOT / 'resource' / 'ui' / 'icons'
STATES = ['idle', 'run', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']

# 장비 디자인: (부위, 설명, 디자인 참고 그림)
DESIGN = {
    'pillow_nightmare': ('pillow', 'a SHADOW TENTACLE NIGHTMARE PILLOW: a dark plum pillow with one narrow crimson eye, a couple of '
                         'stitched tears and four soft curly shadow tentacles curling out of its corners (the pillow on the right '
                         'side of the second attached image, at that size next to the hero)', CONCEPT / 'd5.png'),
    'pillow_monster': ('pillow', 'a GRINNING MONSTER PILLOW: a dark indigo-violet pillow with two red button eyes, a wide crescent '
                       'stitched grin and a few patches (the pillow on the right side of the second attached image, at that size '
                       'next to the hero)', CONCEPT / 'd4.png'),
}
BACK = {('pillow_nightmare', 'idle'), ('pillow_nightmare', 'run')}   # 등에 매다는 동작 (빈손 자세 줄 위에)

STYLE = ('Keep EVERYTHING ELSE pixel-for-pixel identical to the first image: the number of frames, every frame\'s position '
         'and spacing, every pose, the face, hair, nightcap, pajamas, hands, feet, outline colors, pixel size and the '
         'transparent background. Same pixel art style: the same chunky pixel size, hard square pixels, colored outlines, '
         'lo-fi soft pastel palette, no anti-aliasing, no blur, no text.')


def full_prompt(item, state):
    part, desc, _ = DESIGN[item]
    if (item, state) in BACK:
        hold = ('He carries this pillow strapped on his BACK like a backpack, behind his body; his hands stay empty exactly as '
                'in the first image. The pillow bounces a little with his motion.')
    else:
        hold = ('Replace ONLY the white pillow he holds or swings with this pillow: same position, angle and grip as the white '
                'pillow in each frame; his hand and arm stay IN FRONT of the pillow, gripping it, exactly as in the first image.')
    return (f'Edit the first attached image, a horizontal pixel art sprite strip of one game character (a sleepy child in '
            f'light-blue striped pajamas and a yellow nightcap) in several animation frames.\n'
            f'The new item is {desc}. {hold} Every frame shows the same item design.\n{STYLE}\n')


def mask_prompt(item):
    part, desc, _ = DESIGN[item]
    return ('Edit the attached image, a horizontal pixel art sprite strip of one game character with an item, in several '
            f'animation frames. The item is {desc.split(":")[0].lower()}.\n'
            'Keep that item EXACTLY as drawn, pixel for pixel: same shape, position, colors and outline.\n'
            'Paint EVERYTHING ELSE of the character as solid flat pure magenta #FF00FF with no outlines and no shading: the head, '
            'face, hair, nightcap and pom-pom, the pajamas, the arms, sleeves, hands and feet. Where a hand or arm is in front of '
            'the item, that hand or arm is painted magenta too (it is not part of the item).\n'
            'The transparent background stays transparent. Keep the number of frames and every frame\'s position and spacing '
            'pixel-for-pixel identical.\n')


def codex(prompt_file, refs, out, report):
    cmd = [str(SG), 'gen', '--provider', 'codex', '--prompt-file', str(prompt_file), '--transparent', '--out', str(out),
           '--report', str(report)]
    for r in refs:
        cmd += ['--ref', str(r)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
    if r.returncode == 75:                      # Codex 를 쓸 수 없음 (로그인·사용량): 사용자에게 물어야 한다
        print(r.stderr.strip().splitlines()[-1])
        raise SystemExit(75)
    if r.returncode or not Path(out).exists():
        print(r.stdout[-600:], r.stderr[-600:])
        return False
    return True


def gen(item, states):
    d = PARTS / item
    for sub in ('full_gen', 'raw_gen', 'codex'):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / 'codex' / 'mask_prompt.txt').write_text(mask_prompt(item), encoding='utf-8')
    for st in states:
        full = d / 'full_gen' / f'{st}.png'
        if not full.exists():
            pf = d / 'codex' / f'{st}.full_prompt.txt'
            pf.write_text(full_prompt(item, st), encoding='utf-8')
            src = (FREE if (item, st) in BACK else RUN) / f'{st}.png'
            if not codex(pf, [src, DESIGN[item][2]], full, d / 'codex' / f'{st}.full.report.json'):
                print('fail full', item, st)
                continue
        mask = d / 'raw_gen' / f'{st}.png'
        if not mask.exists():
            if not codex(d / 'codex' / 'mask_prompt.txt', [full], mask, d / 'codex' / f'{st}.mask.report.json'):
                print('fail mask', item, st)
                continue
        print('ok', item, st, flush=True)


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'gen':
        gen(sys.argv[2], sys.argv[3:] or STATES)
    else:
        print(__doc__)
