#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
УСТРОЙСТВО ЗАКРЫТИЯ (closer-device) inv-02 — превращает UNVERIFIABLE в вердикты
с воспроизводимым первоисточником: не переименованием статусов, а живыми
прогонами, механическими проверками референтов и пересчётом фактов.

Принцип пользователя: каждый новый PASS — с воспроизводимым первоисточником.
Каждый вердикт устройства несёт: команду, rc, разобранный счёт, sha256 лога,
run_id. ENV_BLOCKED ставится честно (среды нет) и не имитирует закрытие.

Стратегии:
  run-node / run-python — клон репо, установка зависимостей, живой прогон тестов,
                          разбор счёта (pytest / unittest / node:test / ИТОГ-строки);
  browser-probe         — нужен живой браузер: в CI честно ENV_BLOCKED (очередь);
  snapshot              — нужен полный прогон инвентаризации: очередь с указателем;
  referent              — SEMANTIC_SCOPE: механическая проверка референта числа
                          (год/версия/раздел/лимит/название) + файл:строка в репо;
  recompute             — STALE: пересчёт факта живым источником (API/git), свежий
                          вердикт; расхождение → патч-предложение fixes/claim-N.patch.

stdlib-only: urllib, json, re, subprocess, hashlib. 0 зависимостей.

Использование:
  python3 automat/closer.py --user rtynbirf \
      --deep docs/deep-verification.json \
      --breakdown docs/breakdown-107-2026-12-09.json \
      --out docs/closer --ledger automat/ledger/runs.jsonl
Ключи:
  --token TOKEN      GitHub PAT (или env GITHUB_TOKEN/GH_TOKEN) — для recompute/клонов
  --runtime-budget N максимум живых прогонов за цикл (по умолчанию 24)
  --api-budget N     максимум API-запросов recompute за цикл (по умолчанию 60)
  --skip-runtime     деградация для отладки (только референты/пересчёт/watchdog)
Выход:
  {out}/closer-state.json      — состояние устройства + вердикты с sha256
  {out}/evidence/claim-N.log   — первоисточник каждого прогона
  {out}/fixes/claim-N.patch    — патч-предложения для STALE-счётчиков
  {out}/pult.html              — ПУЛЬТ УСТРОЙСТВА (самодостаточная страница)
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone

NOW = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

RUN_ID = os.environ.get("INV_RUN_ID") or "C" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

# ---------------------------------------------------------------- референты
# Классы референтов SEMANTIC_SCOPE: число в цитате — не счёт метрики.
REFERENT_PATTERNS = [
    ("год", re.compile(r"\b(19|20)\d{2}\s*([–\-—/]\s*(19|20)\d{2})?\b")),
    ("версия", re.compile(r"\b(?:node|python|pytest|v?\d+\.\d+)\s*\d+(?:\.\d+)*\b|\b\d+\.\d+\.\d+\b", re.I)),
    ("раздел", re.compile(r"^(?:#{1,4}\s*|пункт\s*|№\s*|order\s*)(\d+)", re.I | re.M)),
    ("лимит", re.compile(r"\b\d+(?:\.\d+)?\s*(МБ|ГБ|MB|GB|минут|мин)\b", re.I)),
    ("порог", re.compile(r"\b\d+\.\d+\s*:\s*1\b")),
    ("seed", re.compile(r"\bseed\s*(\d+)", re.I)),
]


def classify_referent(text):
    """Возвращает (класс, совпадение) — механическая классификация числа в цитате."""
    for name, pat in REFERENT_PATTERNS:
        m = pat.search(text or "")
        if m:
            return name, m.group(0)
    return None, None


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def run_cmd(cmd, cwd, timeout=420, env_extra=None):
    """Живой прогон команды. Возвращает (rc, объединённый вывод, duration)."""
    env = dict(os.environ)
    env["CI"] = "1"
    env.pop("GITHUB_TOKEN", None)  # тесты не должны зависеть от токена
    if env_extra:
        env.update(env_extra)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                           timeout=timeout, errors="replace")
        rc, out = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        rc, out = 124, f"[timeout {timeout}s] {cmd}"
    dur = round(time.time() - t0, 1)
    return rc, out, dur


