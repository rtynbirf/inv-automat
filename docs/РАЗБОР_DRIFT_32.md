# РАЗБОР DRIFT 32 — закрытие первоисточниками (2026-12-09)

**Основание:** инвентаризация `R20261209T083511Z` (run 48262222996, main `9873c10`), deep-verification: checked 202/202, 0 FAIL.
**Канон:** [ЗНАМЕНАТЕЛИ](ЗНАМЕНАТЕЛИ.md) п.4 — «зелёный, но счётчик README отстал» = DRIFT счётчика: вердикт счётчику, не коду. Живой счётчик всегда доказуем пересчётом из репо.
**Метод:** каждый факт добыт живым прогоном/пересчётом 2026-12-09 в клоне (не переименованием статуса).

## Группа A — счётчик README отстал: правка первоисточника (21 claims, 11 PR)

Все 21 пункта закрыты правкой README исходного репозитория через ветку `fix/canon-counters-20261209` + PR с доказательствами в описании. Основные PR: singulyar#155 (10 claims), karta#37, ruvson#13, ruvson-lyrics#24, index#20, repo-doctrine#82, domovoy-ritual#4, lex-domus#8, uace-polymat#14, task-graph-propagator#10, door-zero#15.

| claim | репо | qty | было | стало (живой пересчёт) | правка | PR |
|---|---|---|---|---|---|---|
| 27 | repo-doctrine | repositories | 17 | 91 | README repo-doctrine: «всем 17 репо» → «всем 91 репо (пересчёт 2026-12-09)» | repo-doctrine#82 |
| 45 | singulyar | songs | 61 | 68 | README singulyar: «Тексты 61 песни» → «68 песен» (ДАННЫЕ/ЧИСТОВИКИ/lyrics = 68 lrc) | singulyar#155 |
| 47 | singulyar | tests | 55 | 63 | README singulyar: «логика 55/55» → «63/63» | singulyar#155 |
| 53 | singulyar | tests | 21 | 11 | README singulyar: «мосты 21/21» → «11/11 (test_nit_s55_mosty.mjs — 11 pass / 0 fail)» | singulyar#155 |
| 54 | singulyar | tools | 54 | 147 | README singulyar: «тесты/инструменты 54» → «147» (find ИНСТРУМЕНТЫ -type f) | singulyar#155 |
| 55 | singulyar | tests | 54 | 147 | README singulyar: та же строка — тот же счётчик 54 → 147 | singulyar#155 |
| 56 | singulyar | tests | 15 | 30 | README singulyar: «мосты 15/15» → «30/30» (test_crystal_bridges.mjs → tests 30) | singulyar#155 |
| 58 | singulyar | songs | 62 | 79 | README singulyar: «62 локальные минусовки» → «79» (79 mp3) + «тексты 62 песен» → «68 песен» | singulyar#155 |
| 63 | singulyar | tests | 23 | 49 | README singulyar: явный счёт «test_s24_logic.js — 49/49» при сохранении номера модуля «КРУГЕ ·23» | singulyar#155 |
| 65 | singulyar | tests | 49 | 153 | README singulyar: «логика **49/49**» → «**153/153**» (test_s22_logic.js → ИТОГ 153/153) | singulyar#155 |
| 66 | singulyar | tests | 31 | 18 | README singulyar: «архивный тест ядра **31/31**» → «**18/18**» (test_core_integrity.py → ИТОГ 18/18) | singulyar#155 |
| 72 | index | repositories | 63 | 91 | README index: «всеми 63 репо» → «всеми 91 репо» | index#20 |
| 88 | karta | songs | 65 | 68 | README karta (строка ruvson-lyrics): «65 треков» → «68 треков» | karta#37 |
| 139 | domovoy-ritual | repositories | 53 | 91 | README domovoy-ritual: «53 публичных репозитория» → «91 публичный репозиторий» | domovoy-ritual#4 |
| 149 | lex-domus | repositories | 64 | 87 | README lex-domus: «64 репо вселенной» → «91 репо вселенной, n=91» (hologram.json уже n:91) | lex-domus#8 |
| 163 | ruvson | songs | 64 | 71 | README ruvson: «64 песни × 200 языков» → «71 песня × 197 языков» (канон 68+3 ASR; versions.json 197) | ruvson#13 |
| 164 | ruvson | languages | 200 | 197 | README ruvson: та же строка — 200 → 197 | ruvson#13 |
| 173 | ruvson-lyrics | songs | 65 | 68 | README karta: та же строка ruvson-lyrics (дубль id88) — 65 → 68 | karta#37 |
| 177 | ruvson-lyrics | songs | 65 | 68 | README ruvson-lyrics: «Живой корпус 65 треков» → «68 треков» | ruvson-lyrics#24 |
| 191 | uace-polymat | repositories | 26 | 91 | README uace-polymat: «26 репо дома» → «91 репо дома» | uace-polymat#14 |
| 196 | task-graph-propagator | songs | 65 | 68 | README task-graph-propagator: «корпус 65 треков» → «68 треков» | task-graph-propagator#10 |

