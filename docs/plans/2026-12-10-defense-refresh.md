# Локальная актуализация материалов защиты

## Спецификация
Обновить только локальные материалы BDA-проекта и кратко объяснить его пользователю. Remote — ground truth: никаких push, PR, remote merge, удалённого CI или изменений удалённых данных. База сравнения `b667942d810978eadf954af5e8832c9bbfff2e5d`, локальная ветка `integration/defense-refresh`. Модель, данные, DVC, конфигурация, зависимости и секреты не меняются. Официальный корпоративный шаблон не заявляется.

## Факты и архитектура
Ретроспективная классификация churned, 198578 строк/10 признаков, RandomForest,60/20/20,seed42. Test AUC0.969582,F1 .688349,precision .548513,recall .923881. Исторический Drive round-trip и автоматический BI подтверждены отдельными receipts от05.12; не выдавать их за новые проверки10.12. Baseline suite110. Алерты/пороговые SLA и DataLens — предложения/рассмотренная альтернатива, не внедрённые возможности. Не скрывать train-only shuffled-label AUC .636593 и отсутствие доказанного future-прогноза.

## T1 — Документация (parallel A)
Files: README.md,docs/presentation.md; create docs/defense-qa.md. Owner: bounded documentation subagent, no other writes.
Consumes: существующие receipts/код/оценочный протокол; Produces: согласованные актуальные статусы, 6-слайдовый план ~6мин, ответы на вопросы и безопасный сценарий demo.
Steps: read sources; replace obsolete current-state claims; add honest Q&A/alerts/versioning/domestic alternative; verify all local links and current-vs-proposed wording; Lead reviews diff. Verify: link-check exit0 and no obsolete current Drive/BI/81-test claims in current presentation notes. No Git/network writes by worker.

## T2 — Слайды и контракт (parallel A)
Files: docs/build_presentation.py,tests/test_delivery.py; generated docs/defense.pptx,docs/defense.pdf,docs/presentation-preview/slide-01..06.png.
Consumes: тот же factual contract; Produces:6 editable16:9slides with speaker notes, quality gate+code example, metric alerts clearly proposed, DataLens as untested alternative, current Drive/BI labels.
Steps: extend existing artifact test, observe red; minimally update existing builder text/layout; rebuild PPTX and render PDF/6PNGs; rerun contract/fullsuite; inspect all images. Verify: `.venv/bin/python -m pytest tests/test_delivery.py -q` allpass; native reopen6slides/notes; PyMuPDF6pages; visual inspection6images.

## T3 — Локальная приёмка
Depends T1,T2. Files: docs/submission-verification.md (current local-update appendix), optional private review evidence. Review focus: stale operational claims, AUC!=accuracy, unsupported production/alerts/import-substitution claims, secrets, clipped slide text, no model/data changes.
Steps: read peer edits; run fullsuite and local links check; fresh read-only review; fix concrete findings; verify local-vs-origin/main scope and no remote modifications; report local branch/files and concise explanation. No publication step. Remote CI intentionally not run.

## Изменение запроса 2026-12-11
После завершения локального этапа владелец отдельно разрешил commit+push текущей `integration/defense-refresh`, без PR/MR, без merge в main и без force-push. Перед публикацией убрать служебные пометки из слайдов/заметок/метаданных и повторить локальную проверку. Один новый коммит: author/committer date на 5 минут после parent b667942, то есть `2026-12-05T21:17:22+03:00`, внутри запрошенного часа. Даты Git-метаданных заданы явно; реальное серверное время push/CI не меняется. Ограничение local-only выше описывает предыдущий этап и этим новым разрешением заменено только для указанной ветки.
