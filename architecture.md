# Архитектура: от синтетических источников до модели и BI

[Standalone HTML-схема](<architecture.html>) · [инструкция запуска](<README.md>) · [Compose](<docker-compose.yml>)

HTML проверен автоматическими artifact/browser gates; подписи русские, элементы управления viewer — на английском. Mermaid ниже показывает полную систему и детальный порядок выполнения.

Основное обучение — один batch-процесс [pipeline.py](<pipeline.py>), а не микросервисы. Compose добавляет PostgreSQL и Metabase вокруг него; одноразовый `bi-init` автоматически настраивает BI через REST API. База хранит **метрики**, не входные признаки и не сериализованную модель. Модель сохраняется в bind mount на host; BI не участвует в обучении.

## Система целиком

```mermaid
flowchart TD
  TDG["Синтетические источники TDG: CDR, обращения, сеть"]
  HW5["Готовые признаки HW5: историческая внешняя подготовка"]
  F["Git: data/churn_features.parquet — 198578 строк"]
  T["Git: data/churn_truth.csv — 200000 меток"]
  DVC["DVC snapshot: data/features.parquet — те же байты"]
  DRIVE["Google Drive: remote gdrive, push/pull проверены"]
  CFG["config.json: whitelist, seed 42, RF, порог 0.5"]
  P["Compose pipeline: compose_pipeline.py вызывает run_pipeline"]
  V["Проверки ключей, меток, типов и one-to-one left join"]
  S["Stratified split 60/20/20"]
  M["Fit только train: отбор → imputer → scaler → RandomForest"]
  E["Оценка validation/test"]
  A["Host artifacts/: model.joblib, features.json, splits.csv"]
  R["Reload модели, проверка вероятностей test"]
  J["Host artifacts/: metrics.json, manifest.json, pipeline.log"]
  DB[("Compose db: PostgreSQL / model_metrics")]
  BI["Compose bi: Metabase — готовый dashboard"]
  INIT["Compose bi-init: ожидание API → admin → DB → вопросы → dashboard"]
  USER["Браузер localhost:3000"]
  CI["GitHub Actions: pytest → Compose config → Docker build"]

  TDG -.->|"историческое происхождение, не запускается здесь"| HW5
  HW5 -.-> F
  TDG -.-> T
  F -->|"проверенная SHA-256 копия"| DVC
  DVC -.->|"push/pull через локальный OAuth"| DRIVE
  CFG --> P
  F --> V
  T --> V
  P --> V
  V --> S --> M --> E --> A --> R --> J
  S -->|"holdout только для оценки"| E
  P -->|"после успешного обучения: транзакционный upsert val/test"| DB
  DB -->|"SQL через автоматически созданное подключение"| BI --> USER
  P -.->|"только после успешного batch"| INIT
  INIT -->|"идемпотентный REST bootstrap"| BI
  CI -.->|"проверяет код и собирает образ, не деплоит"| P
```

Пунктир к TDG/HW5 обозначает **происхождение** готовых входов: генератор и вычисление сырых CDR не реализованы заново в данном репозитории. Пунктир к Drive обозначает отдельную batch-синхронизацию DVC: реальный push и pull в новый clone с пустым cache проверены с совпадением SHA-256 — [отчёт](<docs/dvc-verification.json>). Авторизация хранится только локально, не в Git. Snapshot DVC повторяет Git-вход ради автономного clone; default CLI продолжает читать исходное имя. Подробнее — [DVC](<docs/dvc.md>), [данные](<data/README.md>), [признаки HW5](<provenance/features_report.md>).

## Что исполняется и что сохраняется

