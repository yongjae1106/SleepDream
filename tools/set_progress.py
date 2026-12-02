"""처음 그림 기준 세트·장비 시험 진행 화면 (tools/first_set_test.py, tools/first_outfit_test.py) — 2026-12-02.

    python tools/set_progress.py        # 브라우저로 실시간 보기 (http://127.0.0.1:8766, 3초마다 자동 갱신)

시험 폴더(resource/concept/first_set_test/<세트>, resource/concept/first_outfit_test)마다:
- 단계: 격자 참고(ref) -> 세트 디자인(concept) -> Codex 생성(gen) -> 칸대로 읽기·GIF(read), 각 단계가 끝난 시각
- 그림: 세트 디자인, 참고 격자, Codex 원본, 처음 그림과 나란히 비교, 달리는 GIF (게임 크기 1도트=2px 의 3배)
"""
import http.server
import time
import urllib.parse
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIRS = lambda: (sorted((ROOT / 'resource/concept/first_pillow_test').glob('*/whole_*/')) + sorted((ROOT / 'resource/concept/first_set_test').glob('*/'))
                + [ROOT / 'resource/concept/first_outfit_test'])
PORT = 8766
STEPS = [('격자 참고', 'ref.png'), ('세트 디자인', 'concept.png'), ('Codex 생성', 'gen.png'), ('읽기·GIF', 'compare.png')]
SHOW = [('세트 디자인', 'concept.png'), ('참고 격자', 'ref.png'), ('Codex 원본', 'gen.png'), ('비교 (위: 처음 그림)', 'compare.png')]


def when(p):
    return time.strftime('%H:%M:%S', time.localtime(p.stat().st_mtime)) if p.exists() else None


def section(d):
    rel = d.relative_to(ROOT).as_posix()
    steps = []
    for name, f in STEPS:
        t = when(d / f)
        if f == 'concept.png' and not (d / f).exists() and 'first_outfit_test' in rel:
            continue
        steps.append(f'<span class="step {"done" if t else "wait"}">{name}<b>{t or "대기"}</b></span>')
    gifs = sorted(d.glob('*.gif'))
    imgs = []
    for g in gifs:
        imgs.append(f'<figure class="gif"><img src="/f/{rel}/{g.name}?t={int(g.stat().st_mtime)}"><figcaption>달리기 GIF (왼쪽 처음 그림)</figcaption></figure>')
    for cap, f in SHOW:
        p = d / f
        if p.exists():
            imgs.append(f'<figure><img src="/f/{rel}/{f}?t={int(p.stat().st_mtime)}"><figcaption>{cap}</figcaption></figure>')
    title = (d.name if d.parent.name == 'first_set_test' else
             f'베개 {d.parent.name} + 세트 {d.name[6:]}' if d.name.startswith('whole_') else '딸기 모자 (부위 시험)')
    motions = ''.join(motion(d / st) for st in MOTIONS if (d / st).is_dir())
    if motions:
        motions = f'<h3>동작별 (tools/first_set_all.py)</h3><div class="motions">{motions}</div>'
    return (f'<section><h2>{title}</h2><div class="steps">{"".join(steps)}</div>'
            f'<div class="imgs">{"".join(imgs) or "<p>아직 그림 없음</p>"}</div>{motions}</section>')


MOTIONS = ['idle', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']
MOTION_KO = {'idle': '대기', 'attack': '공격', 'dash': '대시', 'jump': '점프', 'waking': '깨어나기', 'hit': '피격', 'dead': '쓰러짐'}


def motion(d):
    """동작 하나: 단계 시각 + GIF (없으면 참고 격자)"""
    rel = d.relative_to(ROOT).as_posix()
    st = d.name
    marks = ' '.join(f'<span class="step {"done" if when(d / f) else "wait"}">{n}<b>{when(d / f) or "대기"}</b></span>'
                     for n, f in (('참고', 'ref.png'), ('생성', 'gen.png'), ('GIF', f'{st}.gif')))
    show = d / f'{st}.gif' if (d / f'{st}.gif').exists() else d / 'ref.png'
    img = f'<img src="/f/{rel}/{show.name}?t={int(show.stat().st_mtime)}">' if show.exists() else ''
    return f'<figure class="motion"><figcaption>{MOTION_KO.get(st, st)}</figcaption><div class="steps">{marks}</div>{img}</figure>'


PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>세트 시험 진행</title>
<style>
body{{background:#28263f;color:#e8e6f5;font-family:'Malgun Gothic',sans-serif;margin:24px}}
h1{{font-size:20px;margin:0 0 4px}} .sub{{color:#9a97b8;font-size:13px;margin-bottom:18px}}
section{{background:#33304f;border-radius:10px;padding:16px;margin-bottom:18px}}
h2{{margin:0 0 10px;font-size:17px}}
.steps{{display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap}}
.step{{padding:6px 10px;border-radius:6px;font-size:13px}} .step b{{margin-left:8px;font-weight:normal;opacity:.8}}
.done{{background:#3f6b4c}} .wait{{background:#4a4668;color:#b9b5d6}}
.imgs{{display:flex;gap:14px;flex-wrap:wrap;align-items:flex-start}}
figure{{margin:0;background:#959fc8;padding:6px;border-radius:6px}} figure img{{display:block;max-height:420px;image-rendering:pixelated}}
figure.gif img{{max-height:460px}}
h3{{font-size:15px;margin:16px 0 8px}} .motions{{display:flex;gap:12px;flex-wrap:wrap}}
figure.motion{{background:#3d3a5c;color:#e8e6f5}} figure.motion figcaption{{color:#e8e6f5;font-size:14px;margin:0 0 6px}}
figure.motion img{{max-height:300px;background:#959fc8}} figcaption{{color:#28263f;font-size:12px;margin-top:4px}}
</style></head><body><h1>처음 그림 기준 세트 시험</h1><div class="sub">3초마다 자동 갱신 · 마지막 확인 {now}</div>
<div id="c">{body}</div>
<script>
setInterval(async()=>{{const r=await fetch('/part');if(r.ok){{const h=await r.text();const c=document.getElementById('c');if(c.dataset.h!==h){{c.innerHTML=h;c.dataset.h=h}}}}}},3000);
</script></body></html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype):
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == '/':
            body = ''.join(section(d) for d in DIRS() if d.exists())
            self.send(PAGE.format(now=time.strftime('%H:%M:%S'), body=body).encode('utf-8'), 'text/html; charset=utf-8')
        elif path == '/part':
            self.send(''.join(section(d) for d in DIRS() if d.exists()).encode('utf-8'), 'text/html; charset=utf-8')
        elif path.startswith('/f/'):
            p = (ROOT / urllib.parse.unquote(path[3:])).resolve()
            if ROOT / 'resource/concept' in p.parents and p.is_file():
                self.send(p.read_bytes(), 'image/gif' if p.suffix == '.gif' else 'image/png')
            else:
                self.send_error(404)
        else:
            self.send_error(404)


if __name__ == '__main__':
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    url = f'http://127.0.0.1:{PORT}'
    print(url, flush=True)
    webbrowser.open(url)
    srv.serve_forever()
