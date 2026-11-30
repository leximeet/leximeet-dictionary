<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/logo-dark.png">
  <img src="assets/brand/logo-light.png" width="360" alt="词遇-LexiMeet 标志">
</picture>

<h1>LexiMeet Dictionary</h1>
<p><strong>词遇词典 · 为桌面端和浏览器插件准备的离线英汉词包</strong></p>
<p>
  <a href="https://github.com/leximeet/leximeet-dictionary/actions/workflows/test.yml"><img src="https://github.com/leximeet/leximeet-dictionary/actions/workflows/test.yml/badge.svg?branch=main" alt="Tests"></a>
  <a href="https://github.com/leximeet/leximeet-dictionary/actions/workflows/packages-v0.0.5.yml"><img src="https://github.com/leximeet/leximeet-dictionary/actions/workflows/packages-v0.0.5.yml/badge.svg?event=push" alt="Release"></a>
  <a href="https://github.com/leximeet/leximeet-dictionary/releases"><img src="https://img.shields.io/github/v/release/leximeet/leximeet-dictionary" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/leximeet/leximeet-dictionary" alt="Code license"></a>
</p>
<p>
  <a href="https://github.com/leximeet/leximeet-dictionary">GitHub</a> ·
  <a href="https://gitee.com/leximeet/leximeet-dictionary">Gitee</a> ·
  <a href="https://github.com/leximeet/leximeet-dictionary/releases/tag/v0.0.5"><strong>下载词包（GitHub 0.0.5）</strong></a> ·
  <a href="docs/PACKAGES_0.0.5.md">0.0.5 离线题库</a> ·
  <a href="docs/PACKAGES_0.0.4.md">0.0.4 汉字读音与接入</a> ·
  <a href="docs/WORD_ENTRY_MODEL.md">词条结构</a> ·
  <a href="docs/ROADMAP.md">开发路线</a>
</p>

</div>

