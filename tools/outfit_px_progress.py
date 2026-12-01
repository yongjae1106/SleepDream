"""PixelLab 장비 다시 그리기 진행 화면 (tools/outfit_pixellab.py 의 작업 폴더 resource/concept/outfit_px/<장비>/ 를 본다).

    python tools/outfit_px_progress.py        # 브라우저로 실시간 보기 (http://127.0.0.1:8767, 3초마다 갱신)

PixelLab 은 생성 중간 그림을 주지 않는다: 묶음마다 상태(대기 / 생성 중 몇 초째 / 완료)와, 끝난 묶음의 결과,
맨몸에 다시 입힌 모습(parts_gen 레이어로 조립한 것)을 보여 준다.
생성 중 표시: 작업을 보낼 때 <장비>/jobs.json 에 {묶음: {"job": id, "started": 시각}} 을 적는다.
"""
import http.server
import io
import json
import sys
import time
import webbrowser
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outfit_pixellab as op  # noqa: E402

PORT = 8767
BG = (150, 160, 200, 255)


def items():
    return sorted(p.name for p in op.WORK.glob('*') if (p / 'batches.json').exists())


def status():
    out = []
    for it in items():
        d = op.WORK / it
        bs = json.loads((d / 'batches.json').read_text(encoding='utf-8'))
        jobs = json.loads((d / 'jobs.json').read_text(encoding='utf-8')) if (d / 'jobs.json').exists() else {}
        rows = []
        for b in bs:
            n = len(b['frames'])
            done = sum((d / f"out_{b['name']}_{i}.png").exists() for i in range(n))
            if done == n:
                st = '완료'
            elif b['name'] in jobs:
                st = f"생성 중 {int(time.time() - jobs[b['name']]['started'])}초"
            else:
                st = '대기'
            rows.append({'name': b['name'], 'n': n, 'state': st,
                         'frames': ', '.join(f'{s}{k}' for s, k in b['frames']),
                         'stamp': max([(d / f"out_{b['name']}_{i}.png").stat().st_mtime
                                       for i in range(n) if (d / f"out_{b['name']}_{i}.png").exists()] + [0])})
        built = (op.GEN / f'{it}.png').exists() and (op.GEN / f'{it}.png').stat().st_mtime > (d / 'batches.json').stat().st_mtime
        out.append({'item': it, 'batches': rows, 'built': built,
                    'done': sum(r['state'] == '완료' for r in rows), 'total': len(rows)})
    return out


def strip(images, scale=2):
    w = 82
    c = Image.new('RGBA', (w * max(1, len(images)), w), BG)
    for i, im in enumerate(images):
        if im is not None:
            c.alpha_composite(im, (i * w + 1, 1))
    c = c.resize((c.width * scale, c.height * scale), Image.NEAREST)
    b = io.BytesIO()
    c.save(b, 'PNG')
    return b.getvalue()


def batch_image(it, name, kind):
    d = op.WORK / it
    b = next(x for x in json.loads((d / 'batches.json').read_text(encoding='utf-8')) if x['name'] == name)
    ims = []
    for i in range(len(b['frames'])):
        p = d / f"{'in' if kind == 'in' else 'out'}_{name}_{i}.png"
        ims.append(Image.open(p).convert('RGBA') if p.exists() else None)
    if kind == 'in':
        ims = [Image.open(d / 'ref.png').convert('RGBA')] + ims          # 맨 앞: 기준 그림
    return strip(ims)


def merged_image(it):
    """parts_gen 레이어로 맨몸에 다시 입힌 31 프레임 (게임과 같은 순서: 베개 뒤 -> 몸 -> 잠옷·모자 -> 베개 앞)"""
    body = op.load(op.BODY)
    lay = op.load(op.GEN / f'{it}.png')
    cut = op.load(op.GEN / f'{it}_cut.png') if (op.GEN / f'{it}_cut.png').exists() else None
    front = op.load(op.GEN / f'{it}_front.png') if (op.GEN / f'{it}_front.png').exists() else None
    ims = []
    for st, k in op.frames():
        b = op.sheet_cell(body, st, k)
        if cut is not None:
            b[op.sheet_cell(cut, st, k)[..., 3] > 0] = 0
        L = Image.fromarray(op.sheet_cell(lay, st, k))
        if it.startswith('pillow_'):
            im = L.copy()
            im.alpha_composite(Image.fromarray(b))
        else:
            im = Image.fromarray(b)
            im.alpha_composite(L)
        if front is not None:
            im.alpha_composite(Image.fromarray(op.sheet_cell(front, st, k)))
        ims.append(im)
    return strip(ims, 1)


PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>장비 다시 그리기 (PixelLab)</title>
<style>body{background:#28263f;color:#eee;font-family:sans-serif;margin:16px}h2{margin:18px 0 6px}
.b{background:#34315a;border-radius:8px;padding:8px;margin:6px 0}.ok{color:#9be0a0}.run{color:#ffd27a}.wait{color:#aaa}
img{image-rendering:pixelated;max-width:100%;display:block;margin-top:4px}small{color:#bbb}</style></head><body>
<h1>장비 다시 그리기 — PixelLab transfer_outfit</h1><div id="root"></div>
<script>
let seen={};
async function tick(){
 const s=await (await fetch('/status')).json(); const root=document.getElementById('root');
 let h='';
 for(const it of s){
  h+=`<h2>${it.item} — 묶음 ${it.done}/${it.total} ${it.built?'<span class=ok>· 조립됨</span>':''}</h2>`;
  for(const b of it.batches){
   const cls=b.state=='완료'?'ok':(b.state.startsWith('생성')?'run':'wait');
   h+=`<div class=b><b>${b.name}</b> <span class=${cls}>${b.state}</span> <small>${b.frames}</small>`+
      `<img src="/img/in/${it.item}/${b.name}?t=1"><img src="/img/out/${it.item}/${b.name}?t=${b.stamp}"></div>`;
  }
  if(it.built) h+=`<div class=b><b>맨몸에 다시 입힌 31 프레임 (게임 방식)</b><img src="/img/merged/${it.item}/x?t=${Date.now()>>14}"></div>`;
 }
 if(h!==seen.h){root.innerHTML=h; seen.h=h;}
}
tick(); setInterval(tick,3000);
</script></body></html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype, code=200):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split('?')[0]
        try:
            if path == '/':
                self.send(PAGE.encode('utf-8'), 'text/html; charset=utf-8')
            elif path == '/status':
                self.send(json.dumps(status(), ensure_ascii=False).encode('utf-8'), 'application/json')
            elif path.startswith('/img/'):
                _, _, kind, it, name = path.split('/', 4)
                body = merged_image(it) if kind == 'merged' else batch_image(it, name, kind)
                self.send(body, 'image/png')
            else:
                self.send(b'', 'text/plain', 404)
        except Exception as e:                                   # 쓰는 중인 파일을 읽다 실패해도 화면은 계속
            self.send(str(e).encode('utf-8'), 'text/plain; charset=utf-8', 500)


if __name__ == '__main__':
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    print('진행 화면 http://127.0.0.1:%d' % PORT)
    webbrowser.open('http://127.0.0.1:%d' % PORT)
    srv.serve_forever()
