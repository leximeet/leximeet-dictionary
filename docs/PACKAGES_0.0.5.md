# 0.0.5 离线词条题库

Lite 和 Core 每个词条有两至三道四选一模拟题。先认词义，再做语境填空或根据释义选词。有合适词形依据的词条还有第三题，例如辨认 write 的过去式，或判断 child 与 children 的语法关系。Full 的扩展词有可用的中文释义时也提供辨义题。

| 组合 | 词条 | 有题词条 | 题量 | 完整下载字节数 |
| --- | ---: | ---: | ---: | ---: |
| `lite-text` | 26,417 | 26,417 | 65,662 | 41,798,267 |
| `lite-audio` | 26,417 | 26,417 | 65,662 | 95,905,489 |
| `core-text` | 117,902 | 117,902 | 258,855 | 100,001,821 |
| `core-audio` | 117,902 | 117,902 | 258,855 | 347,729,098 |
| `full-text` | 811,092 | 800,355 | 941,308 | 179,140,517 |

Core 包含 Lite。Full 在核心题库之上，为另 682,453 个扩展词各提供一道辨义题。其余 10,737 个扩展词因缺少合适的中文释义而保留空数组。所有词条均可查询 0.0.4 加入的汉字近似读音。

## 做一道题

在仓库根目录，使用本地的 `dist/v0.0.5` 安装 Lite 文字包。首次准备 Python 环境或重建词包见[构建说明](BUILD.md)。

```sh
build/venv-v005/bin/python -m leximeet_dictionary package-install dist/v0.0.5 --edition lite-text --source dist/v0.0.5 --cache build/v005-cache --out build/v005-installed-lite
build/venv-v005/bin/python -m leximeet_dictionary quiz --installed build/v005-installed-lite cancel --question 2
```

> The customer no longer wants the order. Please ____ it and refund the payment.
>
> A. cancel　 B. confirm　 C. ship　 D. renew

用同一个题号提交选项。程序返回 `correct`、正确选项和解析。`--question` 从 1 开始计数，默认取第一题。

```sh
build/venv-v005/bin/python -m leximeet_dictionary quiz --installed build/v005-installed-lite cancel --question 2 --answer A
```

## 词卡字段

从 `learning.practice.questions[]` 读取。下例是词包内 `cancel` 的第二题。

```json
{
  "question_id": "4daf19b0-6591-50ed-a7cd-53f81b0deb2c:context_cloze",
  "kind": "context_cloze",
  "prompt": "The customer no longer wants the order. Please ____ it and refund the payment.",
  "choices": [
    {"id": "A", "text": "cancel"},
    {"id": "B", "text": "confirm"},
    {"id": "C", "text": "ship"},
    {"id": "D", "text": "renew"}
  ],
  "answer": {
    "choice_ids": ["A"],
    "text": "cancel",
    "explanation_zh": "顾客已经不想要这份订单，并要求退款，所以要取消订单。confirm 是确认，ship 是发货，renew 是续订。"
  },
  "source": "leximeet:practice-editorial-v1",
  "review_status": "unreviewed",
  "provenance": {"field": "editorial"}
}
```

答题前展示 `prompt` 和 `choices`。用户点击某项后，将其 `id` 与 `answer.choice_ids[0]` 比较，再显示 `answer.text` 和 `answer.explanation_zh`。打乱显示顺序时保留每个选项原有的 ID。同一发行包的各组合共享词条、题号和答案。作答记录可按清单 SHA-256 和 `question_id` 存入用户库，这也能区分早期的本地试用包。

| `kind` | 练什么 | Lite 题量 | Core 题量 |
| --- | --- | ---: | ---: |
| `meaning_choice` | 看英文词头选中文释义 | 26,415 | 117,855 |
| `context_cloze` | 根据句意选择能填入空格的英文词 | 18,682 | 70,074 |
| `word_choice` | 从中文释义或英文参见项反选词头 | 7,735 | 47,828 |
| `reference_choice` | 为仅有英文参见或缩写展开的词条选择对应英文名称 | 2 | 47 |
| `form_choice` | 从同词的变化中选正确拼写，或判断给出的变化属于哪种词形 | 12,828 | 23,051 |

## 桌面端与插件端接入

固定下载 `v0.0.5/release.json`，验对清单摘要，再按所选组合的 `editions[edition].assets` 获取资产，逐个核对 `bytes` 和 `sha256`。浏览器插件可从 `lite-text` 开始，桌面端可选择 `core-text` 或 `full-text`。已有需要离线录音的安装可选择对应的有声组合。[固定清单](https://github.com/leximeet/leximeet-dictionary/releases/download/v0.0.5/release.json) · [清单 SHA-256](../sources/practice-release-v0.0.5.sha256)

将 `entry_layers` 指向的 Zstandard JSONL 分片逐行读入本地索引，保留每条记录的 `entry_id` 与 `learning.practice.questions`。0.0.5 会转义例句里的 Unicode 行分隔符，每行就是一个完整词条，JSON 解码后能取回原文。桌面端可从 SQLite 取词卡，插件可从本地词条分片取词卡。两端都按实际数组长度显示题数，空数组可隐藏练习入口。下面的判答函数可直接用于两端的 JavaScript。

```js
function grade(question, selectedId) {
  if (!question?.choices.some(choice => choice.id === selectedId)) return null
  return {
    correct: question.answer.choice_ids.includes(selectedId),
    answer: question.answer.text,
    explanation: question.answer.explanation_zh
  }
}
```

引用旧词包的客户端升级时，按同一版本一起更新下载地址、清单摘要及本地派生索引。各组合的总题量在 `practice_question_count`，有题词条数在 `practice_covered_entry_count`。公开 0.0.5 的 `practice_revision` 为 2。

## 来源与校验

规则题的 `source` 为 `leximeet:practice-rules-v1`。`provenance.field` 标明出题依据。词义来自 `senses.short_gloss`、`senses.learner_explanation_zh` 或 `ecdict.zh_fallback`。三个旧中文释义残缺或不准确的词条使用同卡 `ecdict.en_fallback` 的中文译文。例句题使用 `senses.examples`，通过 `sense_id` 和从 0 开始的 `example_index` 可找到原句。

词形题引用同条 `ecdict.source_fields.exchange`，其 `provenance.exchange_code` 标明过去式、分词、复数或比较等级等变化。`forms[]` 中同样适用的拼写会从干扰项中排除。Full 补充题会跳过空释义、纯类别标签、词头自指和已识别的占位译文。

三种词量档共用 100 道专门编写的常见用法题，题源为 `leximeet:practice-editorial-v1`。两种题源均表示词遇模拟练习，`review_status: unreviewed` 表示尚待逐题人工复核。[编辑题源](../editorial/practice-cloze.jsonl) · [来源锁](../practice-sources.lock.json)

字段设计参考了 kajweb/dict 的逐词测试示例。词遇使用本版词条、已有例句和独立编写的题面生成自己的题库。随包提供原词库的来源与许可。[参考项目的测试示例](https://github.com/kajweb/dict#-json-格式说明) · [数据许可](../DATA-LICENSE.md)

清单按词卡层和安装组合分别给出 `practice_covered_entry_count` 与 `practice_question_count`。深检验证四个选项各不相同、正确项唯一、答案文本一致，以及例句可追溯。旧词包或空题目数组可在客户端显示「暂无练习题」。[词卡 Schema](../schemas/leximeet.entry.v2.schema.json)
