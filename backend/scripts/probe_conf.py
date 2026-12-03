# -*- coding: utf-8 -*-
"""调参辅助：查看领域内/领域外问题首条命中的置信度分布，用于确定拒答阈值。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import INDEX_DIR, STOPWORD_PATH  # noqa: E402
from app.nlp.chunker import load_stopwords  # noqa: E402
from app.nlp.evaluator import load_golden  # noqa: E402
from app.nlp.indexer import load_index  # noqa: E402
from app.nlp.retriever import search  # noqa: E402

if __name__ == "__main__":
    index = load_index(INDEX_DIR)
    stop = load_stopwords(STOPWORD_PATH)
    rows = []
    for it in load_golden():
        r = search(index, it["question"], stop, top_k=1, mode="hybrid")
        c = r["hits"][0]["confidence"] if r["hits"] else 0
        rows.append((c, it["in_domain"], it["qid"], it["question"]))
    rows.sort()
    print(json.dumps([[round(r[0], 3), r[1], r[2], r[3]] for r in rows], ensure_ascii=False, indent=1))
