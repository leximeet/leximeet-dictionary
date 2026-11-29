"""逐条比对原版与新版词卡，统计每个组合及固定历史词频范围的汉字读音覆盖。"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from leximeet_dictionary.compressed import json_lines
from leximeet_dictionary.pronunciation_zh import HINT_COUNT, HINT_FIELD, HINT_VERSION, valid_hint
from leximeet_dictionary.release_v3 import read_manifest


def audit(base: Path, release: Path) -> dict:
    before, after = read_manifest(base), read_manifest(release)
    if before["dictionary_version"] != "0.0.3" or after["dictionary_version"] != HINT_VERSION:
        raise ValueError("请提供 0.0.3 原版与 0.0.4 新版词包")
    layers = {}
    for layer in before["editions"]["full-text"]["entry_layers"]:
        files = before["layers"][layer]["assets"]
        if files != after["layers"][layer]["assets"]:
            raise ValueError(f"词卡分片与原版不同：{layer}")
        counts = Counter()
        for name in files:
            original, enriched = json_lines(base / name), json_lines(release / name)
            for old, new in zip(original, enriched, strict=True):
                word = old["headword"]
                hint = new["learning"].pop(HINT_FIELD, None)
                if old != new or not valid_hint(hint, old.get("pronunciations", [])):
                    raise ValueError(f"旧字段改变或汉字读音缺失：{name} / {word}")
                counts["entries"] += 1
                counts["source:" + hint["source"]] += 1
                # 两榜取并集。同一词就算同时入选也只计一次，缺失排名不算入选。
                ranks = old["ecdict"]["frequency_ranks"]
                rank = min((ranks[k] for k in ("bnc", "frq") if ranks.get(k, 0) > 0), default=None)
                for limit in (1000, 3000, 5000, 10000):
                    if rank is not None and rank <= limit:
                        counts[f"top_{limit}"] += 1
        if counts["entries"] != before["layers"][layer]["entry_count"]:
            raise ValueError(f"词条数与原版不符：{layer}")
        layers[layer] = counts
    editions = {}
    for name, edition in after["editions"].items():
        if edition["entry_layers"] != before["editions"][name]["entry_layers"]:
            raise ValueError(f"组合的词卡层与原版不同：{name}")
        counts = sum((layers[layer] for layer in edition["entry_layers"]), Counter())
        if counts["entries"] != edition[HINT_COUNT]:
            raise ValueError(f"读音覆盖数与清单不符：{name}")
        editions[name] = dict(counts)
    return editions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--release", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.base, args.release), ensure_ascii=False, indent=2))