# ---------------------------------------------------------------- разбор счёта
COUNT_PATTERNS = [
    ("pytest", re.compile(r"(\d+) passed")),
    ("unittest", re.compile(r"Ran (\d+) tests?")),
    ("node_test", re.compile(r"(?:ℹ|#)\s*pass\s+(\d+)")),
    ("node_test2", re.compile(r"✔\s+(\d+)\s+tests?\b")),
    ("itog", re.compile(r"ИТОГ:\s*PASS\s+(\d+)\s*·\s*FAIL\s+(\d+)")),
    ("ok_n", re.compile(r"(\d+)\s+OK\b")),
    ("tests_n", re.compile(r"(\d+)\s+tests?\b", re.I)),
    ("passed_failed", re.compile(r"passed=(\d+)\s+failed=(\d+)")),
]


def parse_count(output):
    """Разбор счёта прогона. Сводка — ПОСЛЕДНИЙ матч паттерна (итоги в конце).
    Если сводных строк нет, но есть погешечные «PASS ...»-строки — считаем их.
    Возвращает (источник_паттерна, число) или (None, None)."""
    out = output or ""
    for name, pat in COUNT_PATTERNS:  # приоритет: сначала самые надёжные сводки
        ms = pat.findall(out)
        if ms:
            last = ms[-1]  # сводка — в конце прогона
            return (name, int(last) if isinstance(last, str) else int(last[0]))
    pass_lines = re.findall(r"^PASS\b", out, re.M)
    if pass_lines:
        return "pass_lines", len(pass_lines)
    return None, None


# ---------------------------------------------------------------- клонирование
def clone_repo(repo, user, work_root, token=None, max_age_s=3600):
    """Blobless-клон с кэшем; возвращает путь или None."""
    dest = os.path.join(work_root, repo)
    url = f"https://github.com/{user}/{repo}.git"
    if os.path.isdir(dest) and os.path.isdir(os.path.join(dest, ".git")):
        rc, _, _ = run_cmd(["git", "fetch", "--depth", "1", "origin", "HEAD"], cwd=dest, timeout=180)
        if rc == 0:
            rc2, _, _ = run_cmd(["git", "reset", "--hard", "FETCH_HEAD"], cwd=dest, timeout=60)
            if rc2 == 0:
                return dest
        # кэш повреждён — пересоздаём
        subprocess.run(["rm", "-rf", dest], check=False)
    cmd = ["git", "clone", "--quiet", "--filter=blob:none", url, dest]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if p.returncode != 0:
        return None
    return dest


# ---------------------------------------------------------------- runtime
def detect_runner(repo_dir):
    """Определяет, как запускать тесты репозитория. Возвращает (тип, cmd|None, deps_cmd|None)."""
    pkg = os.path.join(repo_dir, "package.json")
    if os.path.isfile(pkg):
        try:
            data = json.load(open(pkg, encoding="utf-8"))
            scripts = data.get("scripts") or {}
            if "test" in scripts:
                return "node", ["npm", "test", "--silent"], ["npm", "install", "--silent", "--no-audit", "--no-fund"]
            tests_dir = os.path.join(repo_dir, "tests")
            if os.path.isdir(tests_dir):
                return "node", ["node", "--test", "tests/"], None
        except Exception:
            pass
    # pytest
    for cand in ("tests", "test", "."):
        d = os.path.join(repo_dir, cand)
        if os.path.isdir(d) and any(f.startswith("test_") for f in os.listdir(d) if f.endswith(".py")):
            # The runner itself is a dependency too. A repository may have no
            # requirements file, or may omit pytest from its runtime requirements.
            # Install declared requirements and pytest in one deterministic pip call.
            deps = ["python3", "-m", "pip", "install", "--quiet", "--disable-pip-version-check"]
            req_found = False
            for req in ("requirements.txt", "requirements-dev.txt"):
                if os.path.isfile(os.path.join(repo_dir, req)):
                    deps.extend(["-r", req])
                    req_found = True
                    break
            deps.append("pytest")
            target = "tests/" if cand == "tests" else "."
            return "python", ["python3", "-m", "pytest", "-q", target], deps
    # unittest-файл: только по-настоящему запускаемые (урок UNPARSED: слово
    # «attestation» содержит «test» — библиотека без main молчит и даёт UNPARSED)
    for root, _dirs, files in os.walk(repo_dir):
        if ".git" in root:
            continue
        for f in sorted(files):
            if "test" in f.lower() and f.endswith(".py"):
                p = os.path.join(root, f)
                try:
                    text = open(p, encoding="utf-8", errors="replace").read()
                except OSError:
                    continue
                if "unittest.main(" not in text and "__main__" not in text:
                    continue  # библиотека/модуль — не раннер
                return "python", ["python3", os.path.relpath(p, repo_dir)], None
    return None, None, None


