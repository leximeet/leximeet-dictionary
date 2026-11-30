"""真实协议的小型词包，覆盖出题、判答、版本切换及错误数据拒绝。"""

import copy
import gzip
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from leximeet_dictionary.builder import file_hash, lookup
from leximeet_dictionary.compressed import json_lines, write_record, writer
from leximeet_dictionary.install import install_package, installed_database
from leximeet_dictionary.practice import (
    COVERED, EDITORIAL_FILE, QUESTION_COUNT, ChoicePool, masked_sentence, questions_for,
    quiz_view, read_editorial, select_clue, validate_questions,
)
from leximeet_dictionary.pronunciation_zh import EDITORIAL_READINGS
from leximeet_dictionary.release_v3 import build_layered_release, verify_layered_release, write_manifest
from leximeet_dictionary.release_v4 import build_pronunciation_release
from leximeet_dictionary.release_v5 import build_practice_release
from scripts.audit_practice import audit
from test_package_v3 import package_fixture


def entry(word="apple", gloss="苹果", examples=()):
    return {"entry_id": "id-" + word, "headword": word, "forms": [],
            "ecdict": {"frequency_ranks": {"frq": 230}, "zh_fallback": "n. " + gloss},
            "senses": [{"sense_id": "sense-1", "pos": "noun", "priority": "core",
                        "short_gloss": gloss, "examples": list(examples)}],
            "learning": {"practice": {"questions": []}}}


def write_rows(root, manifest, name, rows):
    layer = next(layer for layer in manifest["layers"].values() if name in layer["assets"])
    with writer(root / name, level=layer.get("compression_level", manifest["compression"]["level"])) as stream:
        for row in rows:
            write_record(stream, row)
    manifest["assets"][name]["bytes"], manifest["assets"][name]["sha256"] = file_hash(root / name)
    write_manifest(root, manifest)


def previous_package(root):
    """从三条词的标准构建夹具升级到 0.0.4，含两条核心词和一条 Full 独有词。"""
    old, base = root / "v3", root / "v4"
    args = package_fixture(root)
    manifest = build_layered_release(*args[:3], old, args[3], lite_cap_bytes=160_000)
    for layer in ("lite-entries", "core-entries", "full-entries"):
        name = manifest["layers"][layer]["assets"][0]
        rows = list(json_lines(old / name))
        for row in rows:
            if row["headword"] == "alpha":
                row["senses"][0].update(short_gloss="希腊字母表首字母", examples=[
                    {"text": "An alpha symbol appears on the page.", "translation": "页面上出现了希腊字母表的首字母。"}])
                row["ecdict"].setdefault("source_fields", {})["exchange"] = "s:alphas"
            elif row["headword"] == "beta":
                row["senses"] = []
                row["ecdict"]["zh_fallback"] = "abbr. Beacon"
            else:
                row["ecdict"]["zh_fallback"] = "n. 伽马射线"
        write_rows(old, manifest, name, rows)
    phones = root / "phones.gz"
    with gzip.open(phones, "wt", encoding="utf-8") as stream:
        for word, sounds in (("alpha", "AE1 L F AX0"), ("beta", "B EY1 T AX0"), ("gamma", "G AE1 M AX0")):
            stream.write(json.dumps([word, "espeak-ng", sounds]) + "\n")
    lock = root / "pronunciation.json"
    lock.write_text(json.dumps({"schema_version": "leximeet.pronunciation-sources.v1",
                                "base_manifest_sha256": file_hash(old / "release.json")[1],
                                "fallback_sha256": file_hash(phones)[1],
                                "editorial_sha256": file_hash(EDITORIAL_READINGS)[1]}))
    build_pronunciation_release(old, base, lock, phones)
    lock = root / "practice.json"
    lock.write_text(json.dumps({"schema_version": "leximeet.practice-sources.v1", "base_version": "0.0.4",
                                "base_manifest_sha256": file_hash(base / "release.json")[1],
                                "editorial_sha256": file_hash(EDITORIAL_FILE)[1]}))
    return base, lock


