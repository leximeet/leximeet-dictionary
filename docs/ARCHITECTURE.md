# 词包架构与代码阅读

0.0.5 在 Lite、Core 和 Full 三层词卡中填充练习题。词卡同时包含题干、选项、正确项和解析，可以离线判答。0.0.4 的汉字读音继续覆盖三个词卡层。词条结构沿用 `leximeet.entry.v2`，清单沿用 `leximeet.release.v3`。[0.0.5 题库](PACKAGES_0.0.5.md) · [0.0.4 汉字读音](PACKAGES_0.0.4.md) · [词条模型](WORD_ENTRY_MODEL.md)

## 从来源到客户端

<!-- leximeet-diagram: figure-ff21b6b9a3-01 -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/rendered/figure-ff21b6b9a3-01.dark.svg">
  <img src="diagrams/rendered/figure-ff21b6b9a3-01.light.svg" alt="本节流程与关系图，明暗主题自适应">
</picture>

<details>
<summary>查看和编辑 Mermaid 源码</summary>

[图源文件](diagrams/figure-ff21b6b9a3-01.mmd)

```mermaid
flowchart TD
  S("固定来源与哈希锁") --> B("基础词卡：身份、释义、音标")
  B --> L("学习层：词书成员与助记")
  L --> V("v2 完整词卡")
  V --> P("lite、core 差量、full 分片")
  A("固定录音与音频索引") --> P
  P --> M("release.json：文件与组合清单")
  M --> C("按哈希下载和复用缓存")
  C --> I("暂存目录内构建查询索引")
  I --> Q("校验覆盖数、外键与完整性")
  Q -->|通过| R("原子切换 current.json")
  Q -->|失败| O("旧安装继续可用")
  class Q decision
```

</details>
<!-- /leximeet-diagram -->

词包仓库负责公共资源和参考安装工具。Desktop、Browser 各自负责把资源装入端侧可查询索引，并在**另一份业务库**保存遇见、笔记和学习事件。下载新词包不能顺便替换用户业务库。

## 模块怎样分工

| 入口                                                  | 输入与结果                                        | 阅读重点                                                            |
| ----------------------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------- |
| [builder.py](../leximeet_dictionary/builder.py)       | 锁定上游数据 → 基础词卡、来源审计、词形和概念索引 | `make_entry`、`stable_id`，主释义与回退字段分开                     |
| [learning.py](../leximeet_dictionary/learning.py)     | 词书、专业目录、助记 → 目录与成员关系             | `build_learning`，整词成员与具体义项成员分开                        |
| [entry_v2.py](../leximeet_dictionary/entry_v2.py)     | 基础词卡 + 同 ID 学习层 → 完整 v2 词卡            | `compose_entry`，保留已有字段；未完成能力使用空数组                 |
| [release_v3.py](../leximeet_dictionary/release_v3.py) | 固定旧版输入 → 五种组合、共享资产及清单           | `build_layered_release`、`validate_manifest`、深检                  |
| [release_v4.py](../leximeet_dictionary/release_v4.py) | 原词包、编辑读音与文本音素 → 全量带汉字读音的词卡 | `build_pronunciation_release`、逐词覆盖校验和旧资产复用 |
| [release_v5.py](../leximeet_dictionary/release_v5.py) | 0.0.4 词包、词条释义、例句和编辑题源 → Core 和 Lite 题库 | `build_practice_release`、`questions_for`、`validate_questions` |
| [install.py](../leximeet_dictionary/install.py)       | 清单 + 哈希缓存 → 本地索引和安装回执              | `plan_upgrade`、`download_assets`、`build_index`、`install_package` |
| [compressed.py](../leximeet_dictionary/compressed.py) | 压缩 JSONL → 流式记录                             | 消费端不必把整个词包读入内存                                        |
| [CLI 入口](../leximeet_dictionary/__main__.py)        | CLI 参数 → 对应构建、验证、安装函数               | 命令入口；正式参数以此处和 `--help` 为准                            |

0.0.3 重新使用已发布的词卡和录音，进行分层与压缩；日常修改安装器无需重建十万条录音。[构建指南](BUILD.md)将轻量测试、分层重建、早期底座重建分开说明。

## 身份与关联

