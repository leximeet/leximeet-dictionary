# 固定输入

0.0.5 的来源锁固定官方 0.0.4 清单和 100 道编辑语境题的 SHA-256。规则题使用同版词条的释义、例句、英文参见项或 ECDICT 词形变化。构建审计逐词核对原字段，公开发行时还会校验清单摘要。[构建说明](BUILD.md) · [题库来源锁](../practice-sources.lock.json) · [清单摘要](../sources/practice-release-v0.0.5.sha256)

0.0.4 的来源锁记录官方 0.0.3 清单、109 条编辑读音及补充音素快照的 SHA-256。快照含 572,756 个缺少完整可解析词典读音的不同词头，记录英文音素和推读方式。构建时优先使用逐词编写的读音，其他词按来源转写为汉字。Lite 名单可通过原样继承的 `selection.json` 与 0.0.3 逐项核对。[来源锁](../pronunciation-sources.lock.json) · [编辑读音](../editorial/pronunciation-zh.jsonl)

0.0.3 按 [package-sources.lock.json](../package-sources.lock.json) 锁定官方 0.0.2 Release 清单、官方 0.0.1 全量 JSONL、功能词和压缩实现。构建时核对输入文件的大小与 SHA-256，不重新访问浮动上游，也不重新合成核心录音。lite 名单由固定规则和完整下载预算产生；最终选词报告和逐文件摘要见新词包的 `selection.json`、`release.json`。构建与自动发布见[构建说明](BUILD.md)。

## 早期版本的数据底座

构建时以仓库根目录 [sources.lock.json](../sources.lock.json) 的文件大小和 SHA-256 为准，而不是跟随上游默认分支。Git 子模块固定 ECDICT、CMUdict 等源码版本；open-dictionary v2.0 的 `distribution` 与 `audit`、Open English WordNet 2025 ZIP 是另外锁定的实际数据文件。

| 来源 | 0.0.1 固定范围 |
| --- | --- |
| open-dictionary | v2.0 `distribution.jsonl.gz` 与同版 `audit.jsonl.gz` |
| Wiktionary / Kaikki | `sources/function-words.jsonl`，34 词、161 条英文义项 |
| ECDICT | Git 子模块 `bc015ed2` 的 `ecdict.csv` |
| CMUdict | Git 子模块 `74790861` 的 `cmudict.dict` |
| Open English WordNet | 2025 JSON ZIP |
| 词遇审校 | `editorial/corrections.json`，SHA-256 记在产物 `manifest.json` |
| 离线录音 | `audio.lock.json`，每个 Commons 文件另有作者、许可和内容哈希 |

构建器在读入前拒绝哈希不匹配；数据底座的输入、输出哈希和生成 commit 见 `build/base/manifest.json`，0.0.1 正式发布资产哈希以 [GitHub Release](https://github.com/leximeet/leximeet-dictionary/releases/tag/v0.0.1) 的 `release.json` 为准。DictionaryByGPT4 和 qwerty-learner 不是 0.0.1 输入；0.0.2 的固定输入和官方 0.0.1 Release 清单哈希见 [learning-sources.lock.json](../learning-sources.lock.json)，字段映射见[设计文档](DESIGN_0.0.2.md)。
