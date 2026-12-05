# BI: метрики обучения в PostgreSQL и Metabase

Compose запускает `db` (PostgreSQL), затем после его healthcheck — одноразовый `pipeline`, и только после успешного обучения и записи метрик — `bi` (Metabase). Обучение использует исходные `config.json`, `data/churn_features.parquet`, `data/churn_truth.csv` и функцию `pipeline.run_pipeline`; обычный `python pipeline.py --config config.json` и Dockerfile `CMD` не меняются. После настройки подключения Metabase читает результаты; в обучении не участвует. Автоматическая регистрация администратора, подключение источника и создание dashboard не реализованы: ниже приведены обязательные шаги владельца для завершения визуализации.

1. Задайте **собственный** пароль в текущей shell-сессии: `read -rsp 'Local PostgreSQL password: ' POSTGRES_PASSWORD; echo; export POSTGRES_PASSWORD`. Без переменной Compose откажется стартовать. Не записывайте пароль в Git, скриншоты или примеры команд. Для локального повторного запуска допустим gitignored `.env` с правами 600 — [пример в README](<../README.md#docker-compose-pipeline--db--bi>); Compose читает его автоматически. Сервис `db` доступен только на `127.0.0.1:5432`, интерфейс BI — только на `127.0.0.1:3000`.
2. Перед запуском создайте `artifacts` (`mkdir -p artifacts`). `pipeline` работает от `${LOCAL_UID:-1000}:${LOCAL_GID:-1000}`: на Linux с другим UID/GID выполните `export LOCAL_UID=$(id -u) LOCAL_GID=$(id -g)` или добавьте их в локальный `.env`. Это сохраняет возможность открыть/перезаписать артефакты локальным CLI без root. Выполните `docker compose up --build` и дождитесь завершения `pipeline` с кодом 0. Откройте [http://127.0.0.1:3000](http://127.0.0.1:3000), создайте локальную учётную запись администратора Metabase.
3. В начальной настройке **Add database** → **PostgreSQL**: hostname `db` (не `localhost`), port `5432`, database name `churn`, username `churn`, password — ваш `POSTGRES_PASSWORD`. При пропуске этого шага: **Admin → Databases → Add a database**. Таблица `public.model_metrics` содержит два split (`val`, `test`) и фактические `auc`, `f1`, `precision`, `recall`, `threshold`, полученные из завершившегося запуска.
4. **New → SQL query**, выбрать базу `churn`, вставить:

```sql
SELECT split, ROUND(auc::numeric, 4) AS roc_auc,
       ROUND(f1::numeric, 4) AS f1,
       ROUND("precision"::numeric, 4) AS "precision",
       ROUND(recall::numeric, 4) AS recall,
       threshold
FROM public.model_metrics
ORDER BY CASE split WHEN 'val' THEN 0 ELSE 1 END;
```

Сохраните вопрос и визуализируйте `roc_auc`, `f1`, `precision` и `recall` по `split` (таблица или столбцы). Это ретроспективная классификация на случайном разбиении, **не** прогноз будущего оттока.

Повторное обучение: `docker compose up --build --force-recreate pipeline` (из корня репозитория). Оно заново обучает модель и **атомарно обновляет** строки `val`/`test` через `ON CONFLICT`; повторный запуск не добавляет дубликатов, а ошибка обучения/публикации возвращает ненулевой код и оставляет ранее опубликованные значения без частичного обновления. Артефакты пишутся в локальный `./artifacts` (bind mount); PostgreSQL сохраняется в named volume `postgres_data`, настройки/дашборды Metabase — в named volume `metabase_data` (локальный H2, не production-конфигурация). `docker compose down` сохраняет эти данные; `docker compose down -v` **удалит обе базы**, поэтому не выполняйте его для сохранённого проекта. Пароль требуется держать тем же при повторном поднятии существующей базы: PostgreSQL применяет `POSTGRES_PASSWORD` только при первичной инициализации тома.

Справка: [Docker Compose: порядок запуска и healthcheck](https://docs.docker.com/compose/how-tos/startup-order/), [Metabase: запуск в Docker и сохранение H2](https://www.metabase.com/docs/latest/installation-and-operation/running-metabase-on-docker), [Psycopg: транзакции и rollback при ошибке](https://www.psycopg.org/psycopg3/docs/basic/transactions.html).