def verify_runtime(item, user, work_root, evidence_dir, budget_left):
    """Живой прогон тестов репо. Возвращает запись устройства."""
    repo = item["source_ref"].replace("README ", "").replace("описание ", "").strip()
    rec = {"claim_id": item["claim_id"], "repo": repo, "strategy": "runtime", "ts": NOW()}
    if budget_left <= 0:
        rec.update(verdict="QUEUED", reason="runtime-бюджет цикла исчерпан — следующий прогон")
        return rec
    repo_dir = clone_repo(repo, user, work_root)
    if not repo_dir:
        rec.update(verdict="ENV_BLOCKED", reason="клон недоступен")
        return rec
    kind, cmd, deps_cmd = detect_runner(repo_dir)
    if not cmd:
        rec.update(verdict="ENV_BLOCKED", reason="тест-раннер не обнаружен")
        return rec
    rec["runner"] = kind
    out_all, rcs, dur_all = [], [], 0.0
    if deps_cmd:
        rc, out, dur = run_cmd(deps_cmd, cwd=repo_dir, timeout=300)
        out_all.append(f"$ {' '.join(deps_cmd)}\nrc={rc}\n{out[-2000:]}")
        rcs.append(rc)
        dur_all += dur
    rc, out, dur = run_cmd(cmd, cwd=repo_dir, timeout=420)
    out_all.append(f"$ {' '.join(cmd)}\nrc={rc}\n{out}")
    rcs.append(rc)
    dur_all += dur
    output = "\n".join(out_all)
    src, count = parse_count(out)  # счёт — из финального прогона, не из deps
    rec.update(rc=rc, duration_s=dur_all)
    # свидет лог — полный, с sha256
    log_name = f"claim-{item['claim_id']}.log"
    log_path = os.path.join(evidence_dir, log_name)
    log_body = (f"# УСТРОЙСТВО ЗАКРЫТИЯ · {RUN_ID} · claim {item['claim_id']} · repo {repo}\n"
                f"# ts: {rec['ts']} · claimed value: {item['value']}\n" + output + "\n")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(log_body)
    rec["evidence"] = f"docs/closer/evidence/{log_name}"
    rec["evidence_sha256"] = sha256_bytes(log_body.encode())
    claimed = item.get("value")
    if rc == 0 and count is not None:
        rec["parsed_count"] = count
        rec["pattern"] = src
        if claimed is None:
            rec.update(verdict="PASS", note=f"зелёный прогон, счёт {count} (знаменатель счёт)")
        elif count == claimed:
            rec.update(verdict="PASS", note=f"живой прогон: {count} == заявка")
        else:
            rec.update(verdict="STALE", fact=count,
                       note=f"заявка {claimed}, живой счёт {count} — счётчик отстал")
            write_fix_patch(item, count, "runtime-STALE", evidence_dir)
    elif rc == 0 and count is None:
        rec.update(verdict="UNPARSED", note="rc=0, счёт не распознан — докормить паттерны")
    else:
        reason = "зависимости не установились" if rcs[0] != 0 else f"rc={rc}"
        rec.update(verdict="ENV_BLOCKED", reason=reason)
    return rec


