"""세트 x 베개 조합 생성 진행 화면 (tools/pillow_combos.py) — 처음 뷰어(outfit_progress.py)와 같은 모양 (2026-12-02).

    python tools/combo_progress.py          # 브라우저로 실시간 보기 (http://127.0.0.1:8765, 3초마다 자동 갱신)
    python tools/combo_progress.py --text   # 콘솔에 한 번 출력

화면:
- 전체 진행률(동작 단위), 남은 시간, 방금 나온 그림 (10분 넘게 없으면 경고)
- 조합마다 한 줄: 8 동작을 칸 하나씩 (보라 = 끝남, 노랑 깜빡 = 지금 그리는 중), 칸을 누르면 그 동작 GIF
- '8동작' 버튼: 그 조합의 동작 GIF 를 한 번에 (왼쪽 = 베개 바꾸기 전 세트 그림, 오른쪽 = 베개 바꾼 것)
"""
import http.server
import json
import sys
import time
import urllib.parse
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PT = ROOT / 'resource/concept/first_pillow_test'
SETS = ['mint', 'night', 'wool', 'fruit', 'basic']          # tools/pillow_combos.py 와 같은 순서
PILLOWS = ['buckwheat', 'cloud', 'monster', 'nightmare']
MOTIONS = ['run', 'idle', 'attack', 'dash', 'jump', 'waking', 'hit', 'dead']
SET_KO = {'mint': '박하', 'night': '밤하늘', 'wool': '양털', 'fruit': '과일', 'basic': '기본'}
PILLOW_KO = {'buckwheat': '메밀', 'cloud': '구름', 'monster': '괴물', 'nightmare': '악몽'}
MOTION_KO = {'run': '달리기', 'idle': '대기', 'attack': '공격', 'dash': '대시', 'jump': '점프', 'waking': '깨어나기',
             'hit': '피격', 'dead': '쓰러짐'}
PORT = 8765


def files(st, pl, m):
    """(끝났는지 보는 파일, 보여줄 GIF, 시작했는지 보는 파일)"""
    w = PT / pl / f'whole_{st}'
    if m == 'run':
        return w / 'compare.png', w / f'run_{st}_{pl}.gif', w / 'ref.png'
    return w / m / 'compare.png', w / m / f'{m}.gif', w / m / 'ref.png'


