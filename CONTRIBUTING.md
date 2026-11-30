# 参与贡献

欢迎修正词义、来源、发音或构建脚本。词典数据变更请同时给出**词头、`entry_id`、原字段、建议内容和可核查来源**；发音问题请说明音频索引中的 `kind`、`style` 与问题词。不要直接修改生成的 `build/`、`dist/` 文件。

代码改动保持简单、附中文注释，并运行 `python3 -m unittest discover -s tests -v`。影响词包格式时同步更新 [客户端协议](docs/CLIENT_CONTRACT.md)、[构建说明](docs/BUILD.md)与 [CHANGELOG.md](CHANGELOG.md)。新数据源应先记录固定版本、文件哈希、许可与逐字段用途，再进入构建器。

公开问题和合并请求可提交到 [GitHub](https://github.com/leximeet/leximeet-dictionary) 或 [Gitee](https://gitee.com/leximeet/leximeet-dictionary)，两个平台平级。选择一个入口即可；如已在另一平台讨论，请贴出链接，避免重复处理。安全漏洞请按 [SECURITY.md](SECURITY.md) 私下报告。

贡献以 `main` 为目标，提供复现和本地测试结果。维护者先整合来自两端的修改，再将同一提交同步到两个仓库；不能用一端旧历史覆盖另一端新贡献。现有 GitHub Actions 只报告 GitHub 上运行的检查，Gitee 的检查状态须单独确认。

反馈汉字近似读音时，请给出原提示、建议汉字、重读位置，以及所依据的英语读音。逐词校订保存在编辑表中，自动采用词卡音标时可用 `pronunciation_index` 定位原始读音。见[编辑表](editorial/pronunciation-zh.jsonl)和[字段示例](docs/PACKAGES_0.0.4.md)。

反馈练习题时，请附词包版本、词头和 `question_id`。如果有多个选项都能成立，请说明各自适用的语境。修改编辑语境题后，同步来源锁中的文件哈希，可运行 `scripts.audit_practice` 与上一版对照核验。[编辑题源](editorial/practice-cloze.jsonl) · [字段与样题](docs/PACKAGES_0.0.5.md)
