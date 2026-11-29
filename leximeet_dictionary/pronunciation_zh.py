"""把词卡里的英语读音转换成普通话汉字跟读提示。所有规则只处理文字。"""

from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path


# 每一列是一种近似的普通话韵母。先把英语声母与元音合成一个汉字，
# 再处理鼻音、辅音群和收尾，避免逐个音素念成一串多余的汉语音节。
_FINALS = "弱 啊 艾 诶 衣 儿 欸 爱 欧 奥 奥伊 喔 乌 安 恩 因 英 昂 翁 温".split()
_ROWS = {
    "":  "呃 阿 艾 诶 伊 儿 诶 艾 欧 奥 奥伊 奥 乌 安 恩 因 英 昂 翁 温",
    "B": "伯 巴 拜 贝 比 伯儿 贝 拜 波 包 波伊 博 布 班 本 宾 冰 邦 崩 本",
    "P": "珀 帕 派 佩 皮 珀儿 佩 派 波 泡 珀伊 珀 普 潘 喷 拼 平 庞 蓬 喷",
    "M": "么 马 麦 梅 米 默儿 梅 麦 莫 猫 莫伊 莫 穆 曼 门 民 明 芒 蒙 门",
    "F": "弗 法 法 费 菲 弗儿 费 法伊 佛 法奥 佛伊 佛 夫 凡 芬 芬 芬 芳 丰 芬",
    "V": "沃 瓦 歪 维 维 沃儿 维 歪 沃 沃奥 沃伊 沃 乌 万 文 温 翁 旺 翁 温",
    "T": "特 塔 泰 泰 提 特儿 泰 泰 托 陶 托伊 托 图 坦 滕 廷 廷 唐 通 吞",
    "D": "德 达 戴 德 迪 德儿 戴 戴 豆 道 多伊 多 杜 丹 登 丁 丁 当 东 敦",
    "N": "呢 纳 奈 内 尼 呢儿 内 奈 诺 闹 诺伊 诺 努 南 嫩 宁 宁 囊 农 嫩",
    "L": "勒 拉 莱 勒 利 勒儿 雷 莱 楼 劳 洛伊 洛 卢 兰 伦 林 灵 朗 龙 伦",
    "K": "克 卡 凯 凯 克伊 科儿 凯 凯 寇 考 科伊 科 库 坎 肯 克因 克英 康 空 昆",
    "G": "格 嘎 盖 盖 格伊 格儿 给 盖 够 高 戈伊 戈 古 甘 根 格因 格英 冈 宫 滚",
    "HH":"赫 哈 嗨 赫 希 赫儿 黑 嗨 厚 豪 霍伊 霍 呼 汉 亨 欣 兴 杭 轰 荤",
    "R": "若 拉 莱 瑞 里 若儿 瑞 赖 柔 饶 若伊 若 如 兰 仁 林 灵 朗 荣 润",
    "Y": "耶 呀 耶 耶 伊 耶儿 耶 雅伊 尤 耀 哟伊 哟 优 延 恩 因 英 央 雍 云",
    "W": "沃 哇 歪 威 威 沃儿 韦 歪 沃 沃奥 沃伊 沃 乌 湾 文 温 翁 旺 翁 温",
    "S": "瑟 萨 赛 塞 西 瑟儿 塞 赛 搜 萨奥 索伊 索 苏 三 森 辛 星 桑 松 孙",
    "Z": "泽 扎 宰 泽 兹 泽儿 泽 宰 奏 枣 佐伊 佐 祖 赞 怎 津 精 藏 宗 尊",
    "SH":"舍 沙 晒 舍 诗 舍儿 谢 晒 收 绍 绍伊 朔 舒 山 深 欣 星 商 松 顺",
    "ZH":"热 扎 宅 热 日 热儿 瑞 宅 柔 饶 若伊 若 如 然 仁 任 荣 嚷 荣 润",
    "CH":"彻 查 柴 切 奇 彻儿 切 柴 抽 超 绰伊 绰 楚 禅 陈 钦 青 昌 冲 春",
    "JH":"哲 扎 宅 杰 吉 哲儿 杰 宅 周 招 卓伊 卓 朱 詹 真 金 京 张 中 准",
}
_SYLLABLE = {c: dict(zip(_FINALS, row.split(), strict=True)) for c, row in _ROWS.items()}
_SYLLABLE["TH"] = _SYLLABLE["S"]
_SYLLABLE["DH"] = _SYLLABLE["D"]
_VOWELS = dict(zip("AX AH AA AE EH IH IY ER EY AY OW AW OY AO UH UW".split(),
                   "弱 啊 啊 艾 诶 衣 衣 儿 欸 爱 欧 奥 奥伊 喔 乌 乌".split(), strict=True))
