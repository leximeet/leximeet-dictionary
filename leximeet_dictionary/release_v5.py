"""从固定的 0.0.4 词包构建 Lite、Core 与 Full 的离线题库。"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from .builder import file_hash
from .compressed import json_lines, write_record, writer
from .practice import (
    CORE_LAYERS, COVERED, EDITORIAL_FILE, LITE_COMPRESSION_LEVEL, PRACTICE_REVISION, QUESTION_COUNT, VERSION,
    ChoicePool, questions_for, read_editorial, validate_questions,
)
from .pronunciation_zh import HINT_VERSION
from .release_v3 import asset_path, read_manifest, write_manifest

SOURCE_LOCK = Path(__file__).resolve().parent.parent / "practice-sources.lock.json"


def build_practice_release(base: Path, out: Path, source_lock: Path = SOURCE_LOCK,
                           editorial_file: Path = EDITORIAL_FILE) -> dict:
    manifest = read_manifest(base)
    lock = json.loads(source_lock.read_bytes())
    if (lock.get("schema_version") != "leximeet.practice-sources.v1"
            or manifest["dictionary_version"] != HINT_VERSION or lock.get("base_version") != HINT_VERSION
            or file_hash(base / "release.json")[1] != lock["base_manifest_sha256"]
            or file_hash(editorial_file)[1] != lock["editorial_sha256"]):
        raise ValueError("原词包或编辑题目与 0.0.5 来源锁不符")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise FileExistsError("发布目录必须为空")
    assets, layers = manifest["assets"], manifest["layers"]
    for name, meta in assets.items():
        if file_hash(asset_path(base, name)) != (meta["bytes"], meta["sha256"]):
            raise ValueError(f"原词包资产损坏：{name}")
    editorial = read_editorial(editorial_file)
    def entries(layer: str):
        for name in layers[layer]["assets"]:
            yield from json_lines(asset_path(base, name))

    pool = ChoicePool(entries("lite-entries"), entries("core-entries"))
    changed = {name: key for key, layer in layers.items() if layer["kind"] == "entries" for name in layer["assets"]}
    manifest["dictionary_version"] = VERSION
    manifest["practice_revision"] = PRACTICE_REVISION
    for layer in layers.values():
        if layer["kind"] == "entries":
            layer[COVERED] = layer[QUESTION_COUNT] = 0
    layers["lite-entries"]["compression_level"] = LITE_COMPRESSION_LEVEL
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".dictionary-005-", dir=out.parent) as tmp:
        stage = Path(tmp)
        for name, meta in assets.items():
            src, dest = asset_path(base, name), stage / name
            if name not in changed:
                shutil.copyfile(src, dest)
                continue
            layer = layers[changed[name]]
            supplemental = changed[name] not in CORE_LAYERS
            with writer(dest, level=layer["compression_level"]) as stream:
                for entry in json_lines(src):
                    practice = entry["learning"]["practice"]
                    if practice["questions"]:
                        raise ValueError(f"原词卡已有练习题：{entry['headword']}")
                    practice["questions"] = questions_for(entry, pool, editorial, supplemental=supplemental)
                    validate_questions(entry, supplemental=supplemental)
                    write_record(stream, entry, escape_line_separators=True)
                    layer[COVERED] += bool(practice["questions"])
                    layer[QUESTION_COUNT] += len(practice["questions"])
            meta["bytes"], meta["sha256"] = file_hash(dest)
        # 各组合按实际包含的层累计。全量版中没有可靠中文释义的补充词保留空数组。
        name = SOURCE_LOCK.name
        shutil.copyfile(source_lock, stage / name)
        size, sha = file_hash(stage / name)
        assets[name] = {"kind": "metadata", "bytes": size, "sha256": sha}
        manifest["common_assets"] = sorted([*manifest["common_assets"], name])
        for edition in manifest["editions"].values():
            edition["assets"] = sorted([*edition["assets"], name])
            for counter in (COVERED, QUESTION_COUNT):
                edition[counter] = sum(layers[key][counter] for key in edition["entry_layers"])
        write_manifest(stage, manifest)
        read_manifest(stage)
        os.replace(stage, out)
    return manifest
