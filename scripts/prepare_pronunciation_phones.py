"""用固定的英文文字转音素规则，补齐缺少可解析读音的词头。只在刷新来源时运行。"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.util
import gzip
import json
import os
import tempfile
import unicodedata
from pathlib import Path

from leximeet_dictionary.builder import file_hash
from leximeet_dictionary.compressed import json_lines
from leximeet_dictionary.pronunciation_zh import dictionary_phones, ipa_phones, spoken_headword
from leximeet_dictionary.release_v3 import read_manifest
from leximeet_dictionary.release_v4 import SOURCE_LOCK


class PhonemeReader:
    """每次仅传入一个词头，逐句取回音素，标点、空输出均不会串到下个词条。"""

    def __init__(self):
        path = ctypes.util.find_library("espeak-ng")
        if not path:
            raise RuntimeError("刷新文本音素快照需要 eSpeak NG 1.52.0")
        lib = ctypes.CDLL(path)
        lib.espeak_Info.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
        lib.espeak_Info.restype = ctypes.c_char_p
        if lib.espeak_Info(None).split()[0] != b"1.52.0":
            raise ValueError("文本音素生成器需要 1.52.0 版本")
        lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
        if lib.espeak_Initialize(2, 0, None, 0x8000) < 0 or lib.espeak_SetVoiceByName(b"en-us"):
            raise RuntimeError("英文读音规则初始化失败")
        lib.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int, ctypes.c_int]
        lib.espeak_TextToPhonemes.restype = ctypes.c_char_p
        self.lib = lib

    def read(self, text: str) -> tuple[str, ...]:
        # 缓冲区需存活到整条文本读取完毕。UTF-8 输入，返回用 | 分开的 IPA 音素。
        buffer = ctypes.create_string_buffer(text.encode("utf-8"))
        cursor = ctypes.cast(buffer, ctypes.c_void_p)
        output = []
        while cursor.value:
            raw = self.lib.espeak_TextToPhonemes(ctypes.byref(cursor), 1, 2 | (ord("|") << 8))
            if raw is None:
                raise ValueError(f"读取英文音素失败：{text}")
            output.extend(raw.decode().split())
        phones = []
        # 少量外来词含英语音表外的辅音或鼻化元音，单独近似，保留词界。
        adapted = {"ɬ": "l", "x": "h", "ç": "h", "ɔ̃": "ɔŋ", "ɑ̃": "ɑŋ", "ææ": "æ",
                   "ɡʲ": "ɡj", "nʲ": "nj"}
        for word in output:
            part = []
            for unit in filter(None, word.split("|")):
                accent = unit[:1] if unit[:1] in ("ˈ", "ˌ") else ""
                sound = unit[len(accent):]
                tokens = ipa_phones(accent + adapted.get(sound, sound), engine=True)
                if not tokens:
                    raise ValueError(f"未识别的文本音素 {unit!r}，词头 {text!r}")
                part.extend(tokens)
            if part:
                if phones:
                    phones.append(".")
                phones.extend(part)
        return tuple(phones)


def prepare(base: Path, out: Path) -> int:
    manifest = read_manifest(base)
    lock = json.loads(SOURCE_LOCK.read_bytes())
    if (manifest["dictionary_version"] != lock["base_version"]
            or file_hash(base / "release.json")[1] != lock["base_manifest_sha256"]):
        raise ValueError("需要使用 0.0.3 原始词卡")
    missing = set()
    for layer in manifest["editions"]["full-text"]["entry_layers"]:
        for name in manifest["layers"][layer]["assets"]:
            meta = manifest["assets"][name]
            if file_hash(base / name) != (meta["bytes"], meta["sha256"]):
                raise ValueError(f"来源词卡分片损坏：{name}")
            missing.update(e["headword"] for e in json_lines(base / name) if not dictionary_phones(e))
    reader = PhonemeReader()
    # 全词库按词头排序后逐行压缩。整份成功才替换旧快照，失败时保留可重建的原文件。
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target = Path(tmp) / "phones.gz"
        with target.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw,
                                                      mtime=0, compresslevel=9) as stream:
            for headword in sorted(missing):
                source = "espeak-ng"
                phones = reader.read(spoken_headword(headword))
                if not phones or not any(c.isalnum() for c in headword):
                    # 纯符号按字符英文名称读，不能把没有词头读音的符号当作普通单词。
                    names = " ".join(unicodedata.name(c).lower() for c in headword if not c.isspace())
                    phones = reader.read(names)
                    source = "spelling"
                if not phones:
                    raise ValueError(f"词头缺少文字读音：{headword!r}")
                row = json.dumps([headword, source, " ".join(phones)], ensure_ascii=False, separators=(",", ":"))
                stream.write((row + "\n").encode("utf-8"))
        os.replace(target, out)
    return len(missing)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    options = parser.parse_args()
    print(prepare(options.base, options.out))
