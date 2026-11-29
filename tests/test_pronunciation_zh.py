"""读音规则、来源优先级及 0.0.3 升级后的真实查词路径。"""

import gzip
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from leximeet_dictionary.builder import file_hash, lookup
from leximeet_dictionary.compressed import json_lines, write_record, writer
from leximeet_dictionary.install import install_package, plan_upgrade
from leximeet_dictionary.pronunciation_zh import (
    EDITORIAL_READINGS, HINT_COUNT, HINT_FIELD, arpabet_phones, dictionary_phones,
    ipa_phones, pronunciation_hint, spoken_headword, valid_hint,
)
from leximeet_dictionary.release_v3 import build_layered_release, verify_layered_release, write_manifest
from leximeet_dictionary.release_v4 import build_pronunciation_release
from scripts.audit_pronunciation import audit
from test_package_v3 import package_fixture


class PronunciationTests(unittest.TestCase):
    def test_learner_readings_keep_stress_word_boundaries_and_source(self):
        def entry(word, *pronunciations, legacy=None):
            return {"headword": word, "pronunciations": list(pronunciations),
                    "ecdict": {"legacy_phonetic": legacy}}

        def cmu(text):
            return {"notation": "ARPABET", "text": text}

        def ipa(text):
            return {"notation": "IPA", "text": text, "source": "open-dictionary:v2.0", "region": "en-US"}

        # 一个音节可含多个汉字。重音数英语音节，从 1 开始。
        for word, expected, stress in (("trajectory", "吹·杰克·特·瑞", [2]), ("apple", "艾·普尔", [1]),
                                       ("hello", "哈·喽", [2]), ("the", "德", [])):
            hint = pronunciation_hint(entry(word), {})
            self.assertEqual((hint["text"], hint["stress"]), (expected, stress))
            self.assertTrue(valid_hint(hint, []))
        sea = entry("sea", ipa("/ˈsea/"), cmu("S IY1"))
        self.assertEqual(pronunciation_hint(sea, {})["text"], "西")
        self.assertEqual(dictionary_phones(sea)[2], 1)
        lead = entry("lead", cmu("L EH1 D"), cmu("L IY1 D"), ipa("/liːd/"))
        self.assertEqual(dictionary_phones(lead)[2], 1)
        self.assertEqual(pronunciation_hint(entry("immune", cmu("IH2 M Y UW1 N")), {})["text"], "伊·缪恩")
        self.assertEqual(pronunciation_hint(entry("tune", cmu("T UW1 N")), {})["text"], "图恩")
        self.assertNotEqual(pronunciation_hint(entry("he", cmu("HH IY1")), {})["text"],
                            pronunciation_hint(entry("she", cmu("SH IY1")), {})["text"])
        self.assertEqual(ipa_phones("/ˈmɪs.teɪk/"), (".", "M", "IH1", "S", ".", "T", "EY0", "K"))
        self.assertEqual(arpabet_phones("K AH0 M"), ("K", "AX0", "M"))
        self.assertFalse(ipa_phones("/kæ? t/"))
        fallback = {"x-ray": ("espeak-ng", "EH1 K S . R EY1")}
        hint = pronunciation_hint(entry("x-ray", ipa("/?#/")), fallback)
        self.assertEqual((hint["text"], hint["stress"], hint["source"]), ("诶克斯·瑞", [1, 2], "espeak-ng"))
        self.assertEqual(pronunciation_hint(entry("in order to", legacy="in ˈɔ:də tu:"), {})["source"], "ecdict")
        # 旧词表的 parking lot 只给第一个词的音标，要改取含 lot 的整条音素。
        partial = entry("parking lot", legacy="ˈpɑːkɪŋ")
        self.assertIsNone(dictionary_phones(partial))
        lot = pronunciation_hint(partial, {"parking lot": ("espeak-ng", "P AA1 R K IH0 NG . L AA1 T")})
        self.assertEqual(lot["text"].split("·")[-1], "拉特")
        for word, expanded in (("help sb. out", "help somebody out"), ("do sth.", "do something"),
                               ("on sb.'s side", "on somebody's side"), ("SB card", "SB card"),
                               ("sb.", "sb."), ("USB cable", "USB cable")):
            self.assertEqual(spoken_headword(word), expanded)
        for short, long in (("ship", "sheep"), ("sit", "seat"), ("full", "fool")):
            self.assertNotEqual(pronunciation_hint(entry(short), {})["tip"],
                                pronunciation_hint(entry(long), {})["tip"])
        # 未收进编辑表的常用单音节词也区分紧、松元音。
        self.assertNotEqual(pronunciation_hint(entry("lit", cmu("L IH1 T")), {})["tip"],
                            pronunciation_hint(entry("leet", cmu("L IY1 T")), {})["tip"])
        self.assertFalse(valid_hint({"text": "IPA", "stress": [], "source": "editorial"}, []))
        self.assertFalse(valid_hint({**hint, "stress": [0]}, []))
        self.assertFalse(valid_hint({**hint, "source": "cmudict", "pronunciation_index": 2}, []))

    def test_release_upgrade_preserves_members_assets_and_searches_text_offline(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            args = package_fixture(root)
            old, new = root / "v3", root / "v4"
            previous = build_layered_release(*args[:3], old, args[3], lite_cap_bytes=160_000)
            snapshot = root / "phones.gz"
            with gzip.open(snapshot, "wt", encoding="utf-8") as stream:
                for word, phones in (("alpha", "AE1 L F AX0"), ("beta", "B EY1 T AX0"),
                                     ("gamma", "G AE1 M AX0")):
                    stream.write(json.dumps([word, "espeak-ng", phones]) + "\n")
            lock = root / "lock.json"
            lock.write_text(json.dumps({"schema_version": "leximeet.pronunciation-sources.v1",
                                        "base_manifest_sha256": file_hash(old / "release.json")[1],
                                        "editorial_sha256": file_hash(EDITORIAL_READINGS)[1],
                                        "fallback_sha256": file_hash(snapshot)[1]}))
            manifest = build_pronunciation_release(old, new, lock, snapshot)
            self.assertEqual(manifest, build_pronunciation_release(old, root / "repeat", lock, snapshot))
            self.assertEqual(verify_layered_release(new, deep=True)["dictionary_version"], "0.0.4")
            self.assertEqual(audit(old, new)["full-text"]["entries"], 3)
            for name, expected in (("lite-text", 1), ("lite-audio", 1), ("core-text", 2),
                                   ("core-audio", 2), ("full-text", 3)):
                self.assertEqual(manifest["editions"][name][HINT_COUNT], expected)
                self.assertEqual(manifest["editions"][name]["entry_count"], previous["editions"][name]["entry_count"])
            for name, meta in previous["assets"].items():
                if meta["kind"] != "entries" and name != "DATA-LICENSE.md":
                    self.assertEqual(previous["assets"][name], manifest["assets"][name], name)
            cache, installed = root / "cache", root / "installed"
            legacy = install_package(old, cache, installed, "core-text", source=old)
            self.assertNotIn(HINT_FIELD, lookup(Path(legacy["package_path"]) / "dictionary.sqlite", "alpha")[0]["learning"])
            self.assertIn("selection.json", plan_upgrade(new, cache, "core-text")["reuse"])
            for edition, word in (("lite-text", "alpha"), ("core-text", "beta"), ("full-text", "gamma")):
                receipt = install_package(new, cache, installed, edition, source=new)
                db_path = Path(receipt["package_path"]) / "dictionary.sqlite"
                with closing(sqlite3.connect(db_path)) as db:
                    self.assertEqual(db.execute("select value from metadata where key='dictionary_version'").fetchone()[0], "0.0.4")
                hint = lookup(db_path, word)[0]["learning"].get(HINT_FIELD)
                output = subprocess.check_output([sys.executable, "-m", "leximeet_dictionary", "lookup",
                                                  "--installed", str(installed), "--pronunciation-zh", word],
                                                 text=True)
                self.assertEqual(hint["text"], {"alpha": "艾尔·弗", "beta": "贝·特", "gamma": "盖·么"}[word])
                self.assertIn({"alpha": "【艾尔】·弗", "beta": "【贝】·特", "gamma": "【盖】·么"}[word], output)
            # 更新文件哈希后再破坏语义，确保深检真的逐词核对，而非只信清单中的覆盖数。
            name = manifest["layers"]["full-entries"]["assets"][0]
            rows = list(json_lines(new / name))
            del rows[0]["learning"][HINT_FIELD]
            with writer(new / name) as stream:
                for row in rows:
                    write_record(stream, row)
            manifest["assets"][name]["bytes"], manifest["assets"][name]["sha256"] = file_hash(new / name)
            write_manifest(new, manifest)
            with self.assertRaisesRegex(ValueError, "汉字读音"):
                verify_layered_release(new, "full-text", deep=True)
            with self.assertRaisesRegex(ValueError, "汉字读音"):
                audit(old, new)
            snapshot.write_bytes(b"wrong")
            failed = root / "failed"
            with self.assertRaisesRegex(ValueError, "来源锁"):
                build_pronunciation_release(old, failed, lock, snapshot)
            self.assertFalse(failed.exists())