def status():
    rows, stamps = [], []
    working = None
    for st in SETS:
        for pl in PILLOWS:
            have = []
            for m in MOTIONS:
                done, gif, ref = files(st, pl, m)
                if done.exists():
                    have.append(m)
                    stamps.append((done.stat().st_mtime, st, pl, m))
                elif ref.exists() and working is None:
                    working = (st, pl, m)
            rows.append({'id': f'{st}+{pl}', 'name': f'{SET_KO[st]} + {PILLOW_KO[pl]}', 'have': have, 'n': len(have)})
    # 지금 그리는 동작: 시작(ref)했는데 안 끝난 것, 없으면 마지막으로 끝난 것 다음 동작
    stamps.sort()
    if working is None and stamps:
        _, st, pl, m = stamps[-1]
        i = MOTIONS.index(m)
        if i + 1 < len(MOTIONS):
            working = (st, pl, MOTIONS[i + 1])
        else:
            k = SETS.index(st) * len(PILLOWS) + PILLOWS.index(pl) + 1
            if k < len(SETS) * len(PILLOWS):
                working = (SETS[k // len(PILLOWS)], PILLOWS[k % len(PILLOWS)], 'run')
    total = len(SETS) * len(PILLOWS) * len(MOTIONS)
    done = sum(r['n'] for r in rows)
    recent = [s[0] for s in stamps if time.time() - s[0] < 3 * 3600][-20:]
    gaps = sorted(b - a for a, b in zip(recent, recent[1:]) if 0 < b - a < 900)
    eta = gaps[len(gaps) // 2] * (total - done) if gaps else None
    latest = None
    if stamps:
        t, st, pl, m = stamps[-1]
        latest = {'id': f'{st}+{pl}', 'name': f'{SET_KO[st]} + {PILLOW_KO[pl]}', 'motion': m, 'ko': MOTION_KO[m],
                  'ago': int(time.time() - t)}
    return {'rows': rows, 'motions': MOTIONS, 'ko': MOTION_KO, 'done': done, 'total': total, 'eta': eta,
            'latest': latest, 'working': ({'id': f'{working[0]}+{working[1]}', 'motion': working[2]} if working else None),
            'combos_done': sum(r['n'] == len(MOTIONS) for r in rows), 'combos': len(rows), 'now': time.strftime('%H:%M:%S')}


PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>세트 x 베개 조합 진행</title>
<style>
body{margin:0;background:#1b1a2b;color:#e9e6f5;font:15px/1.5 'Malgun Gothic',sans-serif}
main{max-width:1200px;margin:0 auto;padding:20px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:17px;margin:24px 0 8px} .sub{color:#a9a3c6;margin-bottom:16px}
.top{display:flex;gap:20px;flex-wrap:wrap}
.card{background:#26243a;border-radius:10px;padding:14px 16px;flex:1;min-width:300px}
.bar{height:14px;background:#3a3755;border-radius:7px;overflow:hidden;margin:8px 0}
.bar>i{display:block;height:100%;background:linear-gradient(90deg,#8f7cf0,#e08ab5)}
table{width:100%;border-collapse:collapse} td,th{padding:5px 6px;text-align:left;border-bottom:1px solid #34314d;vertical-align:middle}
th{color:#a9a3c6;font-weight:normal} tr.set td{border-top:2px solid #4a4668}
.dots{display:inline-flex;gap:3px} .dots b{width:30px;height:16px;border-radius:3px;background:#3a3755;display:inline-block;
 font:normal 10px/16px 'Malgun Gothic';text-align:center;color:#8a85a8}
.dots b.on{background:#9b86ff;color:#1b1a2b;cursor:pointer} .dots b.sel{outline:2px solid #ffd27a}
.dots b.work{background:#ffd27a;color:#1b1a2b;animation:blink 1s infinite} @keyframes blink{50%{opacity:.35}}
img.pix{image-rendering:pixelated;max-width:100%;border-radius:6px;background:#959fc8}
.gifs{display:flex;gap:14px;flex-wrap:wrap} .gifs figure{margin:0} .gifs figcaption{color:#a9a3c6;font-size:13px}
.warn{color:#ffb4a8} .ok{color:#9fe0b4}
button{background:#3a3755;color:#e9e6f5;border:0;border-radius:6px;padding:4px 10px;cursor:pointer}
</style></head><body><main>
<h1>세트 x 베개 조합 생성 진행 (세트 그림 위에 Codex 로 베개만 바꿔 통째로)</h1><div class="sub" id="sub"></div>
<div class="top">
 <div class="card"><div id="total"></div><div class="bar"><i id="totalbar"></i></div><div id="eta"></div><div id="ago"></div></div>
</div>
<div class="card" style="margin-top:20px"><table><thead><tr><th>조합</th><th>동작 (보라 = 끝남, 노랑 = 그리는 중, 누르면 GIF)</th><th>개수</th><th></th></tr></thead>
<tbody id="rows"></tbody></table></div>
<h2 id="vt">결과</h2>
<div class="card"><div class="gifs" id="view"></div></div>
</main><script>
let sel=null, sig='';
function dots(r,s){return '<span class="dots">'+s.motions.map(m=>{const on=r.have.includes(m);
 const w=s.working&&s.working.id===r.id&&s.working.motion===m&&!on;
 const c=(on?'on':'')+(w?' work':'')+((sel&&sel.id===r.id&&sel.m===m)?' sel':'');
 return '<b class="'+c+'" title="'+s.ko[m]+'" '+(on?'onclick="pick(\\''+r.id+'\\',\\''+m+'\\')"':'')+'>'+s.ko[m].slice(0,2)+'</b>'}).join('')+'</span>'}
function pick(id,m){sel={id,m}; sig=''; tick();}
function all(id){sel={id,m:null}; sig=''; tick();}
function gif(id,m,ko){return '<figure><img class="pix" src="/gif?c='+encodeURIComponent(id)+'&m='+m+'&t='+Date.now()+
 '"><figcaption>'+ko+'</figcaption></figure>'}
async function tick(){
 try{
  const s=await (await fetch('/api/status')).json();
  document.getElementById('sub').textContent='마지막 확인 '+s.now+' · 3초마다 자동 갱신';
  const pct=s.total?Math.round(s.done/s.total*100):0;
  document.getElementById('total').textContent='전체 동작 '+s.done+' / '+s.total+' ('+pct+'%) · 끝난 조합 '+s.combos_done+' / '+s.combos;
  document.getElementById('totalbar').style.width=pct+'%';
  document.getElementById('eta').textContent=s.eta?('남은 시간 약 '+Math.floor(s.eta/3600)+'시간 '+Math.floor(s.eta%3600/60)+'분'):'';
  const ago=document.getElementById('ago');
  if(s.latest){
   ago.textContent='방금 나온 그림: '+s.latest.name+' · '+s.latest.ko+' ('+Math.floor(s.latest.ago/60)+'분 '+(s.latest.ago%60)+'초 전)';
   ago.className=s.latest.ago>600?'warn':'';
   if(s.latest.ago>600) ago.textContent+=' — 10분 넘게 새 그림이 없어요. 생성이 멈췄을 수 있어요';
  }
  let last='';
  document.getElementById('rows').innerHTML=s.rows.map(r=>{const st=r.id.split('+')[0]; const cls=(last&&st!==last)?' class="set"':''; last=st;
   return '<tr'+cls+'><td>'+r.name+'</td><td>'+dots(r,s)+'</td><td class="'+(r.n===s.motions.length?'ok':'')+'">'+r.n+'/'+s.motions.length+
   '</td><td>'+(r.n?'<button onclick="all(\\''+r.id+'\\')">8동작</button>':'')+'</td></tr>'}).join('');
  // 고른 게 없으면 방금 나온 그림
  const v=sel||(s.latest?{id:s.latest.id,m:s.latest.motion}:null);
  if(v){const r=s.rows.find(x=>x.id===v.id); const now=v.id+'|'+(v.m||'all')+'|'+r.n;
   if(now!==sig){sig=now;
    if(v.m){document.getElementById('vt').textContent='결과 — '+r.name+' · '+s.ko[v.m]+(sel?'':' (방금 나온 그림)')+'  (왼쪽 = 베개 바꾸기 전, 오른쪽 = 바꾼 것)';
     document.getElementById('view').innerHTML=gif(v.id,v.m,s.ko[v.m]);}
    else{document.getElementById('vt').textContent='결과 — '+r.name+' 8동작 ('+r.n+'/'+s.motions.length+')  (왼쪽 = 베개 바꾸기 전, 오른쪽 = 바꾼 것)';
     document.getElementById('view').innerHTML=s.motions.filter(m=>r.have.includes(m)).map(m=>gif(v.id,m,s.ko[m])).join('');}}}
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
            elif u.path == '/gif':
                st, pl = q['c'].split('+')
                if st not in SETS or pl not in PILLOWS or q['m'] not in MOTIONS:
                    raise FileNotFoundError
                self.send(files(st, pl, q['m'])[1].read_bytes(), 'image/gif')
            else:
                self.send_error(404)
        except Exception:
            self.send_error(404)


def text():
    s = status()
    print(f"세트 x 베개 조합 진행 ({s['now']})  동작 {s['done']}/{s['total']}, 조합 {s['combos_done']}/{s['combos']}")
    for r in s['rows']:
        if r['n']:
            print(f"  {r['name']}: {r['n']}/{len(s['motions'])}")
    if s['eta']:
        print(f"남은 시간 약 {int(s['eta'] // 3600)}시간 {int(s['eta'] % 3600 // 60)}분")


def main():
    if '--text' in sys.argv:
        text()
        return
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    url = f'http://127.0.0.1:{PORT}'
    print(url, flush=True)
    webbrowser.open(url)
    srv.serve_forever()


if __name__ == '__main__':
    main()
