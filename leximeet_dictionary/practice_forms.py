"""把词卡已有的 ECDICT 词形变化转换成四选一，兼顾同形和英美异拼。"""

from __future__ import annotations

import re
from dataclasses import dataclass


FIELD = "ecdict.source_fields.exchange"
# 代码直接对应原表的 exchange。0 和 1 描述派生词与原形的关系，不能当成本词的新变化。
LABELS = {"p": "动词过去式", "d": "动词过去分词", "i": "动词现在分词",
          "3": "动词第三人称单数现在式", "s": "名词复数", "r": "比较级", "t": "最高级"}
_WORD = re.compile(r"[a-z]+(?:[-'][a-z]+)*")


@dataclass
class FormExercise:
    prompt: str
    answer: str
    others: list[str]
    explanation: str
    proof: dict


def _slot(tags: set[str]) -> str | None:
    """把 forms[] 的标签映射到同一个语法位置，地区、古语等额外标签不影响排除异体。"""
    if "participle" in tags:
        return "d" if "past" in tags else "i" if "present" in tags else None
    if "past" in tags:
        return "p"
    if {"present", "third-person", "singular"} <= tags:
        return "3"
    if "comparative" in tags:
        return "r"
    if "superlative" in tags:
        return "t"
    if "plural" in tags and not {"present", "indicative", "imperative"} & tags:
        return "s"
    return None


def form_exercise(entry: dict, seed: int) -> FormExercise | None:
    word = entry["headword"]
    raw = entry["ecdict"].get("source_fields", {}).get("exchange") or ""
    if not raw or not _WORD.fullmatch(word):
        return None
    forms = {key: [] for key in LABELS}
    for part in raw.split("/"):
        key, _, value = part.partition(":")
        if key == "0" and value and value != word:
            return None
        if key in forms and _WORD.fullmatch(value) and value not in forms[key]:
            forms[key].append(value)
    available = [key for key in LABELS if any(f != word for f in forms[key])]
    if not available:
        return None

    # 优先考 wrote、children、better 等不规则变化。规则词按稳定种子轮换题目所考的变化。
    irregular = [key for key in ("p", "d", "s", "r", "t") if key in available
                 and not forms[key][0].startswith(word[:max(1, len(word) - 1)])]
    key = irregular[0] if irregular else available[seed % len(available)]
    form = next(f for f in forms[key] if f != word)
    accepted = {k: set(values) for k, values in forms.items()}
    for row in entry.get("forms", []):
        code = _slot(set(row.get("tags", [])))
        if code:
            accepted[code].add(row["text"].casefold())
    # 只用原词卡记录的拼写。learned / learnt 等同样可以作答的拼写不能作干扰项。
    family = dict.fromkeys([word, *(f for values in forms.values() for f in values)])
    wrong = [f for f in family if f not in accepted[key]]
    explanation = f"{form} 可以作 {word} 的{LABELS[key]}。"
    proof = {"field": FIELD, "exchange_code": key}
    if len(wrong) >= 3:
        return FormExercise(f"以下哪一项可以作「{word}」的{LABELS[key]}？",
                            form, wrong[:3], explanation, proof)

    # child / children 等词形数量不足四个时，改问两者的语法关系，排除同一拼写兼任的所有位置。
    others = [label for other, label in LABELS.items() if form not in accepted[other]]
    if len(others) < 3:
        return None
    offset = seed % len(others)
    return FormExercise(f"在「{word} → {form}」中，{form} 可以作哪种词形？",
                        LABELS[key], (others[offset:] + others[:offset])[:3], explanation, proof)
