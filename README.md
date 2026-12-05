# Воспроизводимый конвейер классификации оттока

[![CI](https://github.com/M1r0-dev/bda-churn-pipeline-homework/actions/workflows/ci.yml/badge.svg)](https://github.com/M1r0-dev/bda-churn-pipeline-homework/actions/workflows/ci.yml)

**Репозиторий для сдачи:** https://github.com/M1r0-dev/bda-churn-pipeline-homework

Учебный BDA-проект: полные синтетические данные TDG → проверки → train/validation/test → RandomForest → сохранённая модель и метрики → PostgreSQL → Metabase (администратор, подключение и дашборд создаются автоматически; владельцу остаётся войти). Реализация обучения: [pipeline.py](<pipeline.py>); конфигурация: [config.json](<config.json>); [архитектурная схема Mermaid](<architecture.md>); [HTML-схема](<architecture.html>).

**Это ретроспективная классификация `churned`, не прогноз будущего оттока.** Признаки могут отражать последствия уже произошедшего ухода. Train-only fit исключает обучение preprocessing на holdout, но не устраняет временную утечку постановки. Высокая AUC не доказывает качество будущего прогноза — [протокол оценки](<docs/evaluation_protocol.md>).

## Статус сдачи

| Пункт | Реализация |
|---|---|
| DVC | Snapshot признаков и hash-pointer; **05.12.2026 подтверждены** загрузка в Google Drive и восстановление в отдельный clone с пустым cache, SHA-256 совпал — [инструкция](<docs/dvc.md>), [акт проверки](<docs/dvc-verification.json>). |
| Docker Compose и BI | `pipeline` + PostgreSQL `db` + Metabase `bi`; `bi-init` автоматически создаёт администратора, подключение, два вопроса и дашборд. Реальное открытие и визуальная проверка дашборда — **05.12.2026**, не повторная проверка 10.12 — [конфигурация](<docker-compose.yml>), [акт BI](<docs/bi-verification.json>), [скриншот](<docs/bi-dashboard.png>). |
| CI | pytest (исторический baseline **110 тестов**), проверка DVC snapshot/Compose и сборка Docker на push и PR — [workflow](<.github/workflows/ci.yml>). Это инженерные проверки, не научная/production-приёмка, не обязательное блокирование merge и не автоматический deploy/registry push. |
| README и схема | Этот документ, [Mermaid и описание потоков](<architecture.md>), [HTML](<architecture.html>). |
| Защита | [6 слайдов PPTX](<docs/defense.pptx>), [PDF](<docs/defense.pdf>), [заметки и регенерация](<docs/presentation.md>), [краткие ответы и безопасное демо](<docs/defense-qa.md>). |

Исторические проверки поставки и ограничения: [отчёт приёмки](<docs/submission-verification.md>). Факт Drive round-trip 05.12 подтверждён отдельным актом; наличие конфигурации само по себе не доказывает повторную загрузку 10.12 или production-развёртывание.

## Данные и постановка

В Git включены полные синтетические входы, поэтому обычный запуск не зависит от Google Drive:

- [Признаки Parquet](<data/churn_features.parquet>): 198 578 абонентов, ключ и 10 числовых признаков HW5.
- [Метки CSV](<data/churn_truth.csv>): 200 000 абонентов; используется только `churned`. 1 422 строки без признаков не участвуют.
- TDG 1.0.0, уровень S, seed 20260827; окно признаков `[2025-11-30, 2025-12-30)`.
- [Происхождение данных](<data/README.md>), [SHA-256 паспорт](<data/source_manifest.json>), [паспорт TDG](<provenance/tdg_passport.json>), [исходные функции notebook](<provenance/original_functions.py>).

## Локальная установка и запуск

CPU, Python **3.11**, около 1 ГБ свободного места для окружения/артефактов. Команды — из корня clone:

```bash
git clone https://github.com/M1r0-dev/bda-churn-pipeline-homework.git
cd bda-churn-pipeline-homework
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q
python pipeline.py --config config.json
```

[ML/runtime-зависимости](<requirements.txt>) отделены от [тестовых](<requirements-dev.txt>) и [DVC](<requirements-dvc.txt>). Для одного обучения достаточно runtime. Для тестов не нужны Docker, БД и Google-ключи.

В [конфигурации](<config.json>) задаются список/порядок признаков, пути, seed, RF, порог и имена выходов. Все относительные пути разрешаются **от каталога самого конфига**. По умолчанию: stratified 60/20/20, seed 42, RF 100 деревьев/depth 10, balanced, порог 0.5. Преобразования fit только на train: whitelist → float64 → inf в NaN → заполнение 0 → StandardScaler → RandomForest. Ключ, метка и исключённые поля не являются признаками; неверные ключи/метки/типы и опасные выходные пути отвергаются.

## Docker Compose: pipeline + db + bi

Нужны Docker Engine и Compose v2+, Unix/Python 3 для генерации локальных реквизитов и сеть для первой сборки. Пароли генерируются автоматически, не попадают в Git и не меняются при повторном запуске:

```bash
python3 scripts/init_env.py
docker compose config --quiet
mkdir -p artifacts
docker compose up --build -d
docker compose wait bi-init
docker compose logs bi-init
```

`pipeline` — одноразовое обучение и публикация метрик; `bi-init` — одноразовая настройка BI. Оба завершаются с кодом 0. `db` и `bi` остаются запущенными; это нормально. Проверка:

```bash
docker compose ps -a
docker compose logs pipeline
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "TABLE model_metrics;"'
```

Откройте **http://localhost:3000** и войдите: логин по умолчанию **admin@churn.local**, пароль — локальный `METABASE_ADMIN_PASSWORD` (просмотреть у себя: `nano .env`). Администратор, подключение PostgreSQL и дашборд **«Отток: качество модели»** уже создаются автоматически; точная ссылка выводится в логе `bi-init`. В дашборде — таблица val/test с шестью знаками и сравнение четырёх метрик на одной шкале 0–1. [Инструкция BI и ограничения](<docs/bi.md>), [реальная проверка API/UI](<docs/bi-verification.json>). Для production нужна отдельная read-only DB-роль.

Повторное обучение и остановка (после изменения конфига или данных обязательно пересоберите образ):

```bash
docker compose build pipeline
docker compose run --rm pipeline
docker compose run --rm --no-deps bi-init
docker compose down
```

Повторный запуск обновляет val/test в `model_metrics` транзакционно, не копит дубликаты. Volumes БД и настроек BI сохраняются при `down`; **не используйте `down -v`, если нужны результаты**. BI и PostgreSQL опубликованы только на loopback host; внутри Compose-сети БД доступна как `db`. Подробности и ограничения persistence — [BI](<docs/bi.md>).

Базовый образ можно запускать без БД (сохраняется прежний CLI):

```bash
docker build -t churn-homework:local .
mkdir -p artifacts
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$(pwd)/artifacts:/app/artifacts" churn-homework:local
```

В Compose используется [обёртка публикации](<compose_pipeline.py>): сначала успешный CLI, затем SQL. При отказе БД результат обучения остаётся на диске, но контейнер возвращает 1; нужна повторная попытка. Весь запуск ML + SQL не является единой транзакцией.

## DVC и Google Drive

```bash
python -m pip install -r requirements-dvc.txt
python scripts/prepare_dvc_snapshot.py
dvc add data/features.parquet
dvc status
```

[Snapshot-pointer](<data/features.parquet.dvc>) версионирует байт-идентичную копию входного Parquet. Исходный вход пока оставлен в Git ради автономности и совместимости — это **переходный вариант, не полная миграция данных из Git**. Тест сопоставляет pointer с фактическим входом обучения. [Скрипт восстановления](<scripts/prepare_dvc_snapshot.py>) проверяет SHA-256 исходника и отказывается затирать отличающиеся данные.

Default remote `gdrive` настроен на папку владельца. По [отчёту Drive от 05.12.2026](<docs/dvc-verification.json>) реальные `dvc push` и `dvc pull` в отдельный clone с пустым cache были выполнены; восстановлены 6 893 349 байт, SHA-256 совпал. Это историческое доказательство одного round-trip, а не новая проверка 10.12, гарантия постоянной доступности или резервная копия. Для доступа с другого компьютера нужны права на папку и собственная локальная OAuth-настройка — [инструкция DVC](<docs/dvc.md>). Приватные данные авторизации не включены в Git; обычное обучение и CI работают без Google credentials.

## Артефакты и результаты

Каталог `artifacts/` создаётся при обучении и исключён из Git; Compose монтирует его на host.

| Имя | Содержимое |
|---|---|
| `model.joblib` | Полный sklearn Pipeline: отбор, preprocessing, RandomForest |
| `features.json` | Упорядоченный список признаков |
| `metrics.json` | ROC-AUC, F1, precision, recall val/test; threshold |
| `manifest.json` | SHA-256 данных/кода/конфига, версии, параметры, размеры split, reload check |
| `splits.csv` | Ключ абонента и назначение train/val/test |
| `pipeline.log` | Шаги, длительности и ошибки |

Полный датасет: train **119 146**, validation **39 716**, test **39 716**. [Реально выполненный исходный baseline](<provenance/baseline_metrics.json>):

| Выборка | ROC-AUC | F1 | Precision | Recall |
|---|---:|---:|---:|---:|
| validation | 0.968909 | 0.677899 | 0.536835 | 0.919523 |
| test | 0.969582 | 0.688349 | 0.548513 | 0.923881 |

Загрузка модели — только из доверенного источника (joblib/pickle может выполнить код):

```python
import joblib
import pandas as pd
model = joblib.load("artifacts/model.joblib")
rows = pd.read_parquet("data/churn_features.parquet").head(100)
probabilities = model.predict_proba(rows)[:, list(model.classes_).index(1)]
```

Каждый запуск переобучает модель, кеша нет. Замена файлов атомарна по одному, но не для всего набора; параллельные писатели в один каталог не поддерживаются. `manifest` и сериализация могут отличаться при смене окружения. Исторический train-label-only shuffle sanity не прошёл диапазон 0.45–0.55; это не скрыто и требует дальнейшего исследования — [журнал эксперимента](<experiments/001-refactoring-equivalence.md>). Независимое перемешивание обоих наборов дало AUC 0.498504, но не доказывает отсутствия временной утечки.

## CI и материалы защиты

[GitHub Actions](<.github/workflows/ci.yml>) на `push`/`pull_request`: Python 3.11 → установка/pip check → offline DVC snapshot → pytest → Compose config → Docker build. Google credentials не требуются. Автодеплой и публикация в registry не заявлены.

- [Архитектура и Mermaid](<architecture.md>), [HTML-схема](<architecture.html>).
- [Презентация PPTX](<docs/defense.pptx>), [PDF](<docs/defense.pdf>), [план выступления](<docs/presentation.md>): проект/вклад → данные/модель → архитектура/версии → метрики/AUC → quality gate/SQL → **предлагаемые**, а не действующие алерты, DataLens и следующие шаги.
- [Краткое объяснение проекта, ответы и безопасное демо](<docs/defense-qa.md>), [исторические проверки поставки](<docs/submission-verification.md>), [отчёт по рефакторингу](<refactoring_report.md>), [протокол оценки](<docs/evaluation_protocol.md>).

Материалы защиты актуализированы 10.12.2026; 11.12 из презентации убраны служебные пометки. Материалы подготовлены в ветке `integration/defense-refresh` и по отдельному запросу владельца включены в `main` локальным merge-коммитом, без PR. В [SQL-таблице](<compose_pipeline.py>) только последние val/test (две строки), истории запусков и доставляемых алертов нет. Git+DVC версионируют код и snapshot данных; модельный binary хранится локально, не в registry. [DataLens](https://github.com/datalens-tech/datalens) рассматривается как OSS self-hosted альтернатива для PostgreSQL, но здесь не развёрнут и не оценивался; с Google Drive и GitHub стек не полностью отечественный.
