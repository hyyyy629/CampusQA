# -*- coding: utf-8 -*-
"""文本切分：句子级切分、滑动窗口知识块构建、jieba 分词。"""
import re

import jieba
import jieba.posseg as pseg

SENT_END = re.compile(r"(?<=[。！？；!?;])")
jieba.setLogLevel(20)


def split_sentences(text: str):
    """按中英文句末标点切句，过滤空句。"""
    parts = SENT_END.split(text)
    return [p.strip() for p in parts if p and p.strip()]


def build_chunks(doc: dict, size: int = 320, overlap: int = 60):
    """把一篇文档按句子聚合成不超过 size 字的知识块，相邻块重叠 overlap 字。"""
    sentences = split_sentences(doc["clean_text"])
    chunks, buf, buf_len = [], [], 0
    for sent in sentences:
        buf.append(sent)
        buf_len += len(sent)
        if buf_len >= size:
            chunks.append("".join(buf))
            # 从尾部回取 overlap 字作为下一块的前缀
            tail, tail_len = [], 0
            for s in reversed(buf):
                if tail_len + len(s) > overlap:
                    break
                tail.insert(0, s)
                tail_len += len(s)
            buf, buf_len = tail, tail_len
    if buf_len > 10:
        chunks.append("".join(buf))
    out = []
    for i, c in enumerate(chunks):
        out.append({
            "chunk_id": f"{doc['doc_id']}#{i:03d}",
            "doc_id": doc["doc_id"],
            "title": doc["title"],
            "category": doc["category"],
            "seq": i,
            "text": c,
        })
    return out


def tokenize(text: str, stopwords=None, for_query: bool = False):
    """jieba 搜索模式分词，去停用词与单字噪声，保留数字和英文词。"""
    stopwords = stopwords or set()
    words = jieba.lcut_for_search(text)
    out = []
    for w in words:
        w = w.strip()
        if not w or w in stopwords:
            continue
        if len(w) == 1 and not re.match(r"[0-9a-zA-Z]", w) and not for_query:
            continue
        out.append(w.lower())
    return out


def pos_tag(text: str):
    """词性标注，用于前端展示分词结果。"""
    return [(w, f) for w, f in pseg.cut(text) if w.strip()]


def load_stopwords(path: str):
    default = set("的 了 是 在 和 与 及 或 对 为 由 从 到 等 有 无 并 且 若 则 者 之 其 该 此 请 a an the of to and for".split())
    if path and path.endswith(".txt"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                default |= {line.strip() for line in f if line.strip()}
        except FileNotFoundError:
            pass
    return default