_SHORT_CONSONANT = {
    "P": "普", "B": "布", "T": "特", "D": "德", "K": "克", "G": "格",
    "F": "夫", "V": "夫", "TH": "斯", "DH": "兹", "S": "斯", "Z": "兹",
    "SH": "什", "ZH": "日", "CH": "奇", "JH": "吉", "HH": "赫", "M": "姆",
    "N": "恩", "NG": "昂", "L": "尔", "R": "尔", "W": "乌", "Y": "伊",
}
# 合法的英语复辅音声母。词典给出音节界线时优先用词典的界线。
_ONSETS = {tuple(group.split()) for group in (
    "P L", "P R", "B L", "B R", "T R", "D R", "K L", "K R", "G L", "G R",
    "F L", "F R", "TH R", "SH R", "S P", "S T", "S K", "S L", "S M", "S N",
    "S W", "T W", "D W", "K W", "G W", "TH W", "S P L", "S P R", "S T R",
    "S K L", "S K R", "S K W",
)} | {(c, "Y") for c in _SYLLABLE if c and c != "Y"}

# IPA 先转换为同一组内部音素，和 CMUdict 共用分节、重音及汉字映射。
# 只接受能完整解释的输入。遇到生僻记法时继续选下一个来源，不丢掉未知字符。
_IPA = {
    "aɪ": "AY", "ɑɪ": "AY", "ɐɪ": "AY", "ai": "AY", "aʊ": "AW", "ɑʊ": "AW", "au": "AW",
    "eɪ": "EY", "ei": "EY", "oʊ": "OW", "əʊ": "OW", "ou": "OW", "əu": "OW",
    "ɔɪ": "OY", "ɔi": "OY", "tʃ": "CH", "dʒ": "JH", "l̩": "AX L",
    "m̩": "AX M", "n̩": "AX N", "ɚ": "ER", "ɝ": "ER", "ɜɹ": "ER", "ɜr": "ER",
    "æ": "AE", "ʌ": "AH", "ɑ": "AA", "a": "AA", "ɒ": "AA", "ə": "AX",
    "ɐ": "AX", "ɜ": "ER", "ɛ": "EH", "e": "EH", "i": "IY", "ɪ": "IH",
    "ᵻ": "IH", "ɔ": "AO", "o": "OW", "ʊ": "UH", "u": "UW",
    "p": "P", "b": "B", "t": "T", "d": "D", "k": "K", "g": "G", "ɡ": "G",
    "f": "F", "v": "V", "θ": "TH", "ð": "DH", "s": "S", "z": "Z", "ʃ": "SH",
    "ʒ": "ZH", "h": "HH", "m": "M", "n": "N", "ŋ": "NG", "l": "L", "ɫ": "L",
    "ɹ": "R", "r": "R", "ɻ": "R", "j": "Y", "w": "W", "ɾ": "D", "ʔ": "T",
}
_IPA_TOKEN = re.compile("|".join(sorted(_IPA, key=len, reverse=True)))
_IGNORE = str.maketrans("", "", "ːˑ̯͜͡ʰ̪̚")


