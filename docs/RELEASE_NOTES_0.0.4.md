# LexiMeet Dictionary 0.0.4

五种离线词包的每个单词和短语都可以照着汉字试读。例如 hello 读「哈·**喽**」，boarding pass 读「**博尔**·丁·帕斯」。中点分节，加粗的一拍重读。

- Lite 覆盖 26,417 条，Core 覆盖 117,902 条，Full 覆盖 811,092 条。Core 和 Full 收齐两份历史词频排名任一榜前 5,000 的全部 5,566 条，Lite 收录其中 5,532 条。
- 109 个常用词和短语提供逐词编写的提示。ship 和 sheep 同样近似「诗普」，可按提示区分元音的舌位与长短。read、record 等词也给出了常见变读。
- 新字段 `learning.pronunciation_hint_zh` 包含汉字、主重音位置、来源和可选跟读说明。显示时可按中点逐节突出重音。
- 0.0.3 的词表、词条 ID 和五种安装组合都可继续使用。两个 Lite 组合仍在 100 MB 下载预算内。每个组合的覆盖数、字节数及文件哈希见本版 `release.json`。

字段说明和真实示例见[词包与接入](https://github.com/leximeet/leximeet-dictionary/blob/v0.0.4/docs/PACKAGES_0.0.4.md)。
