"""배포용 exe 한 파일 만들기 (2026-12-11)

    python tools/build_exe.py
결과: dist/SleepDream.exe (그림·소리·글꼴 포함, 따로 설치할 것 없음)

- 게임이 실제로 쓰는 resource 만 담는다. 작업용 폴더(concept 시안, sprites 생성 작업, ldtk 백업)는 빼서
  2.9GB -> 약 80MB.
- PyInstaller 한 파일(--onefile, 창 모드). 실행하면 임시 폴더에 풀리고, config.RESOURCE_DIR 이 sys._MEIPASS 를 본다.
- SDL2 DLL(pysdl2-dll), numpy, PIL 도 같이 담는다.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(ROOT, 'build', 'stage_resource')
SKIP_DIRS = {'concept', 'sprites'}                 # resource 아래 작업용 폴더 (게임 실행에 안 씀)
SKIP_EXT = {'.bak', '.psd', '.aseprite', '.kra'}
SKIP_NAMES = {'pickup 이거안씀.wav'}


def stage():
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    src = os.path.join(ROOT, 'resource')
    n, size = 0, 0
    for dirpath, dirnames, filenames in os.walk(src):
        rel = os.path.relpath(dirpath, src)
        if rel == '.':
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            if os.path.splitext(f)[1].lower() in SKIP_EXT or f in SKIP_NAMES:
                continue
            dst_dir = os.path.join(STAGE, rel)
            os.makedirs(dst_dir, exist_ok=True)
            shutil.copy2(os.path.join(dirpath, f), os.path.join(dst_dir, f))
            n += 1
            size += os.path.getsize(os.path.join(dirpath, f))
    print(f'resource {n} 개, {size / 1e6:.0f}MB 담음')


def build():
    sep = ';' if os.name == 'nt' else ':'
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--windowed',
           '--name', 'SleepDream',
           '--add-data', f'{STAGE}{sep}resource',
           '--collect-all', 'sdl2dll', '--collect-submodules', 'sdl2',
           '--hidden-import', 'pico2d', '--hidden-import', 'PIL', '--hidden-import', 'numpy',
           '--distpath', os.path.join(ROOT, 'dist'), '--workpath', os.path.join(ROOT, 'build', 'pyi'),
           '--specpath', os.path.join(ROOT, 'build'),
           os.path.join(ROOT, 'main.py')]
    subprocess.run(cmd, check=True, cwd=ROOT)
    print('완료:', os.path.join(ROOT, 'dist', 'SleepDream.exe'))


if __name__ == '__main__':
    stage()
    build()
