# -*- coding: utf-8 -*-
"""语料清洗：编码规范化、噪声过滤、去重、字段解析。"""
import hashlib
import os
import re
import unicodedata

# 页眉页脚、分页符等噪声行的特征
NOISE_PATTERNS = [
    re.compile(r"^\s*第\s*\d+\s*页\s*(共\s*\d+\s*页)?\s*$"),
    re.compile(r"^\s*[-—=*_]{3,}\s*$"),
    re.compile(r"^\s*版权所有.*$"),
    re.compile(r"^\s*(https?://|www\.).*$"),
]
ZW_CHARS = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)
# 只把全角数字/字母/空格转半角，保留中文全角标点（，；：（）！？）不被 NFKC 破坏
FULLWIDTH_MAP = {ord("０") + i: ord("0") + i for i in range(10)}
FULLWIDTH_MAP.update({ord("Ａ") + i: ord("A") + i for i in range(26)})
FULLWIDTH_MAP.update({ord("ａ") + i: ord("a") + i for i in range(26)})
FULLWIDTH_MAP[ord("\u3000")] = ord(" ")


def normalize(text: str) -> str:
    """全角字符规范化 + 去零宽字符 + 统一空白。"""
    if not text:
        return ""
    text = text.translate(FULLWIDTH_MAP).translate(ZW_CHARS)
    text = text.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u3000]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def strip_noise(text: str) -> str:
    lines = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        if any(p.match(s) for p in NOISE_PATTERNS):
            continue
        lines.append(s)
    return "\n".join(lines)


def parse_raw_file(path: str) -> dict:
    """解析带头部字段的原始 txt：标题/类别/发布单位/发布日期/来源 ---- 正文"""
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    head, sep, body = raw.partition("----")
    meta = {"title": "", "category": "", "unit": "", "pub_date": "", "source": ""}
    if sep:
        for line in head.splitlines():
            if "：" not in line:
                continue
            k, v = line.split("：", 1)
            key = {"标题": "title", "类别": "category", "发布单位": "unit",
                   "发布日期": "pub_date", "来源": "source"}.get(k.strip())
            if key:
                meta[key] = v.strip()
    else:
        body = raw
        meta["title"] = os.path.splitext(os.path.basename(path))[0]
    return {**meta, "raw_text": body, "file": os.path.basename(path)}


def fingerprint(text: str) -> str:
    """按正文前 800 字做指纹，用于近似重复检测。"""
    return hashlib.md5(re.sub(r"\s+", "", text)[:800].encode("utf-8")).hexdigest()


def load_and_clean(raw_dir: str, min_len: int = 30):
    """遍历目录 → 解析 → 规范化 → 去噪 → 去重，返回 (文档列表, 统计信息)。"""
    docs, seen, stats = [], {}, {"files": 0, "duplicated": 0, "too_short": 0, "empty": 0}
    for fn in sorted(os.listdir(raw_dir)):
        if not fn.lower().endswith((".txt", ".md")):
            continue
        stats["files"] += 1
        rec = parse_raw_file(os.path.join(raw_dir, fn))
        text = strip_noise(normalize(rec["raw_text"]))
        if not text:
            stats["empty"] += 1
            continue
        if len(text) < min_len:
            stats["too_short"] += 1
            continue
        fp = fingerprint(text)
        if fp in seen:
            stats["duplicated"] += 1
            continue
        seen[fp] = rec["file"]
        rec["clean_text"] = text
        rec["char_count"] = len(text)
        rec["doc_id"] = os.path.splitext(fn)[0].split("_")[0]
        docs.append(rec)
    stats["kept"] = len(docs)
    return docs, stats
