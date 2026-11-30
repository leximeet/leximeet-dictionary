"""命令行入口；所有输入路径显式指定，避免意外使用浮动上游版本。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .builder import build, lookup, verify_package, wordnet_candidates


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="python -m leximeet_dictionary")
    commands = root.add_subparsers(dest="command", required=True)
    build_cmd = commands.add_parser("build", help="生成固定来源的 0.0.1 词典数据底座")
    build_cmd.add_argument("--distribution", type=Path, required=True)
    build_cmd.add_argument("--audit", type=Path, required=True)
    build_cmd.add_argument("--ecdict", type=Path, required=True)
    build_cmd.add_argument("--cmudict", type=Path, required=True)
    build_cmd.add_argument("--wordnet", type=Path, required=True)
    build_cmd.add_argument("--function-words", type=Path, default=Path("sources/function-words.jsonl"))
    build_cmd.add_argument("--editorial", type=Path, default=Path("editorial/corrections.json"))
    build_cmd.add_argument("--lock", type=Path, default=Path("sources.lock.json"))
    build_cmd.add_argument("--out", type=Path, required=True)
    lookup_cmd = commands.add_parser("lookup", help="本地只读查询")
    lookup_location = lookup_cmd.add_mutually_exclusive_group(required=True)
    lookup_location.add_argument("--db", type=Path, help="本地查询数据库")
    lookup_location.add_argument("--installed", type=Path, help="参考安装器的安装目录")
    lookup_cmd.add_argument("word")
    lookup_view = lookup_cmd.add_mutually_exclusive_group()
    lookup_view.add_argument("--wordnet", action="store_true", help="同时展示未对齐的 WordNet 候选概念")
    lookup_view.add_argument("--pronunciation-zh", action="store_true", help="用汉字显示近似读音、重音和跟读提示")
    quiz = commands.add_parser("quiz", help="离线试做词条练习，提交选项后查看解析")
    quiz.add_argument("--installed", type=Path, required=True, help="参考安装器的安装目录")
    quiz.add_argument("word", help="要练习的词头")
    quiz.add_argument("--question", type=int, default=1, help="词卡内的题号，从 1 开始")
    quiz.add_argument("--answer", type=str.upper, choices=list("ABCD"), help="要提交的选项 ID")
    verify_cmd = commands.add_parser("verify", help="核对所有产物的哈希和 SQLite 完整性")
    verify_cmd.add_argument("directory", type=Path)
    verify_cmd.add_argument("--deep", action="store_true", help="逐行比对 SQLite、JSONL、核心包及引用关系")
    audio_cmd = commands.add_parser("audio-pack", help="对高频词逐文件核权并生成离线录音增量包")
    audio_cmd.add_argument("--db", type=Path, required=True)
    audio_cmd.add_argument("--out", type=Path, required=True)
    audio_cmd.add_argument("--limit", type=int, default=500)
    locked_audio_cmd = commands.add_parser("audio-pack-locked", help="从固定录音清单与文件哈希重建带发音版")
    locked_audio_cmd.add_argument("--db", type=Path, required=True)
    locked_audio_cmd.add_argument("--out", type=Path, required=True)
    locked_audio_cmd.add_argument("--audio-lock", type=Path, default=Path("audio.lock.json"))
    locked_audio_cmd.add_argument("--sources-lock", type=Path, default=Path("sources.lock.json"))
    locked_audio_cmd.add_argument("--source-dir", type=Path, help="本地已缓存、且逐文件通过哈希校验的录音目录")
    cache_cmd = commands.add_parser("cache-audio", help="模拟用户点击朗读后的 Commons 按需缓存")
    cache_cmd.add_argument("--db", type=Path, required=True)
    cache_cmd.add_argument("--cache", type=Path, required=True)
    cache_cmd.add_argument("word")
    cache_cmd.add_argument("--region", default="en-US", choices=("en-US", "en-GB"))
    verify_audio_cmd = commands.add_parser("verify-audio", help="核对带发音版录音哈希和署名")
    verify_audio_cmd.add_argument("directory", type=Path)
    audio_review_cmd = commands.add_parser("audio-review-sheet", help="生成分层录音人工复核工作表")
    audio_review_cmd.add_argument("--audio-manifest", type=Path, required=True)
    audio_review_cmd.add_argument("--out", type=Path, required=True)
    audio_review_cmd.add_argument("--minimum", type=int, default=40)
    report_cmd = commands.add_parser("report", help="生成覆盖率、200 条分层复核样本和查询基线")
    report_cmd.add_argument("--db", type=Path, required=True)
    report_cmd.add_argument("--out", type=Path, required=True)
    offline_cmd = commands.add_parser("offline-audio", help="生成可续跑的核心词离线音频缓存")
    offline_cmd.add_argument("--db", type=Path, required=True)
    offline_cmd.add_argument("--out", type=Path, required=True)
    offline_cmd.add_argument("--human-dir", type=Path, help="已核验 Commons 录音目录")
    offline_cmd.add_argument("--workers", type=int, default=8)
    offline_cmd.add_argument("--batch-size", type=int, default=256)
    offline_cmd.add_argument("--max-entries", type=int, help="试产用；部分缓存不能打正式包")
    offline_cmd.add_argument("--all-entries", action="store_true", help="后续版本实验用；0.0.1 只要求核心词")
    release_cmd = commands.add_parser("release-build", help="生成共享核心分片的 core/full 两版资产")
    release_cmd.add_argument("--source", type=Path, required=True)
    release_cmd.add_argument("--audio-cache", type=Path, required=True)
    release_cmd.add_argument("--out", type=Path, required=True)
    release_cmd.add_argument("--shard-mib", type=int, default=256)
    release_verify = commands.add_parser("release-verify", help="校验 core 或 full 的下载资产")
    release_verify.add_argument("directory", type=Path)
    release_verify.add_argument("--edition", choices=("core", "full"), default="full")
    release_verify.add_argument("--deep", action="store_true")
    extract = commands.add_parser("release-audio", help="按 entry_id 从音频分片提取一段供试听")
    extract.add_argument("directory", type=Path)
    extract.add_argument("--edition", choices=("core", "full"), required=True)
    extract.add_argument("--entry-id", required=True)
    extract.add_argument("--out", type=Path, required=True)
    assemble = commands.add_parser("release-assemble", help="校验分片并重组完整版 SQLite")
    assemble.add_argument("directory", type=Path)
    assemble.add_argument("--out", type=Path, required=True)
    learning_build = commands.add_parser("learning-build", help="生成 0.0.2 核心版学习索引候选")
    learning_build.add_argument("--core", type=Path, required=True)
    learning_build.add_argument("--out", type=Path, required=True)
    learning_build.add_argument("--lock", type=Path, default=Path("learning-sources.lock.json"))
    learning_build.add_argument("--qwerty-dicts", type=Path, help="本地 qwerty-learner 的 public/dicts")
    learning_build.add_argument("--gpt-file", type=Path, help="本地 DictionaryByGPT4 的 gptwords.json")
    learning_catalogs = commands.add_parser("learning-catalogs", help="查看考试与专业词书目录")
    learning_catalogs.add_argument("--db", type=Path, required=True)
    learning_members = commands.add_parser("learning-members", help="按词书顺序分页读取词条 ID")
    learning_members.add_argument("--db", type=Path, required=True)
    learning_members.add_argument("catalog_id")
    learning_members.add_argument("--limit", type=int, default=50)
    learning_members.add_argument("--offset", type=int, default=0)
    learning_entry = commands.add_parser("learning-entry", help="查询词条的词书归属与助记内容")
    learning_entry.add_argument("--db", type=Path, required=True)
    learning_entry.add_argument("entry_id")
    learning_missing = commands.add_parser("learning-missing", help="导出后续 AI 待补助记的核心词及真实释义")
    learning_missing.add_argument("--core", type=Path, required=True)
    learning_missing.add_argument("--db", type=Path, required=True)
    learning_missing.add_argument("--out", type=Path, required=True)
    learning_entry_json = commands.add_parser("learning-entry-json", help="组装一个完整的核心版 v2 单词 JSON")
    learning_entry_json.add_argument("--core", type=Path, required=True)
    learning_entry_json.add_argument("--db", type=Path, required=True)
    learning_entry_json.add_argument("word")
    learning_export = commands.add_parser("learning-export", help="导出全部核心词的 v2 JSONL")
    learning_export.add_argument("--core", type=Path, required=True)
    learning_export.add_argument("--db", type=Path, required=True)
    learning_export.add_argument("--out", type=Path, required=True)
    learning_verify = commands.add_parser("learning-verify", help="核验学习索引与核心词卡引用")
    learning_verify.add_argument("--core", type=Path, required=True)
    learning_verify.add_argument("--db", type=Path, required=True)
    core_release_build = commands.add_parser("core-release-build", help="构建 0.0.2 独立核心词包")
    core_release_build.add_argument("--base", type=Path, required=True,
                                    help="官方 v0.0.1 核心 Release 目录（按来源锁核验）")
    core_release_build.add_argument("--db", type=Path, required=True)
    core_release_build.add_argument("--lock", type=Path, default=Path("learning-sources.lock.json"))
    core_release_build.add_argument("--out", type=Path, required=True)
    core_release_verify = commands.add_parser("core-release-verify", help="核验 0.0.2 核心词包")
    core_release_verify.add_argument("directory", type=Path)
    core_release_verify.add_argument("--deep", action="store_true")
    package_build = commands.add_parser("package-build", help="从上一版词包构建下一版；0.0.4 → 0.0.5 加入题库")
    package_build.add_argument("--base", type=Path, required=True, help="上一版官方词包目录")
    package_build.add_argument("--full", type=Path, help="重建 0.0.3 时传入官方 0.0.1 full.entries.jsonl.gz")
    package_build.add_argument("--lock", type=Path, help="目标版本的来源锁")
    package_build.add_argument("--function-words", type=Path, help="0.0.3 选词使用的功能词表")
    package_build.add_argument("--lite-mb", type=int, help="0.0.3 选词预算，最多 100 MB")
    package_build.add_argument("--shard-mib", type=int, help="0.0.3 的分片上限")
    package_build.add_argument("--out", type=Path, required=True)
    package_verify = commands.add_parser("package-verify", help="校验全部或单个分层词包组合")
    package_verify.add_argument("directory", type=Path)
    package_verify.add_argument("--edition", choices=("lite-text", "lite-audio", "core-text",
                                                     "core-audio", "full-text"))
    package_verify.add_argument("--deep", action="store_true")
    package_plan = commands.add_parser("package-plan", help="规划只下载缺少或损坏的资产")
    package_plan.add_argument("directory", type=Path, help="包含 release.json 的目录")
    package_plan.add_argument("--edition", required=True)
    package_plan.add_argument("--cache", type=Path, required=True)
    package_install = commands.add_parser("package-install", help="增量下载、生成索引并原子安装")
    package_install.add_argument("directory", type=Path, help="包含 release.json 的目录")
    package_install.add_argument("--edition", required=True)
    package_install.add_argument("--cache", type=Path, required=True)
    package_install.add_argument("--out", type=Path, required=True, help="独立的词包安装目录")
    location = package_install.add_mutually_exclusive_group(required=True)
    location.add_argument("--source", type=Path, help="本地资产目录")
    location.add_argument("--url", help="固定版本的 Release 下载地址")
    package_audio = commands.add_parser("package-audio", help="从已安装的有声词包提取录音")
    package_audio.add_argument("directory", type=Path, help="包含 dictionary.sqlite 的词包目录")
    package_audio.add_argument("--entry-id", required=True)
    package_audio.add_argument("--out", type=Path, required=True)
    return root


def main() -> None:
    args = parser().parse_args()
    if args.command == "build":
        inputs = {
            "open-dictionary-v2-distribution-jsonl-gz": args.distribution,
            "open-dictionary-v2-audit-jsonl-gz": args.audit,
            "ecdict-csv": args.ecdict,
            "cmudict-dict": args.cmudict,
            "english-wordnet-2025-core": args.wordnet,
            "wiktextract-function-words": args.function_words,
        }
        result = build(inputs, args.lock, args.out, editorial_path=args.editorial)
    elif args.command == "learning-build":
        from .learning import build_learning
        result = build_learning(args.core, args.out, args.lock, args.qwerty_dicts,
                                args.gpt_file)
    elif args.command == "learning-catalogs":
        from .learning import list_catalogs
        result = list_catalogs(args.db)
    elif args.command == "learning-members":
        from .learning import list_members
        result = list_members(args.db, args.catalog_id, args.limit, args.offset)
    elif args.command == "learning-entry":
        from .learning import learning_for_entry
        result = learning_for_entry(args.db, args.entry_id)
    elif args.command == "learning-missing":
        from .learning import export_missing
        result = export_missing(args.core, args.db, args.out)
    elif args.command == "learning-entry-json":
        from .entry_v2 import read_entry
        result = read_entry(args.core, args.db, args.word)
    elif args.command == "learning-export":
        from .entry_v2 import export_core
        result = export_core(args.core, args.db, args.out)
    elif args.command == "learning-verify":
        from .learning_verify import verify_learning
        result = verify_learning(args.core, args.db)
    elif args.command == "core-release-build":
        from .release_v2 import build_core_release
        result = build_core_release(args.base, args.db, args.lock, args.out)
    elif args.command == "core-release-verify":
        from .release_v2 import verify_core_release
        result = verify_core_release(args.directory, args.deep)
    elif args.command == "package-build":
        if args.full is None:
            from .pronunciation_zh import HINT_VERSION
            from .release_v3 import VERSION as LAYERED_VERSION, read_manifest
            from .release_v4 import SOURCE_LOCK, build_pronunciation_release
            from .release_v5 import SOURCE_LOCK as PRACTICE_LOCK, build_practice_release
            if any(x is not None for x in (args.lite_mb, args.shard_mib, args.function_words)):
                raise ValueError("选词选项仅用于 --full 重建 0.0.3")
            version = read_manifest(args.base)["dictionary_version"]
            if version == HINT_VERSION:
                manifest = build_practice_release(args.base, args.out, args.lock or PRACTICE_LOCK)
            elif version == LAYERED_VERSION:
                manifest = build_pronunciation_release(args.base, args.out, args.lock or SOURCE_LOCK)
            else:
                raise ValueError(f"没有从 {version} 继续升级的构建规则")
        else:
            from .release_v3 import LITE_CAP_BYTES, SHARD_BYTES, build_layered_release
            manifest = build_layered_release(
                args.base, args.full, args.lock or Path("package-sources.lock.json"), args.out,
                args.function_words or Path("sources/function-words.jsonl"),
                LITE_CAP_BYTES if args.lite_mb is None else args.lite_mb * 1_000_000,
                SHARD_BYTES if args.shard_mib is None else args.shard_mib * 1024 * 1024)
        result = {"schema_version": manifest["schema_version"],
                  "manifest": str(args.out / "release.json"), "editions": manifest["editions"]}
    elif args.command == "package-verify":
        from .release_v3 import verify_layered_release
        result = verify_layered_release(args.directory, args.edition, args.deep)
    elif args.command == "package-plan":
        from .install import plan_upgrade
        result = plan_upgrade(args.directory, args.cache, args.edition)
    elif args.command == "package-install":
        from .install import install_package
        result = install_package(args.directory, args.cache, args.out, args.edition,
                                 args.source, args.url)
    elif args.command == "package-audio":
        from .install import extract_installed_audio
        result = extract_installed_audio(args.directory, args.entry_id, args.out)
    elif args.command == "quiz":
        from .install import installed_database
        from .practice import quiz_view
        entries = lookup(installed_database(args.installed), args.word)
        if not entries:
            raise SystemExit(f"未查到「{args.word}」。")
        if len(entries) > 1 and entries[0]["headword"] != args.word:
            raise SystemExit("请用准确词头选择：" + "、".join(e["headword"] for e in entries))
        try:
            result = quiz_view(entries[0], args.question, args.answer)
        except ValueError as error:
            raise SystemExit(str(error)) from error
    elif args.command == "lookup":
        db_path = args.db
        if args.installed:
            from .install import installed_database
            db_path = installed_database(args.installed)
        result = {"entries": lookup(db_path, args.word)}
        if args.pronunciation_zh:
            from .pronunciation_zh import reading_text
            for entry in result["entries"]:
                print(reading_text(entry))
            if not result["entries"]:
                print(f"未查到「{args.word}」。")
            return
        if args.wordnet:
            result["wordnet_candidates"] = wordnet_candidates(db_path, args.word)
    elif args.command == "verify":
        result = verify_package(args.directory)
        if args.deep:
            from .integrity import verify_content
            result = {"manifest": result, "content": verify_content(args.directory)}
    elif args.command == "report":
        from .quality import report
        result = report(args.db, args.out)
    elif args.command == "offline-audio":
        from .offline_audio import build_offline_audio
        result = build_offline_audio(args.db, args.out, args.human_dir,
                                     args.workers, args.batch_size, args.max_entries,
                                     args.all_entries)
    elif args.command == "release-build":
        from .release import build_release
        result = build_release(args.source, args.audio_cache, args.out,
                               args.shard_mib * 1024 * 1024)
    elif args.command == "release-verify":
        from .release import verify_release
        result = verify_release(args.directory, args.edition, args.deep)
    elif args.command == "release-audio":
        from .release import extract_audio
        result = extract_audio(args.directory, args.edition, args.entry_id, args.out)
    elif args.command == "release-assemble":
        from .release import assemble_sqlite
        result = assemble_sqlite(args.directory, args.out)
    else:
        from .audio import build_audio, cache_on_demand, install_locked_audio, verify_audio, write_audio_review_sheet
        if args.command == "audio-pack":
            result = build_audio(args.db, args.out, args.limit)
        elif args.command == "audio-pack-locked":
            result = install_locked_audio(args.db, args.out, args.audio_lock, args.sources_lock, args.source_dir)
        elif args.command == "cache-audio":
            result = cache_on_demand(args.db, args.word, args.cache, args.region)
        elif args.command == "audio-review-sheet":
            result = write_audio_review_sheet(args.audio_manifest, args.out, args.minimum)
        else:
            result = verify_audio(args.directory)
    if args.command in ("audio-pack", "audio-pack-locked", "verify-audio"):
        result = {"offline_asset_count": result["offline_asset_count"],
                  "manifest": str((args.out if hasattr(args, "out") else args.directory) / "manifest.json")}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
