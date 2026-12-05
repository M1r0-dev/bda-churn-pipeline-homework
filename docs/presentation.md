# Защита: конвейер классификации оттока

**Важно:** это **неофициальный макет**, а не презентация в фирменном шаблоне РТК ИТ. Официальный шаблон не был предоставлен. **Неофициальный макет; требуется перенос в шаблон РТК ИТ** перед заявлением о соответствии корпоративным требованиям. Цвета — свободная сдержанная интерпретация, официальный логотип не использован. Это предупреждение вынесено на каждый слайд и в заметки докладчика.

## Файлы

- [Редактируемая презентация](<defense.pptx>) — 6 слайдов 16:9 со всеми текстами, фигурами и заметками докладчика.
- [PDF для просмотра](<defense.pdf>) — экспорт LibreOffice, 6 страниц.
- [Скрипт регенерации](<build_presentation.py>) — генерация только PPTX.
- [PNG-превью](<presentation-preview/slide-01.png>), [02](<presentation-preview/slide-02.png>), [03](<presentation-preview/slide-03.png>), [04](<presentation-preview/slide-04.png>), [05](<presentation-preview/slide-05.png>), [06](<presentation-preview/slide-06.png>).

## Содержание и статус утверждений

1. Титул: публичный репозиторий [M1r0-dev/bda-churn-pipeline-homework](https://github.com/M1r0-dev/bda-churn-pipeline-homework); учебная ретроспективная классификация.
2. Задача: 198 578 синтетических абонентов, 10 признаков, 60/20/20; **не** прогноз будущего оттока.
3. Архитектура: batch CLI и реально запущенный Compose (`pipeline`, PostgreSQL `db`, Metabase `bi`). DVC snapshot `data/features.parquet` байт-идентичен исходному Git-входу; Google Drive remote не подтверждён. GitHub Actions с pytest и сборкой образа успешно выполнен; публикация в registry не настроена.
4. Demo/results: test ROC-AUC **0.969582**, F1 **0.688349**, precision **0.548513**, recall **0.923881**, порог 0.5; реальные метрики Compose совпали с [исходным baseline](<../provenance/baseline_metrics.json>), в PostgreSQL записаны val/test. BI health проверен; пользовательский dashboard ещё не настроен.
5. Надёжность: 81 тест, реальный batch → SQL, повторный upsert без дубликатов, Metabase health и успешный CI. Внешние действия отдельно: Google Drive, официальный шаблон РТК ИТ, настройка администратора/графиков Metabase. Пофайловая атомарность артефактов не равна транзакции набора.
6. Улучшения/вывод: исторические срезы, out-of-time оценка, аудит временной утечки, проверка фактической поставки. Высокая AUC на случайном split не доказывает качества прогноза следующего периода.

Заметки к каждому слайду содержат команды для **демонстрации** и оговорки. Проверки Compose/CI выполнены 2026-12-05; точные доказательства и открытые внешние действия — в [отчёте приёмки](<submission-verification.md>). Данные в BI не выдаются за уже оформленный dashboard. После подключения Drive или получения шаблона обновите слайды/заметки и регенерируйте PDF.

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
