"""生成与词条绑定的离线模拟题。选项、正确项和解析随词卡交付。"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .practice_forms import form_exercise

VERSION = "0.0.5"
COVERED = "practice_covered_entry_count"
QUESTION_COUNT = "practice_question_count"
CORE_LAYERS = ("lite-entries", "core-entries")
PRACTICE_REVISION = 2  # 首次公开的题库，包括词形与 Full 补充题。早期本地包没有此字段。
LITE_COMPRESSION_LEVEL = 19  # 保留全部 Lite 词条，同时满足有声版的下载预算。
EDITORIAL_FILE = Path(__file__).resolve().parent.parent / "editorial/practice-cloze.jsonl"
RULE_SOURCE = "leximeet:practice-rules-v1"
EDITOR_SOURCE = "leximeet:practice-editorial-v1"
LETTERS = ("A", "B", "C", "D")
BLANK = "____"

_HAN = re.compile(r"[一-鿿]")
_LEADING_LABELS = re.compile(r"^(?:(?:\[[^\[\]]+\]|【[^【】]+】)\s*)+")
_PARTS = re.compile(r"[,，;；、/（）()\[\]\n]+")
_POS = re.compile(r"^\s*(n|vt|vi|v|adj|a|adv|ad|prep|conj|pron|int|interj|num|art|abbr|pl)\.\s*", re.I)
_POS_NAMES = {"n": "noun", "vt": "verb", "vi": "verb", "v": "verb", "a": "adj",
              "ad": "adv", "int": "intj", "interj": "intj", "art": "article"}
_PRIORITY = {"core": 0, "common": 1, "rare": 2}
# 原词典还收录姓氏、缩写等义项。入门题先选这些高频同形词的常用词性。
_PREFERRED_POS = {word: pos for pos, words in {
    "article": "a an the",
    "conj": "and or if although because but lest nor though unless whether while",
    "pron": "it I he she they you we me us them him her who what which",
    "prep": "of in to at on for from by with into before after",
    "det": "this that my your his its their our",
    "verb": "be do can am is have will would may must could should cancel go make read",
}.items() for word in words.split()}
# 这些旧中文字段只有词根释义或存在残缺。同一词卡的英文原义可核实词性和语义。
_ENGLISH_CLUES = {
    "leftfield": ("n the piece of ground in the outfield on the catcher's left", "棒球场的左外野", "noun"),
    "mustached": ("s having a moustache", "留着小胡子的", "adj"),
    "satiated": ("a supplied (especially fed) to satisfaction", "已得到满足的；已饱足的", "adj"),
}


def _key(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _seed(value: str) -> int:
    # Python 的内置 hash 会随进程变化。固定摘要让相同词包可逐字节重建。
    return int.from_bytes(hashlib.sha256(value.encode()).digest()[:8], "big")


def _term(word: str) -> re.Pattern:
    # 中文紧邻英文时也能识别词界，cat 不会匹配到 educate 或 cats。
    return re.compile(r"(?<![a-zA-Z0-9])" + re.escape(word) + r"(?![a-zA-Z0-9])", re.I)


@dataclass
class Clue:
    text: str
    pos: str
    sense: dict | None = None
    reference: bool = False
    field: str = "ecdict.zh_fallback"

    def evidence(self) -> dict:
        proof = {"field": self.field}
        if self.sense is not None:
            proof["sense_id"] = self.sense["sense_id"]
        return proof


def _legacy_lines(entry: dict) -> list[str]:
    raw = entry["ecdict"].get("zh_fallback") or ""
    return raw.replace("\\r", "").replace("\\n", "\n").splitlines()


def _phrases(value: str):
    """外层逗号和分号分义，括号内的地名、年代与缩写展开保持完整。"""
    start = depth = 0
    for i, char in enumerate(value):
        if char in "(（[【":
            depth += 1
        elif char in ")）]】":
            depth = max(0, depth - 1)
        elif depth == 0 and char in ",，;；":
            yield value[start:i].strip()
            start = i + 1
    yield value[start:].strip()


def _find_clue(entry: dict) -> Clue | None:
    """优先取核心义项的简明中文释义。少数缩写、异拼只有英文参见词，单独出题。"""
    word = entry["headword"]
    if correction := _ENGLISH_CLUES.get(word):
        english, translated, pos = correction
        original = (entry["ecdict"].get("en_fallback") or "").replace("\\n", "\n").splitlines()
        if english in original:
            return Clue(translated, pos, field="ecdict.en_fallback")
    senses = sorted(entry["senses"], key=lambda s: (
        _PRIORITY.get(s.get("priority"), 3), s.get("pos") == "name" and word.islower(),
        s.get("display_order", 0)))
    preferred = _PREFERRED_POS.get(word)
    legacy, preferred_terms, reference = [], set(), None
    for line in _legacy_lines(entry):
        match = _POS.match(line)
        pos = match[1].lower() if match else ""
        value = (line[match.end():] if match else line).strip()
        pos = _POS_NAMES.get(pos, pos)
        # ECDICT 的长串释义按原分隔符取首个有中文的短项，保留原有领域标签。
        # 单独出现的「[美国英语]」「[宗教]」是标签，要继续找同一行或下一行的实义。
        parts = [part for part in _phrases(value) if _HAN.search(_LEADING_LABELS.sub("", part))]
        if parts:
            legacy.append(Clue(parts[0], pos))
            if pos == preferred:
                preferred_terms.update(parts)
        unlabelled = _LEADING_LABELS.sub("", value).strip()
        if unlabelled and not _HAN.search(unlabelled) and reference is None:
            # 标签后的英文可能是参见词，例如 gie 的「[苏]=give」。
            target = re.sub(r"^[^=＝]*[=＝]\s*", "", unlabelled).strip()
            reference = Clue(target, "abbreviation" if pos == "abbr" else "cross-reference", reference=True)
    available = []
    for sense in senses:
        pos = sense.get("pos", "")
        if _HAN.search(gloss := (sense.get("short_gloss") or "").strip()):
            available.append(Clue(gloss, pos, sense, field="senses.short_gloss"))
        elif pos == preferred and _HAN.search(explanation := (sense.get("learner_explanation_zh") or "")):
            available.append(Clue(explanation, pos, sense, field="senses.learner_explanation_zh"))
    if preferred:
        matching = [c for c in available if c.pos == preferred]
        if matching:
            # 词性、义项优先级相同，再用同版 ECDICT 对照。比如 do 首选“做；执行”。
            return min(matching, key=lambda c: (_PRIORITY.get(c.sense.get("priority"), 3),
                       not any(p.strip() in preferred_terms for p in _PARTS.split(c.text))))
        for c in legacy:
            if c.pos == preferred:
                return c
    if available:
        return available[0]
    if legacy:
        return legacy[0]
    return reference


def select_clue(entry: dict) -> Clue:
    if clue := _find_clue(entry):
        return clue
    word = entry["headword"]
    raise ValueError(f"词卡缺少可用于出题的释义或参见词：{word}")


def supplemental_clue(entry: dict) -> Clue | None:
    """Full 补词只考可辨认的中文实义，跳过空释义、占位词及直接包含词头的提示。"""
    clue = _find_clue(entry)
    if not clue or clue.reference:
        return None
    if clue.text.startswith("un. "):
        # 老词表有 un. 词性占位符，保留后面真正的中文释义。
        clue = Clue(clue.text[4:].strip(), clue.pos, clue.sense, field=clue.field)
    body = _LEADING_LABELS.sub("", clue.text).strip(" （）()。.")
    if (len(body) > 96 or not _HAN.search(body)
            or body in {"人名", "地名", "姓氏", "男子名", "女子名", "男名", "女名", "音译", "网络",
                        "无释义", "暂无释义", "同上", "见上", "缩写", "略语", "复数", "变形", "属", "科"}
            # 上游网络释义把许多不同的拉丁科名重复翻成同一个占位词。
            or clue.text in {"[网络] 家id科", "[网络] 家蚕科"}
            or (_key(entry["headword"]) in _key(body) and _term(entry["headword"]).search(body))):
        return None
    return clue


def _meanings(entry: dict) -> frozenset[str]:
    values = [s.get("short_gloss") or "" for s in entry["senses"]] + _legacy_lines(entry)
    return frozenset(_key(part) for value in values for part in _PARTS.split(_POS.sub("", value))
                     if part.strip())


def _related(left: str, right: str) -> bool:
    # 排除相同释义和「河岸 / 河岸边」等包含关系；英文参见词也按归一化文本比较。
    return left in right or right in left


@dataclass
class Candidate:
    word: str
    gloss: str
    pos: str
    meanings: frozenset[str]


class ChoicePool:
    """从同版 Lite 词表选常用备选词，所有安装组合都能离线显示相同的选项。"""

    def __init__(self, entries, core_extra=()):
        self.by_pos = defaultdict(list)
        self.all = []
        self.references = []
        for entry in entries:
            self._add_reference(entry)
            word = entry["headword"]
            ranks = entry["ecdict"]["frequency_ranks"]
            if (not re.fullmatch("[a-z]{2,18}", word)
                    or min((r for r in ranks.values() if r > 0), default=10001) > 10000):
                continue
            clue = select_clue(entry)
            if not 2 <= len(clue.text) <= 12 or not re.fullmatch(r"[一-鿿]+", clue.text):
                continue
            self.all.append(Candidate(word, clue.text, clue.pos, _meanings(entry)))
        for entry in core_extra:
            self._add_reference(entry)
        self.all.sort(key=lambda c: (_seed(c.word), c.word))
        self.references.sort(key=lambda c: (_seed(c.word), c.word))
        for c in self.all + self.references:
            self.by_pos[c.pos].append(c)

    def _add_reference(self, entry: dict) -> None:
        raw = entry["ecdict"].get("zh_fallback") or ""
        if raw and not _HAN.search(_LEADING_LABELS.sub("", _POS.sub("", raw.strip()))):
            clue = select_clue(entry)
            if clue.reference:
                self.references.append(Candidate(entry["headword"], clue.text, clue.pos, frozenset([_key(clue.text)])))

    def distractors(self, entry: dict, clue: Clue, kind: str) -> list[str]:
        seed = _seed(entry["entry_id"] + kind)
        right_gloss = _key(clue.text)
        meanings = _meanings(entry) | {right_gloss}
        forms = {_key(entry["headword"]), *(_key(f["text"]) for f in entry.get("forms", []))}
        chosen, used_values, used_glosses = [], set(), set()
        # 极小构建样本也能生成完整四选一。正式词包优先使用同词性的真实 Lite 词。
        for pool in (self.by_pos[clue.pos], self.references if clue.reference else (), self.all, _RESERVE):
            for i in range(len(pool)):
                c = pool[(seed + i) % len(pool)]
                reference_option = kind == "reference_choice" and c.pos in ("abbreviation", "cross-reference")
                value = c.gloss if kind == "meaning_choice" or reference_option else c.word
                gloss_key, value_key = _key(c.gloss), _key(value)
                if (_key(c.word) in forms or _key(c.word) == right_gloss
                        or value_key in used_values or gloss_key in used_glosses
                        or any(_related(gloss_key, m) for m in meanings)
                        or any(_related(right_gloss, m) for m in c.meanings)):
                    continue
                chosen.append(value)
                used_values.add(value_key)
                used_glosses.add(gloss_key)
                if len(chosen) == 3:
                    return chosen
        raise ValueError(f"找不到三个互异的干扰项：{entry['headword']}")


_RESERVE = [Candidate(w, g, "noun", frozenset([g])) for w, g in (
    ("pencil", "铅笔"), ("river", "河流"), ("spoon", "勺子"), ("lantern", "灯笼"),
    ("bridge", "桥梁"), ("island", "岛屿"), ("pillow", "枕头"), ("candle", "蜡烛"))]


def masked_sentence(sentence: str, word: str) -> str | None:
    if BLANK in sentence:
        return None
    masked, count = _term(word).subn(BLANK, sentence)
    return masked if count == 1 else None


def read_editorial(path: Path = EDITORIAL_FILE) -> dict:
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        word = row["headword"]
        options = [word, *row["distractors"]]
        if (word in result or not masked_sentence(row["sentence"], word)
                or len(options) != 4 or len({_key(x) for x in options if x.strip()}) != 4
                or not _HAN.search(row["explanation_zh"])):
            raise ValueError(f"编辑语境题无效：{word}")
        result[word] = row
    return result


def _example(entry: dict, clue: Clue):
    """只挖掉所选义项例句中唯一一次完整词头，保留原句、原释义与来源定位。"""
    word = entry["headword"]
    if not clue.sense or not re.fullmatch(r"[A-Za-z]+(?:[ '-][A-Za-z]+)*", word):
        return None
    for i, ex in enumerate(clue.sense.get("examples", [])):
        sentence = ex.get("text") or ""
        if 14 <= len(sentence) <= 170 and "\n" not in sentence and len(sentence.split()) >= 4:
            prompt = masked_sentence(sentence, word)
            if prompt:
                cue = ex.get("translation") or clue.text
                # 双语例句有时在译文中直接写出英文答案。试题只展示没有泄题的线索。
                if _HAN.search(cue) and len(cue) <= 110 and not _term(word).search(cue):
                    prompt += "\n" + cue
                return prompt, i, sentence
    return None


def _question(entry: dict, kind: str, prompt: str, right: str, others: list[str],
              explanation: str, evidence: dict, source: str = RULE_SOURCE) -> dict:
    qid = f"{entry['entry_id']}:{kind}"
    position = _seed(qid) % 4
    options = list(others)
    options.insert(position, right)
    return {
        "question_id": qid, "kind": kind, "prompt": prompt,
        "choices": [{"id": letter, "text": text} for letter, text in zip(LETTERS, options, strict=True)],
        "answer": {"choice_ids": [LETTERS[position]], "text": right, "explanation_zh": explanation},
        "source": source, "review_status": "unreviewed", "provenance": evidence,
    }


def _form_question(entry: dict) -> dict | None:
    exercise = form_exercise(entry, _seed(entry["entry_id"]))
    if exercise:
        return _question(entry, "form_choice", exercise.prompt, exercise.answer, exercise.others,
                         exercise.explanation, exercise.proof)
    return None


def questions_for(entry: dict, pool: ChoicePool, editorial: dict, *, supplemental: bool = False) -> list[dict]:
    word = entry["headword"]
    clue = supplemental_clue(entry) if supplemental else select_clue(entry)
    if clue is None:
        return []
    evidence = clue.evidence()
    if clue.reference:
        kind = "reference_choice"
        prompt = f"词典中「{word}」对应哪个英文名称或参见词？"
        explanation = f"词条将 {word} 指向 {clue.text}。"
    else:
        kind = "meaning_choice"
        prompt = f"「{word}」的哪一项释义正确？"
        explanation = f"在本词条中，{word} 表示「{clue.text}」。"
    first = _question(entry, kind, prompt, clue.text,
                      pool.distractors(entry, clue, kind),
                      explanation, evidence)
    if supplemental:
        return [first]
    if row := editorial.get(word):
        second = _question(entry, "context_cloze", masked_sentence(row["sentence"], word),
                           word, row["distractors"], row["explanation_zh"],
                           {"field": "editorial"}, EDITOR_SOURCE)
    else:
        example = _example(entry, clue)
        if example:
            prompt, index, sentence = example
            kind = "context_cloze"
            explanation = f"填入 {word}，这里表示「{clue.text}」。原句：{sentence}"
            evidence = {"field": "senses.examples", "sense_id": clue.sense["sense_id"], "example_index": index}
        else:
            kind = "word_choice"
            cue = _term(word).sub("该词", clue.text)
            prompt = (f"哪个词头的英文参见项是「{cue}」？" if clue.reference
                      else f"哪一个英语词条有「{cue}」这个释义？")
        second = _question(entry, kind, prompt, word,
                           pool.distractors(entry, clue, kind),
                           explanation, evidence)
    result = [first, second]
    if form := _form_question(entry):
        result.append(form)
    return result


def validate_questions(entry: dict, *, supplemental: bool = False, expanded: bool = True) -> None:
    """深检选项、唯一正确项和证据。即使文件哈希重新计算，错绑的答案也不能通过。"""
    word = entry["headword"]
    questions = entry["learning"]["practice"]["questions"]
    clue = supplemental_clue(entry) if supplemental and expanded else None
    if supplemental and clue is None:
        if questions != []:
            raise ValueError(f"补充词条缺少可出题的中文释义：{word}")
        return
    if not isinstance(questions, list) or not questions:
        raise ValueError(f"词条缺少练习题：{word}")
    if not supplemental:
        clue = select_clue(entry)
    expected_kind = "reference_choice" if clue.reference else "meaning_choice"
    form = _form_question(entry) if expanded and not supplemental else None
    expected_size = 1 if supplemental else 2 + bool(form)
    if len(questions) != expected_size or not isinstance(questions[0], dict) or questions[0].get("kind") != expected_kind:
        raise ValueError(f"应先有一道辨义题，词条题量须为 {expected_size}：{word}")
    seen = set()
    for index_in_card, q in enumerate(questions):
        if not isinstance(q, dict):
            raise ValueError(f"练习题结构无效：{word}")
        kind, prompt, proof = q.get("kind"), q.get("prompt"), q.get("provenance")
        if index_in_card == 2:
            # 用原词形重新推导，包括兼任两种语法位置的拼写与不可作为干扰项的异体。
            if q != form:
                raise ValueError(f"词形题与原词形字段不符：{word}")
            continue
        if (kind not in (expected_kind, "word_choice", "context_cloze") or kind in seen
                or q.get("question_id") != f"{entry['entry_id']}:{kind}"
                or not isinstance(prompt, str) or not prompt.strip() or not isinstance(proof, dict)
                or q.get("source") not in (RULE_SOURCE, EDITOR_SOURCE) or q.get("review_status") != "unreviewed"):
            raise ValueError(f"练习题题型、题号或来源无效：{word}")
        seen.add(kind)
        choices, answer = q.get("choices"), q.get("answer")
        if (not isinstance(choices, list) or len(choices) != 4 or not isinstance(answer, dict)
                or any(not isinstance(c, dict) or c.get("id") not in LETTERS
                       or not isinstance(c.get("text"), str) or not c["text"].strip() for c in choices)
                or len({c["id"] for c in choices}) != 4 or len({_key(c["text"]) for c in choices}) != 4):
            raise ValueError(f"练习题需要四个不同选项：{word}")
        right = clue.text if kind == expected_kind else word
        matches = [c["id"] for c in choices if c["text"] == right]
        if (len(matches) != 1 or answer.get("choice_ids") != matches or answer.get("text") != right
                or not isinstance(answer.get("explanation_zh"), str) or not _HAN.search(answer["explanation_zh"])):
            raise ValueError(f"练习题答案或解析与词条不符：{word}")
        if kind == "context_cloze":
            if prompt.count(BLANK) != 1:
                raise ValueError(f"语境题缺少唯一空格：{word}")
            if q["source"] == EDITOR_SOURCE and proof == {"field": "editorial"}:
                continue
            index = proof.get("example_index")
            examples = clue.sense.get("examples", []) if clue.sense else []
            if (q["source"] != RULE_SOURCE or proof.get("field") != "senses.examples"
                    or type(index) is not int or not 0 <= index < len(examples)
                    or proof.get("sense_id") != clue.sense["sense_id"]
                    or prompt.split("\n")[0] != masked_sentence(examples[index]["text"], word)):
                raise ValueError(f"语境题无法还原原义项例句：{word}")
        elif q["source"] != RULE_SOURCE or proof != clue.evidence():
            raise ValueError(f"练习题释义来源无法定位：{word}")


def quiz_view(entry: dict, number: int, selected: str | None = None) -> dict:
    """题面只给题干和选项，提交选项后按稳定 ID 判答，再返回解析。"""
    questions = entry.get("learning", {}).get("practice", {}).get("questions", [])
    if not questions:
        raise ValueError(f"当前词包中「{entry['headword']}」暂无练习题。")
    if not 1 <= number <= len(questions):
        raise ValueError(f"题号应在 1 至 {len(questions)} 之间。")
    q = questions[number - 1]
    result = {key: q[key] for key in ("question_id", "kind", "prompt", "choices")}
    result.update(number=number, total=len(questions))
    if selected is not None:
        if selected not in {choice["id"] for choice in q["choices"]}:
            raise ValueError("请提交题面中存在的选项 ID。")
        result.update(correct=selected in q["answer"]["choice_ids"], answer=q["answer"])
    return result
