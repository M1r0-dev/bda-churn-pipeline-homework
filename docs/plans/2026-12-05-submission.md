# Завершение проекта для сдачи

## Требования
Сохранить существующий ретроспективный churn CLI и полный синтетический датасет. Добавить DVC (Google Drive), Compose `pipeline + db + bi`, GitHub Actions с pytest и Docker build на push, финальный README, схему от источников до модели и шесть слайдов защиты. Сдача — существующий публичный GitHub-репозиторий. Не публиковать credentials и не выдавать недоступные внешние операции за выполненные.

## Архитектура и ограничения
CLI и RandomForest остаются без изменений. Compose запускает обучение и загрузку метрик в PostgreSQL, Metabase показывает результаты из БД. BI не участвует в обучении. DVC версионирует байт-идентичный snapshot `data/features.parquet`; исходный Git-вход сохраняется для автономной совместимости и восстановления snapshot без закрытого Google Drive. Реальный Drive remote требует ID папки и авторизации пользователя. Официальный шаблон РТК ИТ в проекте отсутствует: презентация до его получения — неофициальный черновик, не заявление о соблюдении брендбука.

## T1 — Compose и публикация метрик
Depends: none; Parallel-group: A. Owner: infrastructure subagent.
Files: docker-compose.yml, compose_pipeline.py, requirements.txt, Dockerfile, .dockerignore, tests/test_compose_pipeline.py, tests/test_distribution.py, docs/bi.md.
Consumes: run_pipeline(config_path) -> dict with metrics, manifest, artifacts. Produces: successful training followed by transactional metrics publication in PostgreSQL; three-service Compose with health dependency and persistent database/BI volumes.
Steps: write wrapper tests; observe failure; implement minimal publisher and Compose; run targeted pytest and docker compose config; report changes. Verification: `python -m pytest tests/test_compose_pipeline.py tests/test_distribution.py -q` exits 0; `docker compose config -q` exits 0. Lead owns all Git commits.
Review focus: DB failures return nonzero; repeated publication is idempotent; no metrics on failed training; localhost-only exposed services; secret-free configuration.

## T2 — Презентация
Depends: none; Parallel-group: A. Owner: slides subagent.
Files: docs/defense.pptx, docs/defense.pdf, docs/build_presentation.py, docs/presentation.md, docs/presentation-preview/*.
Consumes: repository code, baseline metrics and T1 architecture contract. Produces: exactly six Russian slides, speaker notes, editable source and rendered PDF; explicit nonofficial template disclosure.
Steps: verify toolchain; build; reopen and assert six slides; render PDF/PNG; inspect each PNG and report. Verify: six PPTX slides and six PDF pages, no out-of-bounds shapes or placeholder text. Lead owns all Git commits.

## T3 — DVC, CI и итоговая документация
Depends: T1 for final documentation; DVC and CI preparation parallel with A. Owner: lead.
Files: .dvc/*, .dvcignore, data/features.parquet.dvc, data/.gitignore, requirements-dev.txt, requirements-dvc.txt, scripts/prepare_dvc_snapshot.py, scripts/configure_dvc_gdrive.sh, tests/test_delivery.py, .github/workflows/ci.yml, README.md, architecture.md, architecture.html, docs/submission-verification.md.
Consumes: existing Git data and SHA-256 manifest; T1 Compose interface. Produces: initialized DVC snapshot, credential-safe remote setup, CI on push/PR, accurate launch and artifact documentation with Mermaid + HTML architecture.
Steps: add delivery assertions and observe failure; implement scripts/config; initialize DVC and create pointer; run tests and data checks; document verified vs external pending states. Verify: pytest full suite exits 0; DVC status clean; snapshot SHA equals source; CI valid YAML and configured build after tests.

## T4 — Интеграция и сдача
Depends: T1, T2, T3. Owner: lead.
Files: docs/submission-verification.md and fixes in owning scopes after workers stop.
Consumes: completed artifacts. Produces: reviewed branch, full local tests, real Compose build/run or precise failure evidence, published GitHub branch and CI result when credentials permit.
Steps: inspect final diff; independent standards/spec review; fix important findings; run pytest/build/Compose/slide checks; commit and push integration branch. Verify: clean tracked working tree, remote commit exists, GitHub Actions result recorded. Never merge main or delete volumes belonging to other applications.

Dependency graph: T1 + T2 + T3 preparation in parallel; T1 -> T3 final docs; T1,T2,T3 -> T4.
Baseline: d4b63c03d828b946a9de4f4290828d6787f84853. Integration branch: integration/submission-ready.