以 [open-dictionary v2.0](https://github.com/ahpxex/open-dictionary) 的学习词卡为主体，结合 ECDICT 的中文与缺词、Wiktionary 的部分功能词义项、CMUdict 音素和 WordNet 概念索引。0.0.2 又加入考试与专业词书，以及有来源的助记材料；每层数据保留来源，发布包附逐文件校验信息。

**0.0.5 的 Lite 和 Core 每词提供两至三道离线练习。** 可以在退款场景中辨认 cancel，也可以从 write、written、writing、wrote 中选出过去式。Core 共 258,855 题，其中 Lite 随包携带 65,662 题。Full 还为有可用中文释义的扩展词提供辨义题。[试做一道题](docs/PACKAGES_0.0.5.md#做一道题)

全部 811,092 个词条都可以照着汉字试读。例如 hello 读「哈·**喽**」，boarding pass 读「**博尔**·丁·帕斯」。中点分节，加粗的一拍重读。[汉字读音接入说明](docs/PACKAGES_0.0.4.md)

GitHub 与 Gitee 是平级的源码、文档和贡献入口，可任选一个平台参与。当前已发布词包及下方 CI 徽章来自 GitHub；Gitee 的发布附件以该仓库实际页面为准。两处提供同一版本时，必须使用同一提交和同一份词包文件，按 `release.json` 校验大小与 SHA-256。

## 文档导览

| 你要解决的问题                     | 从哪里开始                                            |
| ---------------------------------- | ----------------------------------------------------- |
| 为客户端选择词包和学习内容 | [0.0.5 题库](docs/PACKAGES_0.0.5.md) · [0.0.4 汉字读音](docs/PACKAGES_0.0.4.md) · [分层协议](docs/PACKAGES_0.0.3.md) |
| 理解来源、稳定 ID、层和安装事务    | [架构与代码阅读](docs/ARCHITECTURE.md)                |
| 实现查询、私人覆盖、资源缺失和升级 | [客户端集成](docs/CLIENT_INTEGRATION.md)              |
| 阅读完整字段与真实样本             | [词条模型](docs/WORD_ENTRY_MODEL.md)                  |
| 修改构建器、验证来源或维护发布     | [构建](docs/BUILD.md) · [来源锁](docs/SOURCE_LOCK.md) |

## 选择词包

下表取自 0.0.5 的固定发布清单。首次下载量包含所选组合的清单、来源和许可文件，按十进制 MB 计。[0.0.5 发布清单](https://github.com/leximeet/leximeet-dictionary/releases/download/v0.0.5/release.json)

| 0.0.5 组合 | 词条 | 练习题 | 下载大小 | 离线录音 |
| --- | ---: | ---: | ---: | --- |
| **lite-text** | 26,417 | 65,662 | **41.80 MB** | 无 |
| **lite-audio** | 26,417 | 65,662 | **95.91 MB** | 每词都有 |
| core-text | 117,902 | 258,855 | 100.00 MB | 无 |
| core-audio | 117,902 | 258,855 | 347.73 MB | 每词都有 |
| full-text | 811,092 | 941,308 | 179.14 MB | 无 |

Lite 沿用 0.0.3 的名单，包含 23 个学习目录的全部成员和高频功能词。Core 包含全部 open-dictionary 词卡，已有 84,491 个核心词附助记。Full 再加入 11 片非核心差量。安装后还需要本地索引空间。选词规则与版本计划见[分层协议](docs/PACKAGES_0.0.3.md)和[开发路线](docs/ROADMAP.md)。

旧版 [0.0.2 核心版](https://github.com/leximeet/leximeet-dictionary/releases/tag/v0.0.2)和 [0.0.1 完整版](https://github.com/leximeet/leximeet-dictionary/releases/tag/v0.0.1)继续保留。旧客户端使用对应版本的固定清单。

## 为什么做这份词典

| 能力       | open-dictionary v2.0 | ECDICT                   | LexiMeet Dictionary                                  |
| ---------- | -------------------- | ------------------------ | ---------------------------------------------------- |
| 词条       | 84,212 条策展词卡    | 770,611 行原始 CSV       | 核心版收齐主词卡；完整版合并为 811,092 条            |
| 释义与标签 | 逐义解释、领域与用法 | 中文回退、词条级考试标签 | 保留义项与词条各自的作用域，不把补充译文覆盖成主释义 |
| 学习       | 词卡中的短助记       | 考试标签与历史词频       | 有序词书、专业目录、独立助记材料，以及可离线判答的逐词练习 |
| 发音       | IPA 与在线音频线索   | 旧式音标字段             | 全部词条有汉字近似读音，核心词可选离线录音     |
| 交付       | 上游数据格式         | CSV                      | 压缩 JSONL、共享分片与逐文件 SHA-256；安装时建索引   |

ECDICT 补词多数没有人工整理的逐义解释，WordNet 概念也尚未与具体义项自动对齐；词遇不会把这些内容伪装成已审校词义。来源和数量见[词典总览](docs/DICTIONARY_OVERVIEW.md)。

## 接入与使用

本地体验 0.0.5 时，可通过 `quiz` 从已安装的词包出题、提交选项并查看解析。普通 `lookup` 返回的完整词卡也包含 `learning.practice.questions[]`。[0.0.5 安装与试做](docs/PACKAGES_0.0.5.md#做一道题)

其他词遇产品直接使用固定版本的 Release，无需把本仓库作为子模块。消费端从 `release.json` 读取 `editions["lite-audio"].assets` 等目标组合，按字节数和 SHA-256 校验，再建立本地索引。升级只下载缺失或哈希不同的文件；用户笔记、单词本和自定义标签存于词包之外。

以下命令从 GitHub 安装 0.0.5 Lite 文字版，查询汉字读音，并试做一道语境题。

```bash
python3 -m venv build/venv-v005
build/venv-v005/bin/python -m pip install -r requirements.txt
mkdir -p downloads/v0.0.5
curl -fL https://github.com/leximeet/leximeet-dictionary/releases/download/v0.0.5/release.json \
  -o downloads/v0.0.5/release.json
build/venv-v005/bin/python -m leximeet_dictionary package-install downloads/v0.0.5 \
  --edition lite-text --cache build/package-cache --out build/dictionary-install \
  --url https://github.com/leximeet/leximeet-dictionary/releases/download/v0.0.5
build/venv-v005/bin/python -m leximeet_dictionary lookup --installed build/dictionary-install --pronunciation-zh hello
build/venv-v005/bin/python -m leximeet_dictionary quiz --installed build/dictionary-install cancel --question 2
```

将 `--edition` 改成其他组合即可切换，继续使用同一缓存便可复用文件。原生客户端自行实现下载、索引与播放，不要求浏览器运行 Python。详细协议见[0.0.3 接入](docs/PACKAGES_0.0.3.md)；旧版协议见 [0.0.2 核心版](docs/CLIENT_CONTRACT_0.0.2.md)和 [0.0.1 完整版](docs/CLIENT_CONTRACT.md)，源码构建见[构建说明](docs/BUILD.md)。

## 自动化检查与发布

GitHub 在推送到 `main` 或向 `main` 提交 PR 时运行测试。`v0.0.5` 标签触发五种词包组合的构建与深检。工作流逐词核对上一版内容，在 Lite、Core 和 Full 中安装试做，再核对 GitHub 附件的大小与 SHA-256 并发布。[发版工作流](https://github.com/leximeet/leximeet-dictionary/actions/workflows/packages-v0.0.5.yml) · [构建说明](docs/BUILD.md) · [更新记录](CHANGELOG.md)

## 来源与致谢

| 项目                                                                                                                                        | 对词遇的贡献                                                             |
| ------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| [open-dictionary](https://github.com/ahpxex/open-dictionary) 与 English Wiktionary 贡献者                                                   | 主词卡、例句、词义与同版审计信息                                         |
| [Wiktextract / Kaikki](https://kaikki.org/dictionary/)                                                                                      | 主词库缺少的高频功能词义项                                               |
| [ECDICT](https://github.com/skywind3000/ECDICT)                                                                                             | 中文回退、缺词、考试标签与历史词频                                       |
| [kajweb/dict](https://github.com/kajweb/dict) | 逐词练习中题干、选项、正确项及解析的结构参考 |
| [qwerty-learner](https://github.com/RealKai42/qwerty-learner)                                                                               | 0.0.2 固定词书的词头、顺序，以及逐书补充译文和原始英美音标；不覆盖主词义 |
| [DictionaryByGPT4](https://github.com/Ceelog/DictionaryByGPT4)                                                                              | 0.0.2 独立的 AI 学习文章候选；标记待复核，不作为基础释义                 |
| [CMUdict](https://github.com/cmusphinx/cmudict) · [Open English WordNet](https://github.com/globalwordnet/english-wordnet)                  | 美式音素、汉字跟读的词典读音依据与独立概念网络 |
| [Wikimedia Commons](https://commons.wikimedia.org/) · [eSpeak NG](https://github.com/espeak-ng/espeak-ng) · [Opus](https://opus-codec.org/) | 真人录音、合成发音、音频编码，以及缺少词典读音时所用的英文文本音素 |

感谢这些项目、词典编纂者、录音作者和维护者。具体版本、逐层许可、真人录音署名及权利处理方式见 [DATA-LICENSE.md](DATA-LICENSE.md) 和随包 `notice-*` 文件。仓库代码使用 [AGPL-3.0-only](LICENSE)；不同数据和音频保留各自的来源与许可。若发现内容侵权或需要修订，请联系作者并说明具体词条或文件，维护者核查后移除或替换。

0.0.2 的 33,411 个核心词仍无助记；补齐工作与完整版学习内容安排在核心结构稳定之后。现有字段见[真实词条结构](docs/WORD_ENTRY_MODEL.md)，版本安排见[开发路线](docs/ROADMAP.md)。

统一文档源：[GitHub](https://github.com/leximeet/leximeet.github.io/tree/main/docs) · [Gitee](https://gitee.com/leximeet/leximeet.github.io/tree/main/docs) · [许可范围](docs/许可证.md)
