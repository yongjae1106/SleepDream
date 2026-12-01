"""Git 개발 통계 보고서: 시작일, 개발 기간, 총 커밋, 일별 커밋 수.

    python tools/audit.py [브랜치=HEAD] [--out 폴더]   # -> <폴더>/audit.md, audit.json, audit_daily.png

- 기준: 지금 브랜치(HEAD)에서 닿는 모든 커밋, 날짜는 작성일(author date, 로컬 시간대).
- 개발 기간: 첫 커밋 날짜 ~ 마지막 커밋 날짜 (양 끝 포함 일수), 커밋한 날 수도 함께.
- 일별 그래프: 첫날부터 마지막 날까지 하루도 빠짐없이 (커밋 없는 날은 0).
"""
import json
import subprocess
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                          errors='replace', check=True).stdout


def collect(ref='HEAD'):
    lines = git('log', ref, '--format=%ad\t%an\t%s', '--date=short').strip().splitlines()
    commits = [ln.split('\t', 2) for ln in lines if ln]
    days = Counter(date.fromisoformat(d) for d, _, _ in commits)
    start, end = min(days), max(days)
    span = (end - start).days + 1
    daily = [(start + timedelta(i), days.get(start + timedelta(i), 0)) for i in range(span)]
    first = commits[-1]                                  # git log 는 최신부터: 맨 끝이 첫 커밋
    return {
        'ref': ref,
        'start': start.isoformat(), 'end': end.isoformat(),
        'days': span, 'active_days': len(days),
        'commits': len(commits),
        'authors': dict(Counter(a for _, a, _ in commits)),
        'busiest': max(days.items(), key=lambda kv: kv[1])[0].isoformat(),
        'busiest_count': max(days.values()),
        'per_active_day': round(len(commits) / len(days), 1),
        'first_commit': first[2],
        'daily': [(d.isoformat(), n) for d, n in daily],
    }


def chart(stats, path, w=1200, h=420):
    """일별 커밋 막대 그래프 PNG (matplotlib 없이 PIL 로)"""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype('malgun.ttf', 15) if Path('C:/Windows/Fonts/malgun.ttf').exists() else ImageFont.load_default()
    img = Image.new('RGB', (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    daily = stats['daily']
    top = max(n for _, n in daily)
    left, right, y0, y1 = 50, w - 20, 30, h - 50
    bw = (right - left) / len(daily)
    for k in range(0, top + 1, max(1, top // 4)):
        y = y1 - (y1 - y0) * k / top
        d.line([(left, y), (right, y)], fill=(230, 228, 240))
        d.text((10, y - 9), str(k), fill=(94, 84, 134), font=font)
    for i, (day, n) in enumerate(daily):
        x = left + i * bw
        if n:
            d.rectangle([x + 2, y1 - (y1 - y0) * n / top, x + bw - 2, y1], fill=(90, 74, 160))
        if i % max(1, len(daily) // 8) == 0 or i == len(daily) - 1:
            d.text((x, y1 + 8), day[5:], fill=(94, 84, 134), font=font)
    img.save(path)


def report(stats):
    return '\n'.join([
        '# Git 개발 통계',
        '',
        f"- 기준 브랜치: `{stats['ref']}`",
        f"- 시작일: {stats['start']} (첫 커밋: {stats['first_commit']})",
        f"- 마지막 커밋: {stats['end']}",
        f"- 개발 기간: {stats['days']}일 (그중 커밋한 날 {stats['active_days']}일)",
        f"- 총 커밋: {stats['commits']}개 (커밋한 날 하루 평균 {stats['per_active_day']}개)",
        f"- 가장 많이 커밋한 날: {stats['busiest']} ({stats['busiest_count']}개)",
        '',
        '| 날짜 | 커밋 |',
        '|---|---|',
        *[f'| {d} | {n} |' for d, n in stats['daily'] if n],
        '',
    ])


if __name__ == '__main__':
    args = sys.argv[1:]
    out = Path(args[args.index('--out') + 1]) if '--out' in args else ROOT / 'resource/concept/audit'
    ref = next((a for a in args if not a.startswith('--') and (not args or a != str(out))), 'HEAD')
    out.mkdir(parents=True, exist_ok=True)
    s = collect(ref)
    (out / 'audit.json').write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding='utf-8')
    (out / 'audit.md').write_text(report(s), encoding='utf-8')
    chart(s, out / 'audit_daily.png')
    print(report(s))