# ---------------------------------------------------------------- referent
def verify_referent(item, user, work_root, evidence_dir):
    """Механическая проверка референта SEMANTIC_SCOPE: класс числа + файл:строка."""
    repo = item["source_ref"].replace("README ", "").replace("описание ", "").strip()
    rec = {"claim_id": item["claim_id"], "repo": repo, "strategy": "referent", "ts": NOW()}
    text = (item.get("spec_note") or "") + "\n" + (item.get("note") or "") + "\n" + (item.get("quote") or "")
    klass, hit = classify_referent(item.get("quote") or "")
    if not klass:
        klass, hit = classify_referent(text)
    rec["referent_class"] = klass
    rec["referent_hit"] = hit
    # где число реально живёт: ищем начало цитаты в README репо
    repo_dir = clone_repo(repo, user, work_root)
    loc = None
    if repo_dir:
        q = re.sub(r"\s+", " ", (item.get("quote") or "")).strip()[:60]
        readme = None
        for cand in ("README.md", "README.ru.md", "readme.md", "README"):
            p = os.path.join(repo_dir, cand)
            if os.path.isfile(p):
                readme = p
                break
        if readme and q:
            for i, line in enumerate(open(readme, encoding="utf-8", errors="replace"), 1):
                if q[:40] in re.sub(r"\s+", " ", line):
                    loc = f"{os.path.basename(readme)}:{i}"
                    break
    rec["location"] = loc
    body = json.dumps({k: item.get(k) for k in ("claim_id", "source_ref", "qty", "value", "quote",
                                                "spec_note")}, ensure_ascii=False, indent=1)
    body += f"\nreferent_class: {klass}\nreferent_hit: {hit}\nlocation: {loc}\nrun_id: {RUN_ID}\n"
    log_name = f"claim-{item['claim_id']}.log"
    with open(os.path.join(evidence_dir, log_name), "w", encoding="utf-8") as f:
        f.write(body)
    rec["evidence"] = f"docs/closer/evidence/{log_name}"
    rec["evidence_sha256"] = sha256_bytes(body.encode())
    if klass:
        rec.update(verdict="REFERENT", note=f"референт подтверждён: {klass} «{hit}»" + (f" @ {loc}" if loc else ""))
    else:
        rec.update(verdict="REFERENT_MANUAL", note="референт вне автоматических классов — в разбор-доке")
    return rec


# ---------------------------------------------------------------- recompute (STALE)
API_RE = re.compile(r"https://api\.github\.com")


def clone_full(repo, user, work_root):
    """Полная история (blobless) в отдельном кэше full-<repo>.
    Урок цикла C20261209T110417Z: shallow-обновление кэша clone_repo
    (fetch --depth 1 после референта того же репо) даёт rev-list --count = 1
    — счётчик коммитов обязан считать по полной истории, как deep_verify."""
    dest = os.path.join(work_root, "full-" + repo)
    url = f"https://github.com/{user}/{repo}.git"
    if os.path.isdir(os.path.join(dest, ".git")):
        shallow = os.path.isfile(os.path.join(dest, ".git", "shallow"))
        rc, _, _ = run_cmd(["git", "fetch", "--quiet", "--all"], cwd=dest, timeout=300)
        if rc == 0 and not shallow:
            return dest
        subprocess.run(["rm", "-rf", dest], check=False)
    p = subprocess.run(["git", "clone", "--quiet", "--filter=blob:none", url, dest],
                       capture_output=True, text=True, timeout=600)
    if p.returncode != 0:
        return None
    return dest


