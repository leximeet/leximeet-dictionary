# 构建、校验与发布

## 0.0.5 离线词条题库

从官方 0.0.4 词包重建。以下命令可在仓库根目录用 fish、bash 或 zsh 执行。已有完整的 `dist/v0.0.4` 时可直接用作 `--base`。生成新版本时 `--out` 指向空目录。

```sh
python3 -m venv build/venv-v005
build/venv-v005/bin/python -m pip install -r requirements.txt
gh release download v0.0.4 --repo leximeet/leximeet-dictionary --dir downloads/v0.0.4 --pattern '*' --skip-existing
build/venv-v005/bin/python -m leximeet_dictionary package-build --base downloads/v0.0.4 --out dist/v0.0.5
build/venv-v005/bin/python -m leximeet_dictionary package-verify dist/v0.0.5 --deep
build/venv-v005/bin/python -m scripts.audit_practice --base downloads/v0.0.4 --release dist/v0.0.5
build/venv-v005/bin/python -m unittest discover -s tests -v
```

使用 Node.js 24 或更高版本，可运行 `node scripts/check_practice_client.mjs dist/v0.0.5` 验证 JavaScript 逐行解压、读取整张词卡及按选项 ID 判答。发行工作流也会运行这项检查。

构建器逐文件检查 0.0.4 的大小与哈希，核对编辑题源，再将练习写入三层词卡。审计会逐词对比旧字段，检查每道题的依据，并复核继承的录音、目录和许可。Lite 词卡采用 Zstandard 19 级压缩，两个 Lite 组合均低于 100 MB。[本地试做](PACKAGES_0.0.5.md#做一道题)

推送 `v0.0.5` 标签时，GitHub Actions 会从固定的 0.0.4 资产重建，核对发布清单的 SHA-256，并依次验证 Lite 有声、Core 文字和 Full 文字的离线判答。工作流核对 GitHub 每个附件的大小和摘要后发布。手动重跑读取同一标签。[发版工作流](../.github/workflows/packages-v0.0.5.yml) · [清单摘要](../sources/practice-release-v0.0.5.sha256)

## 0.0.4 汉字近似读音

在仓库根目录运行以下命令。Python 3.11+ 的虚拟环境可直接在 fish、zsh 和 bash 中调用。

```sh
python3 -m venv build/venv-v004
build/venv-v004/bin/python -m pip install -r requirements.txt
gh release download v0.0.3 --repo leximeet/leximeet-dictionary --dir downloads/v0.0.3 --pattern '*' --skip-existing
build/venv-v004/bin/python -m leximeet_dictionary package-build --base downloads/v0.0.3 --out dist/v0.0.4
build/venv-v004/bin/python -m leximeet_dictionary package-verify dist/v0.0.4 --deep
build/venv-v004/bin/python -m scripts.audit_pronunciation --base downloads/v0.0.3 --release dist/v0.0.4
build/venv-v004/bin/python -m unittest discover -s tests -v
```

构建器校验原版清单、每个输入分片、编辑读音与补充文本音素。Lite、Core 差量和 Full 差量的词卡按 Zstandard 16 级压缩。覆盖审计逐词与 0.0.3 对比原字段及 ID，并用同一份词表统计两榜高频词。在 GitHub 推送 `v0.0.4` 标签会触发构建、五种组合深检、覆盖审计和 Full 文字版离线安装查词。工作流核对所有附件的大小及 SHA-256 后公开发布。见[来源锁](../pronunciation-sources.lock.json)、[发布工作流](../.github/workflows/packages-v0.0.4.yml)和[本地查词](PACKAGES_0.0.4.md)。

仅在维护补充音素时需要 eSpeak NG 1.52.0 及 `en-us` 语言数据。可以将重建快照写入单独路径，再与仓库中的来源锁比较。此命令调用文字转音素接口。

```sh
build/venv-v004/bin/python -m scripts.prepare_pronunciation_phones --base downloads/v0.0.3 --out build/pronunciation-phones.jsonl.gz
```

## 0.0.3：从已发布数据生成分层词包

当前自动发版由 GitHub Actions 执行。推送到 main 或提交 PR 只运行轻量测试；推送 **v0.0.3 tag** 才自动生成并深检五种词包，验证真实 lite 安装，补齐草稿资产，核对 GitHub 大小和 SHA-256 后自动发布。手动 Run workflow 用于失败后重试，它始终读取固定 tag。工作流见 [packages-v0.0.3.yml](../.github/workflows/packages-v0.0.3.yml)。

v0.0.3 的[发版流水线](https://github.com/leximeet/leximeet-dictionary/actions/runs/36660279575)已成功，[正式 Release](https://github.com/leximeet/leximeet-dictionary/releases/tag/v0.0.3)有 34 个文件，全部大小与 SHA-256 已核对。使用词包可直接下载 Release，不需要在本地全量重建。

本地只需固定的 Python 压缩依赖，不需要重新下载上游源码或合成十万条录音。以下在仓库根目录执行，下载目录和输出目录应使用新的空路径。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v

gh release download v0.0.2 --repo leximeet/leximeet-dictionary \
  --dir downloads/v0.0.2 --pattern '*'
gh release download v0.0.1 --repo leximeet/leximeet-dictionary \
  --dir downloads/v0.0.1 --pattern full.entries.jsonl.gz
python -m leximeet_dictionary package-build \
  --base downloads/v0.0.2 --full downloads/v0.0.1/full.entries.jsonl.gz \
  --out dist/v0.0.3
python -m leximeet_dictionary package-verify dist/v0.0.3 --deep
```

构建器检查 [package-sources.lock.json](../package-sources.lock.json) 的输入哈希和压缩实现，实际测量词卡、录音和索引大小；两个 lite 包必须各自严格低于 100 MB。深检逐层检查词卡、目录引用、去重、录音偏移及逐词哈希。本地安装和升级命令见[词包接入](PACKAGES_0.0.3.md)。

v0.0.3 已发布，不要移动该 tag 或覆盖正式资产。后续版本在已验证的提交上创建新 tag，并配置对应的版本工作流；推送 main 本身不会发版。流水线中断后可重跑：草稿只补缺失或错误的资产；正式发布的资产不同则停止，不覆盖既有版本。

## GitHub 与 Gitee 的交付一致性

源码入口：[GitHub](https://github.com/leximeet/leximeet-dictionary) · [Gitee](https://gitee.com/leximeet/leximeet-dictionary)。两个平台平级；上面的 GitHub Actions 是当前已经配置的构建实现，不表示 Gitee 已有同样的流水线或发布附件。

- 发布前核对两端用于构建的提交及标签目标一致。Dictionary 沿用自己的版本节奏，现有 `v0.0.1`、`v0.0.2`、`v0.0.3` 不因应用发布 `1.0.0` 而重命名。
- 只构建一次经过验证的词包，向另一个平台提供同一份文件和 `release.json`；逐个核对文件名、字节数、SHA-256，不能各自重建后仍声称是同一发行物。
- 新下载入口完成验证后再更新接入文档。现有固定 GitHub 下载地址和来源锁继续有效；尚未上传的 Gitee 附件不能作为可用下载地址。
- 某个平台同步失败时记录缺失项并补齐，不移动已发布标签，不覆盖已发布文件。第三方上游来源仍使用各自原始地址与许可。

## 0.0.1：重建早期数据底座

构建脚本需要 Python 3.11+；批量音频还需要与 [audio-tools.lock.json](../audio-tools.lock.json) 一致的 eSpeak NG 1.52.0、opus-tools 0.2 / libopus 1.6.1。所有上游输入由 [sources.lock.json](../sources.lock.json) 固定哈希。本页的本地命令是故障排查和离线复核用；正式发版可交给手动 GitHub Action。命令在仓库根目录执行；`build/` 和 `dist/` 被 Git 忽略。构建器不会覆盖已有输出目录。

## 1. 固定词典底座

```bash
git submodule update --init upstream/ecdict upstream/cmudict
mkdir -p downloads/open-dictionary/v2.0 downloads/english-wordnet/2025
curl -fL 'https://github.com/ahpxex/open-dictionary/releases/download/v2.0/distribution.jsonl.gz' -o downloads/open-dictionary/v2.0/distribution.jsonl.gz
curl -fL 'https://github.com/ahpxex/open-dictionary/releases/download/v2.0/audit.jsonl.gz' -o downloads/open-dictionary/v2.0/audit.jsonl.gz
curl -fL 'https://en-word.net/static/english-wordnet-2025-json.zip' -o downloads/english-wordnet/2025/english-wordnet-2025-json.zip

python3 -m leximeet_dictionary build \
  --distribution downloads/open-dictionary/v2.0/distribution.jsonl.gz \
  --audit downloads/open-dictionary/v2.0/audit.jsonl.gz \
  --ecdict upstream/ecdict/ecdict.csv \
  --cmudict upstream/cmudict/cmudict.dict \
  --wordnet downloads/english-wordnet/2025/english-wordnet-2025-json.zip \
  --out build/base
python3 -m leximeet_dictionary verify build/base --deep
```

输入哈希不匹配即停止；不要用上游浮动的 latest 替换固定文件。`build/base/dictionary.sqlite` 可以立即用于开发查询，但可安装的 0.0.1 版本还必须完成下列逐词音频与发包。

## 2. 离线录音

436 条 Commons 真人录音在首次采集时已按 [audio.lock.json](../audio.lock.json) 核对作者、许可和文件哈希。固定录音快照随源码提供，避免 GitHub 共享出口一次请求数百个 Commons 文件而触发限流。安装时先核对快照整体哈希，再由构建器逐文件核对字节数、SHA-256 和固定署名；必要时可不传 `--source-dir` 单独进行在线复核，但在线复核可能收到 HTTP 429。

```bash
shasum -a 256 -c sources/commons-audio-v0.0.1.sha256
mkdir -p build/commons-audio
tar -xzf sources/commons-audio-v0.0.1.tar.gz -C build/commons-audio
python3 -m leximeet_dictionary audio-pack-locked \
  --db build/base/dictionary.sqlite --out build/base/audio \
  --audio-lock audio.lock.json --sources-lock sources.lock.json \
  --source-dir build/commons-audio
python3 -m leximeet_dictionary verify-audio build/base/audio
```

其余**核心词**在本地用锁定的 `en-us` 声线生成 Ogg Opus。macOS 可用 Homebrew 安装工具，但**先检查实际版本**；若版本与锁不符，应取得锁定版本，不要静默改锁。缺少核心词音频会使构建失败。重复执行 `offline-audio` 会校验并复用已生成文件，适合中断后续跑；试产用 `--max-entries` 的部分缓存不可发包。0.0.1 不要求非核心词随包音频。

```bash
espeak-ng --version
opusenc --version
python3 -m leximeet_dictionary offline-audio \
  --db build/base/dictionary.sqlite --human-dir build/base/audio \
  --out build/audio-cache --workers 8
```

`build/audio-cache/build-result.json` 的 `target_entries` 应为 117,902，`covered_core_entries` 应为 117,902，`complete` 必须为 `true`。缓存中保留每词 SHA-256、真人/合成类型及无法直接发声时的字符拼读标记。

## 3. 分片发包与全量校验

```bash
python3 -m leximeet_dictionary release-build \
  --source build/base --audio-cache build/audio-cache \
  --out dist/v0.0.1 --shard-mib 256
python3 -m leximeet_dictionary release-verify dist/v0.0.1 --edition core --deep
python3 -m leximeet_dictionary release-verify dist/v0.0.1 --edition full --deep
python3 -m leximeet_dictionary release-assemble dist/v0.0.1 --out /tmp/leximeet-dictionary.sqlite
python3 -m unittest discover -s tests -v
```

`dist/v0.0.1/release.json` 列出两个版本及每个下载资产的精确字节数与 SHA-256。完整版复用核心音频索引与分片，另外下载 `full.dictionary.sqlite.part-*`；客户端按 `sqlite.parts` 的顺序重组并核对整个 SQLite 哈希。`release-verify --deep` 逐条检查 JSONL、核心词音频、分片字节与重组后的 SQLite。抽听时可用 `release-audio --edition core --entry-id <词条 ID> --out /tmp/sample.ogg dist/v0.0.1` 从分片提取独立文件。

## 4. 在 GitHub Actions 构建并发布

v0.0.1 已由 [全量构建 Action](https://github.com/leximeet/leximeet-dictionary/actions/runs/36463973300) 验证并在 [Release](https://github.com/leximeet/leximeet-dictionary/releases/tag/v0.0.1) 发布。下列命令保留为首次发布流程参考；已有 tag 或 Release 不应照搬重推：

```bash
git push origin main
git push origin v0.0.1
```

等待 `Dictionary tests` 通过，再在 GitHub 仓库的 **Actions → Build 0.0.1 dictionary draft → Run workflow** 中选 `main` 手动运行。工作流从远端 `v0.0.1` tag 检出源码，下载并按哈希验证固定数据，从固定快照逐条核验 436 条真人录音，生成所有核心词音频，构建 `core` 和 `full`，深检两个词包，最后上传 `release.json` 与全部分片到 **草稿 Release**。它不会推送代码、打 tag 或正式发布。维护者检查运行日志、草稿资产与抽样音质后，在 GitHub 页面发布草稿。其他项目应使用已发布版本的固定下载地址。

这条流水线使用标准 `macos-15-intel` 运行器，受 GitHub 单次任务 6 小时和运行器磁盘限制；音频工具版本若与 `audio-tools.lock.json` 不同会立即停止，不会悄悄换声线。**每次修改工作流后仍须以对应 commit 的远端运行结果为准。**失败时可以用本页 1–3 节在本地构建并复核，排查原因后重新运行；已有草稿 Release 不会被自动覆盖。

不要把约 1.74 GB 的完整版放进 Actions artifact：GitHub Free 组织的 artifact 存储额度为 500 MB，而 [Release](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) 单文件上限 2 GiB、总量没有相同限制。本项目按不超过 256 MiB 切分大文件。正式发布后，端侧按 [客户端接入协议](CLIENT_CONTRACT.md) 获取固定版本的 `release.json`，以其中的哈希和大小为准。需要手动上传本地已核验词包时，可参考 [GitHub CLI `gh release create`](https://cli.github.com/manual/gh_release_create)；这只是流水线失败时的备选路径。
