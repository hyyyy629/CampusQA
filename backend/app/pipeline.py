# -*- coding: utf-8 -*-
"""知识库构建流水线：采集 → 清洗 → 切分 → 入库 → 建索引。

供 scripts/build_kb.py（命令行）与 /api/corpus/rebuild（接口）共用。
"""
import json
import os
import time

from .config import (CHUNK_OVERLAP, CHUNK_SIZE, MIN_DOC_LEN, PROCESSED_DIR,
                     RAW_DIR, STOPWORD_PATH, INDEX_DIR)
from .db import get_conn, init_db, now_str, set_meta
from .nlp.chunker import build_chunks, load_stopwords
from .nlp.cleaner import load_and_clean
from .nlp.indexer import build_index, save_index


def build(verbose: bool = True):
    t_start = time.perf_counter()
    init_db()
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    # 1) 采集 + 清洗
    docs, stats = load_and_clean(RAW_DIR, min_len=MIN_DOC_LEN)
    if verbose:
        print(f"[1/4] 采集与清洗：文件 {stats['files']} 个，保留 {stats['kept']} 篇，"
              f"重复 {stats['duplicated']} 篇，过短 {stats['too_short']} 篇")
    if not docs:
        raise RuntimeError("语料目录为空，构建中止")

    # 2) 切分
    all_chunks = []
    for d in docs:
        all_chunks.extend(build_chunks(d, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP))
    if verbose:
        avg = sum(len(c["text"]) for c in all_chunks) / len(all_chunks)
        print(f"[2/4] 知识块切分：{len(all_chunks)} 块，平均 {avg:.0f} 字/块")

    # 3) 入库（覆盖式重建 documents / chunks）
    with get_conn() as conn:
        conn.execute("DELETE FROM chunks")
        conn.execute("DELETE FROM documents")
        for d in docs:
            conn.execute(
                "INSERT OR REPLACE INTO documents(doc_id,title,category,unit,pub_date,source,"
                "content,char_count,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (d["doc_id"], d["title"], d["category"], d["unit"], d["pub_date"],
                 d["source"], d["clean_text"], d["char_count"], now_str()))
        for c in all_chunks:
            conn.execute(
                "INSERT OR REPLACE INTO chunks(chunk_id,doc_id,title,category,seq,text,token_count)"
                " VALUES(?,?,?,?,?,?,?)",
                (c["chunk_id"], c["doc_id"], c["title"], c["category"], c["seq"],
                 c["text"], len(c["text"])))
    if verbose:
        print(f"[3/4] 入库完成：documents {len(docs)} 条，chunks {len(all_chunks)} 条 → campus_qa.db")

    # 4) 索引
    stopwords = load_stopwords(STOPWORD_PATH)
    index = build_index(all_chunks, stopwords)
    save_index(index, INDEX_DIR)
    if verbose:
        print(f"[4/4] 索引构建：BM25 词表 {len(index['bm25'].idf)} 项，"
              f"TF-IDF 特征 {index['tfidf_mat'].shape[1]} 维，"
              f"LSA {index['svd_mat'].shape[1]} 维，累计解释方差 "
              f"{index['explained_variance']:.3f}")
        print(f"      耗时 {time.perf_counter() - t_start:.2f}s")

    with open(os.path.join(PROCESSED_DIR, "chunks.jsonl"), "w", encoding="utf-8") as f:
        for c in all_chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    meta = {
        "doc_count": len(docs),
        "chunk_count": len(all_chunks),
        "vocab_size": len(index["bm25"].idf),
        "char_count": sum(d["char_count"] for d in docs),
        "svd_dim": int(index["svd_mat"].shape[1]),
        "tfidf_dim": int(index["tfidf_mat"].shape[1]),
        "explained_variance": round(index["explained_variance"], 4),
        "clean_stats": stats,
        "built_at": now_str(),
        "cost_seconds": round(time.perf_counter() - t_start, 2),
    }
    set_meta("kb_stats", meta)
    return meta, index
