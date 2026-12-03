# -*- coding: utf-8 -*-
"""全局运行时状态：索引与停用词单例，重建后热替换。"""
import threading

from .config import INDEX_DIR, STOPWORD_PATH
from .nlp.chunker import load_stopwords
from .nlp.indexer import load_index

_lock = threading.Lock()
_state = {"index": None, "stopwords": None}


def get_stopwords():
    if _state["stopwords"] is None:
        _state["stopwords"] = load_stopwords(STOPWORD_PATH)
    return _state["stopwords"]


def get_index():
    if _state["index"] is None:
        with _lock:
            if _state["index"] is None:
                _state["index"] = load_index(INDEX_DIR)
    return _state["index"]


def set_index(index):
    with _lock:
        _state["index"] = index
