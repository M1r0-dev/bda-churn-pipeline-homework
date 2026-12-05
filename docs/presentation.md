# Защита: конвейер классификации оттока

**Материалы защиты:** шесть слайдов 16:9 с заметками докладчика. Содержание актуализировано 10.12.2026; 11.12 удалены служебные пометки из слайдов, заметок и свойств файла. Ниже — расширенный маршрут примерно на **6 минут** (35 + 50 + 60 + 70 + 70 + 75 = 360 секунд); [шпаргалка и сценарий демо](<defense-qa.md>).

## Файлы

- [Редактируемая презентация](<defense.pptx>) — 6 слайдов 16:9 с фигурами и заметками докладчика.
- [PDF для просмотра](<defense.pdf>) — 6 страниц.
- [Скрипт регенерации](<build_presentation.py>) — генерация PPTX.
- [PNG-превью](<presentation-preview/slide-01.png>), [02](<presentation-preview/slide-02.png>), [03](<presentation-preview/slide-03.png>), [04](<presentation-preview/slide-04.png>), [05](<presentation-preview/slide-05.png>), [06](<presentation-preview/slide-06.png>).

## Шесть слайдов и что сказать

1. **Проект и вклад — 35 с.** «Это учебный воспроизводимый batch-конвейер *ретроспективной классификации* `churned`, не продукт для предсказания ухода следующего месяца. Я вынес исходный notebook в CLI, зафиксировал данные/параметры, добавил проверки, Compose → SQL → BI и материалы воспроизведения». Покажите [репозиторий](https://github.com/M1r0-dev/bda-churn-pipeline-homework); не заявляйте production-внедрение.
2. **Данные и модель — 50 с.** 198 578 строк синтетических признаков TDG, 10 числовых признаков, положительный класс ≈10,36%; RandomForest, стратифицированный split 60/20/20 с seed 42, train-only fit preprocessing, порог 0.5. `churned` может быть связан с последствиями уже произошедшего ухода: это не future-прогноз. [Протокол оценки](<evaluation_protocol.md>).
3. **Архитектура и версии — 60 с.** CLI обучает модель и пишет локальные артефакты; Compose запускает `pipeline`, PostgreSQL `db`, Metabase `bi`, `bi-init` автоматически создаёт админа, подключение, два вопроса и дашборд. Git фиксирует код/конфиг и пока сохраняет исходные данные; DVC pointer/alias фиксирует байт-идентичный snapshot, не заменяя оригинал в Git. [Проверка Drive 05.12](<dvc-verification.json>): реальный push и pull в свежем clone с пустым cache, SHA-256 совпал; это не повторный тест 10.12. Модель `model.joblib` — локальный файл, не registry. [Архитектура](<../architecture.md>).
4. **Метрики и высокая AUC — 70 с.** На test: ROC-AUC **0.969582**, F1 **0.688349**, precision **0.548513**, recall **0.923881** ([выполненный baseline](<../provenance/baseline_metrics.json>)); AUC оценивает ранжирование по разным порогам, **не** означает «97% accuracy» или будущую применимость. При пороге 0.5 recall высок, precision ≈0.55: ложные срабатывания остаются. В [эксперименте](<../experiments/001-refactoring-equivalence.md>) перемешивание только train-меток дало **AUC 0.636593** вместо ожидаемого ≈0.5, причина **не установлена**; второе независимое перемешивание validation-меток дало **0.498504**, но не снимает вопрос утечки. Требуются исторические срезы и out-of-time тест.
5. **Quality gate и SQL-код — 70 с.** Покажите [CI workflow](<../.github/workflows/ci.yml>): зависимости/pip check, проверка hash и DVC snapshot без OAuth, pytest (исторический baseline **110 тестов**), Compose config, Docker build; исторический CI success — в [приёмке](<submission-verification.md>). Затем [compose_pipeline.py:22–46](<../compose_pipeline.py>): `CREATE TABLE`, параметризованный `INSERT ... ON CONFLICT` для val/test; при сбое БД обёртка возвращает 1. В `model_metrics` только **две последние строки** val/test, не история запусков. Это инженерный gate эквивалентности baseline и сборки, **не** научная/production-приёмка и **не** заявленное правило блокирования merge защищённой ветки.
6. **Предлагаемые алерты, DataLens, следующие шаги — 75 с.** У [дашборда Metabase](<bi-dashboard.png>) уже проверены 05.12 реальные таблица с 6 знаками и сравнение на общей шкале 0–1 ([акт BI](<bi-verification.json>)); это исторический receipt, не новый запуск 10.12. **Только предложение:** для будущих мониторинга/доставки уведомлений пороги F1 <0.65, recall <0.90, precision <0.50, AUC <0.94 — иллюстративные, не внедрены и не калиброваны; SQL-таблица не хранит историю. [DataLens OSS](https://github.com/datalens-tech/datalens) поддерживает PostgreSQL и self-hosting, но здесь **не развёрнут и не benchmarked**; с Google Drive/GitHub это не «полностью отечественный стек». Следующие шаги: разделить временные срезы, проверить необычный shuffle и качество out-of-time, затем оценить пороги и надёжную историю/алерты.

**Демо 5–7 минут:** заранее войти в дашборд; показать четыре test-метрики и две строки val/test, затем [исторический зелёный CI](<submission-verification.md>) и SQL-код. При недоступном UI используйте [сохранённый скриншот](<bi-dashboard.png>) и [фактологический акт](<bi-verification.json>), честно обозначив их датой. Не открывать локальные секреты и не проводить OAuth/новый Drive push во время защиты — [пошаговый сценарий](<defense-qa.md>).

## Регенерация и QA

Отдельных runtime-зависимостей проекту не добавляется. Только для сборки PPTX нужен доступный глобально `python-pptx` (`python3 -m pip install python-pptx` в отдельном инструментальном окружении при необходимости). Для экспорта/QA используются установленные глобально LibreOffice и PyMuPDF (`fitz`); они не нужны для обучения модели.

Из корня репозитория:

```bash
python3 docs/build_presentation.py
soffice --headless -env:UserInstallation=file:///tmp/lo-bda-defense --convert-to pdf --outdir docs docs/defense.pptx
python3 - <<'PY'
import fitz
from pathlib import Path
from pptx import Presentation
p = Presentation('docs/defense.pptx')
d = fitz.open('docs/defense.pdf')
assert len(p.slides) == d.page_count == 6
Path('docs/presentation-preview').mkdir(exist_ok=True)
for i, page in enumerate(d, 1):
    page.get_pixmap(dpi=120, alpha=False).save(f'docs/presentation-preview/slide-{i:02}.png')
print('6 слайдов / 6 страниц / 6 PNG')
PY
```

Проверяйте каждое PNG визуально после редактирования: нет обрезки, перекрытия и макетного текста. Исходный `.pptx` позволяет менять все блоки/цифры/стрелки штатными средствами PowerPoint или LibreOffice; PDF и PNG — производные артефакты.
