"""90초 발표 PPT: 게임 소개 / Git 개발 통계 / 게임 시연 영상 (2026-12-02).

    python tools/audit.py                    # 먼저 Git 통계 (resource/concept/audit/audit.json)
    python tools/make_deck.py [영상.mp4]      # -> 2023182041_이용재_3차발표_90초.pptx

- 템플릿: 2차 발표 90초 파일의 레이아웃(CONTENT: 보랏빛 배경 + 위 띠)과 글꼴(NEXON Lv1 Gothic)을 그대로 쓴다.
- 일별 커밋 그래프는 PowerPoint 차트(값을 고칠 수 있음). 영상이 없으면 시연 슬라이드에 영상 자리(게임 화면 + 안내)만.
- 발표 대본 (소개 25초 · 통계 15초 · 시연 50초): resource/concept/deck/대본.md
"""
import copy
import json
import sys
from datetime import date
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / '2023182041_이용재_2차발표_90초.pptx'
OUT = ROOT / '2023182041_이용재_3차발표_90초.pptx'
SHOT = ROOT / 'resource/concept/deck/intro_shot.png'
AUDIT = ROOT / 'resource/concept/audit/audit.json'
FONT = 'NEXON Lv1 Gothic Low OTF'
DARK, MID, BAND, WHITE = RGBColor(0x2B, 0x23, 0x50), RGBColor(0x5E, 0x54, 0x86), RGBColor(0x3A, 0x2E, 0x6E), RGBColor(255, 255, 255)
ACCENT = RGBColor(0x8A, 0x6C, 0xD8)


def text(slide, x, y, w, h, s, size=12, bold=False, color=DARK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for k, line in enumerate(s.split('\n')):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), bold, color
    return tb


def box(slide, x, y, w, h, fill=WHITE, round_=True):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE,
                                Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    if round_:
        sh.adjustments[0] = 0.08
    return sh


def header(slide, title, sub):
    """2차 발표와 같은 위 띠: 오른쪽 굵은 제목, 가운데 한 줄 요약"""
    text(slide, 2.3, 0.0, 4.6, 0.62, sub, 15, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 6.6, 0.0, 3.2, 0.62, title, 19, True, WHITE, PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)


SCRIPT = []


def notes(slide, s):
    """발표 대본: 템플릿 메모 양식에 본문 칸이 없어 PPT 메모 대신 resource/concept/deck/대본.md 로 모은다"""
    tf = slide.notes_slide.notes_text_frame
    if tf is not None:
        tf.text = s
    SCRIPT.append(s)


def clear_slides(prs):
    for sld in list(prs.slides._sldIdLst):
        prs.part.drop_rel(sld.rId)
        prs.slides._sldIdLst.remove(sld)


