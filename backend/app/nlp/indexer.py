# -*- coding: utf-8 -*-
"""索引构建：BM25 稀疏索引 + 字符 n-gram TF-IDF + TruncatedSVD（LSA）语义向量。

全部基于 numpy 实现，不依赖 scipy/sklearn 的编译扩展，便于在受限环境稳定运行。
"""
import math
import os
from collections import Counter

import joblib
import numpy as np

from ..config import SVD_DIM
from .chunker import tokenize


class BM25:
    """Okapi BM25：k1 控制词频饱和，b 控制文档长度惩罚。"""

    def __init__(self, corpus_tokens, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.N = len(corpus_tokens)
        self.doc_len = np.array([len(d) for d in corpus_tokens], dtype=np.float32)
        self.avgdl = float(self.doc_len.mean()) if self.N else 0.0
        df = Counter()
        for d in corpus_tokens:
            df.update(set(d))
        self.idf = {t: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.tf = [Counter(d) for d in corpus_tokens]

    def get_scores(self, query_tokens):
        scores = np.zeros(self.N, dtype=np.float32)
        for term in query_tokens:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, tf in enumerate(self.tf):
                f = tf.get(term, 0)
                if not f:
                    continue
                denom = f + self.k1 * (1 - self.b + self.b * self.doc_len[i] / max(self.avgdl, 1e-6))
                scores[i] += idf * f * (self.k1 + 1) / denom
        return scores


class CharTfidf:
    """字符 2-3 元 TF-IDF：中文无需分词即可捕捉词形，缓解口语化表达与书面语的词面差异。"""

    def __init__(self, ngram_range=(2, 3), sublinear: bool = True):
        self.lo, self.hi = ngram_range
        self.sublinear = sublinear
        self.vocab = {}
        self.idf = None

    def _grams(self, text: str):
        t = "".join(text.split())
        for n in range(self.lo, self.hi + 1):
            for i in range(len(t) - n + 1):
                yield t[i:i + n]

    def fit(self, texts):
        df = Counter()
        for t in texts:
            df.update(set(self._grams(t)))
        self.vocab = {g: i for i, g in enumerate(sorted(df))}
        n = len(texts)
        self.idf = np.array([math.log((1 + n) / (1 + df[g])) + 1.0 for g in sorted(df)],
                            dtype=np.float32)
        return self

    def transform(self, texts):
        mat = np.zeros((len(texts), len(self.vocab)), dtype=np.float32)
        for r, t in enumerate(texts):
            for g, c in Counter(self._grams(t)).items():
                j = self.vocab.get(g)
                if j is None:
                    continue
                mat[r, j] = (1 + math.log(c)) if self.sublinear else c
        mat *= self.idf
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return mat / norms


def lsa_fit(matrix: np.ndarray, dim: int):
    """对 TF-IDF 矩阵做截断 SVD，返回 (文档语义向量, 投影矩阵 Vt, 解释方差占比)。"""
    k = int(min(dim, matrix.shape[0] - 1, matrix.shape[1] - 1))
    u, s, vt = np.linalg.svd(matrix, full_matrices=False)
    k = max(2, k)
    docs = u[:, :k] * s[:k]
    norms = np.linalg.norm(docs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    energy = float((s[:k] ** 2).sum() / max((s ** 2).sum(), 1e-9))
    return (docs / norms).astype(np.float32), vt[:k].astype(np.float32), energy


def build_index(chunks, stopwords, svd_dim: int = SVD_DIM):
    """输入知识块列表，返回可序列化的索引字典。

    标题重复两次参与索引（字段加权），使“图书馆借阅”“转专业”这类以标题为核心的
    问题更容易命中对应制度文档。
    """
    texts = [c["text"] for c in chunks]
    fields = [f"{c['title']}。{c['title']}。{c['text']}" for c in chunks]
    tokens = [tokenize(f, stopwords) for f in fields]

    bm25 = BM25(tokens)
    tfidf = CharTfidf((2, 3)).fit(fields)
    tfidf_mat = tfidf.transform(fields)
    svd_mat, vt, energy = lsa_fit(tfidf_mat, svd_dim)

    return {
        "chunks": chunks,
        "bm25": bm25,
        "tfidf": tfidf,
        "tfidf_mat": tfidf_mat,
        "svd_vt": vt,
        "svd_mat": svd_mat,
        "explained_variance": energy,
        "version": 1,
    }


def save_index(index, index_dir: str):
    os.makedirs(index_dir, exist_ok=True)
    joblib.dump(index, os.path.join(index_dir, "kb_index.joblib"), compress=3)


def load_index(index_dir: str):
    path = os.path.join(index_dir, "kb_index.joblib")
    if not os.path.exists(path):
        return None
    return joblib.load(path)


def transform_query(index, query: str, stopwords):
    """把查询映射到三路表示：BM25 词项、TF-IDF 稀疏向量、LSA 稠密向量。"""
    tokens = tokenize(query, stopwords, for_query=True)
    tfidf_q = index["tfidf"].transform([query])
    svd_q = tfidf_q @ index["svd_vt"].T
    norm = np.linalg.norm(svd_q)
    if norm > 0:
        svd_q = svd_q / norm
    return tokens, tfidf_q, svd_q
