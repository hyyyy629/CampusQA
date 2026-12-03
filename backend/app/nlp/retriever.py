# -*- coding: utf-8 -*-
"""检索服务：关键词（BM25）、语义（LSA）、混合三路召回与加权融合。"""
import time

import numpy as np

from ..config import RRF_K, TITLE_BOOST, W_BM25, W_SVD, W_TFIDF
from .indexer import transform_query


def _minmax(scores: np.ndarray) -> np.ndarray:
    lo, hi = float(scores.min()), float(scores.max())
    if hi - lo < 1e-9:
        return np.zeros_like(scores, dtype=np.float32)
    return (scores - lo) / (hi - lo)


def _ranks(scores: np.ndarray):
    order = np.argsort(-scores)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    return rank


def search(index, query: str, stopwords, top_k: int = 5, mode: str = "hybrid",
           category: str = None, max_per_doc: int = 1):
    t0 = time.perf_counter()
    chunks = index["chunks"]
    n = len(chunks)
    if n == 0:
        return {"query": query, "mode": mode, "hits": [], "latency_ms": 0, "candidate_count": 0}

    tokens, tfidf_q, svd_q = transform_query(index, query, stopwords)

    bm25_raw = index["bm25"].get_scores(tokens)
    tfidf_raw = (index["tfidf_mat"] @ tfidf_q.ravel()).astype(np.float32)
    svd_raw = (index["svd_mat"] @ svd_q.ravel()).astype(np.float32)

    bm25_n, tfidf_n, svd_n = _minmax(bm25_raw), _minmax(tfidf_raw), _minmax(svd_raw)
    bm25_max = float(bm25_raw.max()) if n else 0.0

    if mode == "keyword":
        fused = bm25_n
    elif mode == "vector":
        fused = svd_n
    else:
        fused = W_BM25 * bm25_n + W_TFIDF * tfidf_n + W_SVD * svd_n
        rrf = (1.0 / (RRF_K + _ranks(bm25_raw))
               + 1.0 / (RRF_K + _ranks(tfidf_raw))
               + 1.0 / (RRF_K + _ranks(svd_raw)))
        fused = 0.85 * fused + 0.15 * _minmax(rrf)

    if mode in ("keyword", "hybrid"):
        # 标题命中奖励：制度类问题（如“补考”“申诉”）标题即主题，命中标题的可解释性更强
        uniq_q = list(dict.fromkeys(tokens))
        title_cov = np.array([
            sum(1 for t in uniq_q if t in c["title"].lower()) / max(len(uniq_q), 1)
            for c in chunks], dtype=np.float32)
        fused = fused + TITLE_BOOST * title_cov

    if category:
        mask = np.array([1.0 if c.get("category") == category else 0.0 for c in chunks])
        fused = fused * mask

    order = np.argsort(-fused)
    uniq_terms = list(dict.fromkeys(tokens))
    hits, per_doc = [], {}
    for idx in order:
        if fused[idx] <= 0:
            break
        doc_id = chunks[idx]["doc_id"]
        if per_doc.get(doc_id, 0) >= max_per_doc:
            continue
        per_doc[doc_id] = per_doc.get(doc_id, 0) + 1
        c = chunks[idx]
        haystack = (c["title"] + c["text"]).lower()
        covered = sum(1 for t in uniq_terms if t in haystack) / max(len(uniq_terms), 1)
        # 置信度基于原始信号（词项覆盖率 + 语义余弦），不受 min-max 归一化影响
        confidence = 0.6 * covered + 0.4 * max(float(svd_raw[idx]), 0.0)
        hits.append({
            "chunk_id": c["chunk_id"],
            "doc_id": doc_id,
            "title": c["title"],
            "category": c.get("category", ""),
            "text": c["text"],
            "score": round(float(fused[idx]), 4),
            "confidence": round(float(confidence), 4),
            "score_detail": {
                "bm25": round(float(bm25_raw[idx]) / bm25_max, 4) if bm25_max > 0 else 0.0,
                "tfidf": round(float(tfidf_raw[idx]), 4),
                "svd": round(float(svd_raw[idx]), 4),
                "coverage": round(float(covered), 4),
                "semantic": round(max(float(svd_raw[idx]), 0.0), 4),
                "weights": [W_BM25, W_TFIDF, W_SVD],
            },
            "matched_terms": [t for t in tokens if t in haystack][:8],
        })
        if len(hits) >= top_k:
            break

    return {
        "query": query,
        "mode": mode,
        "tokens": tokens,
        "hits": hits,
        "latency_ms": int((time.perf_counter() - t0) * 1000),
        "candidate_count": n,
    }