def slide_intro(prs, layout):
    s = prs.slides.add_slide(layout)
    header(s, '게임 소개', '잠들면 던전, 깨어나면 정비')
    # 게임 화면
    box(s, 0.42, 0.8, 5.06, 2.85, round_=False)
    s.shapes.add_picture(str(SHOT), Inches(0.45), Inches(0.83), Inches(5.0), Inches(2.8125))
    # 제목 + 장르
    box(s, 0.42, 3.72, 3.05, 0.45, BAND)
    text(s, 0.5, 3.72, 2.95, 0.45, '꿈속 던전  SleepDream', 17, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
    chip = box(s, 3.55, 3.78, 1.93, 0.33, WHITE)
    tf = chip.text_frame
    tf.margin_top = tf.margin_bottom = Inches(0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = '2D 횡스크롤 로그라이크'
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(11), True, BAND
    # 핵심 규칙
    text(s, 5.7, 0.78, 3.9, 0.32, '핵심 규칙', 14, True, WHITE)
    box(s, 5.7, 1.12, 3.88, 2.98)
    rules = [('현실', '침대에서 잠들기, 모은 꿈 조각으로\n강화·스킬·장비 교환'),
             ('꿈', '방 4종을 돌며 양·그림자를 물리치고\n조각을 모은다'),
             ('악몽 게이지', '오래 머물수록 보상↑ 위험↑,\n100%가 되면 보스 누르미'),
             ('탈출은 내 선택', '깨어나면 조각 보존,\n쓰러지면 절반을 잃는다')]
    for k, (t, d) in enumerate(rules):
        y = 1.22 + k * 0.71
        num = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.82), Inches(y + 0.04), Inches(0.34), Inches(0.34))
        num.fill.solid()
        num.fill.fore_color.rgb = BAND
        num.line.fill.background()
        nt = num.text_frame
        nt.margin_left = nt.margin_right = nt.margin_top = nt.margin_bottom = Inches(0)
        np_ = nt.paragraphs[0]
        np_.alignment = PP_ALIGN.CENTER
        nr = np_.add_run()
        nr.text = str(k + 1)
        nr.font.name, nr.font.size, nr.font.bold, nr.font.color.rgb = FONT, Pt(12), True, WHITE
        text(s, 6.25, y - 0.02, 3.25, 0.26, t, 12.5, True, DARK)
        text(s, 6.25, y + 0.22, 3.25, 0.46, d, 9.5, color=MID)
    # 조작법
    text(s, 0.42, 4.2, 2.0, 0.3, '조작법', 13, True, WHITE)
    keys = [('← →', '이동'), ('↑ / C', '점프'), ('Z', '공격 (3단 콤보)'), ('X', '대시 (무적)'),
            ('A · S', '스킬'), ('↓ + 점프', '발판 내려가기'), ('SPACE', '잠들기 · 깨어나기')]
    gap, w = 0.08, (9.16 - 0.08 * 6) / 7
    for k, (key, desc) in enumerate(keys):
        x = 0.42 + k * (w + gap)
        box(s, x, 4.52, w, 0.88)
        text(s, x, 4.56, w, 0.38, key, 15, True, BAND, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        text(s, x, 4.95, w, 0.4, desc, 9, color=MID, align=PP_ALIGN.CENTER)
    notes(s, '[25초] 꿈속 던전은 잠들면 던전, 깨어나면 정비하는 2D 횡스크롤 로그라이크입니다. '
             '현실에서 침대에 누우면 꿈속 방 네 곳 중 하나로 들어가, 양과 그림자를 물리치고 꿈 조각을 모읍니다. '
             '오래 머물수록 악몽 게이지가 올라 보상도 위험도 커지고, 100%가 되면 보스 누르미가 나타납니다. '
             '깨어날 때는 플레이어가 정합니다. 깨어나면 조각을 지키고, 쓰러지면 절반을 잃습니다. '
             '조작은 방향키 이동, Z 공격, X 대시, A·S 스킬, 스페이스로 잠들고 깨어납니다.')
    return s


def slide_stats(prs, layout, st):
    s = prs.slides.add_slide(layout)
    header(s, 'Git 개발 통계', f"{st['days']}일 동안 커밋 {st['commits']}개")
    fmt = lambda d: date.fromisoformat(d).strftime('%Y.%m.%d')  # noqa: E731
    cards = [('시작일', fmt(st['start']), f"첫 커밋 · {st['first_commit'][:14]}"),
             ('개발 기간', f"{st['days']}일", f"{fmt(st['start'])[5:]} ~ {fmt(st['end'])[5:]}"),
             ('총 커밋', f"{st['commits']}개", f"커밋한 날 {st['active_days']}일 · 하루 평균 {st['per_active_day']}개"),
             ('최다 커밋일', f"{st['busiest_count']}개", fmt(st['busiest']))]
    gap, w = 0.12, (9.16 - 0.12 * 3) / 4
    for k, (t, v, d) in enumerate(cards):
        x = 0.42 + k * (w + gap)
        box(s, x, 0.82, w, 1.22)
        text(s, x + 0.12, 0.88, w - 0.2, 0.3, t, 11, True, MID)
        text(s, x + 0.12, 1.14, w - 0.2, 0.5, v, 22 if len(v) > 6 else 26, True, BAND)
        text(s, x + 0.12, 1.68, w - 0.2, 0.3, d, 8.5, color=MID)
    # 일별 커밋 그래프 (PowerPoint 차트)
    box(s, 0.42, 2.16, 9.16, 3.2)
    text(s, 0.58, 2.22, 4, 0.3, '일별 커밋 수', 12, True, DARK)
    cd = CategoryChartData()
    cd.categories = [d[5:].replace('-', '/') for d, _ in st['daily']]
    cd.add_series('커밋', [n for _, n in st['daily']])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(2.5), Inches(9.0), Inches(2.82), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.name, ch.font.size, ch.font.color.rgb = FONT, Pt(8), MID
    plot = ch.plots[0]
    plot.gap_width = 40
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.font.size, dl.font.bold, dl.font.color.rgb = Pt(8), True, BAND
    dl.number_format, dl.number_format_is_linked = '0;;;', False      # 0 인 날은 숫자를 숨긴다
    ser = plot.series[0]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = ACCENT
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xE6, 0xE3, 0xF0)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(8)
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(7)
    ca.format.line.color.rgb = RGBColor(0xC8, 0xC2, 0xE0)
    notes(s, f"[15초] 개발은 {fmt(st['start'])}에 시작해 {st['days']}일 동안 커밋 {st['commits']}개를 남겼습니다. "
             f"커밋한 날은 {st['active_days']}일로, 한 번에 몰아서 크게 작업하는 편이었고 "
             f"가장 많이 커밋한 날은 {fmt(st['busiest'])}, {st['busiest_count']}개입니다.")
    return s


