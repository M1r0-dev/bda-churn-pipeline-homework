# Автоматическая настройка Metabase OSS

## Спецификация и ограничения
По подтверждению владельца (`давай`) убрать ручное создание администратора, подключение PostgreSQL и сборку dashboard. Обычный запуск должен создавать готовый dashboard с таблицей val/test и сравнением ROC-AUC/F1/precision/recall. Повторный запуск не создаёт дубликаты, не сбрасывает пароль, чужие объекты и пользовательскую раскладку. Пароли только в локальном gitignored `.env`, без значений в логах/исходниках. Модель, данные, DVC и презентация не меняются.

Metabase остаётся OSS `v0.65.8`, PostgreSQL `16.11`, локальный UI `127.0.0.1:3000`. Инициализация из config.yml требует Pro/Enterprise и не используется. Применяется REST API pinned версии. Добавляется одноразовый `bi-init` на существующем Python-образе: он ждёт готовности `bi` после успешного `pipeline` и настраивает BI; ML CLI и SQL-обёртка сохраняют прежнее поведение.

Baseline main: `0d1d6791d6589ee141f1185e71287d74562c2775`; branch `integration/automatic-bi`; baseline pytest 81 passed.

## T1 — Локальное окружение (параллельно T2)
Files: create `scripts/init_env.py`, `tests/test_init_env.py`.
Consumes: `initialize_env(path: Path) -> list[str]`, existing dotenv bytes owned by user. Produces: missing POSTGRES_PASSWORD, LOCAL_UID, LOCAL_GID, METABASE_ADMIN_EMAIL=admin@churn.local, METABASE_ADMIN_PASSWORD (strong generated value); file mode600. Existing values/comments preserved, no symlink following, no printed values.
Steps: one failing behavior test; minimal implementation; tests for rerun/partial file/privacy/symlink; run `.venv/bin/python -m pytest tests/test_init_env.py -q` (all pass); Lead commits after review. Owner: isolated subagent, only two files, no real `.env` access.

## T2 — REST bootstrap и тесты
Files: create `setup_bi.py`, `tests/test_setup_bi.py`.
Consumes: standard-library HTTP client + injected API boundary in `provision(api, settings)`; env METABASE_URL, METABASE_ADMIN_EMAIL/PASSWORD, PGHOST/PORT/DATABASE/USER/PASSWORD. Produces: admin on unset setup only, one named PostgreSQL connection, two owned saved questions, one owned dashboard; returns dashboard ID. Existing login is required if setup already done; failures do not reset it. API errors must not expose response bodies, passwords or session data.
Steps: test first fresh setup; implement first slice; add rerun/recovery/collision/auth/privacy cases; verify native SQL and chart payload on real API; run `.venv/bin/python -m pytest tests/test_setup_bi.py -q` (all pass); Lead commits after fresh review.
Endpoints: GET /api/session/properties; POST /api/setup; POST /api/session; GET/POST /api/database; GET/POST /api/card; GET/POST /api/dashboard; GET dashboard/:id and PUT dashboard/:id/cards. Own objects use exact names and a description marker; refuse name conflicts. Populate only empty owned dashboard; if required cards already present preserve layout and extra cards, otherwise refuse destructive partial-layout replacement. Two cards created before atomic initial layout write, so normal retry handles interrupted setup. Bootstrap serial, concurrent init unsupported.

## T3 — Compose, реальная проверка и публикация
Depends T1,T2. Files: modify `docker-compose.yml`, `Dockerfile`, `.dockerignore`, `tests/test_distribution.py`, `pipeline.py` (protect new runtime entrypoint only), `tests/test_delivery.py` (new path-protection cases), README/BI/verification/architecture docs. Add `bi-init` with same build context and nonroot host UID/GID, required locally-generated admin password, dependencies `bi: service_started`, `pipeline: service_completed_successfully`. Training and model unchanged.
Steps: contract red/green; run init_env without revealing secrets; actual compose up/build; test API login, saved-card query results vs baseline, dashboard layout and repeated init IDs/counts unchanged; headless Chrome screenshot of authenticated dashboard; update docs; fresh Standards/Spec reviews; full pytest + compose config + image build; commit/push/PR/merge and verify main CI. Do not delete existing volumes or overwrite existing admin configuration.

Review focus: credentials not in logs/Git; setup not repeated on existing account; no duplicate resources after partial/repeated run; no foreign dashboard overwrite; bounded readiness wait and nonzero failure. API tests mock only HTTP boundary; env tests only temporary files. Actual BI data/UI verified separately, not inferred from healthcheck. No manual dashboard setup remaining on fresh deployment; user still signs in using local credentials.
