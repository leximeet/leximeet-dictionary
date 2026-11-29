# 0.0.4 汉字近似读音

即使还不会音标，也可以先照着汉字模仿英语单词。中点分隔要连起来读的音节，每段读一拍。加粗的一段读得更响、更清楚。汉字取普通话近似音，声调不用照搬。碰到齿间音、卷舌或辅音收尾，按词条的跟读提示调整口形。

| 单词 | 照着念 | 跟读 |
| --- | --- | --- |
| hello | 哈·**喽** | 第一节带过，把「喽」读响。 |
| apple | **艾**·普尔 | 第一节张大嘴短读，第二节轻轻收住。 |
| computer | 克姆·**皮尤**·特儿 | 「皮尤」两个字连成一拍。 |
| trajectory | 吹·**杰克**·特·瑞 | 「吹」轻读，重音落在「杰」，「克」只做收尾。 |
| ship / sheep | **诗普** / **诗普** | ship 的元音短而松。sheep 的舌位更靠前、靠高，把「衣」拉长再闭唇。 |
| boarding pass | **博尔**·丁·帕斯 | 「丁」收后鼻音，接着把 pass 的嘴张开，末尾轻轻吹气。 |

## 覆盖哪些词

| 词表 | 有汉字读音的词条 / 全部词条 | 收录的两榜前 5,000 高频词条 |
| --- | ---: | ---: |
| Lite | 26,417 / 26,417 | 5,532 / 5,566 |
| Core（含 Lite） | 117,902 / 117,902 | 5,566 / 5,566 |
| Full（含 Core） | 811,092 / 811,092 | 5,566 / 5,566 |

高频范围取本词库 ECDICT 的 `bnc` 和 `frq` 两份历史词频排名，任一榜排名在 1 至 5,000 即计入，同一词条只计一次。Full 额外收录的 693,190 条也都有读音，包括 boarding pass、washing machine 和 parking lot 等生活短语。五种安装组合均可离线查阅，精确下载大小见本版 `release.json`。

## 客户端怎么显示

读 `learning.pronunciation_hint_zh`。以下对象取自 trajectory 的词卡。

```json
{
  "text": "吹·杰克·特·瑞",
  "stress": [2],
  "source": "editorial",
  "tip": "“吹”轻读，重音落在“杰”，“克”轻收。"
}
```

| 字段 | 用法 |
| --- | --- |
| `text` | 可直接展示的简体汉字。按 `·` 拆分音节，一节可有多个字。 |
| `stress` | 主重音音节序号，从 1 开始。短语可有多个，空数组表示无标示的主重音。 |
| `tip` | 可选的中文跟读指导。用于口形、轻读、收尾或常见变读。 |
| `source` | `editorial` 为词遇逐词编写，`cmudict` 为 CMUdict 音素，`dictionary-ipa` 为原词卡 IPA，`ecdict` 为 ECDICT 旧音标，`espeak-ng` 为文本规则推读，`spelling` 为字符英文名称。 |
| `pronunciation_index` | 两种直接取自 `pronunciations` 的来源提供从 0 开始的下标，可追溯到原始音标和口音。 |

每个词头给出一种入门读法。原词卡的 IPA、词性、英美变体和其他读音继续通过 `pronunciations` 查询。对于带词典读音的词，构建器优先取 CMUdict，多读音时参考主词卡 IPA。缺少可用词典读音时才使用固定的补充文本音素。自动转写的汉字可能与母语发音有出入，尤其是人名、缩写、连缀辅音和短语。

0.0.4 的每张词卡都有此字段。兼容旧版词包的客户端可在字段缺失时省略这一行。清单 `editions[组合].pronunciation_hint_covered_entry_count` 给出该组合的覆盖数。词条 ID、五种组合及原字段沿用 0.0.3。协议为 `leximeet.release.v3` 与 `leximeet.entry.v2`，三个词卡层均在清单声明 `compression_level`。

## 本地安装与查词

在仓库根目录准备好 `dist/v0.0.4` 后，使用参考安装器安装文字版。

```sh
build/venv-v004/bin/python -m leximeet_dictionary package-install dist/v0.0.4 --edition core-text --source dist/v0.0.4 --cache build/v004-cache --out build/installed
```

查询时使用同一个安装目录即可看到当前版本。命令行用「【】」标出重读的一拍。普通 `lookup` 同时提供原音标以及含来源的完整 JSON 词卡。

```sh
build/venv-v004/bin/python -m leximeet_dictionary lookup --installed build/installed --pronunciation-zh trajectory
```

```text
trajectory　吹·【杰克】·特·瑞
“吹”轻读，重音落在“杰”，“克”轻收。
```

本地重建方法见[构建说明](BUILD.md)。已有 0.0.3 客户端的基础分层协议见[原版接入说明](PACKAGES_0.0.3.md)。

要查生活短语，可安装 Full 文字版并用引号传入整条短语。

```sh
build/venv-v004/bin/python -m leximeet_dictionary package-install dist/v0.0.4 --edition full-text --source dist/v0.0.4 --cache build/v004-cache --out build/installed-full
build/venv-v004/bin/python -m leximeet_dictionary lookup --installed build/installed-full --pronunciation-zh "boarding pass"
```