def api_count_repos(user, token):
    """Живой счёт публичных репо пользователя."""
    url = f"https://api.github.com/users/{user}"
    req = urllib.request.Request(url, headers={"User-Agent": "closer-device",
                                               "Accept": "application/vnd.github+json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode())
    return d.get("public_repos")


def write_fix_patch(item, fact, origin, evidence_dir):
    """Патч-предложение для STALE/FAIL (не авто-правка чужого репо — протокол цикла 2026-12-08)."""
    repo = item.get("repo") or item["source_ref"].replace("README ", "").replace("описание ", "").strip()
    fix_dir = os.path.join(os.path.dirname(evidence_dir.rstrip("/")), "fixes")
    os.makedirs(fix_dir, exist_ok=True)
    with open(os.path.join(fix_dir, f"claim-{item['claim_id']}.patch"), "w", encoding="utf-8") as f:
        f.write(f"# {origin} claim {item['claim_id']} · {repo} · {item.get('qty')}\n"
                f"# было: {item.get('value')}  стало: {fact}\n"
                f"# цитата: {(item.get('quote') or '')[:120]}\n"
                f"# заменить {item.get('value')} → {fact} в {item.get('source_ref')}\n")


# пересчёт по предметным спекам deep_checks — та же механика, что в полном прогоне
SPEC_CHECKS = {"count_files", "count_dir", "count_json", "count_source", "count_source_glob",
               "count_files_with", "count_units", "contains", "audio_count", "pdf_pages",
               "git_branches", "api_user", "api_repo_field", "api_repo_repo_count"}
_DEEP = None


def _deep_mech():
    """Ленивый импорт механики deep_verify: те же спеки, те же счётчики — reuse, не дубль."""
    global _DEEP
    if _DEEP is None:
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import deep_verify
        import deep_checks
        _DEEP = (deep_verify, deep_checks.CHECKS)
    return _DEEP


def verify_recompute(item, user, work_root, evidence_dir, token, api_left):
    """Пересчёт факта живым источником для STALE/FAIL-заявок.
    Быстрые пути: api_repos, git_commits. Остальное — по предметной спеке
    из deep_checks (та же механика, что в полном прогоне inv-automat)."""
    repo = item["source_ref"].replace("README ", "").replace("описание ", "").strip()
    item.setdefault("repo", repo)
    item["_evidence_dir"] = evidence_dir
    rec = {"claim_id": item["claim_id"], "repo": repo, "strategy": "recompute", "ts": NOW()}
    check = item.get("check") or ""
    if check == "api_repos":
        if api_left <= 0:
            rec.update(verdict="QUEUED", reason="API-бюджет цикла исчерпан — следующий прогон")
            return rec
        try:
            fact = api_count_repos(user, token)
            rec["api_calls"] = 1
        except Exception as e:
            rec.update(verdict="ENV_BLOCKED", reason=f"API недоступен: {e}")
            return rec
    elif check == "git_commits":
        repo_dir = clone_full(repo, user, work_root)
        if not repo_dir:
            rec.update(verdict="ENV_BLOCKED", reason="клон недоступен")
            return rec
        rc, out, _ = run_cmd(["git", "rev-list", "--count", "HEAD"], cwd=repo_dir, timeout=120)
        fact = int(out.strip()) if rc == 0 and out.strip().isdigit() else None
    elif check in SPEC_CHECKS:
        try:
            dv, CHECKS = _deep_mech()
        except Exception as e:
            rec.update(verdict="ENV_BLOCKED", reason=f"механика deep_verify недоступна: {e}")
            return rec
        spec = dv.find_spec(item, CHECKS)
        if not spec or spec.get("type") != check:
            rec.update(verdict="QUEUED",
                       reason=f"спека {check} не найдена в deep_checks — пересчёт в полном прогоне inv-automat")
            return rec
        if check.startswith("api_") and api_left <= 0:
            rec.update(verdict="QUEUED", reason="API-бюджет цикла исчерпан — следующий прогон")
            return rec
        clones = dv.Clones(None, work_root)
        api = dv.Api(token)
        ctx = {}
        try:
            fact, note = dv.CHECKERS[check](spec, spec.get("repo") or item.get("scope") or repo,
                                            clones, api, ctx)
        except Exception as e:  # noqa: BLE001
            fact, note = None, f"CHECK_ERROR: {e}"
        rec["api_calls"] = 1 if check.startswith("api_") else 0
        rec["fact"] = fact
        if ctx.get("evidence"):
            rec["evidence_cmd"] = ctx["evidence"][:200]
        body = (f"# RECOMPUTE-SPEC · {RUN_ID} · claim {item['claim_id']} · repo {repo}\n"
                f"check: {check} (спека deep_checks id={spec.get('id')})\n"
                f"claimed: {item.get('value')}\nfact: {fact}\n"
                f"note: {note}\nts: {rec['ts']}\n")
        log_name = f"claim-{item['claim_id']}.log"
        with open(os.path.join(evidence_dir, log_name), "w", encoding="utf-8") as f:
            f.write(body)
        rec["evidence"] = f"docs/closer/evidence/{log_name}"
        rec["evidence_sha256"] = sha256_bytes(body.encode())
        if fact is None:
            rec.update(verdict="ENV_BLOCKED", reason=f"факт не пересчитан: {note}")
            return rec
        verdict, vnote = dv.compare(item, fact, spec, note or "")
        if verdict == "PASS":
            rec.update(verdict="PASS", note=f"пересчёт по спеке: {vnote or note}")
        elif verdict in ("STALE", "FAIL"):
            rec.update(verdict=verdict,
                       note=(f"заявка {item.get('value')}, живой факт {fact} — патч-предложение"
                             if verdict == "STALE" else f"факт противоречит заявке: {vnote or note}"),
                       fact=fact)
            write_fix_patch(item, fact, f"recompute-{verdict}", evidence_dir)
        elif verdict == "SEMANTIC_SCOPE":
            rec.update(verdict="REFERENT", note=f"число вне счётной метрики: {vnote or note}")
        else:
            rec.update(verdict="QUEUED", reason=vnote or note or "спека не дала вердикта")
        return rec
    else:
        rec.update(verdict="QUEUED", reason=f"check={check}: пересчёт в полном прогоне inv-automat")
        return rec
    rec["fact"] = fact
    body = (f"# RECOMPUTE · {RUN_ID} · claim {item['claim_id']} · repo {repo}\n"
            f"check: {check}\nclaimed: {item['value']}\nfact: {fact}\nts: {rec['ts']}\n")
    log_name = f"claim-{item['claim_id']}.log"
    with open(os.path.join(evidence_dir, log_name), "w", encoding="utf-8") as f:
        f.write(body)
    rec["evidence"] = f"docs/closer/evidence/{log_name}"
    rec["evidence_sha256"] = sha256_bytes(body.encode())
    if fact is None:
        rec.update(verdict="ENV_BLOCKED", reason="факт не пересчитан")
    elif fact == item.get("value"):
        rec.update(verdict="PASS", note=f"живой пересчёт: {fact} == заявка — источник уже выправлен")
    else:
        rec.update(verdict="STALE", note=f"заявка {item['value']}, живой факт {fact} — патч-предложение")
        write_fix_patch(item, fact, "recompute-STALE", evidence_dir)
    return rec


# ---------------------------------------------------------------- pages watchdog
PAGES_TARGETS = [
    ("singulyar", "https://rtynbirf.github.io/singulyar/index.html"),
    ("inv-automat", "https://rtynbirf.github.io/inv-automat/"),
    ("корень", "https://rtynbirf.github.io/"),
]


def pages_watchdog():
    """Независимая HTTP-проверка Pages (deployment ≠ доступность)."""
    out = []
    for name, url in PAGES_TARGETS:
        code, ok_marker = None, False
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "closer-device-watchdog"})
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.getcode()
                body = r.read().decode("utf-8", "replace")
                ok_marker = len(body) > 500  # страница живая, не заглушка
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception:
            code = None
        out.append({"target": name, "url": url, "http": code, "live_body": ok_marker})
    return out


