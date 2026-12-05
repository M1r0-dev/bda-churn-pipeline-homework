#!/usr/bin/env python3
"""Build the editable six-slide Russian defense deck; requires only python-pptx.

Six slides with speaker notes. Render/QA separately with LibreOffice and PyMuPDF.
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
FOOTER = "Учебный проект BDA"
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
    text(slide, FOOTER, .76, 7.05, 10.6, .25, size=8.5, color="D5C9DE" if dark else MUTED)
    text(slide, f"{number:02d} / 06", 11.78, 7.05, .75, .25, size=9, color="D5C9DE" if dark else MUTED,
         align=PP_ALIGN.RIGHT)


def notes(slide, content):
    slide.notes_slide.notes_text_frame.text = content


def pill(slide, label, x, y, w, *, fill=PALE, color=PURPLE):
    rect(slide, x, y, w, .4, fill, radius=True)
    text(slide, label, x+.13, y+.01, w-.26, .38, size=10, color=color, bold=True)


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
blank = prs.slide_layouts[6]
prs.core_properties.title = "Отток: от notebook к воспроизводимому pipeline"
prs.core_properties.subject = "Защита проекта: воспроизводимый конвейер классификации оттока"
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
text(s, FOOTER, .93, 7.07, 10.5, .25, size=8.5, color="D5C5E1")
text(s, "01 / 06", 11.78, 7.07, .75, .25, size=9, color="D5C5E1", align=PP_ALIGN.RIGHT)
notes(s, "РЕЧЬ — около 35 секунд. Мой проект — воспроизводимый конвейер классификации оттока. "
      "Исходная точка — существующий notebook и стандартный RandomForest. Мой вклад — не новый алгоритм, "
      "а сохранение исходного результата при переходе к проверяемой поставке: данные, код, окружение, "
      "сохранённая модель, SQL-метрики и готовый BI. Важно: это учебная ретроспективная классификация "
      "известной метки churned, а не обещание предсказать будущий уход клиентов. "
      "На защите показываю публичный репозиторий https://github.com/M1r0-dev/bda-churn-pipeline-homework . "
      "Обучение и BI можно повторить по инструкциям репозитория.")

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
text(s, "Положительный класс: 10,36% · preprocessing обучается только на train", .84, 6.28, 11.7, .42,
     size=12.5, color=MUTED)
notes(s, "РЕЧЬ — около 50 секунд. Используются полные синтетические входы TDG: 198 578 абонентов и десять признаков активности, "
      "обращений и сетевых событий. Из 200 000 меток 1 422 не имеют признаков и не участвуют. "
      "Положительный класс составляет 20 563 строки, около 10,36 процента. RandomForest имеет 100 деревьев, глубину 10 и seed 42. "
      "Разбиение стратифицированное 60/20/20, preprocessing fit только на train; ключи и прямые служебные поля в признаки не входят. "
      "Это защищает от части технических ошибок, но не от временной утечки: окно может содержать последствия уже произошедшего ухода. "
      "Установка и обучение описаны в README.md, параметры в config.json; гиперпараметры и порог по test не подбирались.")

# 3 — architecture, separate present model and target integrations.
s = prs.slides.add_slide(blank)
header(s, 3, "02 / поток данных", "Архитектура: модель — batch, BI — после обучения")
pill(s, "ПРОВЕРЕННЫЙ БАЗОВЫЙ CLI", .78, 2.04, 2.73)
pill(s, "ПРОВЕРЕНО 05.12: BATCH → SQL → ГОТОВЫЙ BI", 6.64, 2.04, 5.92,
     fill="F8E8DD", color="935024")
# Four pipeline cards with connection arrows and separated zones.
cards = [(.78, "01", "Входы", "Parquet + CSV\nconfig.json"),
         (3.72, "02", "Pipeline", "Проверки → split →\nRF → оценка"),
         (6.70, "03", "Публикация", "Метрики → PostgreSQL\nмодель → host"),
         (9.67, "04", "Визуализация", "Metabase + bi-init\nготовый дашборд")]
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
text(s, "Drive push/pull: новый clone и пустой cache · SHA-256 совпал (05.12)",
     3.0, 5.32, 9.0, .48, size=12, color=INK)
text(s, "Git: код / конфиг · DVC: snapshot данных · Docker: окружение · модель — на host, не в БД",
     .82, 6.53, 11.8, .29, size=11.5, color=MUTED)
notes(s, "РЕЧЬ — около 60 секунд. Пайплайн проверяет входы, делит данные, обучает модель, оценивает и сохраняет её на host. "
      "Только после успешного обучения SQL-обёртка публикует две строки val/test. Metabase читает метрики, но не обучает модель. "
      "В Compose есть pipeline, db, bi и одноразовый bi-init: он автоматически создаёт администратора, подключение, вопросы и дашборд. "
      "Git хранит код и конфиг; DVC с Google Drive — snapshot признаков. Реальный push и pull в новый clone с пустым cache проверены 05.12, SHA-256 совпал. "
      "Оригинальные данные пока также остаются в Git для offline-запуска — это переходная схема, не полная миграция. "
      "Манифест связывает текущую модель с SHA данных/кода/конфига и версиями пакетов; реестра версий моделей нет. "
      "Для демонстрации архитектуры открыть architecture.md. Обновление материалов защиты не меняет методику обучения и исходные данные.")

# 4 — metrics, actual baseline outcome.
s = prs.slides.add_slide(blank)
header(s, 4, "03 / результаты", "ROC-AUC ≈ 0.97 — не 97% правильных ответов")
metric_cards = [("ROC-AUC", "0.969582", PURPLE), ("F1", "0.688349", PURPLE),
                ("Precision", "0.548513", INK), ("Recall", "0.923881", INK)]
for j, (name, value, tint) in enumerate(metric_cards):
    x = .80 + j*2.99
    rect(s, x, 2.27, 2.75, 1.82, WHITE, radius=True, stroke=EDGE)
    rect(s, x+.19, 2.52, .48, .06, ORANGE)
    text(s, name, x+.19, 2.69, 2.5, .33, size=13, color=MUTED)
    text(s, value, x+.17, 3.27, 2.58, .55, size=23, color=tint, bold=True, font=MONO)
rect(s, .80, 4.47, 11.72, 1.36, PALE, radius=True)
text(s, "Высокую AUC трактуем осторожно: синтетика и ретроспектива", 1.11, 4.71, 10.85, .45,
     size=17, color=PURPLE, bold=True)
text(s, "Precision ≈ 55%: около 45% положительных срабатываний ошибочны. F1 — основная метрика.",
     1.11, 5.23, 10.73, .36, size=11.8, color=MUTED)
text(s, "Порог 0.5 · test 39 716 строк · BI: localhost:3000 → «Отток: качество модели»",
     .85, 6.28, 11.72, .45, size=12, color=MUTED)
notes(s, "РЕЧЬ — около 70 секунд. На test ROC-AUC равна 0.969582, F1 0.688349, precision 0.548513 и recall 0.923881 при пороге 0.5. "
      "AUC оценивает ранжирование, а не долю правильных ответов. При 10.36 процента положительного класса ответ «никто не уйдёт» дал бы около 89.6 процента accuracy, "
      "но нулевой F1. Модель находит около 92 процентов положительного класса, однако примерно 45 процентов её положительных срабатываний ошибочны. "
      "Высокий AUC может объясняться разделимостью синтетики и ретроспективной постановкой: в признаках возможны последствия ухода. "
      "Качество будущего прогноза не доказано. Результаты зафиксированы в provenance/baseline_metrics.json. "
      "В конце коротко показать заранее открытый BI; если сервис недоступен, использовать docs/bi-dashboard.png. "
      "Не запускать установку, OAuth и полное обучение во время доклада; логин выполнить заранее, секреты не показывать.")

# 5 — verified vs unverified, engineering caveats.
s = prs.slides.add_slide(blank)
header(s, 5, "04 / надёжность и код", "Quality gate: воспроизводимость и безопасный повтор")
rect(s, .80, 2.06, 5.71, 3.85, WHITE, radius=True, stroke=EDGE)
rect(s, 6.76, 2.06, 5.71, 3.85, WHITE, radius=True, stroke=EDGE)
rect(s, 1.07, 2.34, .10, .43, GREEN)
rect(s, 7.02, 2.34, .10, .43, ORANGE)
text(s, "Код: транзакционный UPSERT", 1.35, 2.31, 4.78, .43, size=17, color=PURPLE, bold=True)
text(s, "Gate: приёмка изменений", 7.31, 2.27, 4.76, .64, size=16, color=PURPLE, bold=True)
text(s, 'ON CONFLICT (split) DO UPDATE SET\n  auc = EXCLUDED.auc,\n  f1 = EXCLUDED.f1,\n  "precision" = EXCLUDED."precision",\n  recall = EXCLUDED.recall,\n  threshold = EXCLUDED.threshold',
     1.12, 3.12, 5.02, 1.75, size=12.5, color=PURPLE, font=MONO, valign=MSO_ANCHOR.TOP)
text(s, "Одна транзакция для val/test.\nПовторный запуск — без дубликатов.",
     1.12, 5.07, 5.0, .57, size=12.5, color=MUTED)
for y, title, body in ((3.13, "110 тестов", "baseline, split, train-only fit, reload"),
                        (4.05, "CI", "DVC → pytest → Compose → Docker build"),
                        (4.97, "Интеграции", "Drive round-trip; фактические API / UI BI")):
    circle(s, 7.06, y+.10, .13, ORANGE)
    text(s, title, 7.36, y, 4.72, .30, size=14, color=INK, bold=True)
    text(s, body, 7.36, y+.34, 4.72, .39, size=11, color=MUTED)
text(s, "Фрагмент: compose_pipeline.py:22–46 · Инженерный gate ≠ допуск модели в production",
     .84, 6.28, 11.65, .45, size=12, color=MUTED)
notes(s, "РЕЧЬ — около 70 секунд. На слайде реальный SQL-фрагмент из compose_pipeline.py. Он выполняется внутри контекстного менеджера соединения: "
      "val и test публикуются в одной транзакции, а ON CONFLICT обновляет существующие строки. Ошибка публикации откатывает SQL; дубликаты не накапливаются. "
      "Инженерный quality gate включает 110 тестов, совпадение восьми метрик baseline, корректность split и train-only fit, reload модели, DVC pointer, Compose config и Docker build. "
      "Приёмка интеграций 05.12 подтверждена receipts: реальный Drive restore, запросы Metabase и визуальная проверка BI. "
      "Локальные тесты выполняются перед публикацией; исторические облачные проверки отделены от новых проверок материалов. "
      "Такой gate доказывает воспроизводимость, а не научную валидность будущего прогноза. Branch protection не заявляется. "
      "Открыть compose_pipeline.py:22–46; не открывать файлы окружения и не выводить полный docker compose config с секретами. "
      "Артефакты на диске заменяются по одному, весь ML+SQL запуск не является единой транзакцией.")

# 6 — next steps and precise takeaway.
s = prs.slides.add_slide(blank)
header(s, 6, "05 / контроль и развитие", "Что контролировать — и что ещё предстоит", dark=True)
for n, (heading, desc) in enumerate((
    ("01  План алертов — не реализован", "F1 < 0.65 · Recall < 0.90 · Precision < 0.50 · AUC < 0.94\nЭто примеры порогов, а не проверенный SLA; нужна калибровка на validation."),
    ("02  Отечественная альтернатива", "DataLens Яндекса: PostgreSQL, self-hosted. Рассмотрен, не внедрён и не бенчмаркался."),
    ("03  До будущего прогноза", "Исторические срезы и out-of-time. Shuffle AUC 0.6366 вместо ≈0.5: причина не установлена."),
)):
    yy = 2.23+n*1.12
    circle(s, .85, yy+.15, .12, ORANGE)
    text(s, heading, 1.16, yy, 5.65, .44, size=17, color=WHITE, bold=True)
    text(s, desc, 1.16, yy+.46, 10.65, .47, size=12, color="D9CBDF")
rect(s, .82, 5.73, 11.67, .81, "5B4074", radius=True)
text(s, "Итог: воспроизводимая ретроспективная классификация ≠ готовый прогноз будущего оттока",
     1.09, 5.88, 10.95, .48, size=14, color=WHITE, bold=True)
notes(s, "РЕЧЬ — около 75 секунд. Сейчас четыре метрики уже доступны в BI; пятый операционный сигнал — успешность запуска pipeline и bi-init. "
      "Алерт при ненулевом exit code требует внимания. Автоматической доставки уведомлений пока нет, как и истории всех запусков в таблице: она хранит только последние val/test. "
      "Пороги F1 .65, recall .90, precision .50 и AUC .94 — иллюстрация будущих правил, не реализованный и не откалиброванный SLA. "
      "Как отечественную альтернативу BI рассмотрел DataLens Яндекса: есть PostgreSQL и самостоятельное развёртывание; источник https://github.com/datalens-tech/datalens . "
      "Его не разворачивал и сравнительную производительность не измерял; текущий Metabase выбран как уже проверенная интеграция. Весь стек с GitHub и Google Drive не отечественный. "
      "Для будущего прогноза нужны корректные исторические срезы и out-of-time test. В текущем sanity train-only shuffle дал AUC .636593 вместо около .5; причина не установлена. "
      "Вторая независимая перестановка дала .498504, но не снимает первый вопрос и не доказывает отсутствие утечки. Нужны несколько seed и интервалы неопределённости. "
      "Итог: моя работа — проверяемая инженерная поставка, не обещание production-прогноза. Ответы комиссии и безопасный demo-сценарий в docs/defense-qa.md.")

assert len(prs.slides) == 6
prs.save(OUT)
print(f"Saved {OUT} — {len(prs.slides)} editable slides, 16:9")
