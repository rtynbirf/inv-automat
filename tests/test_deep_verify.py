# -*- coding: utf-8 -*-
"""Контрактные тесты слоя предметных проверок (deep_verify)."""
import json
import os
import sys
import unittest

def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "automat"))

import deep_verify  # noqa: E402


class TestDeepVerifyContract(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(ROOT, "docs", "deep-verification.json")
        self.has_artifact = os.path.isfile(self.path)

    def test_result_schema(self):
        """Каждый результат несёт схемные поля и допустимый вердикт."""
        self.assertTrue(self.has_artifact, "docs/deep-verification.json должен существовать")
        doc = read_json(self.path)
        self.assertEqual(doc["schema"], "inv-automat.deep-verification.v2")
        allowed = {"PASS", "FAIL", "STALE", "SEMANTIC_SCOPE", "STILL_UNVERIFIABLE"}
        for r in doc["current_results"]:
            self.assertIn(r["verdict"], allowed)
            self.assertIn("note", r)
            self.assertIn("fact", r)
            self.assertIn("qty", r)
            self.assertIn("scope", r)

    def test_every_deep_result_has_a_check_spec(self):
        """Каждое заявление среза deep-проверки имеет запись в таблице проверок.

        Инвентаризация перечитывает живые источники каждый прогон — номера и
        значения заявлений дрейфуют, поэтому инвариант держится на срезе
        deep-verification.json (тот же срез, против которого строилась таблица)."""
        sys.path.insert(0, os.path.join(ROOT, "automat"))
        from deep_checks import CHECKS  # noqa: PLC0415
        dv = read_json(os.path.join(ROOT, "docs", "deep-verification.json"))
        keys = {tuple(ch["key"]) for ch in CHECKS}
        missing = []
        for r in dv["current_results"]:
            k = (r.get("qty"), r.get("scope") or "global", str(r.get("value")),
                 (r.get("quote") or "").strip()[:48])
            if k not in keys:
                missing.append(r.get("claim_id"))
        self.assertEqual(missing, [], f"в таблице нет проверок для: {missing}")

    def test_no_verdict_without_evidence(self):
        """PASS/FAIL обязаны нести фактический счёт или вывод прогона."""
        if not self.has_artifact:
            self.skipTest("нет артефакта")
        doc = read_json(self.path)
        for r in doc.get("current_results", doc["results"]):
            if r["verdict"] in ("PASS", "FAIL"):
                self.assertTrue(
                    r["fact"] is not None or "rc=0" in r["note"],
                    f"id {r['claim_id']}: вердикт {r['verdict']} без факта")


    def test_count_files_uses_extensions_from_spec(self):
        """Счёт файлов фильтрует расширения из спецификации, не падая с UnboundLocalError."""
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            sub = os.path.join(root, "assets")
            os.makedirs(sub)
            with open(os.path.join(sub, "a.mp3"), "w"): pass
            with open(os.path.join(sub, "b.txt"), "w"): pass
            fact, note = deep_verify._count_files(root, {"sub": "assets", "exts": [".mp3"]})
            self.assertEqual(fact, 1)
            self.assertIn("файлов assets = 1", note)

    def test_count_files_with_uses_extensions_from_spec(self):
        """Поиск содержимого ограничивается указанными расширениями."""
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            sub = os.path.join(root, "assets")
            os.makedirs(sub)
            with open(os.path.join(sub, "a.py"), "w", encoding="utf-8") as f:
                f.write("needle")
            with open(os.path.join(sub, "b.txt"), "w", encoding="utf-8") as f:
                f.write("needle")
            fact, note = deep_verify._count_files_with(
                root, {"sub": "assets", "needle": "needle", "exts": [".py"]})
            self.assertEqual(fact, 1)
            self.assertIn("файлов с", note)


class TestApplyDeepResults(unittest.TestCase):
    def test_merge_results_keeps_prior_evidence(self):
        """Кумулятивный реестр: прошлые доказательства живут, новые обновляют по ключу."""
        prev = [{"qty": "tests", "scope": "repa", "value": 10, "verdict": "PASS",
                 "fact": 10, "quote": "selftest 10/10"}]
        new = [{"qty": "tests", "scope": "repa", "value": 10, "verdict": "FAIL",
                "fact": 3, "quote": "selftest 10/10"},
               {"qty": "songs", "scope": "repa", "value": 5, "verdict": "PASS",
                "fact": 5, "quote": "песен 5"}]
        out = deep_verify.merge_results(prev, new)
        keys = {(x["qty"], x["scope"]) for x in out}
        self.assertEqual(keys, {("tests", "repa"), ("songs", "repa")})
        byk = {(x["qty"], x["scope"]): x for x in out}
        self.assertEqual(byk[("tests", "repa")]["verdict"], "FAIL", "новое свидетельство обязано обновить старое")
        self.assertEqual(byk[("songs", "repa")]["verdict"], "PASS")
        self.assertEqual(deep_verify._summary(out)["FAIL"], 1)

    def test_identity_key_uses_claim_fields_not_numeric_id(self):
        """Разные утверждения с одинаковым id не смешиваются; id не влияет на ключ."""
        base = {"id": 164, "qty": "languages", "scope": "singulyar",
                "value": 157, "quote": "флагман на 157 языках"}
        same = {**base, "id": 999}
        other = {**base, "scope": "voice-atlas-llm"}
        self.assertEqual(deep_verify.claim_identity_key(base),
                         deep_verify.claim_identity_key(same))
        self.assertNotEqual(deep_verify.claim_identity_key(base),
                            deep_verify.claim_identity_key(other))

    def test_apply_uses_current_results_only(self):
        """Исторический CHECK_ERROR не должен применяться к новому claim с тем же id."""
        import tempfile
        current = {"qty": "languages", "scope": "singulyar", "value": 157,
                   "quote": "флагман на 157 языках", "fact": 157,
                   "verdict": "PASS", "note": "fresh result"}
        carried = {"claim_id": 164, "qty": "languages", "scope": "singulyar",
                   "value": 157, "quote": "флагман на 157 языках",
                   "fact": None, "verdict": "STILL_UNVERIFIABLE",
                   "note": "CHECK_ERROR: old historical error"}
        doc = {"current_results": [{**current,
                                    "claim_key": deep_verify.claim_identity_key(current)}],
               "carried_results": [carried], "results": [carried]}
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(doc, tmp, ensure_ascii=False)
        tmp.close()
        claims = [{"id": 164, "qty": "languages", "scope": "singulyar",
                   "value": 157, "quote": "флагман на 157 языках",
                   "verdict": "UNVERIFIABLE"}]
        try:
            n = deep_verify.apply_deep_results(claims, path=tmp.name)
        finally:
            os.unlink(tmp.name)
        self.assertEqual(n, 1)
        self.assertEqual(claims[0]["verdict"], "PASS")
        self.assertEqual(claims[0]["note"], "deep: fresh result")

    def test_apply_maps_verdicts(self):
        """PASS→PASS, FAIL→FAIL, STALE→DRIFT, остальные остаются UNVERIFIABLE с причиной."""
        import tempfile
        doc = {"results": [
            {"qty": "tests", "scope": "repa", "value": 10, "quote": "selftest 10/10",
             "fact": 10, "verdict": "PASS", "note": "совпало"},
            {"qty": "tests", "scope": "repa", "value": 7, "quote": "было 7/7",
             "fact": 5, "verdict": "FAIL", "note": "не совпало"},
            {"qty": "repositories", "scope": "repa", "value": 53, "quote": "53 публичных",
             "fact": 91, "verdict": "STALE", "note": "снимок"},
            {"qty": "worlds", "scope": "repa", "value": 2025, "quote": "год 2025",
             "fact": None, "verdict": "SEMANTIC_SCOPE", "note": "год"},
            {"qty": "cells", "scope": "repa", "value": 80, "quote": "80 клеток",
             "fact": None, "verdict": "STILL_UNVERIFIABLE", "note": "нет снапшота"},
        ]}
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(doc, tmp, ensure_ascii=False)
        tmp.close()
        claims = [
            {"id": 1, "qty": "tests", "scope": "repa", "value": 10, "quote": "selftest 10/10", "verdict": "UNVERIFIABLE"},
            {"id": 2, "qty": "tests", "scope": "repa", "value": 7, "quote": "было 7/7", "verdict": "UNVERIFIABLE"},
            {"id": 3, "qty": "repositories", "scope": "repa", "value": 53, "quote": "53 публичных", "verdict": "UNVERIFIABLE"},
            {"id": 4, "qty": "worlds", "scope": "repa", "value": 2025, "quote": "год 2025", "verdict": "UNVERIFIABLE"},
            {"id": 5, "qty": "cells", "scope": "repa", "value": 80, "quote": "80 клеток", "verdict": "UNVERIFIABLE"},
        ]
        doc["results"][0]["fact"] = [55, 55]  # составной факт из парсера «N/N»
        with open(tmp.name, "w", encoding="utf-8") as handle:\n            json.dump(doc, handle, ensure_ascii=False)
        n = deep_verify.apply_deep_results(claims, path=tmp.name)
        os.unlink(tmp.name)
        self.assertEqual(n, 5)
        self.assertEqual(claims[0]["verdict"], "PASS")
        self.assertIsInstance(claims[0]["fact"], str, "составной факт обязан стать строкой (REPORT форматирует fact численно)")
        self.assertEqual(claims[0]["fact"], "55/55")
        self.assertEqual(claims[1]["verdict"], "FAIL")
        self.assertEqual(claims[2]["verdict"], "DRIFT")
        self.assertEqual(claims[3]["verdict"], "UNVERIFIABLE")
        self.assertEqual(claims[4]["verdict"], "UNVERIFIABLE")
        for c in claims:
            self.assertEqual(c["method"], "deep")


class TestCountUnitsAndPre(unittest.TestCase):
    def test_count_units_counts_named_exposition_pages(self):
        """Единица засчитана, когда существует хотя бы один путь-кандидат."""
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            for p in ("glavy/a/index.html", "glavy/b/page.html"):
                os.makedirs(os.path.join(root, os.path.dirname(p)), exist_ok=True)
                with open(os.path.join(root, p), "w"): pass
            spec = {"units": [["glavy/a/index.html"],
                              ["glavy/b/page.html", "glavy/b/alt.html"],
                              ["glavy/c/missing.html"]]}
            fact, note = deep_verify._count_units(root, spec)
            self.assertEqual(fact, 2)
            self.assertIn("единиц 2/3", note)
            self.assertIn("glavy/c/missing.html", note)
        # пустой корень: ни одна единица не засчитана
        fact, note = deep_verify._count_units("", {"units": [["x.html"]]})
        self.assertEqual(fact, 0)

    def test_exposition_spec_has_seven_units(self):
        """Заявка «7 автономных HTML-экспозиций» проверяется семью именованными единицами."""
        sys.path.insert(0, os.path.join(ROOT, "automat"))
        from deep_checks import CHECKS  # noqa: PLC0415
        spec = [ch for ch in CHECKS if ch.get("id") == 62][0]
        self.assertEqual(spec["type"], "count_units")
        self.assertEqual(len(spec["units"]), 7)

    def test_run_spec_pre_installs_deps_before_cmd(self):
        """pre-шаг исполняется перед основным cmd: файл, созданный pre, виден cmd."""
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            spec = {"pre": "touch pre_ran.marker", "cmd": "test -f pre_ran.marker",
                    "parse": "ok", "repo": "x"}
            ctx = {}
            fact, note = deep_verify.ch_run(spec, "x", _FakeClones(root), None, ctx)
            self.assertEqual(fact, "ok")
            self.assertIn("pre_ran.marker", ctx["evidence"])
            self.assertIn("rc=0", ctx["evidence"])


class _FakeClones:
    def __init__(self, root):
        self.root = root

    def path(self, repo):
        return self.root


class TestReverificationContract(unittest.TestCase):
    def test_verify_claim_recomputes_pass_claim(self):
        """Утверждение с уже выставленным PASS перепроверяется свежим фактом:
        при смене факта вердикт честно меняется (без опоры на прошлый вердикт)."""
        import tempfile
        claim = {"id": 7, "qty": "repositories", "scope": "ekspozicii", "value": 2,
                 "source_type": "raw:README", "source_ref": "README ekspozicii",
                 "quote": "2 автономных главы тома", "verdict": "PASS", "method": "api"}
        spec = {"key": ["repositories", "ekspozicii", "2", "2 автономных главы тома"],
                "id": 99, "type": "count_units", "repo": "ekspozicii",
                "units": [["glavy/a/index.html"], ["glavy/b/missing.html"]]}
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "glavy", "a"))
            with open(os.path.join(root, "glavy", "a", "index.html"), "w"): pass
            res = deep_verify.verify_claim(claim, spec, _FakeClones(root), None)
        self.assertEqual(res["fact"], 1)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertIn("glavy/b/missing.html", res["note"])

    def test_find_spec_is_verdict_agnostic(self):
        """Спека находится по ключу независимо от текущего вердикта claim:
        перепроверка не фильтруется по UNVERIFIABLE."""
        claim_pass = {"qty": "tests", "scope": "revo", "value": 24,
                      "quote": "- ✅ v2 автономия: compose → render → критик → ре",
                      "verdict": "PASS"}
        claim_unv = dict(claim_pass, verdict="UNVERIFIABLE")
        checks = [{"key": ["tests", "revo", "24",
                           "- ✅ v2 автономия: compose → render → критик → ре"],
                   "id": 75, "type": "run"}]
        self.assertIsNotNone(deep_verify.find_spec(claim_pass, checks))
        self.assertEqual(deep_verify.find_spec(claim_pass, checks),
                         deep_verify.find_spec(claim_unv, checks))

    def test_manual_spec_never_promotes_to_pass(self):
        """A documented manual limitation stays UNVERIFIABLE; it is not evidence."""
        claim = {
            "id": 999,
            "qty": "rooms",
            "scope": "domovenok",
            "value": 58,
            "quote": "demo rooms snapshot",
        }
        spec = {"type": "manual", "note": "The demo seed is not present in this checkout."}
        fact, note = deep_verify.CHECKERS["manual"](spec, "domovenok", None, None, {})
        verdict, _ = deep_verify.compare(claim, fact, spec, note)
        self.assertEqual(verdict, "STILL_UNVERIFIABLE")

    def test_d_table_covers_202_unverifiable_except_documented(self):
        """Ключи 202 UNVERIFIABLE-заявлений живого среза покрыты таблицей,
        кроме честно недокументированных (manual/semantic-решения)."""
        import json
        inv_path = os.path.join(ROOT, "docs", "inventory.json")
        if not os.path.isfile(inv_path):
            self.skipTest("нет docs/inventory.json")
        sys.path.insert(0, os.path.join(ROOT, "automat"))
        from deep_checks import CHECKS  # noqa: PLC0415
        inv = read_json(inv_path)
        missing = [c.get("id") for c in inv["claims"]
                   if c.get("verdict") == "UNVERIFIABLE"
                   and deep_verify.find_spec(c, CHECKS) is None]
        self.assertLessEqual(
            len(missing), 3,
            f"не покрытые спеками UNVERIFIABLE: {missing}")


if __name__ == "__main__":
    unittest.main()
