"""장비 외형 생성 진행 + 도트 크기 점검 화면 (tools/body_gen.py: 맨몸 위에 Codex 로 장비를 그리는 방식).

    python tools/outfit_progress.py          # 브라우저로 실시간 보기 (http://127.0.0.1:8765, 3초마다 자동 갱신)
    python tools/outfit_progress.py --text   # 콘솔에 한 번 출력

화면:
- 장비마다 프레임별 생성 여부 (칸 하나 = 프레임 하나), 전체 진행률, 남은 시간, 방금 나온 그림
- 칸을 누르면 그 프레임 점검: Codex 원본에 도트 격자를 겹친 그림 / 격자대로 읽은 도트 / 원래 맨몸,
  격자 맞음(칸 안이 한 색인 비율)과 맨몸 일치율(장비 밖 맨몸 도트가 그대로인 비율), 1도트가 몇 px 로 그려졌는지
- 장비마다 지금까지 나온 프레임을 맨몸에 입힌 모습 (게임 크기 1도트 = 2px 의 2배)
"""
import http.server
import io
import json
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import items  # noqa: E402
import body_gen as bg  # noqa: E402

ORDER = ['hat_berry', 'hat_nightcap', 'hat_mint', 'hat_moon', 'hat_wool',
         'pj_stripe', 'pj_wool', 'pj_peach', 'pj_starry',
         'pillow_feather', 'pillow_buckwheat', 'pillow_cloud', 'pillow_monster', 'pillow_nightmare']
FRAMES = [(st, k) for st in bg.STATES for k in range(len(bg.LAY['states'][st]['cells']))]
PORT = 8765
BG = (40, 38, 64, 255)
_cache = {}


def cached(key, path, fn):
    """그림 파일이 바뀌지 않았으면 다시 계산하지 않는다"""
    m = path.stat().st_mtime
    if key not in _cache or _cache[key][0] != m:
        _cache[key] = (m, fn())
    return _cache[key][1]


def name_of(item):
    return items.ITEMS[item]['name'] if item in items.ITEMS else item


def frame_path(item, st, k):
    return bg.WORK / item / f'{st}{k}.png'