def ipa_phones(raw: str, *, engine: bool = False) -> tuple[str, ...]:
    """保留重音、音节和词界。eSpeak 把重音放在元音前，不能用它切断声母。"""
    value = unicodedata.normalize("NFC", raw.strip())
    if value.startswith(("/", "[")):
        match = re.match(r"^/([^/]+)/|^\[([^\]]+)\]", value)
        if not match:
            return ()
        value = match.group(1) or match.group(2)
    value = re.sub(r"\(([əɹr])\)", r"\1", value).translate(_IGNORE)
    result = []
    stress = ""
    pos = 0
    while pos < len(value):
        ch = value[pos]
        if ch in "ˈˌ":
            stress = "1" if ch == "ˈ" else "2"
            if not engine:
                result.append(".")
        elif ch == "." or ch.isspace():
            result.append(".")
        elif match := _IPA_TOKEN.match(value, pos):
            for phone in _IPA[match.group()].split():
                if phone in _VOWELS:
                    result.append(phone + (stress or "0"))
                    stress = ""
                else:
                    result.append(phone)
            pos = match.end()
            continue
        else:
            return ()
        pos += 1
    return tuple(result) if any(t != "." for t in result) else ()


def arpabet_phones(raw: str) -> tuple[str, ...]:
    result = []
    for p in raw.split():
        if p in _SHORT_CONSONANT:
            result.append(p)
        elif p[-1:] in ("0", "1", "2") and p[:-1] in _VOWELS:
            result.append("AX0" if p == "AH0" else p)
        else:
            return ()
    return tuple(result)


def dictionary_phones(entry: dict) -> tuple[tuple[str, ...], str, int | None] | None:
    """优先采用 CMU 的词典读音。多读音时用主词卡 IPA 选变体，避开异义或地区变读。"""
    cmu, ipa = [], []
    for i, p in enumerate(entry.get("pronunciations", [])):
        notation, region = p["notation"], p.get("region")
        if notation == "IPA":
            main = p.get("source") == "open-dictionary:v2.0"
            priority = (not main, {"en-US": 0, None: 1, "en-GB": 2}.get(region, 3))
            ipa.append((priority, i))
        elif notation == "ARPABET":
            phones = arpabet_phones(p["text"])
            if phones:
                cmu.append((phones, "cmudict", i))
    if len(cmu) == 1:
        return cmu[0]
    variants = {}
    for candidate in cmu:
        key = tuple(p.rstrip("012") for p in candidate[0])
        variants.setdefault(key, candidate)
    for _, index in sorted(ipa):
        phones = ipa_phones(entry["pronunciations"][index]["text"])
        if phones:
            if not cmu:
                return phones, "dictionary-ipa", index
            key = tuple(p.rstrip("012") for p in phones if p != ".")
            if key in variants:
                return variants[key]
    if cmu:
        return cmu[0]
    # ECDICT 的旧音标使用西里尔字母 ә、冒号和 ASCII 重音符。只转换明确的形式。
    legacy = entry["ecdict"].get("legacy_phonetic")
    if legacy:
        # 如 parking lot 的旧字段只给 parking 的音标。短语缺词界时改用整词头推读，
        # 避免把截断的音标或黏连片段当成整条短语的近似发音。
        words = sum(any(c.isalnum() for c in part) for part in entry["headword"].split())
        if len(legacy.split()) < words:
            return None
        value = legacy.translate(str.maketrans({"ә": "ə", "'": "ˈ", ",": "ˌ", ":": "ː"}))
        phones = ipa_phones(value)
        if phones:
            return phones, "ecdict", None
    return None


def _chunks(word: list[str]):
    """在两个元音之间，把最长合法声母留给后一节，其余辅音归前一节收尾。"""
    nuclei = [i for i, token in enumerate(word) if token[-1].isdigit()]
    start = 0
    for left, right in zip(nuclei, nuclei[1:]):
        cut = right
        if right > left + 1 and word[right - 1] != "NG":
            cut -= 1
            while cut > left + 1 and tuple(word[cut - 1:right]) in _ONSETS:
                cut -= 1
        yield word[start:cut]
        start = cut
    if start < len(word):
        yield word[start:]


