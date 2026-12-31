#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deep_verify.py — ГЛУБОКАЯ ПРОВЕРКА утверждений inv-automat (слой предметных доказательств).

Каждое UNVERIFIABLE-утверждение получает предметную проверку:
  * запуск заявленного selftest/скрипта в клоне репозитория (парс «N/N»);
  * подсчёт корпусов/файлов/веток/аудио/страниц по факту в клоне;
  * факты GitHub API (подписчики, репозитории, описания);
  * git-счётчики (blob-less клоны — коммиты, ls-remote — ветки);
  * статические сверканья кода/канона (#[test], SUPPLEMENTS, «N/N» в таблицах).

ПЕРЕПРОВЕРКА: каждое утверждение, у которого есть предметная спека,
исполняется заново каждым прогоном — вердикт зарабатывается свежим
свидетельством текущего прогона, а не переносится из накопленной истории
(история ведётся в carried_results и применяется только как provenance).

Терминальные вердикты:
  PASS              — факт добыт и совпал (или вырос в рамках «>=»)
  FAIL              — факт добыт и противоречит заявке
  STALE             — заявка была верна на дату снимка; живой факт другой (дрейф)
  SEMANTIC_SCOPE    — число в цитате не является заявленной метрикой (год, версия, № раздела)
  STILL_UNVERIFIABLE— предметная проверка невозможна в этой среде (браузер, дата-срез, тяжёлые зависимости)

Применение к инвентаризации:
  apply_deep_results(claims) читает docs/deep-verification.json и переносит
  вердикты в claims (method="deep"). PASS→PASS, FAIL→FAIL, STALE→DRIFT,
  SEMANTIC_SCOPE/STILL_UNVERIFIABLE→UNVERIFIABLE с честной причиной.

Запуск:  python3 automat/deep_verify.py --user rtynbirf \
             --inventory docs/inventory.json --out docs \
             [--clones /путь/к/клонам] [--cache deep-cache] [--offline]
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request

def _read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _read_text(path, errors="strict"):
    with open(path, encoding="utf-8", errors=errors) as handle:
        return handle.read()

import urllib.error
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CLONES = "/home/z/my-project/work/clones"
AUDIO_EXT = (".mp3", ".wav", ".ogg", ".m4a", ".flac", ".opus")

# ---------------------------------------------------------------- утилиты


def run(cmd, cwd, timeout=120, env_extra=None):
    """Запустить команду, вернуть (rc, stdout+stderr хвост)."""
    env = dict(os.environ)
    env.pop("GH_TOKEN", None)  # скрипты репо не должны видеть наш токен
    env.setdefault("CI", "true")
    if env_extra:
        env.update(env_extra)
    try:
        p = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str),
                           capture_output=True, text=True,
                           timeout=timeout, env=env)
        out = (p.stdout or "") + (p.stderr or "")
        return p.returncode, out[-120000:]
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT"
    except Exception as e:  # noqa: BLE001
        return 1, f"EXEC_ERROR: {e}"


def parse_nn(out):
    """Все пары «N/N» из вывода."""
    return [(int(a), int(b)) for a, b in re.findall(r"\b(\d+)\s*/\s*(\d+)\b", out)]


