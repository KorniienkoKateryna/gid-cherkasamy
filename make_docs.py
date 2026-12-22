"""Збирає опис проєкту (docx) і презентацію (pptx). Запуск: python make_docs.py"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor as PRGB
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt as PPt

HERE = Path(__file__).parent
SHOT = HERE / "docs" / "ui-screenshot.png"
AUTHOR = "Корнієнко Катерина Сергіївна, група МІСТ-1"
TITLE = "Гід Черкасами"


# =====================================================================
#  DOCX: звичайний акуратний документ, без кольорових заголовків і списків-кліше
# =====================================================================
def _font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)


def _para(d, text="", size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
          after=4, first_indent=True, before=0):
    p = d.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(after)
    pf.space_before = Pt(before)
    pf.line_spacing = 1.08
    if first_indent:
        pf.first_line_indent = Cm(1.0)
    if text:
        _font(p.add_run(text), size, bold, italic)
    return p


def _heading(d, text):
    p = _para(d, "", align=WD_ALIGN_PARAGRAPH.LEFT, after=2, first_indent=False, before=6)
    _font(p.add_run(text), 12.5, bold=True)
    p.paragraph_format.keep_with_next = True


def _cell(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.space_before = Pt(1)
    _font(p.add_run(text), 11.5, bold)


def build_docx(path):
    d = Document()
    for s in d.sections:
        s.top_margin = Cm(1.8)
        s.bottom_margin = Cm(1.6)
        s.left_margin = Cm(2.5)
        s.right_margin = Cm(1.5)
    d.styles["Normal"].font.name = "Times New Roman"

    p = _para(d, "", align=WD_ALIGN_PARAGRAPH.CENTER, after=0, first_indent=False)
    _font(p.add_run("ПІДСУМКОВИЙ ПРОЄКТ"), 14, bold=True)
    p = _para(d, "", align=WD_ALIGN_PARAGRAPH.CENTER, after=0, first_indent=False)
    _font(p.add_run("Чат-асистент «Гід Черкасами» (RAG + агент з інструментами)"), 13, bold=True)
    p = _para(d, "", align=WD_ALIGN_PARAGRAPH.CENTER, after=0, first_indent=False)
    _font(p.add_run("з дисципліни «Методи та системи штучного інтелекту»"), 12)
    p = _para(d, "", align=WD_ALIGN_PARAGRAPH.CENTER, after=6, first_indent=False)
    _font(p.add_run("Виконала: " + AUTHOR), 12, italic=True)

    _heading(d, "1. Задача")
    _para(d,
          "Я зробила чат-асистента про Черкаси. У нього можна запитати про історію міста і його "
          "заклади культури, дізнатися погоду або попросити скласти маршрут на день. Це тема 11 зі "
          "списку тем (агент + RAG). Під кожною відповіддю видно, які інструменти викликав агент і "
          "з яких статей взято факти, тож відповідь можна перевірити.")

    _heading(d, "2. Технології і модель")
    _para(d,
          "Мовна модель - gemini-3.5-flash-lite, звертаюсь до неї через OpenAI-сумісний API Gemini "
          "на безкоштовному тарифі. Для RAG статті розрізано на фрагменти по 1000 символів із "
          "перекриттям 150 (цей розмір я вибирала ще в лабораторній №5), фрагменти перетворено на "
          "вектори моделлю intfloat/multilingual-e5-base, а найближчі до питання шукаються за "
          "косинусною подібністю.")
    _para(d,
          "Агент працює циклом: модель повертає JSON або з викликом інструмента, або з фінальною "
          "відповіддю, і так не більше шести кроків. Інструментів чотири: пошук у статтях "
          "(search_docs), прогноз погоди з Open-Meteo (get_weather), список місць за категорією "
          "(list_places) і маршрут на день (build_route). Інтерфейс зроблено на Gradio. Ключ API "
          "береться зі змінної середовища або секретів Colab, у коді його немає.")

    _heading(d, "3. Дані")
    _para(d,
          "Корпус складається з 13 статей української Вікіпедії: про Черкаси та їхню історію, "
          "замок, краєзнавчий і художній музеї, філармонію, драматичний театр, зоопарк, бульвар "
          "Шевченка, пам'ятник Богдану Хмельницькому, ботанічний сад і бібліотеку, а також про ЧНУ. "
          "Разом це 348 фрагментів. Для маршрутів є окрема таблиця з 11 місць: категорія, чи місце "
          "під дахом, скільки приблизно триває візит, і координати (вони є лише для 6 місць). "
          "Тривалість візитів я оцінила на око, а не за довідниками.")

    _heading(d, "4. Результати перевірки")
    _para(d,
          "Перевірку проведено в Colab на невеликому наборі: 10 фактичних питань, 4 питання на "
          "вибір інструментів і 6 «поганих» запитів. Я запускала її двічі (19 і 22 грудня), бо "
          "відповіді моделі від запуску до запуску трохи відрізняються. Результати такі.",
          after=3)

    rows = [
        ("Перевірка", "Запуск 1", "Запуск 2"),
        ("Пошук у статтях (Hit Rate, 10 питань)", "@1 = 0,8;  @3 = 0,9;  @5 = 1,0", "так само"),
        ("Фактичні питання без RAG (просто модель)", "1 з 10", "0 з 10"),
        ("Фактичні питання з RAG", "9 з 10", "9 з 10"),
        ("Фактичні питання, агент з інструментами", "10 з 10", "9 з 10"),
        ("Вибір потрібних інструментів", "4 з 4", "4 з 4"),
        ("Порожні, безглузді, не по темі, небезпечні запити", "6 з 6", "6 з 6"),
    ]
    t = d.add_table(rows=len(rows), cols=3)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (a, b, c) in enumerate(rows):
        _cell(t.cell(i, 0), a, bold=(i == 0))
        _cell(t.cell(i, 1), b, bold=(i == 0), align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell(t.cell(i, 2), c, bold=(i == 0), align=WD_ALIGN_PARAGRAPH.CENTER)
    for r in t.rows:
        r.cells[0].width = Cm(8.2)
        r.cells[1].width = Cm(5.6)
        r.cells[2].width = Cm(3.0)

    _para(d,
          "Автоматично відповіді перевірялися за ключовою фразою, тому відповіді переглянуто й вручну. "
          "Без RAG модель найчастіше просить уточнити, про яке місто мова, або вигадує: для "
          "філармонії назвала 3 травня замість 1 червня 1955 року, а будівничим другого замку "
          "вказала Глинського замість Ошпана. Єдину правильну відповідь без RAG в першому запуску "
          "(про видр) зараховано швидше випадково, бо модель просто перелічила багато тварин. "
          "У другому запуску агент на питання про видр відповів, що в джерелах цього немає, хоча RAG "
          "відповів правильно: агент іноді перестраховується. Через такий розкид правильно казати "
          "«RAG 9 з 10, агент 9-10, без RAG 0-1», а не одне число.",
          before=5)

    _heading(d, "5. Обмеження")
    _para(d,
          "Тест маленький, тому це перевірка того, що все працює, а не точна статистика. У частини "
          "питань немає слова «Черкаси», через що порівняння з варіантом без RAG трохи несправедливе. "
          "Асистент знає лише 13 статей: години роботи, ціни й афішу він не знає і чесно про це "
          "каже. Час переходів між місцями без координат приблизний (15 хвилин), а маршрут "
          "інколи виходить задовгим або закоротким. Агент також не сперечається з користувачем: "
          "якщо написати «завтра дощ», а прогноз без опадів, він усе одно складе план під дахом. "
          "Безкоштовний ключ Gemini має ліміти запитів, тому застосунок обмежує частоту викликів. "
          "Для постійного публічного сервісу потрібен власний ключ.")

    _heading(d, "6. Як запустити")
    _para(d,
          "Найпростіше - відкрити в Colab зошит Proekt-Gid-Cherkasamy.ipynb, додати секрет "
          "GEMINI_API_KEY і виконати всі клітинки: він сам збере дані, проведе перевірку й дасть "
          "посилання на застосунок. Локально: pip install -r requirements.txt, задати змінну "
          "GEMINI_API_KEY і виконати python app.py. Докладніше - у файлі README.md.")

    _heading(d, "7. Використання ШІ")
    _para(d,
          "Код і тексти проєкту я готувала за допомогою ШІ-асистента Claude (Anthropic). "
          "Цифри в цьому описі взято з реального запуску зошита.")
    d.save(path)


# =====================================================================
#  PPTX: світла сітка в стилі Google, один акцент (синій) + нейтральні сірі
# =====================================================================
def C(h):
    return PRGB.from_string(h)


BG, INK, MUTED = C("FFFFFF"), C("202124"), C("5F6368")
LINE, SOFT = C("DADCE0"), C("F1F3F4")
BLUE, BLUE_SOFT = C("1A73E8"), C("E8F0FE")
GREY_BAR = C("9AA0A6")
FONT = "Segoe UI"


def box(s, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04, lw=1.0):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = PPt(lw)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    sh.shadow.inherit = False
    return sh


def hline(s, x, y, w, color=LINE, lw=1.0):
    return box(s, x, y, w, lw / 72, fill=color, shape=MSO_SHAPE.RECTANGLE)


def vline(s, x, y, h, color=LINE, lw=1.0):
    return box(s, x, y, lw / 72, h, fill=color, shape=MSO_SHAPE.RECTANGLE)


def txt(s, x, y, w, h, paras, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, spacing=4):
    """paras: str або список (text, size, bold, color)."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    if isinstance(paras, str):
        paras = [(paras, size, bold, color)]
    for i, item in enumerate(paras):
        t, sz, b, col = item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = PPt(spacing)
        r = p.add_run()
        r.text = t
        r.font.size = PPt(sz)
        r.font.bold = b
        r.font.color.rgb = col
        r.font.name = FONT
    return tb


