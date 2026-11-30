// 用桌面端和插件端可使用的 JavaScript 验证完整词卡、选项 ID 与中文解析。
import assert from "node:assert/strict";
import { createReadStream } from "node:fs";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { createZstdDecompress } from "node:zlib";

const root = process.argv[2];
if (!root) throw new Error("请提供 0.0.5 词包目录");
const manifest = JSON.parse(await readFile(join(root, "release.json"), "utf8"));
assert.equal(manifest.dictionary_version, "0.0.5");

for (const [name, layer] of Object.entries(manifest.layers)) {
  if (layer.kind !== "entries") continue;
  let words = 0, covered = 0, questions = 0;
  for (const asset of layer.assets) {
    const stream = createReadStream(join(root, asset)).pipe(createZstdDecompress());
    const lines = createInterface({ input: stream, crlfDelay: Infinity });
    let lineNumber = 0;
    for await (const line of lines) {
      lineNumber++;
      let entry;
      try {
        entry = JSON.parse(line);
      } catch (cause) {
        throw new Error(`${asset} 第 ${lineNumber} 行无法作为完整词卡读取`, { cause });
      }
      const items = entry.learning.practice.questions;
      words++;
      if (items.length > 0) covered++;
      for (const item of items) {
        // 客户端可以重排显示顺序，判答只依赖选项 ID。
        const choices = [...item.choices].reverse();
        assert.equal(new Set(choices.map(choice => choice.id)).size, 4);
        const correct = choices.filter(choice => item.answer.choice_ids.includes(choice.id));
        assert.equal(correct.length, 1);
        assert.equal(correct[0].text, item.answer.text);
        assert.ok(item.answer.explanation_zh.trim());
        questions++;
      }
    }
  }
  assert.equal(words, layer.entry_count);
  assert.equal(covered, layer.practice_covered_entry_count);
  assert.equal(questions, layer.practice_question_count);
  console.log(`${name}：${words} 个词条，${covered} 个有题，${questions} 道题通过 JavaScript 校验`);
}
