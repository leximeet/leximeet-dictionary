"""沿用 0.0.3 的五种组合，为全部词卡分片加入汉字近似读音。"""

from __future__ import annotations

import gzip
import json
import os
import shutil
import tempfile
from pathlib import Path

from .builder import file_hash
from .compressed import json_lines, write_record, writer
from .pronunciation_zh import (
    EDITORIAL_READINGS, HINT_COMPRESSION_LEVEL, HINT_COUNT, HINT_FIELD, HINT_VERSION,
    pronunciation_hint, valid_hint,
)
from .release_v3 import asset_path, read_manifest, write_manifest

ROOT = Path(__file__).resolve().parent.parent
SOURCE_LOCK = ROOT / "pronunciation-sources.lock.json"
FALLBACK_PHONES = ROOT / "sources/pronunciation-phones-v0.0.4.jsonl.gz"


def load_fallbacks(path: Path) -> dict:
    result = {}
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            word, source, phones = json.loads(line)
            if word in result or source not in ("espeak-ng", "spelling") or not phones:
                raise ValueError(f"无效的补充音素记录：{word}")
            # 整表保存紧凑的音素串，逐词使用时再拆分，以控制 Full 构建的峰值内存。
            result[word] = (source, phones)
    return result


def build_pronunciation_release(base: Path, out: Path, source_lock: Path = SOURCE_LOCK,
                                fallback_path: Path = FALLBACK_PHONES) -> dict:
    """逐片校验输入，在临时目录生成；全部满足覆盖数和 lite 预算后才交付。"""
    lock = json.loads(source_lock.read_bytes())
    manifest = read_manifest(base)
    if (lock.get("schema_version") != "leximeet.pronunciation-sources.v1"
            or manifest["dictionary_version"] != "0.0.3"
            or file_hash(base / "release.json")[1] != lock["base_manifest_sha256"]
            or file_hash(EDITORIAL_READINGS)[1] != lock["editorial_sha256"]
            or file_hash(fallback_path)[1] != lock["fallback_sha256"]):
        raise ValueError("原词包、编辑读音或补充音素与 0.0.4 来源锁不符")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise FileExistsError("发布目录必须为空")
    out.parent.mkdir(parents=True, exist_ok=True)
    fallbacks = load_fallbacks(fallback_path)
    layers, assets = manifest["layers"], manifest["assets"]
    changed = {name: layer for layer in manifest["editions"]["full-text"]["entry_layers"]
               for name in layers[layer]["assets"]}
    manifest["dictionary_version"] = HINT_VERSION
    with tempfile.TemporaryDirectory(prefix=".dictionary-004-", dir=out.parent) as tmp:
        stage = Path(tmp)
        for layer in layers.values():
            if layer["kind"] == "entries":
                layer[HINT_COUNT] = 0
        for name, meta in assets.items():
            src, dest = asset_path(base, name), stage / name
            if file_hash(src) != (meta["bytes"], meta["sha256"]):
                raise ValueError(f"原词包资产损坏：{name}")
            if name in changed:
                layer = layers[changed[name]]
                layer["compression_level"] = HINT_COMPRESSION_LEVEL
                with writer(dest, level=HINT_COMPRESSION_LEVEL) as target:
                    for entry in json_lines(src):
                        hint = pronunciation_hint(entry, fallbacks)
                        if not valid_hint(hint, entry.get("pronunciations", [])):
                            raise ValueError(f"汉字读音无效：{entry['headword']}")
                        entry["learning"][HINT_FIELD] = hint
                        write_record(target, entry)
                        layer[HINT_COUNT] += 1
            elif name == "DATA-LICENSE.md":
                shutil.copyfile(ROOT / name, dest)
            else:
                shutil.copyfile(src, dest)
                continue
            meta["bytes"], meta["sha256"] = file_hash(dest)
        # 消费端随包拿到来源与版本；词头转音素的构建快照不占下载预算。
        name = SOURCE_LOCK.name
        shutil.copyfile(source_lock, stage / name)
        size, digest = file_hash(stage / name)
        assets[name] = {"kind": "metadata", "bytes": size, "sha256": digest}
        manifest["common_assets"] = sorted([*manifest["common_assets"], name])
        for edition in manifest["editions"].values():
            edition["assets"] = sorted([*edition["assets"], name])
            edition[HINT_COUNT] = sum(layers[layer][HINT_COUNT] for layer in edition["entry_layers"])
        write_manifest(stage, manifest)
        read_manifest(stage)
        os.replace(stage, out)
    return manifest