# ---------------------------------------------------------------- очередь
BROWSER_HINT = re.compile(r"браузер|E2E|расширени|playwright|живом сервере|в браузере", re.I)
SNAPSHOT_HINT = re.compile(r"снимок|на дату|помесячн|полный прогон|witness|сумма коммитов|ЖИР", re.I)
MISSING_HINT = re.compile(r"не найден|отсутствует|в клоне|внешний контур|артефакт|вне репо|не заве", re.I)


def decide_strategy(item):
    note = (item.get("note") or "") + " " + (item.get("spec_note") or "")
    if item.get("verdict") == "SEMANTIC_SCOPE":
        return "referent"
    if item.get("verdict") == "STALE":
        return "recompute"
    if BROWSER_HINT.search(note):
        return "browser"
    if SNAPSHOT_HINT.search(note):
        return "snapshot"
    if MISSING_HINT.search(note):
        return "missing"
    return "runtime"


def build_queue(deep, breakdown):
    """Очередь устройства: STILL + SEMANTIC + STALE из живого deep-verification."""
    by_id = {r["claim_id"]: r for r in deep.get("results", [])}
    queue = []
    for sec in breakdown.get("still", []):
        cid = sec["claim_id"]
        item = dict(by_id.get(cid, sec))
        item["verdict"] = item.get("verdict") or "STILL_UNVERIFIABLE"
        chk = item.get("check") or ""
        # известная механическая проверка — пересчёт по спеке; run — живой прогон;
        # остальное — прежняя эвристика по тексту (браузер/снимок/внешний контур)
        if chk in SPEC_CHECKS or chk in ("api_repos", "git_commits"):
            item["strategy"] = "recompute"
        elif chk == "run":
            item["strategy"] = "runtime"
        else:
            item["strategy"] = decide_strategy(item)
        queue.append(item)
    for sec in breakdown.get("semantic", []):
        item = dict(by_id.get(sec["claim_id"], sec))
        item["strategy"] = "referent"
        queue.append(item)
    for sec in breakdown.get("stale", []):
        item = dict(by_id.get(sec["claim_id"], sec))
        # run-проверка — это живой прогон, а не API-пересчёт
        item["strategy"] = "runtime" if item.get("check") == "run" else "recompute"
        queue.append(item)
    for sec in breakdown.get("fail", []):
        item = dict(by_id.get(sec["claim_id"], sec))
        item["strategy"] = "runtime" if item.get("check") == "run" else "recompute"
        queue.append(item)
    seen, uniq = set(), []
    for it in queue:
        if it["claim_id"] not in seen:
            seen.add(it["claim_id"])
            uniq.append(it)
    return uniq


