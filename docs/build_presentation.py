#!/usr/bin/env python3
"""Build the editable six-slide Russian defense deck; requires only python-pptx.

This is an UNOFFICIAL layout, not the РТК ИТ corporate template. No corporate
logo/assets were supplied. Render/QA separately with LibreOffice and PyMuPDF.
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT = Path(__file__).with_name("defense.pptx")
W, H = 13.333, 7.5
INK = "282139"
PURPLE = "452C65"
VIOLET = "7851A1"
ORANGE = "E98A48"
CREAM = "F7F4F0"
WHITE = "FFFFFF"
PALE = "EEE9F3"
MUTED = "736B7B"
EDGE = "DED7E3"
GREEN = "46745E"
FONT = "DejaVu Sans"
MONO = "DejaVu Sans Mono"
DISCLAIMER = "Неофициальный макет · требуется перенос в шаблон РТК ИТ"
REPO = "https://github.com/M1r0-dev/bda-churn-pipeline-homework"


def rgb(code):
    return RGBColor.from_string(code)


def rect(slide, x, y, w, h, fill, *, radius=False, stroke=None, width=1):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    if stroke:
        sh.line.color.rgb = rgb(stroke)
        sh.line.width = Pt(width)
    else:
        sh.line.fill.background()
    if radius:
        try:
            sh.adjustments[0] = 0.12
        except (IndexError, ValueError):
            pass
    return sh


def circle(slide, x, y, diameter, fill, stroke=None, width=1):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(diameter), Inches(diameter))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    if stroke:
        sh.line.color.rgb = rgb(stroke)
        sh.line.width = Pt(width)
    else:
        sh.line.fill.background()
    return sh


def line(slide, x1, y1, x2, y2, color, width=1):
    sh = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    sh.line.color.rgb = rgb(color)
    sh.line.width = Pt(width)
    return sh


def text(slide, value, x, y, w, h, *, size=18, color=INK, bold=False,
         font=FONT, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.01)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = valign
    for index, content in enumerate(value.split("\n")):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.text = content
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.font.name = font
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = rgb(color)
    return box


def header(slide, number, kicker, title, *, dark=False):
    bg = PURPLE if dark else CREAM
    main = WHITE if dark else INK
    soft = "CEBBD9" if dark else VIOLET
    rect(slide, 0, 0, W, H, bg)
    rect(slide, .55, .55, .10, .34, ORANGE)
    text(slide, kicker.upper(), .83, .51, 10.1, .40, size=11, color=soft, bold=True)
    text(slide, title, .74, 1.12, 11.9, .74, size=29, color=main, bold=True)
    line(slide, .75, 6.99, 12.57, 6.99, "78628C" if dark else EDGE)
    text(slide, DISCLAIMER, .76, 7.05, 10.6, .25, size=8.5, color="D5C9DE" if dark else MUTED)
    text(slide, f"{number:02d} / 06", 11.78, 7.05, .75, .25, size=9, color="D5C9DE" if dark else MUTED,
         align=PP_ALIGN.RIGHT)


def notes(slide, content):
    slide.notes_slide.notes_text_frame.text = content + "\n\n" + DISCLAIMER + ". Официальный шаблон РТК ИТ не предоставлен."


def pill(slide, label, x, y, w, *, fill=PALE, color=PURPLE):
    rect(slide, x, y, w, .4, fill, radius=True)
    text(slide, label, x+.13, y+.01, w-.26, .38, size=10, color=color, bold=True)


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
blank = prs.slide_layouts[6]
prs.core_properties.title = "Отток: от notebook к воспроизводимому pipeline"
prs.core_properties.subject = "Неофициальный макет защиты учебного проекта"
prs.core_properties.author = "Учебный проект BDA"

# 1 — title / conceptual batch motif.
s = prs.slides.add_slide(blank)
rect(s, 0, 0, W, H, PURPLE)
rect(s, .72, .7, .12, .43, ORANGE)
text(s, "УЧЕБНЫЙ ПРОЕКТ  /  BDA", 1.02, .72, 8.2, .38, size=13, color="D5C5E1", bold=True)
text(s, "Отток: от notebook\nк воспроизводимому\npipeline", .89, 1.57, 10.8, 2.67,
     size=35, color=WHITE, bold=True)
text(s, "Ретроспективная классификация · RandomForest · 198 578 абонентов", .94, 4.65, 10.9, .43,
     size=15, color="E6DAEA")
# Three connected nodes: no official mark implied.
line(s, 1.06, 5.79, 10.62, 5.79, "9171A9", 2)
for idx, (x, label) in enumerate(((1.04, "ДАННЫЕ"), (5.16, "МОДЕЛЬ"), (10.61, "МЕТРИКИ"))):
    circle(s, x, 5.67, .25, ORANGE if idx == 1 else WHITE)
    text(s, label, x-.05, 6.02, 1.8, .35, size=10, color="D5C5E1", bold=True)
text(s, REPO, .93, 6.71, 9.2, .29, size=10, color="D5C5E1", font=MONO)
text(s, DISCLAIMER, .93, 7.07, 10.5, .25, size=8.5, color="D5C5E1")
text(s, "01 / 06", 11.78, 7.07, .75, .25, size=9, color="D5C5E1", align=PP_ALIGN.RIGHT)
notes(s, "Представиться; это учебный проект из публичного репозитория https://github.com/M1r0-dev/bda-churn-pipeline-homework . "
      "Показать структуру GitHub. Не представлять оформление как официальный брендбук. "
      "Тезис защиты: воспроизводимость существующей ретроспективной классификации, не прогноз следующего месяца.")

# 2 — problem and boundaries.
s = prs.slides.add_slide(blank)
header(s, 2, "01 / постановка", "Задача: воспроизвести результат, не обещая прогноз")
text(s, "ИСХОДНЫЕ ДАННЫЕ", .78, 2.11, 5.45, .35, size=12, color=VIOLET, bold=True)
for y, value, label in ((2.54, "198 578", "абонентов с признаками и меткой"),
                         (3.60, "10", "числовых признаков HW5"),
                         (4.66, "60 / 20 / 20", "train / validation / test, seed 42")):
    line(s, .78, y-.08, 6.06, y-.08, EDGE)
    text(s, value, .82, y, 3.4, .58, size=26, color=PURPLE, bold=True)
    text(s, label, .83, y+.58, 5.05, .29, size=12, color=MUTED)
rect(s, 6.6, 2.09, 5.93, 3.75, WHITE, radius=True, stroke=EDGE)
rect(s, 6.93, 2.45, .09, .43, ORANGE)
text(s, "Что решаем", 7.21, 2.39, 4.65, .43, size=18, bold=True)
text(s, "Классифицируем известную метку churned на синтетических данных.",
     6.94, 3.03, 5.08, .83, size=17)
line(s, 6.94, 4.10, 12.1, 4.10, EDGE)
text(s, "Что НЕ утверждаем", 6.94, 4.29, 4.84, .37, size=14, color=VIOLET, bold=True)
text(s, "AUC на случайном split не доказывает прогноз будущего оттока: в признаках возможны последствия уже произошедшего ухода.",
     6.94, 4.76, 5.12, .83, size=12.4, color=MUTED)
notes(s, "Открыть README.md: описание синтетических полных входов TDG S и оговорку в первых строках. "
      "Из 200 000 меток 1 422 не имеют строк признаков и не участвуют. "
      "Разбиение стратифицированное и случайное, окно признаков до 2025-12-30; временная утечка постановки возможна. "
      "Команда демонстрации базового процесса из корня: python pipeline.py --config config.json . "
      "Точность на будущих клиентах и production-эффект не заявлены.")

# 3 — architecture, separate present model and target integrations.
s = prs.slides.add_slide(blank)
header(s, 3, "02 / поток данных", "Архитектура: модель — batch, BI — после обучения")
pill(s, "ПРОВЕРЕННЫЙ БАЗОВЫЙ CLI", .78, 2.04, 2.73)
pill(s, "ПРОВЕРЕНО: BATCH → POSTGRESQL · METABASE HEALTH", 6.64, 2.04, 5.92,
     fill="F8E8DD", color="935024")
# Four pipeline cards with connection arrows and separated zones.
cards = [(.78, "01", "Входы", "Parquet + CSV\nconfig.json"),
         (3.72, "02", "Pipeline", "Проверки → split →\nRF → оценка"),
         (6.70, "03", "Публикация", "artifacts/ →\nPostgreSQL"),
         (9.67, "04", "Визуализация", "Metabase\nподключить в UI")]
for x, num, name, desc in cards:
    rect(s, x, 2.79, 2.78, 2.02, WHITE, radius=True, stroke=EDGE)
    text(s, num, x+.19, 3.01, .58, .34, size=12, color=ORANGE, bold=True, font=MONO)
    text(s, name, x+.19, 3.44, 2.36, .44, size=17, color=PURPLE, bold=True)
    text(s, desc, x+.19, 4.01, 2.38, .62, size=11.2, color=MUTED)
for x in (3.56, 6.54, 9.51):
    line(s, x-.03, 3.76, x+.11, 3.76, VIOLET, 2)
    text(s, "›", x-.05, 3.54, .23, .42, size=21, color=VIOLET, bold=True)
rect(s, .79, 5.19, 11.66, 1.12, PALE, radius=True)
text(s, "DATA / DVC", 1.06, 5.38, 2.0, .34, size=12, color=PURPLE, bold=True)
text(s, "snapshot data/features.parquet = исходный Git-вход по байтам · Google Drive upload не подтверждён",
     3.0, 5.32, 9.0, .48, size=12, color=INK)
text(s, "CI: pytest + Docker build — успешный GitHub Actions. Google Drive push/pull остаётся отдельной проверкой.",
     .82, 6.53, 11.8, .29, size=11.5, color=MUTED)
notes(s, "Демо сначала реального базового CLI: python pipeline.py --config config.json ; затем artifacts/metrics.json и artifacts/manifest.json . "
      "Compose проверен: docker compose -p bda-submission-check up --build -d ; batch exit 0, PostgreSQL healthy, /api/health Metabase вернул status ok. "
      "Для своего запуска сначала задать POSTGRES_PASSWORD и LOCAL_UID/LOCAL_GID по README, затем docker compose up --build . "
      "PostgreSQL получает метрики только после успешного обучения, После подключения источника через UI Metabase читает БД и не обучает модель. "
      "DVC snapshot должен быть byte-identical оригинальному bundled Git data/churn_features.parquet; Drive setup подготовлен, remote upload без ID/авторизации не подтверждён. "
      "Действительный outcome CI/Docker build демонстрировать только после проверки Actions.")

# 4 — metrics, actual baseline outcome.
s = prs.slides.add_slide(blank)
header(s, 4, "03 / демонстрация и результаты", "Фактические метрики test · CLI и Compose")
metric_cards = [("ROC-AUC", "0.969582", PURPLE), ("F1", "0.688349", PURPLE),
                ("Precision", "0.548513", INK), ("Recall", "0.923881", INK)]
for j, (name, value, tint) in enumerate(metric_cards):
    x = .80 + j*2.99
    rect(s, x, 2.27, 2.75, 1.82, WHITE, radius=True, stroke=EDGE)
    rect(s, x+.19, 2.52, .48, .06, ORANGE)
    text(s, name, x+.19, 2.69, 2.5, .33, size=13, color=MUTED)
    text(s, value, x+.17, 3.27, 2.58, .55, size=23, color=tint, bold=True, font=MONO)
rect(s, .80, 4.47, 11.72, 1.36, PALE, radius=True)
text(s, "$ python pipeline.py --config config.json", 1.11, 4.73, 9.55, .43,
     size=16, color=PURPLE, font=MONO)
text(s, "На выходе: model.joblib · metrics.json · manifest.json · splits.csv", 1.11, 5.24, 10.73, .32,
     size=11, color=MUTED)
text(s, "Порог 0.5 · test 39 716 строк · Compose совпал с baseline; пользовательский BI-дашборд пока не настроен.",
     .85, 6.28, 11.72, .45, size=11.7, color=MUTED)
notes(s, "Фактические test метрики из provenance/baseline_metrics.json и README: AUC 0.9695817244936411, "
      "F1 0.6883493386483058, precision 0.5485128501299451, recall 0.9238813229571985. "
      "Validation: AUC 0.9689088149805355, F1 0.6778992651012726. "
      "Демонстрация: python pipeline.py --config config.json ; открыть artifacts/metrics.json, artifacts/manifest.json; "
      "сравнить test-поля с provenance/baseline_metrics.json . "
      "Числа — реальный локальный baseline; команда на слайде описывает повторение, не утверждает её выполнение во время выступления. "
      "Высокая AUC не доказывает отсутствие temporal hindsight или обобщение на новые периоды.")

# 5 — verified vs unverified, engineering caveats.
s = prs.slides.add_slide(blank)
header(s, 5, "04 / надёжность", "Что подтверждено — и где ещё нужна проверка")
rect(s, .80, 2.06, 5.71, 3.85, WHITE, radius=True, stroke=EDGE)
rect(s, 6.76, 2.06, 5.71, 3.85, WHITE, radius=True, stroke=EDGE)
rect(s, 1.07, 2.34, .10, .43, GREEN)
rect(s, 7.02, 2.34, .10, .43, ORANGE)
text(s, "Проверено в текущей поставке", 1.35, 2.31, 4.78, .43, size=17, color=PURPLE, bold=True)
text(s, "Нужны внешние действия", 7.31, 2.27, 4.76, .64, size=15, color=PURPLE, bold=True)
for y, title, body in ((3.13, "Данные", "ключи, метки, SHA-256 и DVC snapshot"),
                        (4.05, "Оценка", "81 тест; baseline и reload совпали"),
                        (4.97, "Поставка", "batch → SQL; Metabase health; CI build")):
    circle(s, 1.1, y+.10, .13, GREEN)
    text(s, title, 1.42, y, 4.64, .30, size=13, color=INK, bold=True)
    text(s, body, 1.42, y+.34, 4.64, .39, size=10.4, color=MUTED)
for y, title, body in ((3.13, "DVC / Drive", "папка, OAuth и проверка push / pull"),
                        (4.05, "Шаблон РТК ИТ", "перенос шести слайдов в оригинальный шаблон"),
                        (4.97, "BI-дашборд", "создать администратора и графики в UI")):
    circle(s, 7.06, y+.10, .13, ORANGE)
    text(s, title, 7.36, y, 4.72, .30, size=13, color=INK, bold=True)
    text(s, body, 7.36, y+.34, 4.72, .39, size=10.4, color=MUTED)
text(s, "Ограничение: файлы артефактов атомарны по одному; весь набор не транзакционен. При сбое нужен повторный запуск.",
     .84, 6.28, 11.65, .45, size=11.4, color=MUTED)
notes(s, "Приёмка 2026-12-05: полный pytest 81 passed; Compose pipeline exit 0, PostgreSQL healthy, две строки val/test совпали с baseline; повторный upsert не добавил дубликаты. "
      "Metabase /api/health вернул status ok; пользователь/дашборд намеренно не созданы вместо владельца. GitHub Actions успешно выполнил pytest и Docker build. "
      "Демо: python -m pytest -q ; docker compose config -q ; docker compose up --build . "
      "Точные команды и ссылки CI — docs/submission-verification.md. " 
      "Проверки не исключают временной утечки; train-only fit устраняет только leakage между выборками при обучении трансформеров. "
      "Запись артефактов атомарна пофайлово, набор файлов не транзакционен; повторный запуск переобучает модель.")

# 6 — next steps and precise takeaway.
s = prs.slides.add_slide(blank)
header(s, 6, "05 / вывод", "Следующий шаг — честная временная постановка", dark=True)
for n, (heading, desc) in enumerate((
    ("01  Исторические срезы", "Признаки строго до даты решения; цель — отток в будущем окне."),
    ("02  Out-of-time test", "Проверка на более позднем периоде, отдельный аудит post-factum полей."),
    ("03  Завершить внешние шаги", "Подключить Google Drive, официальный шаблон РТК ИТ и BI-дашборд."),
)):
    yy = 2.23+n*1.12
    circle(s, .85, yy+.15, .12, ORANGE)
    text(s, heading, 1.16, yy, 5.65, .44, size=17, color=WHITE, bold=True)
    text(s, desc, 1.16, yy+.46, 10.65, .47, size=12, color="D9CBDF")
rect(s, .82, 5.73, 11.67, .81, "5B4074", radius=True)
text(s, "Итог: воспроизводимая ретроспективная классификация ≠ готовый прогноз будущего оттока",
     1.09, 5.88, 10.95, .48, size=14, color=WHITE, bold=True)
notes(s, "Заключение: результат защищает корректный инженерный рефакторинг и прозрачные границы оценки. "
      "Следующая исследовательская задача — построить исторические снимки до даты решения, определить будущий churn_30d, "
      "отделить по времени train/test, проверить leakage, несколько seed и интервалы неопределённости. "
      "Перед сдачей проверить репозиторий https://github.com/M1r0-dev/bda-churn-pipeline-homework , "
      "GitHub Actions, docker compose up и BI по фактическим логам; DVC remote upload отдельно после авторизации. "
      "Нельзя выдавать планируемую конфигурацию за успешное развёртывание или заявлять продакшен-качество.")

assert len(prs.slides) == 6
prs.save(OUT)
print(f"Saved {OUT} — {len(prs.slides)} editable slides, 16:9")
