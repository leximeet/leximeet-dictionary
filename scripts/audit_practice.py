"""对照 0.0.4 核验题库的词条、题型和答案分布，并验证可复用文件。"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from leximeet_dictionary.builder import file_hash
from leximeet_dictionary.compressed import json_lines
from leximeet_dictionary.practice import CORE_LAYERS, COVERED, QUESTION_COUNT, VERSION, validate_questions
from leximeet_dictionary.pronunciation_zh import HINT_VERSION
from leximeet_dictionary.release_v3 import read_manifest
from leximeet_dictionary.release_v5 import SOURCE_LOCK


def audit(base: Path, release: Path) -> dict:
    before, after = read_manifest(base), read_manifest(release)
    if before["dictionary_version"] != HINT_VERSION or after["dictionary_version"] != VERSION:
        raise ValueError("需要 0.0.4 原包和 0.0.5 题库包")
    if set(after["assets"]) != set(before["assets"]) | {SOURCE_LOCK.name}:
        raise ValueError("新旧资产集合不符")
    layers = {}
    changed = set()
    for key, layer in before["layers"].items():
        if layer["kind"] != "entries":
            continue
        files = before["layers"][key]["assets"]
        if files != after["layers"][key]["assets"]:
            raise ValueError(f"词卡分片变化：{key}")
        changed.update(files)
        stats = Counter()
        for name in files:
            for old, new in zip(json_lines(base / name), json_lines(release / name), strict=True):
                validate_questions(new, supplemental=key not in CORE_LAYERS)
                practice = new["learning"]["practice"]
                for q in practice["questions"]:
                    stats[QUESTION_COUNT] += 1
                    stats[q["kind"]] += 1
                    stats["answer_" + q["answer"]["choice_ids"][0]] += 1
                    stats[q["source"]] += 1
                stats[COVERED] += bool(practice["questions"])
                practice["questions"] = []
                if old != new:
                    raise ValueError(f"题库之外的旧字段发生变化：{old['headword']}")
        layers[key] = stats
    # 三层词卡已逐项核对。沿用的录音、目录和许可仍应与 0.0.4 逐字节相同。
    for name, meta in before["assets"].items():
        if name not in changed and (after["assets"][name] != meta or
                file_hash(release / name) != (meta["bytes"], meta["sha256"])):
            raise ValueError(f"继承资产发生变化：{name}")
    result = {}
    for name, edition in after["editions"].items():
        stats = sum((layers[k] for k in edition["entry_layers"] if k in layers), Counter())
        if any(stats[k] != edition[k] for k in (COVERED, QUESTION_COUNT)):
            raise ValueError(f"组合题量与实测不符：{name}")
        result[name] = dict(stats)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--release", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.base, args.release), ensure_ascii=False, indent=2))
