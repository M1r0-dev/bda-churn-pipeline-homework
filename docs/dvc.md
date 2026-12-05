# Версионирование данных DVC + Google Drive

## Что уже сделано

DVC инициализирован; [указатель snapshot](<../data/features.parquet.dvc>) хранит MD5 и размер `data/features.parquet`. Это байт-идентичная копия [входа обучения](<../data/churn_features.parquet>) (SHA-256 `769b2b7627315f62fd85cfc0f05bcc40f4543b7adab8dd5ba01248a392b1b222`). Snapshot и локальный DVC cache не коммитятся. Исходный вход пока остаётся в Git для совместимости CLI и автономного CI; это осознанная переходная схема, **не полная миграция хранения данных из Git**. Тест проверяет соответствие DVC-указателя фактическим входным байтам.

Без доступа к Drive можно восстановить snapshot и наполнить локальный DVC cache:

```bash
python -m pip install -r requirements-dvc.txt
python scripts/prepare_dvc_snapshot.py
dvc add data/features.parquet
dvc status
```

Скрипт сверяет исходник с [SHA-256 паспортом](<../data/source_manifest.json>), не заменяет отличающийся snapshot. При изменении данных сначала осознанно обновите исходный вход и его паспорт, затем snapshot и DVC-указатель; старые версии сохраняются Git/DVC. При восстановлении старого Git-коммита используйте соответствующий DVC pointer и `dvc pull`, а не подменяйте его текущими данными.

## Подключить реальную папку Google Drive

**Владелец предоставил папку, default remote `gdrive` настроен на `gdrive://1kIsRJBfAOQJRDsoWtbTuxEyE7gnL1DRB`. Стандартное OAuth-приложение DVC заблокировано Google при попытке входа; нужен собственный OAuth Desktop client. Удалённые `push`/`pull` пока не подтверждены.**

Создайте папку Drive, скопируйте её ID из `https://drive.google.com/drive/folders/ID`, дайте своему Google-аккаунту доступ на запись. В активном окружении проекта:

```bash
read -r -p 'Google Drive folder ID: ' GDRIVE_FOLDER_ID
test -n "$GDRIVE_FOLDER_ID"
dvc remote add --default gdrive "gdrive://${GDRIVE_FOLDER_ID:?}"
dvc push -r gdrive
# Пройдите Google OAuth в браузере по инструкции DVC.
dvc status --cloud -r gdrive
git add .dvc/config data/features.parquet.dvc data/.gitignore
git commit -m "chore(dvc): configure Google Drive remote"
git push
```

ID папки не является паролем; URL remote можно хранить в Git. OAuth tokens, service-account JSON и client secret — **только вне репозитория или через `dvc remote modify --local`**. Локальный [.dvc/config.local](<../.dvc/.gitignore>) игнорируется Git. Не присылайте ключи в чат. Если remote уже существует, измените его URL командой `dvc remote modify gdrive url "gdrive://${GDRIVE_FOLDER_ID:?}"` вместо повторного `remote add`.

Если Google блокирует стандартное DVC OAuth-приложение, используйте собственный Google Cloud OAuth Desktop client, включив Drive API:

```bash
dvc remote modify --local gdrive gdrive_client_id 'YOUR_CLIENT_ID'
dvc remote modify --local gdrive gdrive_client_secret 'YOUR_CLIENT_SECRET'
dvc push -r gdrive
```

Для скачивания опубликованной версии:

```bash
git pull
dvc pull -r gdrive
dvc status
```

Для проверки именно удалённого восстановления выполните `dvc pull` в новом clone с пустым cache, затем сравните SHA-256 snapshot с паспортом. Локальный clean status сам по себе не доказывает наличие данных в Drive.

## Зависимости и CI

[DVC-зависимости](<../requirements-dvc.txt>) отделены от [ML runtime](<../requirements.txt>); они не увеличивают production-образ. `pathspec==0.12.1` закреплён из-за несовместимости DVC 3.63 с удалённым private API в pathspec 1.x; реальный `dvc init/add/status` проверен на этой версии.

[CI](<../.github/workflows/ci.yml>) восстанавливает snapshot из bundled Git-источника, проверяет DVC pointer и запускает pytest/сборку. CI намеренно не требует Google-ключей и **не проверяет удалённую синхронизацию Drive**.

Источник синтаксиса и OAuth-ограничений: [официальная документация DVC Google Drive](https://dvc.org/doc/user-guide/data-management/remote-storage/google-drive), [её исходник](https://github.com/iterative/dvc.org/blob/main/content/docs/user-guide/data-management/remote-storage/google-drive.md).
