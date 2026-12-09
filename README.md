<!--ФОРЖ:МУЗА:НАЧАЛО-->
<div align="center">
  <img src="https://cdn.jsdelivr.net/gh/rtynbirf/inv-automat@main/repo-muse.svg" width="100%" alt="Муза inv-automat: мастерская КУЗНЯ ПОЛИМАТ, кузня ПОЛИМАТ, раунд 12 · REVE=РЕВО" />
  <br/>
  <img src="https://cdn.jsdelivr.net/gh/rtynbirf/inv-automat@main/forge-divider.svg" width="62%" alt="делитель мастерской КУЗНЯ ПОЛИМАТ" />
</div>
<!--ФОРЖ:МУЗА:КОНЕЦ-->

<!--ФОРЖ:ПАСПОРТ:НАЧАЛО-->
<div align="center">
  <img src="revo-page.svg" width="100%" alt="РЕВО-паспорт страницы inv-automat в каноне ORNAMENTAL MYTHO-REALISM: орнаментальная решётка, медальон-миф, строение файлов, лексикон — по фактическому контенту" />
</div>

| ФАЙЛОВ | ПАПОК | КОММИТОВ | ОБНОВЛЕНО | РЕЛИЗОВ |
|---:|---:|---:|---|---:|
| 277 | 16 | 430 | 2026-12-09 | 1 |
<!--ФОРЖ:ПАСПОРТ:КОНЕЦ-->

# inv-automat

<div align="center">

<a href="https://github.com/rtynbirf/inv-automat"><img src="banner.png" width="100%" alt="inv-automat — штандарт мастерской в каноне ORNAMENTAL MYTHO-REALISM"></a>

</div>





# inv-automat

<p align="center"><img src="https://cdn.jsdelivr.net/gh/rtynbirf/inv-automat@main/.github/social-preview.png" alt="inv-automat" width="100%"></p>

<div align="center">

<a href="https://github.com/rtynbirf/inv-automat"><img src="banner.png" width="100%" alt="inv-automat — штандарт мастерской в каноне ORNAMENTAL MYTHO-REALISM"></a>

</div>



# inv-automat — КОНЕЧНЫЙ АВТОМАТ инвентаризации

МЕХАНИЗМ inv-01 переведён в конечный автомат и встроен в геном роя.
Ни одна цифра не берётся из README без сверки с живым фактом.

## Автомат (FSM)

```
IDLE --start--> BOOT --ok--> INVENTORY --ok--> CLAIMS --ok--> VERIFY
      --ok--> LEDGER --ok--> REPORT --ok--> PUBLISH --ok--> DONE
любой проблемный переход --> DEGRADED --report--> REPORT (честный частичный прогон)
защита от зацикливания: MAX_STEPS=24 --> HALT
```

Таблица переходов — единственный источник движения (`automat/inv_automat.py`).
Каждый переход дописывается в `automat/ledger/runs.jsonl` (append-only):

```json
{"ts": "...", "run_id": "R...", "from": "BOOT", "guard": "ok", "to": "INVENTORY", "evidence": {"core_remaining": 4995}}
```

Состояние персистится в `automat/state.json`; `last_summary` даёт drift-детект
между прогонами (дельты: репо, коммиты, claims, противоречия).

## Источники фактов (бюджет-осведомлённые)

- core api.github.com: /users, /repos, /events, /rate_limit (5000/ч с токеном)
- search api.github.com: /search/repositories, /search/commits
- git: clone --bare --filter=blob:none → rev-list --count, ls-tree (точные коммиты и деревья, ноль бинарников)
- raw: README и data-файлы для deep-счёта (корпус RUVSON, catalog.json)
- html: вкладка Repositories, SVG/HTML-календарь контрибуций

## Чего взято у мировых практик, а что своё

Заимствовано: плановые workflow по расписанию (паттерн OpenSSF Scorecard),
reusable-воркфлоу для org-wide governance (github.blog), least-privilege
`permissions: contents: write`, идемпотентные коммиты автоматов.

Своё эмерджентное: FSM с ledger'ом **переходов** (не только результатов),
периферийные свидетели в каждом репо роя (пишут свидетельства в самих репо,
append-only `INV_LEDGER.jsonl`), разнесённый cron-такт по хэшу имени клетки
(рой дышит не одним тактом), честное состояние DEGRADED с частичными
свидетельствами, drift-детект между прогонами.

## Интеграция в геном

- центральный автомат: этот репо, `automat/inv_automat.py` + `automat/inv_mechanism.py`
- свидетель в каждой клетке: `.github/workflows/inv-witness.yml` — коммиты,
  файлы, claims README → `INV_LEDGER.jsonl` в самом репо
- отчёт: `docs/index.html` → статический отчёт в каталоге публикации Pages (факт внешнего деплоя проверяется отдельно)
- расписание в этом репозитории: центральный inventory — пн 05:37 UTC; inv-witness — пн 05:43 UTC. Расписания периферийных репозиториев независимы и сверяются по их workflow

## УСТРОЙСТВО ЗАКРЫТИЯ inv-02

- двигатель: `automat/closer.py` · привод: `.github/workflows/closer.yml` (каждые 3 часа)
- превращает UNVERIFIABLE в вердикты **доказательствами, а не переименованием**:
  живые прогоны тестов, механические референты SEMANTIC_SCOPE, пересчёт STALE-фактов
- каждый вердикт несёт команду, счёт и sha256 лога в `docs/closer/evidence/`
- пульт: `docs/closer/pult.html` · паспорт: [docs/УСТРОЙСТВО.md](docs/УСТРОЙСТВО.md)

## Honesty

- DEGRADED — не ошибка, а честная метка частичного прогона
- UNVERIFIABLE — в GitHub API факта нет (нужен CI-прогон), не «не проверено потому что лень»
- search-индекс может отставать от реальности на минуты; это помечено в отчёте

<!--ФОРЖ:ПОДВАЛ-->
