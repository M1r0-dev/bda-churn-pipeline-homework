# Приёмка поставки — 2026-12-05

## Зафиксированная реализация

Базовый commit: `d4b63c03d828b946a9de4f4290828d6787f84853`. Инфраструктурный commit: `28876674ef261d6932b621003a95c7d3a96b319c`, ветка `integration/submission-ready`. К существующему ML CLI добавлены [Compose](<../docker-compose.yml>), [SQL-обёртка](<../compose_pipeline.py>), [DVC snapshot](<../data/features.parquet.dvc>) и [CI](<../.github/workflows/ci.yml>). Исходные данные и логика обучения не изменены. Общий валидатор путей дополнен защитой нового Compose-entrypoint от перезаписи артефактами/логом, включая symlink и hardlink.

## Наблюдённые проверки

| Проверка | Команда / доказательство | Результат |
|---|---|---|
| Исходная suite | `.venv/bin/python -m pytest -q` до изменений | 63 passed, 28.76 s |
| Полная финальная suite | `.venv/bin/python -m pytest -q` | 81 passed, 22.27 s, exit 0 |
| Совместимость окружения | `uv pip check --python .venv/bin/python` | All installed packages are compatible, exit 0 |
| Compose-конфигурация | `POSTGRES_PASSWORD=validation-only docker compose config --quiet` | exit 0; пароль требуется намеренно |
| DVC | `dvc init`, `dvc add data/features.parquet`, `dvc status` | Локальный cache и pointer созданы; Data and pipelines are up to date |
| DVC vs ML-вход | Тест `test_dvc_pointer_matches_bundled_training_features` | Совпадают MD5 и размер; source SHA-256 проверен скриптом |
| Docker build | `docker compose -p bda-submission-check build pipeline` | Образ собран, exit сборки 0; код/входы и wrapper скопированы |
| GitHub Actions | [CI run 47520409682](https://github.com/M1r0-dev/bda-churn-pipeline-homework/actions/runs/47520409682), [run 47521075181](https://github.com/M1r0-dev/bda-churn-pipeline-homework/actions/runs/47521075181) после safety fix | success: зависимости, DVC, pytest, Compose config, Docker build |
| Полный Compose | `docker compose -p bda-submission-check up --build -d` | db healthy, pipeline Exited (0), bi Up; exit 0 |
| Реальная SQL-публикация | `TABLE model_metrics`, затем повторный `docker compose ... run --rm pipeline` и `SELECT count(*)` | Ровно 2 строки val/test; все 8 метрик совпали с baseline с допуском 1e-12, reload passed |
| BI | HTTP GET `http://127.0.0.1:3000/api/health` с ограниченным ожиданием начальной загрузки | HTTP 200, `{"status":"ok"}`; начальные reset/503 до готовности обработаны retry |
| Права host | Проверка UID всех файлов `artifacts` после Compose | Host UID 1000 владеет артефактами; pipeline использует настраиваемые LOCAL_UID/GID |
| Архитектурный HTML | Archify `finalize architecture ... --repo-root . --quality showcase --json` | validate/deliver/check/browser-check pass, exit 0; визуальная оценка HTML не заявлена |
| Слайды | Повторное открытие python-pptx/PyMuPDF, LibreOffice export | 6 редактируемых слайдов 16:9, 6 PDF страниц; заметки и границы фигур проверены |
| Рендер слайдов | PNG каждого из шести слайдов прочитаны агентом и Lead | Перекрытия/обрезка не обнаружены; превью в [материалах защиты](<presentation.md>) |

Окружение: CPython 3.11.18 в локальном venv, pinned ML-зависимости; Docker Engine 29.5.2, Compose v5.1.4, Linux x86_64. Сборка презентации использует отдельный уже установленный Python с python-pptx 1.0.2 / PyMuPDF 1.27.2.3 и LibreOffice 24.2.7.2; эти пакеты не являются ML runtime.

Предупреждения: HTML viewer использует английский интерфейс при русских подписях. LibreOffice сообщил `javaldx`, PyMuPDF — предупреждение PDF structure tree; экспорт открылся, все шесть страниц отрендерены, геометрия и тексты доступны. Они не скрываются как «отсутствие любых предупреждений».

## Найденная и исправленная несовместимость

Первый `dvc init` с автоматически выбранным pathspec 1.1.1 завершился ImportError `_DIR_MARK`. Прямой import воспроизводил ошибку независимо от Git. С закреплением `pathspec==0.12.1` import, повторная инициализация нового `.dvc`, `dvc add` и status успешно выполнились. Pin сохранён в [DVC-зависимостях](<../requirements-dvc.txt>); установка и выполнение этих команд прошли также в GitHub Actions.

## Независимое ревью и исправления

Два независимых reviewer-прохода: Standards и Spec. Подтверждён и исправлен риск перезаписи нового Compose-entrypoint пользовательским конфигом; regression сначала показал `DID NOT RAISE`, после исправления проходят все шесть сочетаний metrics/log и direct/hardlink/symlink. Также исправлена инструкция повторного обучения: после изменений данных/конфига требуется пересборка, поскольку они включаются в образ через COPY. Внешние acceptance gaps Drive/шаблона не выдаются за исправленные кодом. Финальное Standards-ревью не оставило Critical/Important в коде; Spec-ревью потребовало отличать Metabase health от готовой BI-визуализации. Слайды и подписи исправлены: SQL-чтение условно после настройки UI, незавершённая визуализация явно вынесена ниже. Проверочный Compose-проект остановлен через `down` после тестирования, без `-v`: его volumes сохранены, порты освобождены.

## Что пока НЕ подтверждено

- **Визуализация BI не завершена:** сервис Metabase и его health проверены, но подключение PostgreSQL, администратор и dashboard не настроены. Health не доказывает отображение метрик. Обязательные шаги владельца — подключить `db:5432/churn` и сохранить готовый SQL как вопрос/график по [инструкции BI](<bi.md>).
- **Google Drive:** folder ID предоставлен, default remote настроен. Первая попытка выявила TLS-несовместимость pyOpenSSL 22 / cryptography 51; совместимые версии закреплены, импорты и pip check проходят. Следующая попытка дошла до OAuth; владелец сообщил, что Google блокирует стандартное DVC-приложение. Ожидается собственный OAuth Desktop client. Удалённый push/pull не заявлен; [инструкция](<dvc.md>).
- **Презентация исключена из дальнейшей работы владельцем 2026-12-05.** [Существующий макет](<defense.pptx>) сохранён без изменений и остаётся неофициальным; перенос в шаблон РТК ИТ больше не является текущей задачей. Формальное соответствие исходному требованию о шаблоне не заявляется.
- Автоматический production deploy, registry push, TLS, backup и production-БД для собственных настроек Metabase не входят в реализованный учебный CI.

Локальная реализация и CI проверены. Для оставшейся DVC-задачи нужна OAuth-авторизация владельца через собственный Desktop client; folder ID уже получен. Полное формальное соответствие первоначальному чеклисту не заявляется: BI-визуализация требует настройки UI, а работу над официальным шаблоном презентации владелец отменил.