`entry_id` 是真实的 UUID 字符串。基础构建器使用固定命名空间的 **UUID v5**：主词卡按上游稳定 ID 生成，补词按来源与词头生成。它不是安装时随机产生的 UUID。`compose_entry` 保留这个 ID，学习层和音频也按该 ID 关联。

`lookup_key` 是 NFC 规范化后大小写折叠的**查询键**。它方便找到 `the`、`The` 的候选，却不能代替词条身份。例如真正具有不同身份的 `May` 和 `may` 不能在建包时仅因查询键相同而合并。客户端应先查候选、确定真实 `entry_id`，再保存遇见关系。词形索引也可以将屈折变化关联到基础词，而不是新建一份用户词条。

<!-- leximeet-diagram: figure-ff21b6b9a3-02 -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/rendered/figure-ff21b6b9a3-02.dark.svg">
  <img src="diagrams/rendered/figure-ff21b6b9a3-02.light.svg" alt="本节流程与关系图，明暗主题自适应">
</picture>

<details>
<summary>查看和编辑 Mermaid 源码</summary>

[图源文件](diagrams/figure-ff21b6b9a3-02.mmd)

```mermaid
erDiagram
  ENTRY ||--o{ SENSE : "逐义解释"
  ENTRY ||--o{ FORM : "词形候选"
  ENTRY ||--o{ MEMBER : "参与目录"
  CATALOG ||--o{ MEMBER : "有序成员"
  ENTRY ||--o{ MNEMONIC : "来源明确的助记"
  ENTRY ||--o| AUDIO_INDEX : "按 ID 定位录音"
  ENTRY {
    string entry_id PK
    string headword
    string lookup_key
    string payload
  }
  MEMBER {
    string catalog_id FK
    string entry_id FK
    int position
    string sense_ids
  }
```

</details>
<!-- /leximeet-diagram -->

图表示资源关系，并不要求所有消费端复制 Python 安装器的 SQL 表。Browser 可使用 IndexedDB，Desktop 可使用 SQLite；稳定身份、字段语义、关系和缺失处理必须一致。公开词条引用与用户自建词引用的区别由连接/同步合同规定。

## 层、文件与组合

lite 包保留 23 个学习目录的完整成员和固定功能词，再按历史频率补入其他核心词；lite 入选词的词卡不会删掉义项或已有助记。core 在 lite 之上增加核心词卡差量；full-text 再增加非核心分片。音频是另一条可选分层链。

五种组合共享内容和哈希相同的分片。各组合的词条数、下载预算和大小由对应版本的 `release.json` 给出。[0.0.4 覆盖与接入](PACKAGES_0.0.4.md) · [分层协议](PACKAGES_0.0.3.md)

每个核心词条提供两道基础题，有合适的词形记录时附第三题。Full 独有词条如有可用中文释义则附一道辨义题，其余保留空数组。练习判分记录、FSRS 卡片、熟练度和提醒队列由应用的用户库保存。

## 安装失败为何不损坏旧版本

参考安装器先核验清单，逐片下载到临时文件；大小或 SHA-256 不符则删除**本次临时文件**，不替换有效缓存。全部资产准备好后，在安装暂存目录中生成 SQLite，检查词数、音频覆盖、目录外键和 `integrity_check`。

只有这些步骤完成后才写新版本目录、安装回执，再原子替换 `current.json`。旧版本目录继续保留。这解决“下载到一半断网”“空间不足”“索引构建失败”时的可用性；并不表示磁盘一定有足够空间，客户端仍需在安装前检查剩余空间及自身回收策略。

跨版本更新复用哈希相同的文件；不提供任意两版之间的二进制补丁。资产哈希用于完整性校验，不能单独证明下载清单的发布者身份；来源与发布信任仍由固定发布渠道和客户端策略保证。

## 验证和修改边界

- 改词条组装：验证基础字段保留、ID 不变、缺失学习层和来源字段。
- 改选词/分片：验证必选目录完整、差量无重复、预算、清单与深检一致。
- 改安装：验证损坏缓存重下、失败指针不变、外键和音频偏移正确。
- 改许可：源码许可与数据、录音来源许可分开，不能改写已有来源权利声明。

日常测试使用临时小样本。标签发布还会重建真实词包、审计每个原词条、验证安装和远端附件。完整输入、构建命令和发布范围见[来源锁](SOURCE_LOCK.md)、[构建说明](BUILD.md)和[0.0.4 发布记录](RELEASE_NOTES_0.0.4.md)。