def slide_demo(prs, layout, video):
    s = prs.slides.add_slide(layout)
    header(s, '게임 시연', '현실 → 꿈 → 악몽 → 탈출')
    x, y, w, h = 0.9, 0.8, 8.2, 4.6125
    box(s, x - 0.04, y - 0.04, w + 0.08, h + 0.08, round_=False)
    if video and Path(video).exists():
        s.shapes.add_movie(str(video), Inches(x), Inches(y), Inches(w), Inches(h),
                           poster_frame_image=str(SHOT), mime_type='video/mp4')
    else:
        s.shapes.add_picture(str(SHOT), Inches(x), Inches(y), Inches(w), Inches(h))
        cover = box(s, x + w / 2 - 1.9, y + h / 2 - 0.35, 3.8, 0.7, BAND)
        cover.fill.fore_color.rgb = BAND
        tf = cover.text_frame
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = '▶ 시연 영상 (약 50초)'
        r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(16), True, WHITE
    notes(s, '[50초] (영상과 함께)\n'
             '0~8초 현실 방: 여기가 현실의 방입니다. 침대에서 스페이스를 누르면 잠이 듭니다.\n'
             '8~20초 구름 정원: 첫 꿈은 구름 정원입니다. 비탈을 타고 오르고, 튕김 베개로 높이 뛰어오릅니다. '
             '돌진하는 양은 Z 3단 콤보로 잡고, X 대시로 피합니다.\n'
             '20~30초 다른 방: 들어가는 방은 매번 무작위입니다. 별빛 도서관, 시계탑, 물 침실까지 방마다 지형과 장치가 다릅니다.\n'
             '30~42초 악몽: 시간이 지나면 악몽 게이지가 오르고 그림자가 따라붙습니다. 더 버틸지, 지금 깨어날지 여기서 고민하게 됩니다.\n'
             '42~50초 정비: 깨어나면 모은 조각으로 능력을 강화하고 장비를 바꿔 입은 뒤 다시 잠듭니다. 감사합니다.')
    return s


def main(video=None):
    st = json.loads(AUDIT.read_text(encoding='utf-8'))
    prs = Presentation(str(TEMPLATE))
    clear_slides(prs)
    layout = next(l for l in prs.slide_layouts if l.name == 'CONTENT')
    slide_intro(prs, layout)
    slide_stats(prs, layout, st)
    slide_demo(prs, layout, video)
    body = '\n\n'.join(f'## {k + 1}장\n{t}' for k, t in enumerate(SCRIPT))
    (ROOT / 'resource/concept/deck/대본.md').write_text('# 90초 발표 대본\n\n' + body + '\n', encoding='utf-8')
    prs.save(str(OUT))
    print(OUT)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
