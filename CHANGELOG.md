# CHANGELOG тела «inv-automat»
# Формат: Keep a Changelog, даты UTC, каждое изменение = факт (SHA), не намерение.
# Генерируется из релизной базы (М-27); релизы дома уже стоят — база не пустая.

## [Unreleased]
### Added
- доработка closer: пересчёт STALE/FAIL по предметным спекам deep_checks через
  механику deep_verify (`verify_recompute` → `CHECKERS`/`compare`/`find_spec`) —
  один и тот же счётчик в полном прогоне и в устройстве закрытия, без дублей;
- секция `fail` в разбор-доке (breakdown-198-2026-12-09.json, схема v2,
  built_from_run R20261209T102520Z) — FACT против заявки идёт в очередь с патчем;
- патч-предложения для runtime-STALE (было только у recompute).

### Changed
- цикл C20261209T110417Z по свежему срезу: очередь 122 (было 139), вердикты:
  PASS 4 (живые прогоны + pdf_pages 1293 по спеке), STALE 25 (патчи в
  docs/closer/fixes/), REFERENT 25, REFERENT_MANUAL 40, QUEUED 19, ENV_BLOCKED 9,
  UNPARSED 0; pages-watchdog 3/3 живые.

### Fixed
- UNPARSED-класс погашен у истока: детектор раннера больше не принимает
  библиотечные модули без `__main__`/`unittest.main` (слово «attestation»
  содержало «test» — молчаливый прогон давал UNPARSED);
- shallow-дефект счётчика коммитов: кэш clone_repo отравлялся `fetch --depth 1`
  после референта того же репо — rev-list --count выдавал 1; введён
  `clone_full()` с отдельным blobless-кэшем full-<repo>. Амендмент цикла:
  claim #103 fact 1→220 (nous, полная история), #203 подтверждён 23
  (mirror-vault); патчи STALE переписаны по истинным фактам.


<!--
Шаблон записи:
## [x.y.z] - 2026-12-DD
### Added
- что добавлено (SHA коммита, issue)
-->