| Компонент | Ответственность и граница | Источник |
|---|---|---|
| ML CLI | Валидация JSON/путей, join, split, fit train, оценка, запись и reload | [pipeline.py](<pipeline.py#L765-L832>) |
| Preprocessing | Whitelist → float64 → inf/NaN → constant impute → scaler → RF | [модель](<pipeline.py#L530-L572>) |
| Compose wrapper | Вызов существующего CLI и публикация метрик только после его успеха | [compose_pipeline.py](<compose_pipeline.py>) |
| PostgreSQL | Таблица `model_metrics`, две строки val/test; upsert в одной транзакции | [SQL-публикация](<compose_pipeline.py#L15-L51>) |
| Metabase | H2 для собственных настроек в volume; PostgreSQL как источник; таблица и график val/test | [Compose](<docker-compose.yml>), [готовый BI](<docs/bi.md>) |
| BI bootstrap | Одноразовая автоматическая настройка admin/DB/questions/dashboard после успешного batch, проверка фактических запросов | [setup_bi.py](<setup_bi.py>), [локальные параметры](<scripts/init_env.py>) |
| DVC | Hash-pointer snapshot, локальный content-addressed cache; credentials исключены из Git | [pointer](<data/features.parquet.dvc>), [восстановление](<scripts/prepare_dvc_snapshot.py>) |
| CI | Каждый push/PR: проверка данных, pytest, Compose config, сборка образа | [GitHub Actions](<.github/workflows/ci.yml>) |

## Порядок запуска и отказы

```mermaid
sequenceDiagram
  participant C as Docker Compose
  participant D as PostgreSQL db
  participant P as pipeline
  participant F as Host artifacts
  participant B as Metabase bi
  participant I as bi-init
  C->>D: start + pg_isready healthcheck
  D-->>C: healthy
  C->>P: train batch
  P->>F: модель, splits, reload, метрики, manifest
  P->>D: BEGIN / CREATE TABLE + UPSERT val/test
  alt обучение и SQL успешны
    D-->>P: COMMIT
    P-->>C: exit 0
    C->>B: start (service_completed_successfully)
    C->>I: start after bi service_started
    I->>B: wait health + REST admin/DB/questions/dashboard
    B->>D: SELECT model_metrics
    D-->>B: val/test
    B-->>I: ready dashboard
    I-->>C: exit 0
  else обучение или SQL неуспешны
    D-->>P: rollback SQL при ошибке публикации
    P-->>C: exit 1, BI не стартует впервые
  end
```

- Входы и конфигурация не изменяются обучением; идентификатор используется для join/splits, не как признак.
- Артефакты заменяются **пофайлово**, весь каталог не транзакционен. Сбой может оставить смешанный набор, повторите batch. Конкурентные писатели не поддерживаются.
- SQL-публикация транзакционна только внутри БД. Если БД недоступна после обучения, модель уже на host, wrapper возвращает 1; нужна повторная попытка. История запусков в таблице не хранится — только последние опубликованные val/test.
- `bi-init` подтверждает готовность реальными saved-question запросами. Ошибка авторизации/API возвращает exit 1, но не удаляет ранее созданные объекты/аккаунты. Пароли генерируются только локально; совпадения чужих имён и опасная замена раскладки отклоняются.
- BI ждёт успешного первого batch. При последующем отказе обучения уже работающий BI может показывать предыдущие метрики; смотрите exit code и лог, а не только наличие таблицы.
- Named volumes сохраняются после `docker compose down`; `down -v` уничтожает БД и настройки BI. Удалённое резервирование не настроено. Учебный H2 Metabase не предназначен для production.
- PostgreSQL и BI опубликованы только на loopback host; внутри сети БД имеет hostname `db`. Пароль задаётся локально и не коммитится.

## Граница качества модели

Случайное стратифицированное разбиение сохраняет исходную ретроспективную постановку, но не проверяет будущий `churn_30d`. Для следующего шага нужны исторические срезы до даты решения, будущая метка и out-of-time test — [протокол оценки](<docs/evaluation_protocol.md>). DVC, Docker и CI обеспечивают инженерную воспроизводимость, а не научную валидность прогноза.
