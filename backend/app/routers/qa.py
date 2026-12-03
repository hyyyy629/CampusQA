# -*- coding: utf-8 -*-
"""检索与问答路由：混合检索、RAG 问答、历史记录。"""
import json

from fastapi import APIRouter, Header

from ..config import TOP_K
from ..db import get_conn, now_str
from ..nlp.generator import answer_question
from ..nlp.retriever import search as do_search
from ..schemas import QAIn, SearchIn
from ..state import get_index, get_stopwords
from .auth import current_user

router = APIRouter(prefix="/api", tags=["search-qa"])


def _require_index():
    index = get_index()
    if index is None or not index.get("chunks"):
        return None
    return index


@router.post("/search")
def search_api(body: SearchIn, authorization: str = Header(None)):
    index = _require_index()
    if index is None:
        return {"code": 2006, "message": "知识库尚未构建，请先在“语料库”页面重建索引"}
    res = do_search(index, body.query.strip(), get_stopwords(),
                    top_k=body.top_k, mode=body.mode, category=body.category)
    u = current_user(authorization)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO search_logs(user_id,query,mode,top_k,hits,latency_ms,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (u["id"] if u else None, body.query, body.mode, body.top_k,
             json.dumps([{"doc_id": h["doc_id"], "score": h["score"]} for h in res["hits"]],
                        ensure_ascii=False), res["latency_ms"], now_str()))
    return {"code": 0, "data": res}


@router.post("/qa")
def qa_api(body: QAIn, authorization: str = Header(None)):
    index = _require_index()
    if index is None:
        return {"code": 2006, "message": "知识库尚未构建，请先在“语料库”页面重建索引"}
    question = body.question.strip()
    res = do_search(index, question, get_stopwords(), top_k=min(body.top_k, TOP_K), mode=body.mode)
    gen = answer_question(question, res["hits"], res["tokens"],
                          use_llm=body.use_llm, temperature=body.temperature)
    u = current_user(authorization)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO qa_logs(user_id,question,answer,mode,citations,latency_ms,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (u["id"] if u else None, question, gen["answer"], gen["mode"],
             json.dumps(gen["citations"], ensure_ascii=False),
             gen["latency_ms"], now_str()))
    return {"code": 0, "data": {
        "question": question,
        "answer": gen["answer"],
        "mode": gen["mode"],
        "refused": gen.get("refused", False),
        "confidence": gen["confidence"],
        "llm_error": gen.get("llm_error"),
        "latency_ms": gen["latency_ms"],
        "citations": gen["citations"],
        "hits": res["hits"],
        "retrieval_ms": res["latency_ms"],
    }}


@router.get("/history")
def history(type: str = "qa", limit: int = 20, authorization: str = Header(None)):
    u = current_user(authorization)
    if not u:
        return {"code": 1003, "message": "请先登录后查看历史记录"}
    table, fields = ("qa_logs", "id,question,answer,mode,latency_ms,created_at") if type == "qa" \
        else ("search_logs", "id,query,mode,top_k,latency_ms,created_at")
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT {fields} FROM {table} WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (u["id"], max(1, min(limit, 100)))).fetchall()
    return {"code": 0, "data": [dict(r) for r in rows]}