def new_slide(prs, title=None, notes=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    if title:
        txt(s, 0.7, 0.45, 11.9, 0.9, title, size=32, anchor=MSO_ANCHOR.MIDDLE)
        hline(s, 0.75, 1.4, 11.85)
    n = len(prs.slides)
    txt(s, 0.7, 7.0, 6, 0.3, "Гід Черкасами", size=11, color=MUTED)
    txt(s, 11.7, 7.0, 0.9, 0.3, str(n), size=11, color=MUTED, align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def circle(s, x, y, d, fill=None, line=None, lw=1.0):
    return box(s, x, y, d, d, fill=fill, line=line, shape=MSO_SHAPE.OVAL, lw=lw)


def arrow(s, x, y, w=0.4, h=0.3, color=GREY_BAR, shape=MSO_SHAPE.RIGHT_ARROW):
    return box(s, x, y, w, h, fill=color, shape=shape)


def build_pptx(path):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    # ---------------- 1. титул ----------------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    cx, cy = 10.3, 3.75
    for r in (3.3, 2.4, 1.5, 0.7):
        circle(s, cx - r, cy - r, 2 * r, line=LINE, lw=1.0)
    circle(s, cx - 0.22, cy - 0.22, 0.44, fill=BLUE)
    circle(s, cx + 1.5 - 0.08, cy - 1.0 - 0.08, 0.16, fill=GREY_BAR)
    circle(s, cx - 2.0 - 0.08, cy + 1.2 - 0.08, 0.16, fill=GREY_BAR)
    circle(s, cx + 0.8 - 0.08, cy + 2.3 - 0.08, 0.16, fill=GREY_BAR)
    box(s, 0.85, 2.0, 2.5, 0.42, fill=BLUE_SOFT, radius=0.5)
    txt(s, 0.85, 2.0, 2.5, 0.42, "Підсумковий проєкт", size=13, color=BLUE, bold=True,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, 0.8, 2.65, 8, 1.3, TITLE, size=64, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, 0.85, 3.95, 8, 0.6, "RAG + агент з інструментами", size=26, color=MUTED)
    hline(s, 0.9, 5.2, 3.2)
    txt(s, 0.85, 5.35, 8, 1.1,
        [("«Методи та системи штучного інтелекту»", 16, False, MUTED),
         (AUTHOR, 16, False, INK)], spacing=3)
    s.notes_slide.notes_text_frame.text = (
        "Привітатися, назвати тему. Один рядок: це чат-асистент про Черкаси, який вміє відповідати "
        "за статтями, показувати погоду й складати маршрут.")

    # ---------------- 2. що вміє ----------------
    s = new_slide(prs, "Що вміє асистент",
                  "Ідея: приїхав у місто і не знаєш, куди піти. Три задачі: розповісти, підказати за "
                  "погодою, скласти маршрут. Під відповіддю завжди видно джерела й інструменти.")
    cols = [("01", "Розповідає", "Історія, пам'ятки й заклади культури. Відповідає за 13 статтями "
                                 "Вікіпедії і називає джерело."),
            ("02", "Дивиться погоду", "Прогноз на сьогодні чи завтра. Якщо дощ, радить місця під дахом."),
            ("03", "Складає маршрут", "Порядок місць, час візиту й переходів, пішки чи транспортом.")]
    for i, (num, head, body) in enumerate(cols):
        x = 0.75 + i * 4.05
        txt(s, x, 1.95, 1.2, 0.6, num, size=26, color=BLUE)
        hline(s, x + 0.05, 2.65, 3.6)
        txt(s, x, 2.85, 3.7, 0.6, head, size=26)
        txt(s, x, 3.6, 3.6, 1.6, body, size=17, color=MUTED)
    box(s, 0.75, 5.55, 11.85, 0.95, fill=BLUE_SOFT, radius=0.08)
    txt(s, 1.05, 5.55, 11.3, 0.95,
        "Під кожною відповіддю видно, які інструменти викликав агент і з яких статей взято факти.",
        size=18, color=BLUE, anchor=MSO_ANCHOR.MIDDLE)

    # ---------------- 3. архітектура ----------------
    s = new_slide(prs, "Як це працює",
                  "Питання спочатку перевіряється (порожній чи не по темі запит відсікається без виклику "
                  "моделі). Далі агент у циклі до 6 кроків: модель повертає JSON з інструментом, ми його "
                  "виконуємо й повертаємо результат, поки не буде фінальної відповіді.")
    box(s, 0.75, 1.95, 2.7, 1.5, line=LINE)
    txt(s, 0.75, 1.95, 2.7, 1.5, [("Питання", 22, False, INK), ("з перевіркою вводу", 13, False, MUTED)],
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=2)
    arrow(s, 3.6, 2.55, 0.5, 0.3)
    box(s, 4.25, 1.8, 4.8, 1.8, fill=BLUE_SOFT, line=BLUE, lw=1.5)
    txt(s, 4.25, 1.8, 4.8, 1.8,
        [("Агент", 28, False, BLUE), ("gemini-3.5-flash-lite", 15, False, INK),
         ("вибирає інструмент, до 6 кроків", 13, False, MUTED)],
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=2)
    arrow(s, 9.2, 2.55, 0.5, 0.3)
    box(s, 9.85, 1.95, 2.75, 1.5, line=LINE)
    txt(s, 9.85, 1.95, 2.75, 1.5, [("Відповідь", 22, False, INK), ("+ джерела й кроки", 13, False, MUTED)],
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=2)
    arrow(s, 6.45, 3.7, 0.3, 0.5, color=BLUE, shape=MSO_SHAPE.UP_DOWN_ARROW)
    txt(s, 6.9, 3.75, 5, 0.4, "викликає інструменти й читає результат", size=14, color=MUTED,
        anchor=MSO_ANCHOR.MIDDLE)
    tools = [("search_docs", "Пошук у статтях (RAG), 348 фрагментів"),
             ("get_weather", "Прогноз погоди, Open-Meteo"),
             ("list_places", "11 місць: категорія, під дахом чи ні"),
             ("build_route", "Порядок, час візиту й переходи")]
    for i, (name, desc) in enumerate(tools):
        x = 0.75 + i * 3.0
        box(s, x, 4.45, 2.8, 1.9, line=LINE)
        txt(s, x + 0.2, 4.65, 2.4, 0.5, name, size=19, color=BLUE)
        txt(s, x + 0.2, 5.25, 2.4, 1.0, desc, size=15, color=MUTED)

    # ---------------- 4. дані і RAG ----------------
    s = new_slide(prs, "Дані і RAG",
                  "Корпус - 13 статей української Вікіпедії про Черкаси. Розмір фрагмента 1000 з перекриттям "
                  "150 я вибирала в лабораторній №5. Пошук - косинусна подібність між вектором питання і "
                  "векторами фрагментів.")
    stats = [("13", "статей Вікіпедії"), ("348", "фрагментів"),
             ("1000 / 150", "розмір і перекриття"), ("11", "місць у таблиці")]
    for i, (big, small) in enumerate(stats):
        x = 0.75 + i * 3.0
        if i:
            vline(s, x - 0.1, 1.95, 1.7)
        txt(s, x, 1.9, 2.8, 1.1, big, size=48 if len(big) < 5 else 38, color=BLUE,
            anchor=MSO_ANCHOR.MIDDLE)
        txt(s, x, 3.05, 2.8, 0.5, small, size=16, color=MUTED)
    txt(s, 0.75, 4.15, 12, 0.5, "Як шукається відповідь", size=20)
    steps = ["Стаття", "Фрагменти", "Вектори\ne5-base", "Косинусна\nподібність", "Топ-4\nфрагменти", "Відповідь\nLLM"]
    n = len(steps)
    w = 1.78
    for i, st in enumerate(steps):
        x = 0.75 + i * (w + 0.23)
        last = i == n - 1
        box(s, x, 4.85, w, 1.3, fill=BLUE if last else None, line=None if last else LINE)
        txt(s, x, 4.85, w, 1.3, st, size=16, color=BG if last else INK,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        if i < n - 1:
            arrow(s, x + w + 0.02, 5.38, 0.19, 0.24, color=GREY_BAR)

    # ---------------- 5. результати ----------------
    s = new_slide(prs, "Результати: RAG і агент проти «просто моделі»",
                  "Фактичні питання - 10 штук, перевірка запускалась двічі. Без RAG правильно 1 і 0 (та одна випадково), з RAG 9 і 9, агент 10 і 9. "
                  "Агент у другому запуску на питання про видр відмовився, хоча відповідь у статті є. "
                  "Вибір інструментів 4 з 4, некоректні запити 6 з 6. Тест маленький, це перевірка роботи.")
    txt(s, 0.75, 1.7, 7, 0.4, "Правильних відповідей з 10 фактичних питань, два запуски", size=15, color=MUTED)
    cd = CategoryChartData()
    cd.categories = ["Без RAG", "З RAG", "Агент"]
    cd.add_series("Запуск 1", (1, 9, 10))
    cd.add_series("Запуск 2", (0, 9, 9))
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(2.1), Inches(7.1),
                            Inches(4.6), cd)
    ch = gf.chart
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = PPt(14)
    ch.legend.font.color.rgb = MUTED
    ch.has_title = False
    ch.font.name = FONT
    ch.font.size = PPt(16)
    ch.font.color.rgb = INK
    va = ch.value_axis
    va.maximum_scale, va.minimum_scale = 12, 0
    va.visible = False
    va.has_major_gridlines = False
    ca = ch.category_axis
    ca.format.line.color.rgb = LINE
    ca.tick_labels.font.size = PPt(16)
    ca.tick_labels.font.color.rgb = MUTED
    plot = ch.plots[0]
    plot.gap_width = 70
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.font.size = PPt(20)
    dl.font.color.rgb = INK
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    for ser, col in zip(plot.series, [GREY_BAR, BLUE]):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = col
    tiles = [("0,9", "Hit Rate@3: потрібний фрагмент у топ-3"),
             ("4 з 4", "правильний вибір інструментів"),
             ("6 з 6", "порожні, не по темі й небезпечні запити")]
    vline(s, 8.3, 1.75, 4.9)
    for i, (big, small) in enumerate(tiles):
        y = 1.7 + i * 1.7
        txt(s, 8.6, y, 4.0, 0.9, big, size=38, color=BLUE, anchor=MSO_ANCHOR.MIDDLE)
        txt(s, 8.6, y + 0.9, 4.0, 0.6, small, size=14, color=MUTED)
        if i < 2:
            hline(s, 8.65, y + 1.55, 3.9)

    # ---------------- 6. навіщо RAG ----------------
    s = new_slide(prs, "Без RAG модель вигадує",
                  "Два приклади з тесту. Модель без джерел впевнено називає неправильну дату й неправильного "
                  "будівничого. Агент знаходить відповідь у статті й вказує її.")
    pairs = [("Коли створили Черкаську обласну філармонію?",
              "3 травня 1955 року", "1 червня 1955 року", "джерело: Черкаська обласна філармонія"),
             ("Хто взявся будувати другий замок у Черкасах у 1490-х?",
              "Богдан Глинський", "Ошпан", "джерело: Черкаський замок")]
    for i, (q, bad, good, src) in enumerate(pairs):
        y = 1.75 + i * 2.6
        txt(s, 0.75, y, 12, 0.5, q, size=20)
        box(s, 0.75, y + 0.6, 5.8, 1.7, line=LINE)
        txt(s, 1.0, y + 0.72, 5.3, 0.35, "Без RAG", size=13, color=MUTED, bold=True)
        txt(s, 1.0, y + 1.1, 5.3, 1.0, bad, size=24, anchor=MSO_ANCHOR.MIDDLE)
        box(s, 6.8, y + 0.6, 5.8, 1.7, line=BLUE, lw=1.5)
        txt(s, 7.05, y + 0.72, 5.3, 0.35, "Агент з RAG", size=13, color=BLUE, bold=True)
        txt(s, 7.05, y + 1.1, 5.3, 0.65, good, size=24, anchor=MSO_ANCHOR.MIDDLE)
        txt(s, 7.05, y + 1.75, 5.3, 0.4, src, size=12, color=MUTED)

    # ---------------- 7. демо ----------------
    s = new_slide(prs, "Демо",
                  "Показати запит «Завтра дощ. Куди піти на 3 години?». Агент викликає погоду, потім список "
                  "місць під дахом, потім будує маршрут. Внизу видно всі кроки.")
    txt(s, 0.75, 1.75, 3.6, 1.1, "«Завтра дощ. Куди піти в Черкасах на 3 години?»", size=17)
    steps = [("1", "get_weather", "прогноз на завтра"),
             ("2", "list_places", "місця під дахом"),
             ("3", "build_route", "порядок і час")]
    for i, (num, name, desc) in enumerate(steps):
        y = 3.2 + i * 1.15
        circle(s, 0.8, y, 0.6, line=BLUE, lw=1.5)
        txt(s, 0.8, y, 0.6, 0.6, num, size=18, color=BLUE, align=PP_ALIGN.CENTER,
            anchor=MSO_ANCHOR.MIDDLE)
        txt(s, 1.6, y - 0.05, 2.7, 0.4, name, size=17, color=INK)
        txt(s, 1.6, y + 0.32, 2.7, 0.4, desc, size=13, color=MUTED)
    if SHOT.exists():
        box(s, 4.55, 1.65, 8.1, 5.15, line=LINE, radius=0.02)
        s.shapes.add_picture(str(SHOT), Inches(4.62), Inches(1.72), width=Inches(7.96))

    # ---------------- 8. обмеження ----------------
    s = new_slide(prs, "Обмеження",
                  "Чесно сказати: тест маленький; у частини питань немає слова «Черкаси», тому порівняння з "
                  "«без RAG» не зовсім чесне; ліміти безкоштовного ключа.")
    lim = [("Маленький тест", "10 + 4 + 6 запитів. Це перевірка, що все працює, а не точна статистика."),
           ("Лише 13 статей", "Годин роботи, цін і афіші асистент не знає, і каже про це чесно."),
           ("Приблизні маршрути", "Координати лише у 6 з 11 місць, тривалість візитів оцінена на око."),
           ("Ліміти ключа", "Безкоштовний Gemini обмежує запити. Для постійного сервісу потрібен свій ключ.")]
    for i, (h, b) in enumerate(lim):
        x = 0.75 + (i % 2) * 6.05
        y = 1.8 + (i // 2) * 2.5
        box(s, x, y, 5.8, 2.25, line=LINE)
        txt(s, x + 0.3, y + 0.25, 1.0, 0.4, f"0{i + 1}", size=14, color=BLUE)
        txt(s, x + 0.3, y + 0.65, 5.2, 0.6, h, size=22)
        txt(s, x + 0.3, y + 1.3, 5.2, 0.9, b, size=15, color=MUTED)

    # ---------------- 9. висновки ----------------
    s = new_slide(prs, "Висновки",
                  "Підсумувати: RAG дав 9 з 10, агент 9-10, проста модель 0-1. Сказати, що запусків було два і результат трохи відрізняється. Показати, де код і як запустити. "
                  "Сказати, що код і слайди готувала з ШІ-асистентом Claude, а результати з реального запуску.")
    pts = [("9-10 з 10", "правильних відповідей у RAG і агента проти 0-1 просто в моделі"),
           ("Інструменти", "дають те, чого немає в статтях: погоду, порядок місць і час"),
           ("Перевірюваність", "кожна відповідь має джерело, а кроки агента видно в інтерфейсі")]
    for i, (h, b) in enumerate(pts):
        y = 1.75 + i * 1.35
        txt(s, 0.75, y, 3.9, 1.1, h, size=26, color=BLUE, anchor=MSO_ANCHOR.MIDDLE)
        txt(s, 4.8, y, 7.8, 1.1, b, size=19, anchor=MSO_ANCHOR.MIDDLE)
        hline(s, 0.75, y + 1.2, 11.85)
    txt(s, 0.75, 5.95, 12, 0.4,
        "Код і запуск: README.md та зошит Proekt-Gid-Cherkasamy.ipynb. Код і слайди підготовлено з ШІ-асистентом Claude.",
        size=13, color=MUTED)
    txt(s, 0.75, 6.35, 12, 0.5, "Дякую за увагу!", size=22, color=BLUE)

    prs.save(path)


if __name__ == "__main__":
    build_docx(HERE / "Opys-proektu.docx")
    build_pptx(HERE / "Prezentatsiia-Gid-Cherkasamy.pptx")
    print("ok")
