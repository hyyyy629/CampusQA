# -*- coding: utf-8 -*-
"""混合检索权重网格搜索（结果供报告“关键参数”一节引用）。"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import INDEX_DIR, STOPWORD_PATH  # noqa: E402
from app.nlp import retriever  # noqa: E402
from app.nlp.chunker import load_stopwords  # noqa: E402
from app.nlp.evaluator import evaluate  # noqa: E402
from app.nlp.indexer import load_index  # noqa: E402

if __name__ == "__main__":
    index = load_index(INDEX_DIR)
    stop = load_stopwords(STOPWORD_PATH)
    rows = []
    for wb, ws in itertools.product([0.3, 0.4, 0.5, 0.6, 0.7], [0.1, 0.2, 0.3, 0.4]):
        wt = round(1 - wb - ws, 3)
        if wt < 0.1:
            continue
        retriever.W_BM25, retriever.W_SVD, retriever.W_TFIDF = wb, ws, wt
        m = evaluate(index, stop, modes=("hybrid",))["metrics"]["hybrid"]
        rows.append((round(m["recall@1"] + m["mrr"], 4), wb, wt, ws, m["recall@1"], m["mrr"]))
    rows.sort(reverse=True)
    print(f"{'w_bm25':>7}{'w_tfidf':>9}{'w_svd':>8}{'R@1':>8}{'MRR':>8}")
    for r in rows[:10]:
        print(f"{r[1]:>7}{r[2]:>9}{r[3]:>8}{r[4]:>8}{r[5]:>8}")