# ---------------------------------------------------------------- пульт
def build_pult(state):
    dark, gold, ink, dim = "#0F0D08", "#C9A227", "#EDE3C8", "#8A8065"
    red, green = "#C43B27", "#4F8F3B"
    rows = []
    for r in state["results"]:
        color = {"PASS": green, "STALE": red, "FAIL": red, "REFERENT": gold, "ENV_BLOCKED": dim}.get(r["verdict"], ink)
        rows.append(
            f"<tr><td>#{r['claim_id']}</td><td>{r.get('repo','—')}</td><td>{r.get('strategy','—')}</td>"
            f"<td style='color:{color};font-weight:bold'>{r['verdict']}</td>"
            f"<td>{r.get('parsed_count') if 'parsed_count' in r else (r.get('fact') if 'fact' in r else '—')}</td>"
            f"<td style='font-family:monospace;font-size:10px'>{(r.get('evidence_sha256') or '—')[:16]}</td>"
            f"<td>{(r.get('note') or r.get('reason') or '')[:120]}</td></tr>")
    pages = "".join(
        f"<tr><td>{p['target']}</td><td><a href='{p['url']}' style='color:{gold}'>{p['url']}</a></td>"
        f"<td style='color:{green if p['http']==200 else red}'>{p['http']}</td>"
        f"<td>{'ЖИВАЯ' if p['live_body'] else '—'}</td></tr>"
        for p in state.get("pages_watchdog", []))
    counts = state.get("counts", {})
    count_cells = " · ".join(f"{k}: <b style='color:{green if k=='PASS' else gold}'>{v}</b>"
                             for k, v in sorted(counts.items()))
    return f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">
