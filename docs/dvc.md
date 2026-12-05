# Версионирование данных DVC + Google Drive

## Подтверждённое состояние

DVC инициализирован; [указатель snapshot](<../data/features.parquet.dvc>) хранит MD5 и размер `data/features.parquet`. Это байт-идентичная копия [входа обучения](<../data/churn_features.parquet>): 6 893 349 байт, SHA-256 `769b2b7627315f62fd85cfc0f05bcc40f4543b7adab8dd5ba01248a392b1b222`.

Default remote `gdrive` настроен на папку владельца:

```text
gdrive://1kIsRJBfAOQJRDsoWtbTuxEyE7gnL1DRB
```

**2026-12-05 реально выполнены:** OAuth через собственный Desktop client владельца, `dvc push` → `1 file pushed`, cloud status → `Cache and remote 'gdrive' are in sync`. В отдельном clone с отсутствующим snapshot и пустым изолированным cache выполнен `dvc pull` → `1 file fetched and 1 file added`; размер и SHA-256 совпали с паспортом исходника. Подробности — [отчёт проверки Drive](<dvc-verification.json>).

Snapshot и локальный DVC cache не коммитятся. Исходный вход пока остаётся в Git для совместимости CLI и автономного CI; это осознанная переходная схема, **не полная миграция хранения данных из Git**. Тест проверяет соответствие DVC-указателя фактическим входным байтам.

## Восстановление опубликованной версии

В активном окружении проекта:

```bash
python -m pip install -r requirements-dvc.txt
git pull
dvc pull -r gdrive
dvc status
```

Google-аккаунту нужен доступ к папке. Знание URL remote не даёт прав на данные. Делать папку публичной не требуется; для совместной работы владелец выдаёт доступ конкретным пользователям.

Для проверки именно облачного восстановления используйте новый clone с пустым cache, **не запускайте в нём bootstrap-скрипт или `dvc add` перед pull**. После pull сравните SHA-256 snapshot с [паспортом](<../data/source_manifest.json>). Локальный clean status сам по себе не доказывает облачную копию.

## Авторизация: собственный OAuth Desktop client

Стандартное DVC OAuth-приложение было заблокировано Google. Для успешного входа владелец создал Google Cloud OAuth Desktop client с включённым Drive API и подтвердил доступ через браузер. JSON клиента находится вне репозитория; приватные параметры DVC хранятся в игнорируемом Git локальном конфиге с правами 600, кеш авторизации — вне Git. Проверено, что реальные значения OAuth-клиента не попали в отслеживаемые файлы.

Для другого компьютера/пользователя:

1. В своём Google Cloud проекте включите Google Drive API.
2. Настройте Google Auth Platform; для External/Testing добавьте свой аккаунт в Test users.
3. Создайте OAuth Client ID типа **Desktop app**, скачайте JSON вне репозитория.
4. Настройте `gdrive_client_id` и `gdrive_client_secret` через **`dvc remote modify --local`**. Не коммитьте эти значения и не публикуйте содержимое JSON. Локальный конфиг исключён правилами [.dvc/.gitignore](<../.dvc/.gitignore>).
5. Выполните `dvc pull -r gdrive` или `dvc push -r gdrive` и подтвердите вход через браузер. Проверьте запрошенные разрешения: используемый клиент DVC запрашивает доступ ко всему Drive, а не только к папке проекта.

URL папки можно хранить в Git, авторизацию — нельзя. Не присылайте пароль, коды авторизации и приватные данные в чат. При замене папки используйте `dvc remote modify gdrive url "gdrive://ID"`, а не повторный `remote add`.

## Автономный bootstrap без Drive

Для обычного обучения Google-авторизация не нужна: CLI читает bundled Git-вход. Без доступа к Drive можно также восстановить snapshot и наполнить локальный cache:

```bash
python scripts/prepare_dvc_snapshot.py
dvc add data/features.parquet
dvc status
```

Скрипт сверяет исходник с SHA-256 паспортом и не заменяет отличающийся snapshot. При изменении данных осознанно обновите исходный вход, его паспорт, snapshot и DVC-указатель, затем выполните `dvc push` и закоммитьте метаданные. При восстановлении старого Git-коммита используйте соответствующий pointer и `dvc pull`, а не текущие входы.

## Зависимости и CI

[DVC-зависимости](<../requirements-dvc.txt>) отделены от [ML runtime](<../requirements.txt>); production-образ не содержит DVC. Закреплены совместимые версии:

- `pathspec==0.12.1`: DVC 3.63 использует private API, удалённый в pathspec 1.x.
- `pyOpenSSL==24.2.1`, `cryptography==43.0.3`: PyDrive2 ограничивает pyOpenSSL сверху; автоматически выбранный pyOpenSSL 22 с cryptography 51 падал при импорте (`GEN_EMAIL`).

[CI](<../.github/workflows/ci.yml>) проверяет pip dependencies, импорты OpenSSL/GDrive, offline snapshot, pytest и сборку. Google credentials в CI намеренно не передаются; облачный round-trip проверен отдельно владельцем, а не каждым push. Проверка одного round-trip не гарантирует бессрочную доступность OAuth или резервного хранилища.

Справка: [DVC Google Drive](https://dvc.org/doc/user-guide/data-management/remote-storage/google-drive), [создание OAuth-клиента Google](https://developers.google.com/workspace/guides/create-credentials#oauth-client-id).