class Clones:
    """Доступ к рабочим клонам: готовые (--clones) или свои мелкие копии (--cache)."""

    def __init__(self, clones_dir, cache_dir, offline=False):
        self.clones_dir = clones_dir
        self.cache_dir = cache_dir
        self.offline = offline
        if cache_dir:
            os.makedirs(cache_dir, exist_ok=True)

    def path(self, repo):
        for base in (self.clones_dir, self.cache_dir):
            if not base:
                continue
            p = os.path.join(base, repo)
            if os.path.isdir(os.path.join(p, ".git")) or (
                    os.path.isdir(p) and os.listdir(p)):
                return p
        if self.offline:
            return None
        # рабочая мелкая копия (только default branch)
        dest = os.path.join(self.cache_dir, repo)
        url = f"https://github.com/rtynbirf/{repo}.git"
        rc, _ = run(["git", "clone", "-q", "--depth", "1", url, dest],
                    cwd=self.cache_dir, timeout=300)
        if rc != 0:
            return None
        return dest

    def ensure_full_history(self, repo):
        """Blob-less клон с полной историей (для счёта коммитов)."""
        dest = os.path.join(self.cache_dir, "full-" + repo)
        if os.path.isdir(os.path.join(dest, ".git")):
            return dest
        url = f"https://github.com/rtynbirf/{repo}.git"
        rc, out = run(["git", "clone", "-q", "--filter=blob:none",
                       url, dest], cwd=self.cache_dir, timeout=600)
        if rc != 0:
            rc2, out2 = run(["git", "clone", "-q", url, dest],
                            cwd=self.cache_dir, timeout=900)
            if rc2 != 0:
                return None
        return dest


class Api:
    def __init__(self, token=None):
        self.token = token

    def get(self, url):
        req = urllib.request.Request(url)
        if self.token:
            req.add_header("Authorization", "Bearer " + self.token)
        req.add_header("Accept", "application/vnd.github+json")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 403 and e.headers.get("X-RateLimit-Remaining") == "0":
                raise
            return None
        except Exception:  # noqa: BLE001
            return None

    def repos_count(self, user):
        n, page = 0, 1
        while page <= 10:
            rows = self.get(f"https://api.github.com/users/{user}/repos?per_page=100&page={page}")
            if not rows:
                break
            n += len(rows)
            if len(rows) < 100:
                break
            page += 1
        return n or None

    def user_field(self, user, field):
        d = self.get(f"https://api.github.com/users/{user}")
        return (d or {}).get(field)

    def repo_field(self, user, repo, field):
        d = self.get(f"https://api.github.com/repos/{user}/{repo}")
        return (d or {}).get(field)


# ------------------------------------------------------------ проверки


def ch_run(spec, repo, clones, api, ctx):
    root = clones.path(repo)
    if not root:
        return None, "нет клона"
    pre = spec.get("pre")
    pre_rc = None
    if pre:
        # подготовка среды перед прогоном (например, зависимости из requirements.txt);
        # неудача pre не прерывает проверку — основной cmd покажет честный rc
        pre_rc, pre_out = run(pre, root, timeout=spec.get("pre_timeout", 300))
        ctx["evidence"] = f"$ {pre} → rc={pre_rc}"
    cand = spec.get("candidates") or [spec.get("cmd")]
    outs = []
    for cmd in cand:
        if not cmd:
            continue
        rc, out = run(cmd, root, timeout=spec.get("timeout", 120))
        outs.append((cmd, rc, out))
        if spec.get("expect_rc") is not None:
            if rc == spec["expect_rc"] and (not spec.get("parse") or parse_nn(out)):
                break
        elif rc == 0:
            break
        if rc == 124:
            break
    cmd, rc, out = outs[-1]
    evidence = f"$ {cmd} → rc={rc}; " + " | ".join(
        l for l in out.splitlines() if l.strip())[-260:]
    if pre is not None:
        evidence = f"$ {pre} → rc={pre_rc}; " + evidence
    ctx["evidence"] = evidence
    if spec.get("parse") == "nn":
        pairs = parse_nn(out)
        if spec.get("expect"):
            exp = spec["expect"]
            for a, b in pairs:
                if a == exp[0] and b == exp[1]:
                    return (a, b), f"вывод содержит {a}/{b}"
            return (None, None), f"ожидались {exp[0]}/{exp[1]}, вывод: {pairs[:6]}"
        if pairs:
            a, b = pairs[0]
            return (a, b), f"первая пара вывода {a}/{b}"
        return None, "пар «N/N» не найдено"
    if spec.get("parse") == "pass_count":
        m = re.findall(r"(\d+) passed", out)
        if m:
            return int(m[-1]), f"pytest: {m[-1]} passed"
        m = re.findall(r"Ran (\d+) tests", out)
        if m:
            return int(m[-1]), f"unittest: Ran {m[-1]} tests"
        m = re.findall(r"# pass (\d+)", out)
        if m:
            return int(m[-1]), f"node:test: pass={m[-1]}"
        m = re.findall(r"(\d+) tests? collected", out)
        if m:
            return int(m[-1]), f"собрано тестов: {m[-1]}"
        return None, "число пройденных тестов не распознано"
    if spec.get("parse") == "unittest":
        m = re.findall(r"Ran (\d+) tests?", out)
        if m:
            return int(m[-1]), f"unittest: Ran {m[-1]} tests"
        return None, "строка «Ran N tests» не найдена"
    if spec.get("parse") == "pf2":
        m = re.findall(r"PASS (\d+)\s*[·•]\s*FAIL (\d+)", out)
        if m:
            return (int(m[-1][0]), int(m[-1][1])), f"итог: PASS {m[-1][0]} · FAIL {m[-1][1]}"
        return None, "паттерн «PASS N · FAIL N» не найден"
    if spec.get("parse") == "count_ok":
        n = len(re.findall(r"✔|✓", out)) + len(re.findall(r"(?m):\s*ok\s*$", out)) \
            + len(re.findall(r"(?m):\s*OK\s*$", out))
        return n, f"зелёных проб в выводе: {n}"
    if spec.get("parse") == "passfail":
        m = re.findall(r"(\d+)\s+PASS\s*/\s*(\d+)\s+FAIL", out)
        if m:
            return (int(m[-1][0]), int(m[-1][1])), f"вывод: {m[-1][0]} PASS / {m[-1][1]} FAIL"
        return None, "паттерн «N PASS / N FAIL» не найден"
    if spec.get("parse") == "int":
        m = re.findall(r"\d+", out)
        if m:
            return int(m[-1]), f"число из вывода: {m[-1]}"
        return None, "числа в выводе нет"
    if spec.get("parse") == "ok":
        return ("ok" if rc == 0 else "fail"), f"rc={rc}"
    return (rc, None), f"rc={rc}"


