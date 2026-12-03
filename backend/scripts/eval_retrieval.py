# -*- coding: utf-8 -*-
"""检索评测脚本：python scripts/eval_retrieval.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import INDEX_DIR, STOPWORD_PATH  # noqa: E402
from app.db import init_db  # noqa: E402
from app.nlp.chunker import load_stopwords  # noqa: E402
from app.nlp.evaluator import evaluate  # noqa: E402
from app.nlp.indexer import load_index  # noqa: E402
from app.nlp.retriever import search  # noqa: E402

if __name__ == "__main__":
    init_db()
    index = load_index(INDEX_DIR)
    stopwords = load_stopwords(STOPWORD_PATH)
    res = evaluate(index, stopwords)
    print(json.dumps(res["metrics"], ensure_ascii=False, indent=2))
    print("\n--- 示例查询 ---")
    for q in ["转专业需要什么条件", "图书馆借书能借几本", "宿舍可以用电饭煲吗", "今天天气如何"]:
        r = search(index, q, stopwords, top_k=3, mode="hybrid")
        print(f"Q: {q} | {r['latency_ms']}ms")
        for h in r["hits"]:
            print(f"   {h['doc_id']} {h['score']:.3f} 《{h['title']}》")