_NASAL_FINALS = {
    "N": {"AX": "恩", "AH": "恩", "AE": "安", "AA": "安", "EH": "恩",
          "IH": "因", "IY": "因"},
    "NG": {"AX": "恩", "AH": "昂", "AA": "昂", "AE": "昂", "EH": "英", "AO": "翁",
           "IH": "英", "IY": "英"},
}
# /uːn/ 保留元音和收鼻音两个动作，如 tune 的「图恩」和 immune 的「缪恩」。
_YU = {"P": "皮尤", "B": "比尤", "M": "缪", "F": "菲尤", "V": "维尤", "K": "克尤",
       "G": "格尤", "N": "纽", "L": "柳", "HH": "休", "T": "提尤", "D": "迪尤"}


@lru_cache(maxsize=8192)
def _render_syllable(phones: tuple[str, ...]) -> str:
    for i, phone in enumerate(phones):
        if phone[-1].isdigit():
            break
    else:
        return "".join(_SHORT_CONSONANT[c] for c in phones)
    onset, vowel, coda = phones[:i], phone[:-1], phones[i + 1:]
    final = _VOWELS[vowel]
    if coda and vowel in _NASAL_FINALS.get(coda[0], {}):
        final = _NASAL_FINALS[coda[0]][vowel]
        coda = coda[1:]
    initial = onset[-1] if onset else ""
    prefix = "".join(_SHORT_CONSONANT[c] for c in onset[:-1])
    if initial == "NG":
        prefix += "嗯"
        initial = ""
    syllable = _SYLLABLE[initial][final]
    if len(onset) == 2 and initial == "Y" and vowel == "UW" and onset[0] in _YU:
        prefix, syllable = "", _YU[onset[0]]
    if final == "弱" and coda == ("L",) and initial in ("P", "B", "F"):
        syllable = {"P": "普", "B": "布", "F": "弗"}[initial]
    tail = "".join(_SHORT_CONSONANT[c] for c in coda)
    if coda[-2:] == ("TH", "S"):
        # 如 months 尾部的连续摩擦音，使用一个汉字和对应的收舌提示。
        tail = tail[:-1]
    return prefix + syllable + tail


EDITORIAL_READINGS = Path(__file__).resolve().parent.parent / "editorial/pronunciation-zh.jsonl"


@lru_cache(maxsize=1)
def editorial_readings() -> dict:
    """按原词头区分大小写。常用词的弱读、变读和连读可在编辑表逐条校订。"""
    result = {}
    with EDITORIAL_READINGS.open(encoding="utf-8") as stream:
        for line in stream:
            hint = json.loads(line)
            headword = hint.pop("headword")
            hint["source"] = "editorial"
            if headword in result or not valid_hint(hint, []):
                raise ValueError(f"编辑读音重复或无效：{headword}")
            result[headword] = hint
    return result


HINT_FIELD = "pronunciation_hint_zh"
HINT_VERSION = "0.0.4"
HINT_COUNT = "pronunciation_hint_covered_entry_count"
HINT_COMPRESSION_LEVEL = 16
HINT_SOURCES = ("editorial", "cmudict", "dictionary-ipa", "ecdict", "espeak-ng", "spelling")

_PLACEHOLDER = re.compile(r"(?<![\w.])(sb|sth)\b\.?")
_SPOKEN_FORMS = {"sb": "somebody", "sth": "something"}
_VOWEL_TIPS = {
    "IH1": "接近“衣”，舌位稍低，嘴角放松，元音短读。",
    "IY1": "嘴角微展，舌位靠前，把“衣”的音保持片刻。",
    "UH1": "嘴唇略圆，舌头放松，“乌”的元音短读。",
    "UW1": "嘴唇收圆，舌背抬高，把“乌”的元音拉长。",
}