def status():
    rows, stamps = [], []
    for it in ORDER:
        have = []
        for st, k in FRAMES:
            p = frame_path(it, st, k)
            if p.exists():
                have.append(f'{st}{k}')
                stamps.append((p.stat().st_mtime, it, st, k))
        rows.append({'id': it, 'name': name_of(it), 'have': have, 'n': len(have)})
    started = [r for r in rows if r['n']]
    total = len(FRAMES) * len(ORDER)
    done = sum(r['n'] for r in rows)
    stamps.sort()
    eta = None
    recent = [s[0] for s in stamps if time.time() - s[0] < 3 * 3600][-20:]
    gaps = sorted(b - a for a, b in zip(recent, recent[1:]) if 0 < b - a < 900)
    if gaps and started:
        left = sum(len(FRAMES) - r['n'] for r in started)        # 시작한 장비의 남은 프레임
        eta = gaps[len(gaps) // 2] * left
    latest = None
    if stamps:
        t, it, st, k = stamps[-1]
        latest = {'item': it, 'name': name_of(it), 'frame': f'{st}{k}', 'ago': int(time.time() - t)}
    return {'rows': rows, 'frames': [f'{s}{k}' for s, k in FRAMES], 'done': done, 'total': total, 'eta': eta,
            'latest': latest, 'now': time.strftime('%H:%M:%S')}


def split(f):
    st = f.rstrip('0123456789')
    return st, int(f[len(st):])


def png(im):
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def dots_img(d, scale):
    im = Image.new('RGBA', (d.shape[1], d.shape[0]), BG)
    im.alpha_composite(Image.fromarray(d))
    return im.resize((d.shape[1] * scale, d.shape[0] * scale), Image.NEAREST)


def check(item, f):
    """한 프레임 점검 그림 + 숫자"""
    st, k = split(f)
    p = frame_path(item, st, k)
    g, b, lay, cut = bg.frame_layer(item, st, k)
    fit, py, px = bg.grid_fit(p)
    outside = (b[..., 3] > 0) & (lay[..., 3] == 0) & ~cut
    same = outside & (np.abs(g[..., :3].astype(int) - b[..., :3].astype(int)).sum(-1) <= bg.DIFF) & (g[..., 3] > 0)
    match = same.sum() / max(outside.sum(), 1)
    # 확대할 곳: 장비 둘레 (없으면 전체)
    m = lay[..., 3] > 0
    if m.any():
        ys, xs = np.nonzero(m)
        y0, y1 = max(ys.min() - 3, 0), min(ys.max() + 4, bg.CELL)
        x0, x1 = max(xs.min() - 3, 0), min(xs.max() + 4, bg.CELL)
    else:
        y0, x0, y1, x1 = 0, 0, bg.CELL, bg.CELL
    S = max(4, min(14, 420 // max(y1 - y0, x1 - x0)))
    # 1) Codex 원본 같은 곳을 같은 배율로 + 도트 격자선
    src = Image.open(p).convert('RGBA')
    crop = src.crop((int(x0 * px), int(y0 * py), int(x1 * px), int(y1 * py)))
    a = crop.resize(((x1 - x0) * S, (y1 - y0) * S), Image.BILINEAR)
    dr = ImageDraw.Draw(a)
    for i in range(x1 - x0 + 1):
        dr.line([(i * S, 0), (i * S, a.height)], fill=(0, 0, 0, 90))
    for j in range(y1 - y0 + 1):
        dr.line([(0, j * S), (a.width, j * S)], fill=(0, 0, 0, 90))
    # 2) 격자대로 읽은 도트  3) 원래 맨몸
    bimg = dots_img(np.ascontiguousarray(g[y0:y1, x0:x1]), S)
    cimg = dots_img(np.ascontiguousarray(b[y0:y1, x0:x1]), S)
    W = a.width
    out = Image.new('RGBA', (W * 3 + 40, a.height), (27, 26, 43, 255))
    for n, im in enumerate((a, bimg, cimg)):
        out.paste(im, (n * (W + 20), 0))
    info = {'fit': round(float(fit) * 100, 1), 'match': round(float(match) * 100, 1),
            'px': round(float(px), 2), 'py': round(float(py), 2), 'size': f'{src.width}x{src.height}'}
    return out, info


def preview(item):
    """지금까지 나온 프레임을 맨몸에 입힌 모습 (동작마다 한 줄)"""
    S = 2
    rows = []
    for st in bg.STATES:
        body = bg.body_dots(st)
        n = len(bg.LAY['states'][st]['cells'])
        row = Image.new('RGBA', (bg.CELL * S * 6, bg.CELL * S), BG)
        for k in range(n):
            p = frame_path(item, st, k)
            if p.exists():
                _, b, lay, cut = cached(('fl', item, st, k), p, lambda: bg.frame_layer(item, st, k, body))
                b = b.copy()
                b[cut] = 0
                im = Image.fromarray(b)
                im.alpha_composite(Image.fromarray(lay))
            else:
                im = Image.fromarray(body[:, k * bg.CELL:(k + 1) * bg.CELL]).copy()
                im.putalpha(Image.fromarray((np.asarray(im)[..., 3] // 4).astype(np.uint8)))   # 아직: 흐리게 맨몸
            t = Image.new('RGBA', im.size, BG)
            t.alpha_composite(im)
            row.paste(t.resize((bg.CELL * S, bg.CELL * S), Image.NEAREST), (k * bg.CELL * S, 0))
        rows.append(row)
    out = Image.new('RGBA', (rows[0].width, sum(r.height for r in rows)), BG)
    for i, r in enumerate(rows):
        out.paste(r, (0, i * r.height))
    return out


PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>장비 생성 진행</title>
<style>
body{margin:0;background:#1b1a2b;color:#e9e6f5;font:15px/1.5 'Malgun Gothic',sans-serif}
main{max-width:1200px;margin:0 auto;padding:20px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:17px;margin:24px 0 8px} .sub{color:#a9a3c6;margin-bottom:16px}
.top{display:flex;gap:20px;flex-wrap:wrap}
.card{background:#26243a;border-radius:10px;padding:14px 16px;flex:1;min-width:300px}
.bar{height:14px;background:#3a3755;border-radius:7px;overflow:hidden;margin:8px 0}
.bar>i{display:block;height:100%;background:linear-gradient(90deg,#8f7cf0,#e08ab5)}
table{width:100%;border-collapse:collapse} td,th{padding:5px 6px;text-align:left;border-bottom:1px solid #34314d;vertical-align:middle}
th{color:#a9a3c6;font-weight:normal}
.dots{display:inline-flex;gap:2px;flex-wrap:wrap} .dots b{width:13px;height:13px;border-radius:3px;background:#3a3755;display:inline-block}
.dots b.on{background:#9b86ff;cursor:pointer} .dots b.sel{outline:2px solid #ffd27a} .dots i{width:6px;display:inline-block}
img.pix{image-rendering:pixelated;max-width:100%;border-radius:6px}
.lbl{display:flex;gap:20px;color:#a9a3c6;font-size:13px;margin-bottom:6px} .lbl span{flex:1}
.num{display:flex;gap:24px;flex-wrap:wrap;margin:6px 0 10px} .num b{font-size:20px;color:#fff}
.warn{color:#ffb4a8} .ok{color:#9fe0b4}
button{background:#3a3755;color:#e9e6f5;border:0;border-radius:6px;padding:4px 10px;cursor:pointer}
</style></head><body><main>
<h1>장비 생성 진행 (맨몸 위에 sprite-gen Codex)</h1><div class="sub" id="sub"></div>
<div class="top">
 <div class="card"><div id="total"></div><div class="bar"><i id="totalbar"></i></div><div id="eta"></div><div id="ago"></div></div>
</div>
<div class="card" style="margin-top:20px"><table><thead><tr><th>장비</th><th>프레임 (보라 = 생성됨, 누르면 점검)</th><th>개수</th><th></th></tr></thead>
<tbody id="rows"></tbody></table></div>
<h2 id="cht">도트 크기 점검 — 위 표에서 보라색 칸을 누르세요</h2>
<div class="card" id="chk" style="display:none">
 <div class="num" id="nums"></div>
 <div class="lbl"><span>Codex 원본 (검은 선 = 캐릭터 도트 격자)</span><span>격자대로 읽은 도트</span><span>원래 맨몸</span></div>
 <img class="pix" id="chkimg">
</div>
<h2 id="pvt">입힌 모습</h2>
<div class="card"><img class="pix" id="pv"></div>
</main><script>
let sel=null, pvItem=null, sig='';
function dots(r,frames){let last='';return '<span class="dots">'+frames.map(f=>{const st=f.replace(/[0-9]+$/,'');
 const gap=(last&&st!==last)?'<i></i>':''; last=st; const on=r.have.includes(f);
 const s=(sel&&sel.item===r.id&&sel.f===f)?' sel':'';
 return gap+'<b class="'+(on?'on':'')+s+'" title="'+f+'" '+(on?'onclick="pick(\\''+r.id+'\\',\\''+f+'\\')"':'')+'></b>'}).join('')+'</span>'}
function pick(item,f){sel={item,f}; pvItem=item; load(); tick();}
async function load(){
 if(!sel) return;
 document.getElementById('chk').style.display='';
 const info=await (await fetch('/api/check?item='+sel.item+'&f='+sel.f)).json();
 const name=info.name;
 document.getElementById('cht').textContent='도트 크기 점검 — '+name+' · '+sel.f;
 document.getElementById('nums').innerHTML=
  '<div>격자 맞음 <b class="'+(info.fit>=75?'ok':'warn')+'">'+info.fit+'%</b><br><small>칸 안이 한 가지 색인 비율</small></div>'+
  '<div>맨몸 일치 <b class="'+(info.match>=90?'ok':'warn')+'">'+info.match+'%</b><br><small>장비 밖 맨몸 도트가 그대로인 비율</small></div>'+
  '<div>1도트 = <b>'+info.px+'</b> px<br><small>Codex 그림 '+info.size+' / 85도트</small></div>';
 document.getElementById('chkimg').src='/check.png?item='+sel.item+'&f='+sel.f+'&t='+Date.now();
}
async function tick(){
 try{
  const s=await (await fetch('/api/status')).json();
  document.getElementById('sub').textContent='마지막 확인 '+s.now+' · 3초마다 자동 갱신';
  const pct=s.total?Math.round(s.done/s.total*100):0;
  document.getElementById('total').textContent='전체 프레임 '+s.done+' / '+s.total+'장 ('+pct+'%)';
  document.getElementById('totalbar').style.width=pct+'%';
  document.getElementById('eta').textContent=s.eta?('시작한 장비 남은 시간 약 '+Math.floor(s.eta/3600)+'시간 '+Math.floor(s.eta%3600/60)+'분'):'';
  const ago=document.getElementById('ago');
  if(s.latest){
   ago.textContent='방금 나온 그림: '+s.latest.name+' · '+s.latest.frame+' ('+Math.floor(s.latest.ago/60)+'분 '+(s.latest.ago%60)+'초 전)';
   ago.className=s.latest.ago>600?'warn':'';
   if(s.latest.ago>600) ago.textContent+=' — 10분 넘게 새 그림이 없어요. 생성이 멈췄을 수 있어요';
   if(!pvItem) pvItem=s.latest.item;
  }
  document.getElementById('rows').innerHTML=s.rows.map(r=>'<tr><td>'+r.name+'</td><td>'+dots(r,s.frames)+'</td><td>'+r.n+'/'+s.frames.length+
   '</td><td>'+(r.n?'<button onclick="pvItem=\\''+r.id+'\\';sig=\\'\\';tick()">입힌 모습</button>':'')+'</td></tr>').join('');
  if(pvItem){const r=s.rows.find(x=>x.id===pvItem); const now=pvItem+r.n;
   if(now!==sig){sig=now; document.getElementById('pvt').textContent='입힌 모습 — '+r.name+' ('+r.n+'/'+s.frames.length+', 흐린 건 아직 안 나온 프레임)';
    document.getElementById('pv').src='/preview.png?item='+pvItem+'&t='+Date.now();}}
 }catch(e){document.getElementById('sub').textContent='서버에 연결할 수 없어요 (창을 닫았나요?)';}
}
tick(); setInterval(tick,3000);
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
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        try:
            if u.path == '/':
                self.send(PAGE.encode('utf-8'), 'text/html; charset=utf-8')
            elif u.path == '/api/status':
                self.send(json.dumps(status(), ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')
            elif u.path in ('/api/check', '/check.png'):
                item, f = q['item'], q['f']
                if item not in ORDER or f not in [f'{s}{k}' for s, k in FRAMES]:
                    raise FileNotFoundError
                st, k = split(f)
                im, info = cached(('chk', item, f), frame_path(item, st, k), lambda: check(item, f))
                if u.path == '/check.png':
                    self.send(png(im), 'image/png')
                else:
                    info = dict(info, name=name_of(item))
                    self.send(json.dumps(info, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')
            elif u.path == '/preview.png':
                item = q['item']
                if item not in ORDER:
                    raise FileNotFoundError
                self.send(png(preview(item)), 'image/png')
            else:
                self.send_error(404)
        except Exception:
            self.send_error(404)


def text():
    s = status()
    print(f"장비 생성 진행 ({s['now']})  전체 {s['done']}/{s['total']}장")
    for r in s['rows']:
        if r['n']:
            print(f"  {r['name']}: {r['n']}/{len(s['frames'])}")
    if s['eta']:
        print(f"남은 시간 약 {int(s['eta'] // 3600)}시간 {int(s['eta'] % 3600 // 60)}분")


def main():
    if '--text' in sys.argv:
        text()
        return
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    url = f'http://127.0.0.1:{PORT}'
    print(f'진행 상황 화면: {url}  (끝내려면 Ctrl+C)', flush=True)
    if '--no-browser' not in sys.argv:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main()