**Ключевые доказательства (собственные прогоны 2026-12-09):**
- `ls singulyar/ДАННЫЕ/ЧИСТОВИКИ/lyrics | wc -l` → **68**; `find . -path "*minus*" -name "*.mp3" | wc -l` → **79**; `find singulyar/ИНСТРУМЕНТЫ -type f | wc -l` → **147**
- `node ИНСТРУМЕНТЫ/test_nit_s55_mosty.mjs` → **11 pass / 0 fail**; `node ИНСТРУМЕНТЫ/test_crystal_bridges.mjs` → **tests 30**; `node ИНСТРУМЕНТЫ/test_s24_logic.js` → **ИТОГ 49/49**; `node ИНСТРУМЕНТЫ/test_s22_logic.js` → **ИТОГ 153/153**; `python3 ИНСТРУМЕНТЫ/test_core_integrity.py` → **ИТОГ 18/18**
- `GET /users/rtynbirf/repos?per_page=100` → **91** публичных; lex-domus `hologram.json` → `"n": 91`; singulyar `data/versions.json` → `счётчики.языков = 197`
- канон «71 песня» = 68 чистовиков + 3 ASR (запечатан PR inv-automat#7)

## Группа B — снимок с датой: знаменатель расщепляется, README не правится (6 claims)

По канону ЗНАМЕНАТЕЛИ п.1–2 сравнение снимка с живым счётом запрещено: снимок верен на свою дату, у него свой знаменатель.

| claim | репо | qty | снимок | живой счёт | знаменатель снимка |
|---|---|---|---|---|---|
| 36 | nous | commits | 9493 | 220 | census_snapshot (суточная сверка, организм) |
| 37 | nous | followers | 3 | 1 | census_snapshot (суточная сверка) |
| 93 | karta | repositories | 88 | 91 | census_snapshot 2026-12-01 «ФОНД 71 ЕДИНЫЙ» (README сам декларирует RASSINHRON) |
| 115 | polimat-hub | repositories | 41 | 42 | mandate_snapshot 2026-11-08 («Снимок-сверка на дату мандата») |
| 154 | meta | repositories | 83 | 91 | artifact_build 2026-11-25 (MAP.md + map.json — сборка с датой) |
| 207 | mirror-vault | commits | 2387 | 397 | mirror_all_branches (зеркало считало все ветки 2387; default-branch 397) |

**Решение:** README не трогается — он честен. В deep-checks заявка расщепляется на сущность со своим знаменателем (`census_snapshot@дата`, `mandate_snapshot@дата`, `artifact_build@дата`, `mirror_all_branches`) и сверяется только с артефактом той же даты (канон ЗНАМЕНАТЕЛИ п.3). Для meta (id 154) путь регенерации сборки — следующий такт workflow.

## Группа C — канон страниц (2 claims)

| claim | репо | суть |
|---|---|---|
| 59 | singulyar | «вшит во все 26 страниц» — живой счёт машинных меток 0 |
| 195 | singulyar-llm | «навигация по 12 страницам» — машинных меток 0 |

**Решение:** правка числа на 0 была бы ложью (страницы существуют, отсутствуют машинные метки). Путь закрытия — канон-метки страниц (как канон-пломбы PR #7): добавить в канон-страницы singulyar машинный маркер счёта, после чего счётчик страниц становится наблюдаемым. Задача включена в план цикла singulyar.

## Группа D — ложное срабатывание извлечения (3 claims)

| claim | репо | суть | действие |
|---|---|---|---|
| 76 | neutral-browser | «128» взято из HTML-сущности `&#128;` (windows-1252 евро) — заявки «128 юнит-тестов» в README нет; реальный счёт `#[test]` = 123 (статически, ripgrep-пересчёт 2026-12-09) | README верен — не правится; в верификатор вносится фильтр: число внутри `&#N;` — не метрика |
| 179 | ruvson-lyrics | «9» — это треки из `singulyar minus/голос/`, не репозитории | правка формулировки: «9 треков из…» (PR ruvson-lyrics#24) |
| 183 | door-zero | «204 / 403» — номера дверей (тесты дверей зелёные: `make test` → 4 скрипта ok) | правка формулировки: «дверь 204 · дверь 403 Void» (PR door-zero#15) |

## Итог цикла

- **21 claim закрыт правкой первоисточника** (11 PR, каждая правка = живой пересчёт с датой).
- **6 claims** снимаются расщеплением знаменателя (снимок ≠ живой счёт — канон п.2).
- **2 claims** — задача «канон-метки страниц» (singulyar).
- **3 claims** — ложные срабатывания извлечения (фильтр верификатора + уточнение формулировок).
- Ожидаемый эффект на следующем прогоне: DRIFT → ≤ 8, дальше — только канон-страницы и регенерация сборки meta.

Машиночитаемо: `drift_lines.json` + `breakdown.json` (артефакт цикла).
## Результат валидационного прогона R20261209T092738Z (run 48270915236, SUCCESS 9/9)

Прогон после слияния всех 13 PR цикла — независимое подтверждение канона:

- **DRIFT: 32 → 11** (−21 — вся группа A закрыта правками счётчиков); claims 217 → 213.
- **Второй виток** (хвосты первого прогона): описание репозитория ruvson-lyrics 65 → 68 (PATCH about) и singulyar#156 — счёт 49/49 переставлен рядом со словом «Тесты», номер модуля «·23» обособлен. Ожидание следующего прогона: **DRIFT ≤ 9**.
- Остаток 11 — документированные канон-классы, не счётчики: 6 снимков-знаменателей (karta перепись, nous сверка ×2, polimat-hub мандат, meta сборка, mirror-vault ветки), 2 канон-страницы (singulyar, singulyar-llm), 1 ложное срабатывание `&#128;` (neutral-browser).
- Новые claims правок (~20) получили UNVERIFIABLE до своей deep-проверки (ledger переносит результаты: carried 202). Следующий deep-прогон верифицирует их против живых пересчётов — команды и результаты зафиксированы в PR-ах и в этом документе; это не переименование, а ожидаемый PASS с воспроизводимым первичным источником.

**Merge-цепочка цикла:** inv-automat#9 (3fa2779) → singulyar#155 (dd75ab0), karta#37 (b1d8cb6), ruvson#13 (6e92e07), ruvson-lyrics#24 (ee2c0d4), index#20 (80827fd), repo-doctrine#82 (49847d2), domovoy-ritual#4 (5c06ff4), lex-domus#8 (0ca568a), uace-polymat#14 (0357ecc), task-graph-propagator#10 (5ecfe61), door-zero#15 (3aa9630), karta#38 (f3d90cc), domovoy-tweaker#34 (bb34071) → singulyar#156 (db56512).
