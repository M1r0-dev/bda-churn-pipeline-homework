# Приёмка поставки — 2026-12-05

## Зафиксированная реализация

Базовый commit: `d4b63c03d828b946a9de4f4290828d6787f84853`. Инфраструктурный commit: `28876674ef261d6932b621003a95c7d3a96b319c`, ветка `integration/submission-ready`. К существующему ML CLI добавлены [Compose](<../docker-compose.yml>), [SQL-обёртка](<../compose_pipeline.py>), [DVC snapshot](<../data/features.parquet.dvc>) и [CI](<../.github/workflows/ci.yml>). Исходные данные и логика обучения не изменены. Общий валидатор путей дополнен защитой нового Compose-entrypoint от перезаписи артефактами/логом, включая symlink и hardlink.

## Наблюдённые проверки

| Проверка | Команда / доказательство | Результат |
|---|---|---|
| Исходная suite | `.venv/bin/python -m pytest -q` до изменений | 63 passed, 28.76 s |
| Suite первоначальной поставки | `.venv/bin/python -m pytest -q` | 81 passed, 22.27 s, exit 0 |
| Suite после автоматизации BI | `.venv/bin/python -m pytest -q` | 110 passed, 25.47 s, exit 0 |
| Совместимость окружения | `uv pip check --python .venv/bin/python` | All installed packages are compatible, exit 0 |
| Compose-конфигурация | `docker compose config --quiet` после генерации локальных параметров | exit 0; обязательные пароли не выводятся |
| DVC | `dvc init`, `dvc add data/features.parquet`, `dvc status` | Локальный cache и pointer созданы; Data and pipelines are up to date |
| DVC vs ML-вход | Тест `test_dvc_pointer_matches_bundled_training_features` | Совпадают MD5 и размер; source SHA-256 проверен скриптом |
| Google Drive round-trip | Реальный `dvc push`, cloud status, `dvc pull` в отдельный clone с пустым cache — [отчёт](<dvc-verification.json>) | `1 file pushed`; remote/cache in sync; `1 file fetched and 1 file added`, exit 0; восстановлены 6 893 349 байт, SHA-256 совпал |
| OAuth privacy | Проверены Git ignore, права локальных настроек и отсутствие значений клиента в отслеживаемых файлах | Настройки 600, кеш авторизации вне Git; реальные значения OAuth-клиента не опубликованы |
| Docker build | `docker compose -p bda-submission-check build pipeline` | Образ собран, exit сборки 0; код/входы и wrapper скопированы |
| GitHub Actions | [CI run 47520409682](https://github.com/M1r0-dev/bda-churn-pipeline-homework/actions/runs/47520409682), [run 47521075181](https://github.com/M1r0-dev/bda-churn-pipeline-homework/actions/runs/47521075181) после safety fix | success: зависимости, DVC, pytest, Compose config, Docker build |
| Полный Compose | `docker compose -p bda-submission-check up --build -d` | db healthy, pipeline Exited (0), bi Up; exit 0 |
| Реальная SQL-публикация | `TABLE model_metrics`, затем повторный `docker compose ... run --rm pipeline` и `SELECT count(*)` | Ровно 2 строки val/test; все 8 метрик совпали с baseline с допуском 1e-12, reload passed |
| Автоматический BI | `docker compose up --build -d`, `wait bi-init`, реальные saved-question запросы и повторный bootstrap | Admin/DB/2 questions/1 dashboard созданы REST; оба запроса по 2 строки, метрики совпали с артефактами с допуском 1e-12; ID/количество после rerun не изменились — [отчёт](<bi-verification.json>) |
| BI в браузере | Авторизованный headless Chrome, ожидание запросов/отрисовки, визуальное чтение screenshot | Видны таблица с 6 знаками и график на единой шкале 0–1, без перекрытий; [скриншот](<bi-dashboard.png>) |
| Права host | Проверка UID всех файлов `artifacts` после Compose | Host UID 1000 владеет артефактами; pipeline использует настраиваемые LOCAL_UID/GID |
| Архитектурный HTML | Archify `finalize architecture ... --repo-root . --quality showcase --json` | validate/deliver/check/browser-check pass, exit 0; визуальная оценка HTML не заявлена |
| Слайды | Повторное открытие python-pptx/PyMuPDF, LibreOffice export | 6 редактируемых слайдов 16:9, 6 PDF страниц; заметки и границы фигур проверены |
| Рендер слайдов | PNG каждого из шести слайдов прочитаны агентом и Lead | Перекрытия/обрезка не обнаружены; превью в [материалах защиты](<presentation.md>) |

Окружение: CPython 3.11.18 в локальном venv, pinned ML-зависимости; Docker Engine 29.5.2, Compose v5.1.4, Linux x86_64. Сборка презентации использует отдельный уже установленный Python с python-pptx 1.0.2 / PyMuPDF 1.27.2.3 и LibreOffice 24.2.7.2; эти пакеты не являются ML runtime.

Предупреждения: HTML viewer использует английский интерфейс при русских подписях. LibreOffice сообщил `javaldx`, PyMuPDF — предупреждение PDF structure tree; экспорт открылся, все шесть страниц отрендерены, геометрия и тексты доступны. Они не скрываются как «отсутствие любых предупреждений».

## Найденные и исправленные несовместимости

Первый `dvc init` с автоматически выбранным pathspec 1.1.1 завершился ImportError `_DIR_MARK`. Прямой import воспроизводил ошибку независимо от Git. С закреплением `pathspec==0.12.1` import, повторная инициализация нового `.dvc`, `dvc add` и status успешно выполнились. Pin сохранён в [DVC-зависимостях](<../requirements-dvc.txt>); установка и выполнение этих команд прошли также в GitHub Actions.

Первый реальный Drive-запрос также обнаружил несовместимость pyOpenSSL 22 / cryptography 51 (`GEN_EMAIL`); закрепление pyOpenSSL 24.2.1 / cryptography 43.0.3 исправило прямой import и реальный OAuth/Drive round-trip. В CI добавлен import smoke check. Стандартное DVC OAuth-приложение было заблокировано Google; вместо обхода блокировки использован собственный Desktop client владельца, настроенный только локально.

## Независимое ревью и исправления

Два независимых reviewer-прохода: Standards и Spec. Подтверждён и исправлен риск перезаписи нового Compose-entrypoint пользовательским конфигом; regression сначала показал `DID NOT RAISE`, после исправления проходят все шесть сочетаний metrics/log и direct/hardlink/symlink. Также исправлена инструкция повторного обучения: после изменений данных/конфига требуется пересборка, поскольку они включаются в образ через COPY. Внешние acceptance gaps Drive/шаблона не выдаются за исправленные кодом. Финальное Standards-ревью не оставило Critical/Important в коде; Spec-ревью потребовало отличать Metabase health от готовой BI-визуализации. Слайды и подписи исправлены: SQL-чтение условно после настройки UI, на этом историческом этапе визуализация оставалась открытым пунктом; последующая автоматизация описана ниже. Проверочный Compose-проект остановлен через `down` после тестирования, без `-v`: его volumes сохранены, порты освобождены.

## Дополнение: автоматизация BI

Владелец отдельно подтвердил автоматизацию вместо ручного setup. Добавлены [локальный генератор параметров](<../scripts/init_env.py>) и [REST-bootstrap](<../setup_bi.py>) в одноразовом `bi-init`. Реальный Metabase v0.65.8 нормализует native queries в MBQL v5 `stages`; это воспроизведено в тесте и учтено в проверке собственных вопросов. Также regression закрыл dotenv-интерполяцию символа `$` в случайных паролях: новые значения используют безопасный для unquoted dotenv алфавит. Защита runtime-entrypoint расширена на новый скрипт, проверены 12 комбинаций metrics/log и direct/hardlink/symlink. Чужие/архивированные объекты и изменённая раскладка не сбрасываются. В ходе проверки исправлена автоматическая дополнительная Y-ось Metabase: теперь сравнение действительно на общей шкале 0–1. Текущий локальный Compose оставлен запущенным для владельца; первоначальный проверочный проект по-прежнему остановлен с сохранёнными volumes.

## Что пока НЕ подтверждено

- **Презентация исключена из дальнейшей работы владельцем 2026-12-05.** [Существующий макет](<defense.pptx>) сохранён без изменений и остаётся неофициальным; перенос в шаблон РТК ИТ больше не является текущей задачей. Формальное соответствие исходному требованию о шаблоне не заявляется.
- Автоматический production deploy, registry push, TLS, backup и production-БД для собственных настроек Metabase не входят в реализованный учебный CI.

Локальная реализация и CI проверены. DVC-задача завершена: владелец авторизовал собственный OAuth Desktop client, фактические push/pull и целостность восстановленного snapshot проверены. BI-визуализация теперь создаётся автоматически и проверена реальными запросами и браузером; ручная настройка администратора/источника/дашборда больше не требуется. Работу над официальным шаблоном презентации владелец отменил; старый макет не изменялся.