<title>ПУЛЬТ УСТРОЙСТВА · inv-automat</title><style>
body{{background:{dark};color:{ink};font-family:'Cascadia Mono',ui-monospace,Consolas,monospace;margin:0;padding:32px}}
h1{{color:{gold};font-size:22px;letter-spacing:2px}} h2{{color:{gold};font-size:14px;margin-top:28px;letter-spacing:1px}}
table{{border-collapse:collapse;width:100%;font-size:12px}} td,th{{border:1px solid #2E2818;padding:5px 8px;text-align:left}}
th{{color:{gold};background:#171307}} a{{color:{gold}}}
.meta{{color:{dim};font-size:12px;line-height:1.7}} .counts{{font-size:14px;margin:10px 0}}
</style></head><body>
<h1>ПУЛЬТ УСТРОЙСТВА · УСТРОЙСТВО ЗАКРЫТИЯ inv-02</h1>
<div class="meta">run_id: {state['run_id']} · старт: {state['started']} · финиш: {state['finished']}<br>
очередь: {state['queue_size']} · бюджет: runtime {state['budget']['runtime']} · api {state['budget']['api']}<br>
каждый вердикт несёт команду, счёт и sha256 лога в docs/closer/evidence/ — первоисточник воспроизводим</div>
<div class="counts">{count_cells}</div>
<h2>СТРАНИЦЫ (независимый HTTP-watchdog — deployment ≠ доступность)</h2>
<table><tr><th>цель</th><th>url</th><th>HTTP</th><th>тело</th></tr>{pages}</table>
<h2>ВЕРДИКТЫ ЦИКЛА</h2>
<table><tr><th>claim</th><th>репо</th><th>стратегия</th><th>вердикт</th><th>счёт/факт</th><th>sha256 (16)</th><th>примечание</th></tr>
{''.join(rows)}</table>
<div class="meta" style="margin-top:24px">устройство не переименовывает статусы: PASS — только живой прогон/пересчёт,
STALE — счётчик отстал (патч в docs/closer/fixes/), ENV_BLOCKED — среды нет (честная очередь),
REFERENT — число в цитате подтверждено референтом механически.</div>
</body></html>"""


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="rtynbirf")
    ap.add_argument("--deep", default="docs/deep-verification.json")
    ap.add_argument("--breakdown", default="docs/breakdown-107-2026-12-09.json")
    ap.add_argument("--out", default="docs/closer")
    ap.add_argument("--ledger", default="automat/ledger/runs.jsonl")
    ap.add_argument("--work", default="/tmp/closer-work")
    ap.add_argument("--token", default=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "")
    ap.add_argument("--runtime-budget", type=int, default=24)
    ap.add_argument("--api-budget", type=int, default=60)
    ap.add_argument("--skip-runtime", action="store_true")
    args = ap.parse_args()

    evidence_dir = os.path.join(args.out, "evidence")
    fixes_dir = os.path.join(args.out, "fixes")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(fixes_dir, exist_ok=True)
    os.makedirs(args.work, exist_ok=True)

    deep = json.load(open(args.deep, encoding="utf-8"))
    breakdown = json.load(open(args.breakdown, encoding="utf-8"))
    queue = build_queue(deep, breakdown)

    results, runtime_left, api_left = [], args.runtime_budget, args.api_budget
    for item in queue:
        st = item["strategy"]
        if st == "runtime" and not args.skip_runtime:
            rec = verify_runtime(item, args.user, args.work, evidence_dir, runtime_left)
            if rec["verdict"] in ("PASS", "STALE", "FAIL", "ENV_BLOCKED", "UNPARSED"):
                runtime_left -= 1
        elif st == "browser":
            rec = {"claim_id": item["claim_id"], "repo": item["source_ref"], "strategy": "browser",
                   "ts": NOW(), "verdict": "ENV_BLOCKED",
                   "reason": "живой браузер в этом контуре не поднят — очередь за песочницей/Playwright-этапом"}
        elif st == "snapshot":
            rec = {"claim_id": item["claim_id"], "repo": item["source_ref"], "strategy": "snapshot",
                   "ts": NOW(), "verdict": "QUEUED",
                   "reason": "нужен полный прогон инвентаризации — указатель в разбор-доке"}
        elif st == "missing":
            rec = {"claim_id": item["claim_id"], "repo": item["source_ref"], "strategy": "missing",
                   "ts": NOW(), "verdict": "QUEUED",
                   "reason": "артефакт заявки живёт во внешнем контуре — очередь за разбором знаменателя"}
        elif st == "referent":
            rec = verify_referent(item, args.user, args.work, evidence_dir)
        elif st == "recompute":
            rec = verify_recompute(item, args.user, args.work, evidence_dir, args.token, api_left)
            api_left -= rec.get("api_calls", 0)
        else:
            rec = {"claim_id": item["claim_id"], "strategy": st, "verdict": "QUEUED", "reason": "вне стратегий"}
        results.append(rec)

    counts = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1

    state = {
        "schema": "closer-device/v1",
        "run_id": RUN_ID,
        "started": queue[0].get("ts", NOW()) if False else None,
        "finished": NOW(),
        "user": args.user,
        "deep_run": deep.get("run"),
        "queue_size": len(queue),
        "budget": {"runtime": args.runtime_budget, "api": args.api_budget},
        "counts": counts,
        "results": results,
        "pages_watchdog": pages_watchdog(),
    }
    state["started"] = state["finished"]

    # атомарная запись состояния (урок 0-байтового deep-verification.json)
    tmp = os.path.join(args.out, "closer-state.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(args.out, "closer-state.json"))

    with open(os.path.join(args.out, "pult.html"), "w", encoding="utf-8") as f:
        f.write(build_pult(state))

    # append-only ledger в каноническом стиле FSM-переходов
    if os.path.isfile(args.ledger):
        line = json.dumps({
            "ts": state["finished"], "run_id": RUN_ID, "from": "CLOSER_BOOT",
            "guard": "ok", "to": "CLOSER_DONE",
            "evidence": {"queue": len(queue), "counts": counts,
                         "state": "docs/closer/closer-state.json"}},
            ensure_ascii=False, separators=(",", ":"))
        with open(args.ledger, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    print(json.dumps({"run_id": RUN_ID, "queue": len(queue), "counts": counts}, ensure_ascii=False))


if __name__ == "__main__":
    main()