class PracticeTests(unittest.TestCase):
    def test_jsonl_carries_unicode_line_separators_inside_one_record(self):
        item = {"text": "原文\u0085下一行\u2028下一句\u2029下一段", "literal": r"\u2028"}
        legacy, release = io.BytesIO(), io.BytesIO()
        write_record(legacy, item)
        write_record(release, item, escape_line_separators=True)
        self.assertIn("\u2028", legacy.getvalue().decode())
        lines = release.getvalue().decode().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0]), item)

    def test_form_questions_use_recorded_variants_and_keep_old_cards_readable(self):
        write = entry("write", "写")
        write["ecdict"]["source_fields"] = {"exchange": "p:wrote/d:written/i:writing/3:writes"}
        cards = write["learning"]["practice"]["questions"] = questions_for(write, ChoicePool([]), {})
        self.assertEqual((cards[2]["kind"], cards[2]["answer"]["text"]), ("form_choice", "wrote"))
        self.assertEqual(cards[2]["provenance"], {"field": "ecdict.source_fields.exchange", "exchange_code": "p"})
        validate_questions(write)
        cards[2]["provenance"]["exchange_code"] = "d"
        with self.assertRaisesRegex(ValueError, "词形题"):
            validate_questions(write)
        cards.pop()
        validate_questions(write, expanded=False)
        with self.assertRaisesRegex(ValueError, "题量"):
            validate_questions(write)
        child = entry("child", "儿童")
        child["ecdict"]["source_fields"] = {"exchange": "s:children"}
        q = questions_for(child, ChoicePool([]), {})[2]
        self.assertIn("child → children", q["prompt"])
        self.assertEqual(q["answer"]["text"], "名词复数")
        # 派生词的 0/1 表示它和原形的关系，不能将 went 作为一个新动词造题。
        child["ecdict"]["source_fields"]["exchange"] = "0:go/1:p"
        self.assertEqual(len(questions_for(child, ChoicePool([]), {})), 2)

        hang = entry("hang", "悬挂")
        hang["ecdict"]["source_fields"] = {"exchange": "p:hung/d:hanged/i:hanging/3:hangs"}
        hang["forms"] = [{"text": "hanged", "tags": ["past"]}]
        question = questions_for(hang, ChoicePool([]), {})[2]
        self.assertEqual(question["answer"]["text"], "hung")
        self.assertNotIn("hanged", [c["text"] for c in question["choices"]])

    def test_full_uses_substantive_chinese_glosses(self):
        pool = ChoicePool([])
        data = entry("boarding gate", "登机口")
        data["senses"] = []
        qs = data["learning"]["practice"]["questions"] = questions_for(data, pool, {}, supplemental=True)
        self.assertEqual([q["kind"] for q in qs], ["meaning_choice"])
        self.assertEqual(qs[0]["answer"]["text"], "登机口")
        validate_questions(data, supplemental=True)
        for gloss in (None, "n. [网络]", "人名", "[网络] 家id科", "abbr. Cambridge", "n. boarding gate 的拼写"):
            data["ecdict"]["zh_fallback"] = gloss
            self.assertEqual(questions_for(data, pool, {}, supplemental=True), [])
            with self.assertRaisesRegex(ValueError, "补充词条"):
                validate_questions(data, supplemental=True)

    def test_disjoint_choices_source_evidence_and_hidden_answers(self):
        apple = entry(examples=[{"text": "I packed an apple for lunch.", "translation": "我午餐带了一个苹果。"}])
        # 其他词的中文释义相同或是其词形时，两者都不能充当干扰项。
        apple["forms"] = [{"text": "apples"}]
        pool = ChoicePool([entry("pome", "苹果"), entry("apples", "复数形式")])
        questions = questions_for(apple, pool, {})
        apple["learning"]["practice"]["questions"] = questions
        validate_questions(apple)
        first, second = questions
        self.assertEqual(second["provenance"]["example_index"], 0)
        self.assertEqual(second["prompt"], "I packed an ____ for lunch.\n我午餐带了一个苹果。")
        self.assertNotIn("pome", [c["text"] for c in second["choices"]])
        self.assertNotIn("apples", [c["text"] for c in second["choices"]])
        self.assertNotIn("answer", quiz_view(apple, 1))
        missing = copy.deepcopy(apple)
        missing["learning"]["practice"]["questions"].pop()
        with self.assertRaisesRegex(ValueError, "一道"):
            validate_questions(missing)
        swapped = copy.deepcopy(apple)
        swapped["learning"]["practice"]["questions"].reverse()
        with self.assertRaisesRegex(ValueError, "一道"):
            validate_questions(swapped)
        right, = first["answer"]["choice_ids"]
        first["choices"].reverse()
        self.assertTrue(quiz_view(apple, 1, right)["correct"])
        wrong = next(c["id"] for c in first["choices"] if c["id"] != right)
        self.assertFalse(quiz_view(apple, 1, wrong)["correct"])
        with self.assertRaisesRegex(ValueError, "选项 ID"):
            quiz_view(apple, 1, "Z")
        with self.assertRaisesRegex(ValueError, "题号"):
            quiz_view(apple, 0)
        for mutate in (
                lambda q: q["choices"][0].update(text=q["choices"][1]["text"]),
                lambda q: q["answer"].update(choice_ids=[wrong]),
                lambda q: q["answer"].update(text="其他答案"),
                lambda q: q["provenance"].update(sense_id="different")):
            corrupted = copy.deepcopy(apple)
            mutate(corrupted["learning"]["practice"]["questions"][0])
            with self.assertRaises(ValueError):
                validate_questions(corrupted)

    def test_whole_words_sense_preferences_cross_references_and_editorial(self):
        self.assertIsNone(masked_sentence("A caterpillar climbed the tree.", "cat"))
        self.assertIsNone(masked_sentence("A cat watched another cat outside.", "cat"))
        self.assertEqual(masked_sentence("A C++ class starts today.", "C++"), "A ____ class starts today.")
        data = entry("and", "后半拍")
        data["ecdict"]["zh_fallback"] = "conj. 和, 与\\n[计] 与"
        self.assertEqual(select_clue(data).text, "和")
        data = entry("adelaide")
        data["senses"] = []
        data["ecdict"]["zh_fallback"] = "n. 阿德莱德（女子名, 澳大利亚港市）, 地名"
        self.assertEqual(select_clue(data).text, "阿德莱德（女子名, 澳大利亚港市）")
        data["ecdict"]["zh_fallback"] = "[英国英语]\\nn. [棋类]；象棋棋盘；西洋跳棋棋盘"
        self.assertEqual(select_clue(data).text, "象棋棋盘")
        data["ecdict"]["zh_fallback"] = "vt. [主英国英语] ＝ randomize"
        self.assertTrue(select_clue(data).reference)
        self.assertEqual(select_clue(data).text, "randomize")
        mustached = entry("mustached")
        mustached["ecdict"]["en_fallback"] = "s having a moustache"
        clue = select_clue(mustached)
        self.assertEqual((clue.text, clue.evidence()), ("留着小胡子的", {"field": "ecdict.en_fallback"}))
        data["ecdict"]["zh_fallback"] = "abbr. Cambridgeshire"
        other = entry("Middx")
        other.update(senses=[])
        other["ecdict"]["zh_fallback"] = "abbr. Middlesex"
        qs = questions_for(data, ChoicePool([], [data, other]), {})
        self.assertEqual([q["kind"] for q in qs], ["reference_choice", "word_choice"])
        self.assertIn("Middlesex", [c["text"] for c in qs[0]["choices"]])
        self.assertEqual(qs[0]["answer"]["text"], "Cambridgeshire")
        cancel = entry("cancel", "取消")
        cancel["learning"]["practice"]["questions"] = questions_for(cancel, ChoicePool([]), read_editorial())
        q = cancel["learning"]["practice"]["questions"][1]
        self.assertEqual(q["provenance"], {"field": "editorial"})
        self.assertIn("refund", q["prompt"])
        validate_questions(cancel)

    def test_release_build_install_upgrade_quiz_and_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            old, lock = previous_package(root)
            new, cache, installed = root / "v5", root / "cache", root / "installed"
            subprocess.run([sys.executable, "-m", "leximeet_dictionary", "package-build", "--base", str(old),
                            "--out", str(new), "--lock", str(lock)], check=True, capture_output=True)
            manifest = json.loads((new / "release.json").read_bytes())
            self.assertEqual(build_practice_release(old, root / "repeat", lock), manifest)
            self.assertEqual(verify_layered_release(new, deep=True)["dictionary_version"], "0.0.5")
            reports = audit(old, new)
            for edition, covered, count in (("lite-text", 1, 3), ("lite-audio", 1, 3), ("core-text", 2, 5),
                                            ("core-audio", 2, 5), ("full-text", 3, 6)):
                self.assertEqual(reports[edition][COVERED], covered)
                self.assertEqual(reports[edition][QUESTION_COUNT], count)
            install_package(old, cache, installed, "lite-text", source=old)
            self.assertFalse(lookup(installed_database(installed), "alpha")[0]["learning"]["practice"]["questions"])
            command = [sys.executable, "-m", "leximeet_dictionary", "quiz", "--installed", str(installed)]
            for edition, word in (("lite-audio", "alpha"), ("core-text", "beta")):
                install_package(new, cache, installed, edition, source=new)
                row = lookup(installed_database(installed), word)[0]
                q = row["learning"]["practice"]["questions"][1]
                before = json.loads(subprocess.check_output([*command, word, "--question", "2"]))
                self.assertNotIn("answer", before)
                answer = q["answer"]["choice_ids"][0]
                graded = json.loads(subprocess.check_output([*command, word, "--question", "2", "--answer", answer.lower()]))
                self.assertTrue(graded["correct"])
                self.assertEqual(graded["answer"]["explanation_zh"], q["answer"]["explanation_zh"])
                self.assertIn("pronunciation_hint_zh", row["learning"])
            install_package(new, cache, installed, "full-text", source=new)
            self.assertEqual(json.loads(subprocess.check_output([*command, "gamma"]))["total"], 1)
            self.assertEqual(json.loads(subprocess.check_output([*command, "alpha", "--question", "3"]))["kind"], "form_choice")
            name = manifest["layers"]["core-entries"]["assets"][0]
            rows = list(json_lines(new / name))
            rows[0]["learning"]["practice"]["questions"] = []
            write_rows(new, manifest, name, rows)
            with self.assertRaisesRegex(ValueError, "缺少练习题"):
                verify_layered_release(new, "core-text", deep=True)
            source = json.loads(lock.read_bytes())
            source["editorial_sha256"] = "0" * 64
            lock.write_text(json.dumps(source))
            with self.assertRaisesRegex(ValueError, "来源锁"):
                build_practice_release(old, root / "failed", lock)
            self.assertFalse((root / "failed").exists())