def spoken_headword(headword: str) -> str:
    """短语中的 sb./sth. 按词典惯例展开。单独的缩写、大小写和原词头仍保留。"""
    if " " not in headword:
        return headword
    return _PLACEHOLDER.sub(lambda m: _SPOKEN_FORMS[m.group(1)], headword)


def pronunciation_hint(entry: dict, fallbacks: dict) -> dict:
    headword = entry["headword"]
    if edited := editorial_readings().get(headword):
        return {**edited, "stress": list(edited["stress"])}
    choice = dictionary_phones(entry)
    if choice:
        phones, source, index = choice
    else:
        if headword not in fallbacks:
            raise ValueError(f"缺少词头的补充文本音素：{headword!r}")
        source, encoded = fallbacks[headword]
        phones = tuple(encoded.split())
        index = None
    text, stress, word = [], [], []
    for token in (*phones, "."):
        if token != ".":
            word.append(token)
            continue
        for chunk in _chunks(word):
            text.append(_render_syllable(tuple(chunk)))
            if any(c.endswith("1") for c in chunk):
                stress.append(len(text))
        word.clear()
    hint = {"text": "·".join(text), "stress": stress, "source": source}
    if index is not None:
        hint["pronunciation_index"] = index
    if source == "spelling":
        hint["tip"] = "按字符的英文名称连读。"
    elif source == "espeak-ng" and spoken_headword(headword) != headword:
        hint["tip"] = "把短语展开成「" + spoken_headword(headword) + "」连读。"
    elif phones[-2:] == ("TH", "S"):
        hint["tip"] = "末尾先用舌尖在齿间吹气，再收回舌尖接轻轻的“丝”，连成一拍。"
    elif "TH" in phones or "DH" in phones:
        hint["tip"] = ("舌尖轻放在上下齿之间吹气。" if "TH" in phones else
                       "舌尖轻放在上下齿之间，轻轻振动声带。")
    elif "V" in phones:
        hint["tip"] = "发 v 音时用上齿轻触下唇，振动声带。"
    elif len(text) == 1:
        for phone in phones:
            if phone in _VOWEL_TIPS:
                hint["tip"] = _VOWEL_TIPS[phone]
                break
    if "tip" not in hint and phones[-1] in ("T", "D", "K", "G", "P", "B"):
        hint["tip"] = "末尾的辅音轻收，不要把最后一个汉字单独念成一拍。"
    return hint


def valid_hint(hint: object, pronunciations: list) -> bool:
    """深检必须看到可直接念的汉字，并核实重音确实指向存在的音节。"""
    if not isinstance(hint, dict) or hint.get("source") not in HINT_SOURCES:
        return False
    source, index = hint["source"], hint.get("pronunciation_index")
    if source in ("cmudict", "dictionary-ipa"):
        notation = "ARPABET" if source == "cmudict" else "IPA"
        if (type(index) is not int or not 0 <= index < len(pronunciations)
                or pronunciations[index].get("notation") != notation):
            return False
    elif "pronunciation_index" in hint:
        return False
    if "tip" in hint and (not isinstance(hint["tip"], str) or not hint["tip"].strip()):
        return False
    text, stress = hint.get("text"), hint.get("stress")
    if not isinstance(text, str) or not re.fullmatch(r"[一-鿿]+(?:·[一-鿿]+)*", text):
        return False
    return (isinstance(stress, list) and all(type(i) is int and 1 <= i <= text.count("·") + 1
                                              for i in stress) and stress == sorted(set(stress)))


def reading_text(entry: dict) -> str:
    """命令行可直接跟读，用方括号标出重读的一拍，普通查词仍返回完整 JSON。"""
    hint = entry.get("learning", {}).get(HINT_FIELD)
    if not hint:
        return f"{entry['headword']}　该词条暂无汉字读音。"
    parts = [f"【{part}】" if i in hint["stress"] else part
             for i, part in enumerate(hint["text"].split("·"), 1)]
    lines = [entry["headword"] + "　" + "·".join(parts)]
    if "tip" in hint:
        lines.append(hint["tip"])
    return "\n".join(lines)
