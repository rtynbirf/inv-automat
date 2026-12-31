#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор таблицы предметных проверок automat/deep_checks.py.
Ключ проверки: (qty, scope, str(value), quote[:48]) — устойчив между прогонами,
пока не переписаны первоисточники (README/описания/витрина)."""
import json
import os
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
# Источник — снимок решений и текущий inventory: оба пути переносимы.
_DV = os.environ.get("DEEP_DV") or str(_ROOT / "docs" / "deep-verification.json")
_INV = os.environ.get("DEEP_INVENTORY") or str(_ROOT / "docs" / "inventory.json")
with open(_DV, encoding="utf-8") as _dv_file:
    _dv = json.load(_dv_file)
UN = [{"id": r["claim_id"], "qty": r["qty"], "value": r["value"], "scope": r["scope"],
       "quote": r.get("quote") or ""} for r in _dv["results"]]
by_id = {c["id"]: c for c in UN}

# --- решения по каждому утверждению (id -> спецификация) ---
D = {
 8:  dict(type="api_repos", note="«91 Worlds» витрины = 91 репо аккаунта"),
 12: dict(type="count_json", repo="singulyar", path="ДАННЫЕ/ЧИСТОВИКИ/registry.json", chains=[["counts", "tracks"]]),
 13: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "языков"]]),
 14: dict(type="manual", note="ревизия канона OSA4 (ModelCheck.lean) в клоне отсутствует: lean-канон живёт в RequestProject/Atlas — заявка ссылается на ревизию, которой нет в main"),
 15: dict(type="manual", note="OSA4/Audit/Torture20.lean в main отсутствует (см. id 14)"),
 16: dict(type="run", repo="polimat-task174", candidates=["bash -c 'cd external/super_z_core_v3101 && python3 polymath_agent_v3.10.0.py --selftest 2>&1 | tail -3'", "bash -c 'cd external/super_z_core_v3100 && python3 polymath_agent_v3.10.0.py --selftest 2>&1 | tail -3'"], parse="nn", expect=(135, 135), timeout=240),
 17: dict(type="manual", note="скрипты верификации привязаны к собранному артефакту ~/download/uace-pml-v29.0.1-evidence.user.js; сборка артефакта в этой среде падает — честная непроверяемость вне машины сборки"),
 18: dict(type="manual", note="verify_v291.py читает собранный артефакт по жёсткому пути ~/download; артефакта в репо нет, сборщик в этой среде не завершается"),
 19: dict(type="run", repo="uace-pml", cmd="python3 scripts/test_negative.py", parse="pass_count", expect=8),
 20: dict(type="semantic", note="3128 ← «Python 3.12.8»: номер версии, не счёт инструментов"),
 21: dict(type="run", repo="polymath-os", cmd="make verify", parse="pass_count", expect=33, timeout=300, note="в описании: make verify 33/33 — подтверждено; «290 tests green» — другой знаменатель"),
 22: dict(type="semantic", note="«×4» — звенья цепи аттестаций релиза, не счёт тестов"),
 23: dict(type="run", repo="polymath-os", cmd="bash -c 'cd runtime && python3 -m pytest -q 2>&1 | tail -3'", parse="pass_count", mode="snapshot", timeout=300, note="снимок README: 295; живой прогон 291 passed / 0 failed"),
 24: dict(type="run", repo="polymath-os", cmd="make verify", parse="nn", expect=(84, 84), timeout=300),
 25: dict(type="run", repo="polymath-os", cmd="make verify", parse="nn", expect=(130, 130), timeout=300),
 26: dict(type="run", repo="polymath-os", cmd="make verify", parse="nn", expect=(60, 60), timeout=300),
 27: dict(type="run", repo="polymath-os", cmd="make verify", parse="nn", expect=(13, 13), timeout=300),
 28: dict(type="run", repo="polymath-os", cmd="make verify", parse="nn", expect=(30, 30), timeout=300),
 29: dict(type="run", repo="polymath-os", cmd="make verify", parse="nn", expect=(135, 135), timeout=300),
 30: dict(type="run", repo="polymath-os", cmd="make verify", parse="pass_count", expect=33, timeout=300),
 31: dict(type="semantic", note="310 ← «Python 3.10+»; настоящая заявка — zero dependencies (runtime stdlib-only)"),
 34: dict(type="count_source", repo="polymath-tools-atlas", file="scripts/02_add_supplements.py", mode="block", marker="SUPPLEMENTS"),
 35: dict(type="semantic", note="22 ← «Node 22/24»: версия платформы, не счёт тестов"),
 36: dict(type="count_source", repo="combain-v2", file="backend/test/smoke.js", regex=r"\btest\s*\("),
 37: dict(type="semantic", note="«1 смысл = 1 репо» — доктрина, не счёт"),
 38: dict(type="run", repo="nous", cmd="python3 src/runtime/harness/confession_test.py", parse="ok", timeout=180, note="7 фаз исполнены; итог прогона — OVERALL ALL PASS (свидетель в выводе)"),
 39: dict(type="semantic", note="5 — языки сетевой разведки в досье, не языковая метрика репо"),
 40: dict(type="manual", note="80 клеток — состояние роя на дату; нужен живой снапшот роя"),
 41: dict(type="git_commits", repo="nous", mode="snapshot", allow_ge=True, note="«9493 коммита» — счёт РОЯ на дату 20.XI (весь аккаунт), не коммиты nous; у nous default-branch — 217"),
 42: dict(type="api_user", field="followers", mode="snapshot", note="«3 подписчика» — снимок суточной сверки 20.XI; живой счёт профиля меняется"),
 43: dict(type="manual", note="«УСТОЯЛО 11 · ПОПРАВЛЕНО 2» — вердикт критики на дату, не счёт миров"),
 44: dict(type="api_repos"),
 45: dict(type="count_json", repo="polimat-hub", path="audit/inventory-2026-11-08.json", chains=[["repos"], ["repositories"], ["counts", "repos"]], mode="snapshot"),
 46: dict(type="semantic", note="7170 — seed FORK 3, не счёт тестов"),
 47: dict(type="semantic", note="7170 — seed релиза, не счёт тестов"),
 48: dict(type="run", repo="invariant-manifest", cmd="python3 run_all.py", parse="ok", timeout=300, note="run_all завершился rc=0: ВЕРДИКТ КОРПУСА PASS · СТАТУС РЕЛИЗА PASS · хеш-цепь цела"),
 49: dict(type="semantic", note="«7170 живых языков» — референт канон-вселенной манифеста, не языки репо"),
 50: dict(type="count_json", repo="polymath-gen", path="tools/open_source_tools.json", chains=[["tools"]], allow_ge=True),
 51: dict(type="semantic", note="«# 1» — нумерация примера в документе"),
 52: dict(type="api_repos", mode="snapshot", note="снимок даты создания; живой счёт аккаунта"),
 53: dict(type="semantic", note="«Лингвистический код: 20 языков» — название издания"),
 54: dict(type="semantic", note="«~40 переключателей» — элементы UI GitHub, не репо"),
 55: dict(type="semantic", note="«Wiki, Projects, Discussions — OFF» — доктрина настройки"),
 56: dict(type="manual", note="каталог 2444×34: файл каталога в клоне не обнаружен (guard ссылается на внешний контур)"),
 57: dict(type="manual", note="конституция делится римскими разделами I–V; машинный счёт «16 статей» требует разметки, которой нет"),
 58: dict(type="semantic", note="TerminalGate 6/7 — самооценка системы (заявлено самой цитатой)"),
 59: dict(type="semantic", note="«1 смысл = 1 репо» — доктрина"),
 60: dict(type="count_dir", repo="ekspozicii", sub="glavy"),
 61: dict(type="semantic", note="смешанный знаменатель строки главы (число из другой колонки)"),
 62: dict(type="count_units", repo="ekspozicii", units=[
        ["glavy/web-evolution-1991-2026/evolution-web-1991-2026.html"],
        ["glavy/windows-chronicle/timeline.html"],
        ["glavy/yazyk-skvoz-epohi/index.html"],
        ["glavy/yazyk-skvoz-epohi/download/Epohti_jazyka.html"],
        ["glavy/linguistic-code/index.html"],
        ["glavy/polymath-tools-atlas/polymath-final.html",
         "glavy/polymath-tools-atlas/polymath-catalog.html",
         "glavy/polymath-tools-atlas/polymath-hardware.html"],
        ["glavy/global-video-platforms-registry/index.html"],
    ], note="7 автономных HTML-экспозиций тома «КНИГА А»: существование именованных страниц"),
 63: dict(type="semantic", note="«Order 1» — порядок ротації пароля, не счёт тестов"),
 64: dict(type="semantic", note="знаменатель «11 типов» — канон описания; ANN_ORDER несёт 9 порядковых, словарь описаний шире: счёт зависит от выбранного знаменателя"),
 65: dict(type="run", repo="relomat", cmd="python3 test_relomat.py", parse="unittest", timeout=180),
 66: dict(type="semantic", note="«4/4» — строка таблицы ловушек, не счёт инструментов"),
 67: dict(type="semantic", note="«500 МБ» — лимит хранилища Actions, не репо"),
 68: dict(type="semantic", note="8112026 ← дата 08.11.2026 из имени каталога"),
 69: dict(type="run", repo="relomat", cmd="python3 test_relomat.py", parse="unittest", timeout=180, note="перекрёстная проверка: атлас ссылается на соседа relomat"),
 70: dict(type="run", repo="relomat", cmd="python3 test_relomat.py", parse="unittest", timeout=180),
 71: dict(type="semantic", note="2026 — год трендов в названии досье"),
 72: dict(type="semantic", note="2025–2026 — годы в названии слоя устава"),
 73: dict(type="manual", note="«71 тест» валидатора: счётчик в коде lex-domus, run-контракт не найден"),
 74: dict(type="api_repo_repo_count", repo="hologram", mode="snapshot", note="в цитате — старое описание hologram («64»); живое описание сравнивается API"),
 75: dict(type="run", repo="revo", cmd="python3 revo.py selftest",
        pre="pip3 install -q -r requirements.txt", parse="nn", expect=(24, 24),
        timeout=360, pre_timeout=300,
        note="selftest требует pillow (requirements.txt): pre-шаг ставит зависимости перед прогоном"),
 76: dict(type="semantic", note="21/21 — смоук M5 на дату 2026-11-09; текущий selftest 24/24 проверяется отдельно (id 75)"),
 77: dict(type="semantic", note="«SKI 12 поколений, CHEM 30» — поколения эволюции модели, не миры аккаунта"),
 78: dict(type="manual", note="счёт ЖИР-репозиториев — функция factum; нужен прогон с токеном"),
 79: dict(type="run", repo="factum", cmd="python3 run_tests.py", parse="pass_count", expect=15, timeout=180),
 80: dict(type="count_json", repo="noosetka", path="noo/snapshot.json", chains=[["worlds"]]),
 81: dict(type="api_repos", mode="snapshot"),
 82: dict(type="semantic", note="«1 смысл = 1 репо» — доктрина"),
 83: dict(type="count_json", repo="meta", path="map.json", chains=[["repos"]], mode="snapshot"),
 84: dict(type="count_json", repo="meta", path="map.json", chains=[["languages"]], mode="snapshot"),
 85: dict(type="run", repo="lex-naturae", cmd="python3 -m pytest -q test_lex_naturae.py", parse="pass_count", expect=68, allow_ge=True, timeout=240),
 86: dict(type="manual", note="«STRUCTURE PASS 7 узлов» — вердикт аудита на снимке; артефакт аудита в клоне не найден"),
 87: dict(type="semantic", note="920 ← «pytest 9.2.0»: версия пакета, не счёт тестов"),
 88: dict(type="count_dir", repo="ekonomika", sub="glavy"),
 89: dict(type="semantic", note="«7 ядра» — доля из 17 приёмок make verify; полный прогон проверяется в CI репозитория"),
 90: dict(type="semantic", note="310 ← «Python 3.10+»; заявка — stdlib only"),
 91: dict(type="run", repo="nemoy-svidetel", cmd="python3 -m pytest -q tests/", parse="pass_count", expect=29, allow_ge=True, timeout=240),
 92: dict(type="manual", note="gates 83 PASS — результат witness-прогона на данных; нужен live-прогон"),
 93: dict(type="manual", note="all-pass 5/24 — состояние гейтов на снимок данных"),
 94: dict(type="run", repo="lfs-core", cmd="python3 -m pytest -q tests/test_core.py", parse="pass_count", expect=15, timeout=240),
 95: dict(type="count_dir", repo="ruvson", sub="glavy"),
 96: dict(type="semantic", note="71 = 68 чистовиков + 3 ASR-транскрипции (составная метрика); компонент 68 подтверждён реестром (id 12/106/166)"),
 97: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "песен"]], mode="snapshot"),
 98: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "языков"]], mode="snapshot", note="«цель 200» устарела: честный статус — 197 измеренных"),
 99: dict(type="semantic", note="№102 — номер пункта changelog domovoy-tweaker, не счёт зависимостей"),
 100: dict(type="semantic", note="«1 смысл = 1 репо» — доктрина"),
 101: dict(type="api_repos"),
 103: dict(type="manual", note="сумма коммитов по 91 репо считается полным прогоном inv-automat (живой счёт 2026-12-08: 21381)"),
 105: dict(type="semantic", note="290 в строке таблицы karta — деск polymath-os, другой знаменатель"),
 106: dict(type="count_json", repo="singulyar", path="ДАННЫЕ/ЧИСТОВИКИ/registry.json", chains=[["counts", "tracks"]]),
 107: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "языков"]]),
 108: dict(type="count_files", repo="ruvson-lyrics", sub="data/lyrics", exts=[".lrc"], mode="snapshot"),
 109: dict(type="api_repo_repo_count", repo="hologram", note="строка karta цитирует описание hologram"),
 110: dict(type="semantic", note="seed 7170 — не счёт тестов"),
 111: dict(type="run", repo="relomat", cmd="python3 test_relomat.py", parse="unittest", timeout=180),
 112: dict(type="run", repo="genesis-v05", cmd="python3 test_v05.py", parse="unittest", timeout=240),
 113: dict(type="api_repos", mode="snapshot", note="перепись 2026-12-01: 88 тел; живой счёт вырос"),
 115: dict(type="semantic", note="строка РАССИНХРОН: числа 16040/21251 — коммиты, не страницы"),
 116: dict(type="manual", note="2308 коммитов за ноябрь — нужен помесячный срез по 91 репо (полный прогон)"),
 117: dict(type="manual", note="«42 полотна» — нет канона счёта полотен; нужна договорённость о знаменателе"),
 118: dict(type="semantic", note="115 — ветки (полная история), не репо"),
 119: dict(type="manual", note="«21 комнату» — внутреннее отставание зеркала на дату"),
 120: dict(type="semantic", note="исторический аудит зеркала v1 (68 записей при 69 репо)"),
 121: dict(type="contains", repo="edinyy-svod", files=["АВТОМАТ_ДИСЦИПЛИНЫ_МЫШЛЕНИЯ.md", "README.md"], needles=["96 клеток"]),
 122: dict(type="contains", repo="edinyy-svod", files=["АВТОМАТ_ДИСЦИПЛИНЫ_МЫШЛЕНИЯ.md", "README.md"], needles=["120 клеток"]),
 123: dict(type="manual", note="60/60 — «независимый прогон из чистого клона»: скрипт этого прогона в клоне не идентифицирован; pytest-набор 40/40 подтверждён отдельно (id 124)"),
 124: dict(type="run", repo="edinyy-svod", cmd="bash -c 'cd singulyar_host && python3 -m pytest -q 2>&1 | tail -3'", parse="pass_count", expect=40, timeout=300),
 125: dict(type="semantic", note="«## 8. Тесты» — номер раздела README"),
 126: dict(type="api_repos", mode="snapshot"),
 127: dict(type="semantic", note="«за 15 минут» — темп доктрины, не счёт"),
 128: dict(type="semantic", note="512711 ← «правило 51, 27.11.2026»: номер правила и дата"),
 129: dict(type="manual", note="E2E-стенд на живом сервере — среда без такого стенда"),
 130: dict(type="count_source_glob", repo="neutral-browser", glob="src/**/*.rs", regex=r"#\[test\]", allow_ge=True),
 131: dict(type="count_source_glob", repo="neutral-browser", glob="src/**/*.rs", regex=r"#\[test\]", mode="snapshot", note="заявлено 128; живой счёт #[test] — 123"),
 132: dict(type="semantic", note="пункт спецификации CSS-каскада, не страницы"),
 133: dict(type="semantic", note="11 — юнит-тесты подсекции href (RFC 3986 §5); сумма #[test] по всем модулям — 123: знаменатели разные"),
 134: dict(type="count_source_glob", repo="neutral-browser", glob="src/**/*.rs", regex=r"#\[test\]", allow_ge=True, note="«111→123» — историческая строка роста"), 135: dict(type="run", repo="voice-atlas-llm", candidates=["python3 -m pytest -q tests/ 2>&1 | tail -3", "bash -c 'python3 -m pytest -q tests/ --collect-only 2>&1 | tail -2'"], parse="pass_count", expect=41, mode="snapshot", timeout=300),
 136: dict(type="api_repo_repo_count", repo="hologram"),
 137: dict(type="count_files", repo="ruvson-lyrics", sub="data/lyrics", exts=[".lrc"], mode="snapshot"),
 138: dict(type="run", repo="ruvson-lyrics", cmd="python3 engine/tests.py", parse="unittest", expect=26, mode="snapshot", timeout=180, note="заявлено 26/26; живой прогон Ran 23 tests OK"),
 139: dict(type="count_files", repo="singulyar", sub="ДАННЫЕ/ЧИСТОВИКИ/lyrics"),
 140: dict(type="semantic", note="«разогрев 60 сек» — параметр теста, не счёт"),
 141: dict(type="count_files", repo="ruvson-lyrics", sub="data/lyrics", exts=[".lrc"], mode="snapshot"),
 142: dict(type="manual", note="аудио-тела в ruvson-lyrics отсутствуют: репо хранит тексты; «107 треков (звук+текст)» — счёт объединённой вселенной (звук в singulyar)"),
 143: dict(type="count_files", repo="singulyar", sub="minus/голос", mode="snapshot"),
 144: dict(type="semantic", note="«~89 МБ» — вес файла, не репо"),
 145: dict(type="count_dir", repo="github-doctrine", sub="glavy"),
 146: dict(type="semantic", note="«1 смысл = 1 репо» — доктрина"),
 147: dict(type="run", repo="door-zero", cmd="make test", parse="count_ok", mode="snapshot", timeout=300),
 148: dict(type="count_dir", repo="lean-canon", sub="glavy"),
 149: dict(type="semantic", note="«План на 7 дней» — название страницы расширения"),
 150: dict(type="count_dir", repo="uace", sub="glavy"),
 151: dict(type="count_dir", repo="domovoy", sub="glavy"),
 152: dict(type="semantic", note="«≤ 1 ГБ» — бюджет Pages, не счёт страниц"),
 153: dict(type="semantic", note="«157 голосов» — название песни"),
 154: dict(type="manual", note="«2 демо» — фичи приложения; нужен запуск в браузере"),
 155: dict(type="semantic", note="число из описания ограничений, не комнаты"),
 156: dict(type="semantic", note="«фазы 0–5» — дорожная карта, не зависимости"),
 157: dict(type="count_source", repo="karaoke-dream", file="ruvson-catalog.js", regex=r'"num"'),
 158: dict(type="run", repo="karaoke-dream", cmd="node --test tests/", parse="pass_count", expect=21, timeout=180),
 159: dict(type="run", repo="karaoke-dream", cmd="node --test tests/", parse="pass_count", allow_ge=True, timeout=180),
 160: dict(type="run", repo="polymath-multiagent", cmd="python3 -m pytest -q", parse="pass_count", expect=90, allow_ge=True, timeout=300),
 161: dict(type="count_json", repo="singulyar", path="ДАННЫЕ/ЧИСТОВИКИ/registry.json", chains=[["counts", "tracks"]]),
 162: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "языков"]]),
 163: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "песен"]], mode="snapshot"),
 164: dict(type="count_files", repo="singulyar", sub="ДАННЫЕ/флагман_157_языков/srt", exts=[".srt"]),
 165: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "миров"]]),
 166: dict(type="count_json", repo="singulyar", path="ДАННЫЕ/ЧИСТОВИКИ/registry.json", chains=[["counts", "tracks"]]),
 167: dict(type="count_json", repo="singulyar", path="data/versions.json", chains=[["счётчики", "языков"]]),
 168: dict(type="manual", note="канон-страница «ФУНДАМЕНТ» не несёт машинных меток страниц; нужен рендер"),
 169: dict(type="count_files", repo="singulyar", sub="ДАННЫЕ/ЧИСТОВИКИ/lyrics", mode="snapshot"),
 170: dict(type="semantic", note="«·16/·17/…·21» — номера модулей, не счёт тестов"),
 171: dict(type="run", repo="singulyar", cmd="node ИНСТРУМЕНТЫ/test_s18_logic.js", parse="count_ok", mode="snapshot", timeout=180),
 172: dict(type="manual", note="браузерные Playwright-пробы — в среде нет браузера"),
 173: dict(type="semantic", note="«·19» — номер модуля; серверная проба «12/12» подтверждена живым прогоном (12 зелёных)"),
 174: dict(type="manual", note="таблица «ручной override 38 языков»: адрес файла в модуле моста не идентифицирован"),
 175: dict(type="run", repo="singulyar", cmd="node ИНСТРУМЕНТЫ/test_s20_logic.js", parse="count_ok", mode="snapshot", timeout=180),
 176: dict(type="semantic", note="«языки 18» — параметр модуля ·24, не счёт языков корпуса"),
 177: dict(type="semantic", note="«·18/·20 переведены» — история инфраструктуры тестов"),
 178: dict(type="run", repo="singulyar", cmd="node ИНСТРУМЕНТЫ/test_nit_s55_mosty.mjs", parse="count_ok", mode="snapshot", timeout=180),
 179: dict(type="count_files", repo="singulyar", sub="ИНСТРУМЕНТЫ", mode="snapshot"),
 180: dict(type="count_files", repo="singulyar", sub="ИНСТРУМЕНТЫ", mode="snapshot"),
 181: dict(type="run", repo="singulyar", cmd="node ИНСТРУМЕНТЫ/test_crystal_bridges.mjs", parse="count_ok", mode="snapshot", timeout=180),
 182: dict(type="semantic", note="«·33» — номер зеркала модуля"),
 183: dict(type="count_files", repo="singulyar", sub="minus", exts=[".mp3"], mode="snapshot"),
 184: dict(type="count_files_with", repo="singulyar", sub="", exts=[".html"], needle="корд.js", mode="snapshot"),
 185: dict(type="semantic", note="«Мировые практики 2026» — год"),
 186: dict(type="manual", note="тест «111/111» модуля канон-архива: файл не найден в текущем наборе ИНСТРУМЕНТЫ"),
 187: dict(type="manual", note="«16 страниц» модуля: машинных меток страниц нет"),
 188: dict(type="run", repo="singulyar", cmd="node ИНСТРУМЕНТЫ/test_s24_logic.js", parse="count_ok", mode="snapshot", timeout=180),
 189: dict(type="contains", repo="singulyar", files=["ИНСТРУМЕНТЫ/test_s22_logic.js"], needles=["128"]),
 190: dict(type="run", repo="singulyar", cmd="node ИНСТРУМЕНТЫ/test_s22_logic.js", parse="count_ok", mode="snapshot", timeout=180),
 191: dict(type="run", repo="singulyar", cmd="python3 ИНСТРУМЕНТЫ/test_core_integrity.py", parse="count_ok", mode="snapshot", timeout=180),
 192: dict(type="count_files", repo="singulyar", sub="ДАННЫЕ/флагман_157_языков/srt", exts=[".srt"], plus=1),
 193: dict(type="run", repo="uace-polymat", cmd="node cookie-vault/scripts/crypto_smoke.mjs", parse="ok", timeout=180, note="WebCrypto-смоук завершён rc=0 (8 PASS-проб в выводе)"),
 194: dict(type="api_repos", mode="snapshot", note="«26 репо дома» — снимок флота на дату"),
 195: dict(type="manual", note="PDF-отчёт: имя артефакта в клоне не идентифицировано"),
 196: dict(type="semantic", note="«# 1. Зависимости» — номер раздела"),
 197: dict(type="manual", note="демо-сид Next.js: нужно подъём приложения"),
 198: dict(type="count_files", repo="ruvson-lyrics", sub="data/lyrics", exts=[".lrc"], mode="snapshot"),
 199: dict(type="count_files_with", repo="singulyar", sub="", exts=[".html"], needle="корд.js", mode="snapshot"),
 200: dict(type="semantic", note="«6 языковых эпох» — структура издания linguistic-code"),
 201: dict(type="run", repo="svobodny-dom", cmd="node tools/tests.mjs", parse="pf2", expect=(46, 0), timeout=180),
 202: dict(type="run", repo="svobodny-dom", cmd="node tools/tests.mjs", parse="pf2", expect=(46, 0), timeout=180),
 203: dict(type="count_json", repo="svobodny-dom", path="data/domains.json", chains=[[]]),
 204: dict(type="run", repo="svobodny-dom", cmd="node tools/probe_sources.mjs", parse="pf2", expect=(4, 0), timeout=240),
 205: dict(type="manual", note="E2E браузерного расширения — нужен браузер"),
 206: dict(type="semantic", note="100 ← «100% покрытие»; заявка: 21/21 woff2 (счёт шрифтов в клоне даёт факт)"),
 207: dict(type="semantic", note="«5 шагов × 6 эпох» — структура таблицы, не языки"),
 208: dict(type="semantic", note="парсер взял отрицаемое «не 30»; заявлено 28 (ToolInventory, PROVED в README)"),
 209: dict(type="pdf_pages", repo="polymath-atlas", path="archive/POLYMATH_ATLAS_ALL_SESSIONS_IMPERIAL.pdf"),
 210: dict(type="git_commits", repo="singulyar", mode="snapshot", allow_ge=True, note="зеркало считало ВСЕ ветки (2387); живой singulyar на default-branch — 397; знаменатели разные"),
 211: dict(type="semantic", note="«тренды 2023–2026» — годы"),
 212: dict(type="semantic", note="«≥ 4.5:1» — порог контраста WCAG"),
 213: dict(type="contains", repo="disciplina-myshleniya", files=["README.md"], needles=["Q=10", "Σ=12"]),
 214: dict(type="contains", repo="disciplina-myshleniya", files=["README.md"], needles=["120 клеток"]),
 215: dict(type="contains", repo="disciplina-myshleniya", files=["README.md"], needles=["120 клеток"]),
 216: dict(type="run", repo="genesis-v05", cmd="python3 test_v05.py", parse="unittest", timeout=240),
 217: dict(type="run", repo="genesis-v05", cmd="python3 test_v05.py", parse="unittest", timeout=240),
 218: dict(type="count_json", repo="genesis-v05", path="data/genesis-v04.json", chains=[["history", "repos"]]),
 219: dict(type="count_json", repo="genesis-v05", path="data/genesis-v04.json", chains=[["history", "total_commits"]]),
 220: dict(type="run", repo="genesis-v05", cmd="python3 witness_v05.py", parse="passfail", timeout=300),
}

checks = []
for cid, spec in D.items():
    c = by_id.get(cid)
    if not c:
        print(f"WARN: id {cid} отсутствует в unclaims", file=sys.stderr)
        continue
    key = [c["qty"], c["scope"] or "global", str(c["value"]), (c["quote"] or "").strip()[:48]]
    entry = {"key": key, "id": cid}
    entry.update(spec)
    checks.append(entry)

# --- дополнение 2026-12-09: утверждения, появившиеся после среза D ---
# Ключи взяты из живых claims основного прогона R20261209T081440Z (id 221-228).
EXTRA = [{'key': ['songs', 'global', '71', '71 SONGS OFFLINE'], 'id': 221, 'type': 'count_json', 'repo': 'singulyar', 'path': 'ДАННЫЕ/ЧИСТОВИКИ/RUVSON_ТЕКСТЫ_71_ПЛОМБЫ.json', 'chains': [['counts', 'songs']], 'note': 'знаменатель — канон-пломбы (71 = 68 чистовиков + 3 ASR, состав декларирует сам канон)'}, {'key': ['languages', 'global', '197', 'Offline karaoke universe RUVSON: 71 songs × 197 '], 'id': 222, 'type': 'count_json', 'repo': 'singulyar', 'path': 'data/versions.json', 'chains': [['счётчики', 'языков']]}, {'key': ['tests', 'combain-v2', '2', 'test/smoke.js         2 интеграционных smoke-бло'], 'id': 223, 'type': 'count_source', 'repo': 'combain-v2', 'file': 'backend/test/smoke.js', 'regex': '\\btest\\s*\\(', 'note': '«2 smoke-блока» — два test( блока в файле'}, {'key': ['songs', 'singulyar', '71', 'Офлайн-ядро караоке-вселенной RUVSON: **71 песня'], 'id': 224, 'type': 'count_json', 'repo': 'singulyar', 'path': 'ДАННЫЕ/ЧИСТОВИКИ/RUVSON_ТЕКСТЫ_71_ПЛОМБЫ.json', 'chains': [['counts', 'songs']], 'note': 'знаменатель — канон-пломбы (71 = 68 чистовиков + 3 ASR, состав декларирует сам канон)'}, {'key': ['languages', 'singulyar', '157', 'Офлайн-ядро караоке-вселенной RUVSON: **71 песня'], 'id': 225, 'type': 'count_files', 'repo': 'singulyar', 'sub': 'ДАННЫЕ/флагман_157_языков/srt', 'exts': ['.srt'], 'note': 'флагман «Когда теряем»: языки = srt-тела в папке флагмана'}, {'key': ['songs', 'singulyar', '64', 'СИНГУЛЯР_32_СЦЕНА.html            ·32 «СЦЕНА» — '], 'id': 226, 'type': 'manual', 'note': 'счёт песен модуля «СЦЕНА»: знаменатель реестра сцены в клоне не идентифицирован'}, {'key': ['tests', 'singulyar', '58', '- Тесты: логика **58/58** (`node ИНСТРУМЕНТЫ/tes'], 'id': 227, 'type': 'run', 'repo': 'singulyar', 'cmd': 'node ИНСТРУМЕНТЫ/test_s20_logic.js', 'parse': 'count_ok', 'mode': 'snapshot', 'timeout': 180, 'note': 'README-снимок 58/58; живой прогон — зелёные пробы'}, {'key': ['languages', 'singulyar', '17', 'языки 17, фильтр моста 6, голос 6, сплит-регресс'], 'id': 228, 'type': 'semantic', 'note': '«языки 17» — параметр модуля моста (·20), не счёт корпуса'}]

for e in EXTRA:
    checks.append(e)

# --- текущий inventory: ни один UNVERIFIABLE claim не остаётся без явного решения ---
# Для claims, отсутствующих в историческом decision-snapshot, добавляем MANUAL,
# а не выдумываем автоматический факт. Это сохраняет честный verdict STILL_UNVERIFIABLE.
if os.path.isfile(_INV):
    with open(_INV, encoding="utf-8") as _inventory_file:
        _inventory = json.load(_inventory_file)
    covered = {tuple(ch["key"]) for ch in checks}
    for claim in _inventory.get("claims", []):
        if claim.get("verdict") != "UNVERIFIABLE":
            continue
        key = [
            claim.get("qty"),
            claim.get("scope") or "global",
            str(claim.get("value")),
            (claim.get("quote") or "").strip()[:48],
        ]
        if tuple(key) in covered:
            continue
        reason = claim.get("note") or "No executable check is established for this inventory snapshot."
        checks.append({
            "key": key,
            "id": claim.get("id"),
            "type": "manual",
            "note": (
                f"Inventory claim {claim.get('id')} remains UNVERIFIABLE; "
                f"manual limitation: {reason}. This entry does not assert PASS."
            ),
        })
        covered.add(tuple(key))

header = '''# -*- coding: utf-8 -*-
"""deep_checks.py — ТАБЛИЦА ПРЕДМЕТНЫХ ПРОВЕРОК для deep_verify.py.

Сгенерировано из решений рабочего цикла 2026-12-08 (скрипт scripts/gen_deep_checks.py).
Каждая запись: ключ (qty, scope, значение, префикс цитаты) + тип проверки + параметры.
Ни одна запись не «повышает» утверждение без добытого факта: PASS только при
совпадении, STALE — дрейф снимка, SEMANTIC_SCOPE — число не является метрикой,
STILL_UNVERIFIABLE — проверка невозможна в этой среде (честная причина).
"""

CHECKS = [
'''

body_lines = []
for ch in checks:
    body_lines.append("    " + repr(ch) + ",")
footer = "\n]\n"

_output_path = os.environ.get("DEEP_CHECKS_OUT") or str(_ROOT / "automat" / "deep_checks.py")
with open(_output_path, "w", encoding="utf-8") as _output_file:
    _output_file.write(header + "\n".join(body_lines) + footer)
print("generated:", len(checks), "checks; uncovered UNVERIFIABLE ids:",
      sorted(set(by_id) - set(D)))