def _count_files(root, spec):
    sub = os.path.join(root, spec.get("sub", ""))
    if not os.path.isdir(sub):
        return None, f"нет пути {spec.get('sub')}"
    exts = tuple(spec.get("exts") or ()) or None
    n = 0
    for dirpath, _dirs, files in os.walk(sub):
        if spec.get("depth") is not None:
            rel = os.path.relpath(dirpath, sub)
            if rel.count(os.sep) >= spec["depth"]:
                _dirs[:] = []
        for f in files:
            if exts is None or f.lower().endswith(exts):
                n += 1
    n += spec.get("plus", 0)
    return n, f"файлов {spec.get('sub')} = {n - spec.get('plus', 0)}" + (f" +{spec['plus']}" if spec.get("plus") else "")


def _count_dir_entries(root, spec):
    sub = os.path.join(root, spec.get("sub", ""))
    if not os.path.isdir(sub):
        return None, f"нет пути {spec.get('sub')}"
    names = [n for n in os.listdir(sub)
             if not spec.get("skip_hidden") or not n.startswith(".")]
    return len(names), f"записей в {spec.get('sub')} = {len(names)}"


def _json_get(data, chain):
    cur = data
    for k in chain:
        if isinstance(cur, dict):
            if k not in cur:
                return None
            cur = cur[k]
        elif isinstance(cur, list):
            try:
                cur = cur[int(k)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return cur


def _count_json(root, spec):
    p = os.path.join(root, spec["path"])
    if not os.path.isfile(p):
        return None, f"нет файла {spec['path']}"
    try:
        data = _read_json(p)
    except Exception as e:  # noqa: BLE001
        return None, f"JSON не разобран: {e}"
    for chain in spec.get("chains") or [[]]:
        v = _json_get(data, chain)
        if isinstance(v, (int, float)):
            return int(v), f"{spec['path']} {'.'.join(map(str, chain))} = {int(v)}"
        if isinstance(v, list):
            return len(v), f"len({'.'.join(map(str, chain))}) = {len(v)}"
        if isinstance(v, dict):
            return len(v), f"len(dict {'.'.join(map(str, chain))}) = {len(v)}"
    return None, "ни одна цепочка не дала числа"


def _count_source(root, spec):
    p = os.path.join(root, spec["file"])
    if not os.path.isfile(p):
        return None, f"нет файла {spec['file']}"
    text = _read_text(p, errors="replace")
    if spec.get("mode") == "block":
        # посчитать элементы списка после маркера «NAME = [» до «]»
        m = re.search(re.escape(spec["marker"]) + r"\s*=\s*\[", text)
        if not m:
            return None, "маркер списка не найден"
        depth, i = 1, m.end()
        while i < len(text) and depth:
            if text[i] == "[":
                depth += 1
            elif text[i] == "]":
                depth -= 1
            i += 1
        block = text[m.end():i]
        n = len(re.findall(spec.get("item_re", r"\{"), block))
        return n, f"элементов в {spec['marker']} = {n}"
    pat = spec.get("regex", r"test\(")
    n = len(re.findall(pat, text))
    return n, f"совпадений {spec.get('regex')} в {spec['file']} = {n}"


def _count_source_glob(root, spec):
    import glob as _g
    n = 0
    files = _g.glob(os.path.join(root, spec["glob"]), recursive=True)
    pat = re.compile(spec.get("regex", r"#\[test\]"))
    for p in files:
        try:
            n += len(pat.findall(_read_text(p, errors="replace")))
        except OSError:
            pass
    return n, f"совпадений {spec.get('regex')} по {len(files)} файлам = {n}"


def _count_units(root, spec):
    """Счёт именованных единиц: каждая единица — список путей-кандидатов;
    единица засчитана, если существует хотя бы один путь из списка.
    Для заявок вида «N экспозиций/разделов одним томом», где перечень
    именован и каждая единица — отдельная страница."""
    root = root or ""
    units = spec.get("units") or []
    satisfied, missing = 0, []
    for unit in units:
        if any(os.path.isfile(os.path.join(root, p)) for p in unit):
            satisfied += 1
        else:
            missing.append(unit[0])
    note = f"единиц {satisfied}/{len(units)}"
    if missing:
        note += "; нет: " + ", ".join(missing)
    return satisfied, note


def _count_files_with(root, spec):
    sub = os.path.join(root, spec.get("sub", ""))
    if not os.path.isdir(sub):
        return None, f"нет пути {spec.get('sub')}"
    needle = spec["needle"]
    exts = tuple(spec.get("exts") or ()) or None
    n = 0
    for dirpath, _dirs, files in os.walk(sub):
        for f in files:
            if exts is None or f.lower().endswith(exts):
                try:
                    t = _read_text(os.path.join(dirpath, f), errors="replace")
                    if needle in t:
                        n += 1
                except OSError:
                    pass
    return n, f"файлов с «{needle[:24]}» = {n}"


def _api_repo_repo_count(api, repo):
    d = api.get(f"https://api.github.com/repos/rtynbirf/{repo}")
    desc = (d or {}).get("description") or ""
    m = re.search(r"(\d+)\s+репо", desc)
    if not m:
        return None, "в описании нет числа репо"
    return int(m.group(1)), f"описание {repo}: «{desc[:90]}»"


def _contains(root, spec):
    missing = []
    found = []
    for f in spec["files"]:
        p = os.path.join(root, f)
        if not os.path.isfile(p):
            missing.append(f)
            continue
        text = _read_text(p, errors="replace")
        for needle in spec.get("needles", []):
            if needle in text:
                found.append(f"{f}: «{needle[:40]}»")
    if missing:
        return None, "нет файлов: " + ", ".join(missing)
    if spec.get("needles") and not found:
        return None, "ни одна метка не найдена"
    return 1, "; ".join(found[:3])


def _git_branches(repo, clones, ctx):
    url = f"https://github.com/rtynbirf/{repo}.git"
    rc, out = run(["git", "ls-remote", "--heads", url], cwd=clones.cache_dir or "/tmp",
                  timeout=60)
    if rc != 0:
        return None, "ls-remote не ответил"
    n = len([l for l in out.splitlines() if l.strip()])
    return n, f"веток (ls-remote --heads) = {n}"


def _git_commits(repo, clones, ctx):
    dest = clones.ensure_full_history(repo)
    if not dest:
        return None, "полная история недоступна"
    rc, out = run(["git", "rev-list", "--count", "HEAD"], cwd=dest, timeout=120)
    if rc != 0:
        return None, "rev-list не ответил"
    return int(out.strip()), f"git rev-list --count ({repo}) = {out.strip()}"


def _pdf_pages(root, spec):
    p = os.path.join(root, spec["path"])
    if not os.path.isfile(p):
        return None, f"нет файла {spec['path']}"
    try:
        from pypdf import PdfReader  # noqa: F401
    except ImportError:
        try:
            from PyPDF2 import PdfReader  # noqa: F401
        except ImportError:
            return None, "нет pypdf/PyPDF2 в среде"
    try:
        r = PdfReader(p)
        return len(r.pages), f"{spec['path']}: страниц = {len(r.pages)}"
    except Exception as e:  # noqa: BLE001
        return None, f"PDF не разобран: {e}"


CHECKERS = {
    "run": ch_run,
    "count_files": lambda s, r, c, a, ctx: _count_files(c.path(r) or "", s),
    "count_dir": lambda s, r, c, a, ctx: _count_dir_entries(c.path(r) or "", s),
    "count_json": lambda s, r, c, a, ctx: _count_json(c.path(r) or "", s),
    "count_source": lambda s, r, c, a, ctx: _count_source(c.path(r) or "", s),
    "contains": lambda s, r, c, a, ctx: _contains(c.path(r) or "", s),
    "git_branches": lambda s, r, c, a, ctx: _git_branches(r, c, ctx),
    "git_commits": lambda s, r, c, a, ctx: _git_commits(r, c, ctx),
    "api_user": lambda s, r, c, a, ctx: (a.user_field(a and s.get("_user", "rtynbirf"), s["field"]), "api /users." + s["field"]),
    "api_repos": lambda s, r, c, a, ctx: (a.repos_count("rtynbirf"), "api /users/rtynbirf/repos"),
    "api_repo_field": lambda s, r, c, a, ctx: (a.repo_field("rtynbirf", s["repo"], s["field"]), f"api /repos/{s['repo']}.{s['field']}"),
    "pdf_pages": lambda s, r, c, a, ctx: _pdf_pages(c.path(r) or "", s),
    "audio_count": lambda s, r, c, a, ctx: _count_files(c.path(r) or "", {**s, "exts": AUDIO_EXT}),
    "count_files_with": lambda s, r, c, a, ctx: _count_files_with(c.path(r) or "", s),
    "count_units": lambda s, r, c, a, ctx: _count_units(c.path(r) or "", s),
    "count_source_glob": lambda s, r, c, a, ctx: _count_source_glob(c.path(r) or "", s),
    "api_repo_repo_count": lambda s, r, c, a, ctx: _api_repo_repo_count(a, s["repo"]),
    "semantic": lambda s, r, c, a, ctx: ("SEMANTIC", s.get("note", "")),
    "manual": lambda s, r, c, a, ctx: ("MANUAL", s.get("note", "")),
}


# ------------------------------------------------------- запуск и сравнение


def mode_of(claim, spec):
    mode = spec.get("mode")
    if mode:
        return mode
    qty = claim.get("qty") or ""
    if qty in ("commits", "repositories", "tests", "tools", "songs",
               "languages", "pages", "cells", "rooms", "worlds",
               "paintings", "dependencies"):
        src = claim.get("source_type", "")
        if src.startswith("raw:"):
            return "exact"
    return "exact"


def compare(claim, fact, spec, note):
    """fact → вердикт по режиму проверки."""
    value = claim.get("value")
    if spec["type"] == "semantic":
        return "SEMANTIC_SCOPE", note
    if spec["type"] == "manual":
        return "STILL_UNVERIFIABLE", note
    if spec["type"] == "contains":
        if fact == 1:
            return "PASS", note + " — метки канона найдены"
        return "STILL_UNVERIFIABLE", note
    if fact is None:
        return "STILL_UNVERIFIABLE", note
    if isinstance(fact, tuple) and fact and fact[0] == "SEMANTIC":
        return "SEMANTIC_SCOPE", fact[1]
    if isinstance(fact, tuple) and fact and fact[0] == "MANUAL":
        return "STILL_UNVERIFIABLE", fact[1]
    if spec.get("parse") == "unittest":
        exp = spec.get("expect")
        if exp is not None and fact == exp and spec.get("mode") == "snapshot":
            return "STALE", f"снимок: заявлено {exp}, живой прогон Ran {fact}; {note}"
        if exp is not None and fact == exp:
            return "PASS", note
        if value is not None and fact == value:
            return "PASS", note
        if value is not None and isinstance(fact, int) and fact >= value and spec.get("allow_ge"):
            return "PASS", note + f"; выросло {value}→{fact}"
        if value is None:
            return "STILL_UNVERIFIABLE", note
        return "FAIL", f"заявлено {value}, unittest Ran {fact}; {note}"
    if spec.get("parse") == "pf2":
        exp = spec.get("expect") or (value, 0)
        if fact[0] == exp[0] and (exp[1] is None or fact[1] == exp[1]):
            return "PASS", note + f" — PASS {fact[0]} · FAIL {fact[1]}"
        return "FAIL", f"итог {fact}, ожидалось {exp}"
    if spec.get("parse") == "count_ok":
        if value is not None and fact == value:
            return "PASS", note
        if spec.get("mode") == "snapshot":
            return "STALE", f"заявка с даты: {value}; сейчас проб-скрипт выполняется (rc=0) с другим счётом: {fact}"
        return "FAIL", f"заявлено {value}, зелёных проб {fact}; {note}"
    if spec.get("parse") == "passfail":
        a, b = fact
        if a == value and b == 0:
            return "PASS", note + f" — {a} PASS / 0 FAIL"
        return "FAIL", f"вывод: {fact}, заявлено {value}"
    if spec.get("parse") == "ok":
        if fact == "ok":
            return "PASS", note + " — прогон завершился rc=0"
        return "FAIL", f"прогон не прошёл: {fact}"
    if spec.get("parse") == "pass_count":
        exp = spec.get("expect")
        if exp is not None and fact == exp:
            return "PASS", note + f" — пройдено {fact}"
        if value is not None and fact == value:
            return "PASS", note
        if value is not None and isinstance(fact, int) and fact >= value and spec.get("allow_ge"):
            return "PASS", note + f"; выросло {value}→{fact}"
        if spec.get("mode") == "snapshot":
            return "STALE", f"снимок: заявлено {value}, живой факт {fact}"
        return "FAIL", f"заявлено {value if value is not None else exp}, фактически пройдено {fact}"
    if isinstance(fact, tuple):
        exp = spec.get("expect")
        if exp and fact == exp:
            return "PASS", note + " — ожидаемая пара найдена в выводе"
        if value is not None and fact[0] == fact[1] == value:
            return "PASS", note + " — совпало N/N"
        if spec.get("mode") == "snapshot":
            return "STALE", f"заявка с даты снимка; живой вывод: {fact}"
        return "FAIL", f"вывод: {fact} (заявлено {value})"
    if value is None:
        return "PASS", note
    if fact == value:
        return "PASS", note
    if isinstance(fact, int) and isinstance(value, int) and fact >= value and spec.get("allow_ge"):
        return "PASS", note + f"; выросло {value}→{fact} (заявка ≥)"
    if spec.get("mode") == "snapshot" and isinstance(fact, (int, str)):
        return "STALE", f"снимок: заявлено {value}, живой факт {fact}"
    return "FAIL", f"заявлено {value}, факт {fact}; {note}"


def claim_identity_key(claim):
    """Устойчивый ключ утверждения; claim_id намеренно не входит в идентичность."""
    parts = [
        str(claim.get("source_ref") or ""),
        str(claim.get("qty") or ""),
        str(claim.get("scope") or "global"),
        str(claim.get("value")),
        (claim.get("quote") or "").strip()[:48],
    ]
    return json.dumps(parts, ensure_ascii=False, separators=(",", ":"))


def _result_key(r):
    return r.get("claim_key") or claim_identity_key(r)


def merge_results(prev_results, new_results):
    """Сохранить прежние результаты отдельно; текущие результаты не смешивать с историей."""
    merged = {_result_key(r): r for r in prev_results}
    for r in new_results:
        merged[_result_key(r)] = r
    return list(merged.values())


def _summary(results):
    summary = {}
    for result in results:
        verdict = result.get("verdict", "UNKNOWN")
        summary[verdict] = summary.get(verdict, 0) + 1
    return summary


def find_spec(claim, checks):
    """Найти предметную спеку по устойчивому ключу (qty, scope, value, quote[:48])."""
    for ch in checks:
        k = ch["key"]
        if (claim.get("qty") == k[0] and (claim.get("scope") or "global") == k[1]
                and str(claim.get("value")) == k[2]
                and (claim.get("quote") or "").strip()[:48] == k[3]):
            return ch
    return None


def verify_claim(claim, spec, clones, api):
    """Исполнить одну предметную проверку и вернуть запись результата."""
    ctx = {}
    try:
        fact, note = CHECKERS[spec["type"]](
            spec, spec.get("repo") or claim.get("scope") or "global",
            clones, api, ctx)
    except Exception as e:  # noqa: BLE001
        fact, note = None, f"CHECK_ERROR: {e}"
    verdict, vnote = compare(claim, fact, spec, note)
    if spec["type"] in ("semantic", "manual"):
        fact = None
    return {
        "claim_id": claim.get("id"),
        "claim_key": claim_identity_key(claim),
        "source_ref": claim.get("source_ref") or "",
        "qty": claim.get("qty"),
        "scope": claim.get("scope") or "global", "value": claim.get("value"),
        "check": spec["type"], "spec_note": spec.get("note", ""),
        "fact": fact, "verdict": verdict,
        "note": (vnote + ("; " + ctx["evidence"] if ctx.get("evidence") else ""))[:400],
        "quote": (claim.get("quote") or "")[:140],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="rtynbirf")
    ap.add_argument("--inventory", default=os.path.join(HERE, "..", "docs", "inventory.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "docs"))
    ap.add_argument("--clones", default=DEFAULT_CLONES)
    ap.add_argument("--cache", default=os.environ.get("DEEP_CACHE") or "/tmp/inv-deep-cache")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--token", default=os.environ.get("GH_TOKEN"))
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()

    sys.path.insert(0, HERE)
    from deep_checks import CHECKS  # noqa: PLC0415 — таблица предметных проверок

    inv = _read_json(args.inventory)
    claims = inv.get("claims", [])
    clones = Clones(args.clones or None, args.cache, offline=args.offline)
    api = Api(args.token)
    ctx = {}

    results = []
    matched = 0
    # Каждое утверждение с предметной спекой перепроверяется КАЖДЫЙ прогон:
    # вердикт зарабатывается свежим свидетельством, а не переносится из истории.
    # Фильтр «только UNVERIFIABLE» здесь запрещён: иначе после первого прогона,
    # применившего вердикты, фактические проверки выпадают из цикла и свежие
    # claims откатываются к бездоказательному состоянию.
    for c in claims:
        spec = find_spec(c, CHECKS)
        if spec is None:
            continue
        matched += 1
        results.append(verify_claim(c, spec, clones, api))

    run_id = os.environ.get("INV_RUN_ID") or datetime.now(timezone.utc).strftime("R%Y%m%dT%H%M%SZ")
    for result in results:
        result["evidence_run_id"] = run_id
        result["result_state"] = "current"
    current_summary = _summary(results)
    os.makedirs(args.out, exist_ok=True)
    out_json = os.path.join(args.out, "deep-verification.json")
    carried_results = []
    carried = 0
    if os.path.isfile(out_json):
        try:
            prev = _read_json(out_json)
            # v2 уже разделяет свежий срез и историю; v1 мигрируется целиком в историю.
            previous_current = prev.get("current_results")
            if previous_current is None:
                previous_current = prev.get("results", [])
            previous_history = prev.get("carried_results", [])
            for historical in previous_history + previous_current:
                historical["result_state"] = "carried"
                historical.setdefault("evidence_run_id", prev.get("run") or "legacy-unknown")
            carried_results = merge_results(previous_history, previous_current)
            carried = len(carried_results)
        except Exception as e:  # noqa: BLE001 — битая история не загрязняет текущий срез
            print(f"[deep] история не загружена ({e}) — сохраняется свежий срез")
            carried_results = []
    doc = {
        "schema": "inv-automat.deep-verification.v2",
        "run": run_id,
        "user": args.user,
        "claims_total": len(claims),
        "unverifiable_total": sum(1 for c in claims if c.get("verdict") == "UNVERIFIABLE"),
        "checked": matched,
        "checked_this_run": matched,
        "matched_specs": matched,
        "carried_from_previous": carried,
        "cumulative_results": len(results) + len(carried_results),
        "summary": current_summary,
        "cumulative_summary": _summary(carried_results + results),
        "current_results": results,
        "carried_results": carried_results,
        # Совместимость с читателями v1: results теперь строго текущий срез.
        "results": results,
    }
    # Атомарная запись: читатель никогда не видит пустой файл (цикл 09:32 запечатал 0 байт).
    _tmp = out_json + ".tmp"
    with open(_tmp, "w", encoding="utf-8") as _f:
        json.dump(doc, _f, ensure_ascii=False, indent=1)
    os.replace(_tmp, out_json)
    print(json.dumps({"checked": matched, "current_results": len(results),
                      "carried_results": len(carried_results),
                      "summary": current_summary, "out": out_json}, ensure_ascii=False))


def apply_deep_results(claims, path=None):
    """Перенести предметные вердикты в claims инвентаризации (method='deep')."""
    path = path or os.path.join(HERE, "..", "docs", "deep-verification.json")
    if not os.path.isfile(path):
        return 0
    try:
        doc = _read_json(path)
    except Exception:  # noqa: BLE001
        return 0
    # Только текущий запуск может менять claims. Для v1 fallback нужен
    # для старых артефактов; после первой записи v2 история не применяется.
    current_results = doc.get("current_results")
    if current_results is None:
        current_results = doc.get("results", [])
    by_key = {}
    for r in current_results:
        key = r.get("claim_key") or claim_identity_key(r)
        by_key[key] = r
    n = 0
    for c in claims:
        if c.get("verdict") != "UNVERIFIABLE":
            continue
        r = by_key.get(claim_identity_key(c))
        if not r:
            continue
        n += 1
        fact = r.get("fact")
        if isinstance(fact, (list, tuple)):
            # пары «N/N» и прочие составные факты приводятся к строке:
            # REPORT форматирует fact численно, список/кортеж ломает его
            fact = "/".join(map(str, fact)) if fact and all(
                isinstance(x, (int, str)) for x in fact) else str(fact)
        c["fact"] = fact
        c["method"] = "deep"
        if r["verdict"] == "PASS":
            c["verdict"] = "PASS"
        elif r["verdict"] == "FAIL":
            c["verdict"] = "FAIL"
        elif r["verdict"] == "STALE":
            c["verdict"] = "DRIFT"
        else:
            c["verdict"] = "UNVERIFIABLE"
        c["note"] = ("deep: " + (r.get("note") or ""))[:280]
    return n


if __name__ == "__main__":
    main()
