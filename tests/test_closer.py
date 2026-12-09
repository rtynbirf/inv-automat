# -*- coding: utf-8 -*-
"""Контрактные тесты УСТРОЙСТВА ЗАКРЫТИЯ (automat/closer.py).

Тесты offline: сеть не используется — clone_repo, pages_watchdog и сеть
подменяются. Контракт: счёт разбирается по паттернам, вердикты ставятся
доказательством (PASS == совпадение счёта), ENV_BLOCKED честен, очередь
покрывает весь разбор 107 без дублей, ledger — append-only, запись состояния
атомарна (урок 0-байтового deep-verification.json).
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "automat"))

import closer  # noqa: E402


# ---------------------------------------------------------------- разбор счёта
def test_parse_count_pytest():
    src, n = closer.parse_count("====== 42 passed in 1.2s ======")
    assert src == "pytest" and n == 42


def test_parse_count_unittest():
    src, n = closer.parse_count("Ran 23 tests in 0.001s\n\nOK")
    assert src == "unittest" and n == 23


def test_parse_count_node_test():
    src, n = closer.parse_count("ℹ tests 27\nℹ pass 27\nℹ fail 0")
    assert src == "node_test" and n == 27


def test_parse_count_node_mark():
    src, n = closer.parse_count("✔ 21 tests passing")
    assert src == "node_test2" and n == 21


def test_parse_count_itog():
    src, n = closer.parse_count("ИТОГ: PASS 46 · FAIL 0")
    assert src == "itog" and n == 46


def test_parse_count_passed_failed():
    src, n = closer.parse_count("passed=8 failed=0")
    assert n == 8


def test_parse_count_none():
    assert closer.parse_count("ничего не понятно") == (None, None)


# ---------------------------------------------------------------- референты
def test_referent_year():
    assert closer.classify_referent("Мировые практики 2026")[0] == "год"


def test_referent_version():
    assert closer.classify_referent("Тесты на Node 22/24")[0] == "версия"


def test_referent_limit():
    assert closer.classify_referent("лимит 500 МБ")[0] == "лимит"


def test_referent_seed():
    assert closer.classify_referent("seed 7170")[0] == "seed"


# ---------------------------------------------------------------- стратегии
def _item(verdict="STILL_UNVERIFIABLE", note="", check="manual", spec_note="", value=5):
    return {"claim_id": 1, "source_ref": "README demo", "qty": "tests", "value": value,
            "verdict": verdict, "note": note, "check": check, "spec_note": spec_note,
            "quote": "quote"}


def test_strategy_browser():
    assert closer.decide_strategy(_item(note="нужен запуск в браузере")) == "browser"


def test_strategy_snapshot():
    assert closer.decide_strategy(_item(note="нужен полный прогон по 91 репо")) == "snapshot"


def test_strategy_missing():
    assert closer.decide_strategy(_item(note="файл каталога в клоне не обнаружен")) == "missing"


def test_strategy_runtime():
    assert closer.decide_strategy(_item(note="node --test → rc=1", check="run")) == "runtime"


def test_strategy_referent_and_recompute():
    assert closer.decide_strategy(_item(verdict="SEMANTIC_SCOPE")) == "referent"
    assert closer.decide_strategy(_item(verdict="STALE", check="api_repos")) == "recompute"


# ---------------------------------------------------------------- очередь
def test_build_queue_covers_all_no_dupes():
    deep = {"results": [_item(), _item(verdict="SEMANTIC_SCOPE"), _item(verdict="STALE", check="api_repos")]}
    deep["results"][0]["claim_id"], deep["results"][1]["claim_id"], deep["results"][2]["claim_id"] = 7, 8, 9
    breakdown = {"still": [{"claim_id": 7}], "semantic": [{"claim_id": 8}], "stale": [{"claim_id": 9}]}
    q = closer.build_queue(deep, breakdown)
    assert [it["claim_id"] for it in q] == [7, 8, 9]
    assert {it["strategy"] for it in q} == {"runtime", "referent", "recompute"}



def test_detect_runner_bootstraps_pytest_without_requirements(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text("def test_ok(): pass\n", encoding="utf-8")
    kind, cmd, deps = closer.detect_runner(str(tmp_path))
    assert kind == "python"
    assert cmd[:4] == ["python3", "-m", "pytest", "-q"]
    assert deps[-1] == "pytest"
    assert "-r" not in deps


def test_detect_runner_installs_requirements_and_pytest(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text("def test_ok(): pass\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("requests>=2\n", encoding="utf-8")
    kind, cmd, deps = closer.detect_runner(str(tmp_path))
    assert kind == "python"
    assert deps[-3:] == ["-r", "requirements.txt", "pytest"]
    assert deps.count("pytest") == 1


def test_detect_runner_ignores_attestation_module(tmp_path):
    (tmp_path / "attestation.py").write_text(
        "def main():\n    return 0\nif __name__ == '__main__': main()\n",
        encoding="utf-8",
    )
    kind, cmd, deps = closer.detect_runner(str(tmp_path))
    assert kind is None and cmd is None and deps is None


def test_detect_runner_accepts_real_test_module(tmp_path):
    (tmp_path / "test_runner.py").write_text(
        "import unittest\nif __name__ == '__main__': unittest.main()\n",
        encoding="utf-8",
    )
    kind, cmd, deps = closer.detect_runner(str(tmp_path))
    assert kind == "python"
    assert cmd == ["python3", "test_runner.py"]

# ---------------------------------------------------------------- runtime-вердикты
class _Fake:
    pass


def test_verify_runtime_pass(monkeypatch, tmp_path):
    monkeypatch.setattr(closer, "clone_repo", lambda *a, **k: str(tmp_path))
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_a():\n    assert 1\n", encoding="utf-8")

    def fake_run(cmd, cwd, timeout=420, env_extra=None):
        if "pip" in cmd[0:2] or (len(cmd) > 1 and cmd[1] == "-m" and "pip" in cmd):
            return 0, "deps ok", 0.1
        if "pytest" in cmd:
            return 0, "====== 5 passed in 0.01s ======", 1.0
        return 1, "unexpected", 0.0

    monkeypatch.setattr(closer, "run_cmd", fake_run)
    ev = tmp_path / "ev"
    ev.mkdir()
    rec = closer.verify_runtime(_item(value=5, check="run"), "rtynbirf", "/tmp/x", str(ev), 1)
    assert rec["verdict"] == "PASS"
    assert rec["parsed_count"] == 5
    assert os.path.isfile(rec["evidence"]) is False  # evidence — путь вида docs/closer/...
    assert len(rec["evidence_sha256"]) == 64
    assert os.path.isfile(os.path.join(str(ev), "claim-1.log"))


def test_verify_runtime_stale_counter(monkeypatch, tmp_path):
    monkeypatch.setattr(closer, "clone_repo", lambda *a, **k: str(tmp_path))
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_a():\n    assert 1\n", encoding="utf-8")

    def fake_run(cmd, cwd, timeout=420, env_extra=None):
        if "pytest" in cmd:
            return 0, "====== 12 passed in 0.01s ======", 1.0
        return 0, "", 0.0

    monkeypatch.setattr(closer, "run_cmd", fake_run)
    ev = tmp_path / "ev"
    ev.mkdir()
    rec = closer.verify_runtime(_item(value=5, check="run"), "rtynbirf", "/tmp/x", str(ev), 1)
    assert rec["verdict"] == "STALE"
    assert rec["fact"] == 12


def test_verify_runtime_env_blocked_budget(monkeypatch, tmp_path):
    ev = tmp_path / "ev"
    ev.mkdir()
    rec = closer.verify_runtime(_item(value=5), "rtynbirf", "/tmp/x", str(ev), 0)
    assert rec["verdict"] == "QUEUED"
    rec2 = closer.verify_runtime(_item(value=5), "rtynbirf", "/tmp/x", str(ev), 1)
    assert rec2["verdict"] == "ENV_BLOCKED"  # клон недоступен (без подмены) — честно


# ---------------------------------------------------------------- главный цикл
def test_main_end_to_end_offline(monkeypatch, tmp_path):
    # подмены сети
    monkeypatch.setattr(closer, "clone_repo", lambda repo, user, work, **k: str(tmp_path))
    monkeypatch.setattr(closer, "pages_watchdog", lambda: [
        {"target": "singulyar", "url": "https://example.test/", "http": 200, "live_body": True}])
    (tmp_path / "README.md").write_text("quote строка про мир 2026\n", encoding="utf-8")

    deep = {"run": "RTEST", "results": [
        _item(value=5, check="run"),
        _item(verdict="SEMANTIC_SCOPE", note="22 ← «Node 22/24»: версия платформы, не счёт тестов"),
        _item(verdict="STALE", check="api_repos"),
    ]}
    deep["results"][0]["claim_id"], deep["results"][1]["claim_id"], deep["results"][2]["claim_id"] = 1, 2, 3
    deep_path = tmp_path / "deep.json"
    deep_path.write_text(json.dumps(deep, ensure_ascii=False), encoding="utf-8")
    br_path = tmp_path / "breakdown.json"
    br_path.write_text(json.dumps({"still": [{"claim_id": 1}], "semantic": [{"claim_id": 2}],
                                   "stale": [{"claim_id": 3}]}, ensure_ascii=False), encoding="utf-8")
    ledger = tmp_path / "runs.jsonl"
    ledger.write_text('{"ts":"t0","run_id":"R0","from":"A","to":"B"}\n', encoding="utf-8")

    argv = ["closer.py", "--user", "rtynbirf", "--deep", str(deep_path), "--breakdown", str(br_path),
            "--out", str(tmp_path / "closer"), "--ledger", str(ledger), "--work", str(tmp_path / "work"),
            "--api-budget", "0"]
    monkeypatch.setattr(sys, "argv", argv)
    closer.main()

    state = json.load(open(tmp_path / "closer" / "closer-state.json", encoding="utf-8"))
    assert state["queue_size"] == 3
    assert "ПУЛЬТ УСТРОЙСТВА" in open(tmp_path / "closer" / "pult.html", encoding="utf-8").read()
    # runtime item: клона с раннером нет → ENV_BLOCKED честно; referent: год не в этой цитате — класс от spec_note
    verdicts = {r["claim_id"]: r["verdict"] for r in state["results"]}
    assert verdicts[3] == "QUEUED"  # api-budget=0 → честная очередь, не выдумка
    assert state["pages_watchdog"][0]["http"] == 200
    # ledger append-only: прежняя строка на месте, новая добавлена
    lines = open(ledger, encoding="utf-8").read().splitlines()
    assert len(lines) == 2 and json.loads(lines[0])["run_id"] == "R0"
    assert json.loads(lines[-1])["to"] == "CLOSER_DONE"
    # атомарность: tmp-файл не остался
    assert not os.path.exists(tmp_path / "closer" / "closer-state.json.tmp")


def test_atomic_write_no_tmp_left(monkeypatch, tmp_path):
    monkeypatch.setattr(closer, "clone_repo", lambda *a, **k: str(tmp_path))
    monkeypatch.setattr(closer, "pages_watchdog", lambda: [])
    deep = {"run": "R", "results": [_item(verdict="SEMANTIC_SCOPE")]}
    deep["results"][0]["claim_id"] = 42
    dp = tmp_path / "d.json"; bp = tmp_path / "b.json"
    dp.write_text(json.dumps(deep), encoding="utf-8")
    bp.write_text(json.dumps({"still": [], "semantic": [{"claim_id": 42}], "stale": []}), encoding="utf-8")
    argv = ["closer.py", "--deep", str(dp), "--breakdown", str(bp), "--out", str(tmp_path / "out"),
            "--ledger", str(tmp_path / "none.jsonl"), "--work", str(tmp_path / "w")]
    monkeypatch.setattr(sys, "argv", argv)
    closer.main()
    assert (tmp_path / "out" / "closer-state.json").stat().st_size > 50
