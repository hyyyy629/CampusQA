# -*- coding: utf-8 -*-
"""语料库路由：统计、文档浏览、重建索引、语料上传、分词演示。"""
import os
import time
import uuid

from fastapi import APIRouter, File, Form, UploadFile

from ..config import RAW_DIR
from ..db import get_conn, get_meta
from ..nlp.chunker import pos_tag, tokenize
from ..state import get_stopwords, set_index

router = APIRouter(prefix="/api/corpus", tags=["corpus"])


@router.get("/stats")
def stats():
    meta = get_meta("kb_stats", {}) or {}
    with get_conn() as conn:
        users = conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
        qa_cnt = conn.execute("SELECT COUNT(*) c FROM qa_logs").fetchone()["c"]
        search_cnt = conn.execute("SELECT COUNT(*) c FROM search_logs").fetchone()["c"]
        cats = [dict(r) for r in conn.execute(
            "SELECT category, COUNT(*) count FROM documents GROUP BY category ORDER BY count DESC")]
    index = __import__("app.state", fromlist=["get_index"]).get_index() or {}
    return {"code": 0, "data": {
        **meta,
        "categories": cats,
        "user_count": users,
        "qa_count": qa_cnt,
        "search_count": search_cnt,
        "bm25_vocab": len(index.get("bm25").idf) if index.get("bm25") else 0,
        "online": index is not None,
    }}


@router.get("/docs")
def list_docs(page: int = 1, size: int = 10, category: str = None, q: str = None):
    size = max(1, min(size, 50))
    where, args = [], []
    if category:
        where.append("category=?")
        args.append(category)
    if q:
        where.append("(title LIKE ? OR content LIKE ?)")
        args.extend([f"%{q}%", f"%{q}%"])
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) c FROM documents {clause}", args).fetchone()["c"]
        rows = conn.execute(
            f"SELECT doc_id,title,category,unit,pub_date,source,char_count FROM documents "
            f"{clause} ORDER BY doc_id LIMIT ? OFFSET ?", args + [size, (page - 1) * size]).fetchall()
    return {"code": 0, "data": {"total": total, "page": page, "size": size,
                                "items": [dict(r) for r in rows]}}


@router.get("/docs/{doc_id}")
def doc_detail(doc_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM documents WHERE doc_id=?", (doc_id,)).fetchone()
        chunks = conn.execute(
            "SELECT chunk_id,seq,text,token_count FROM chunks WHERE doc_id=? ORDER BY seq",
            (doc_id,)).fetchall()
    if not row:
        return {"code": 2001, "message": "文档不存在"}
    return {"code": 0, "data": {**dict(row), "chunks": [dict(c) for c in chunks]}}


@router.post("/rebuild")
def rebuild():
    from ..pipeline import build
    t0 = time.perf_counter()
    meta, index = build(verbose=False)
    set_index(index)
    return {"code": 0, "message": "知识库重建完成",
            "data": {**meta, "elapsed_ms": int((time.perf_counter() - t0) * 1000)}}


@router.post("/upload")
async def upload(file: UploadFile = File(...), category: str = Form("未分类")):
    filename = file.filename or ""
    if not filename.endswith(".txt"):
        return {"code": 2003, "message": "仅支持 .txt 纯文本文件"}
    content = (await file.read()).decode("utf-8", errors="ignore")
    if len(content.strip()) < 30:
        return {"code": 2004, "message": "文本内容过短（少于 30 字），已拒绝入库"}
    doc_id = "UP" + uuid.uuid4().hex[:6].upper()
    title = os.path.splitext(filename)[0][:40]
    path = os.path.join(RAW_DIR, f"{doc_id}_{title}.txt")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"标题：{title}\n类别：{category}\n发布单位：用户上传\n"
                f"发布日期：{time.strftime('%Y-%m-%d')}\n来源：本地上传\n----\n{content}")
    return {"code": 0, "message": "上传成功，请点击“重建索引”使其生效",
            "data": {"doc_id": doc_id, "file": os.path.basename(path), "chars": len(content)}}


@router.post("/tokenize")
def tokenize_api(payload: dict):
    text = (payload or {}).get("text", "")
    if not text:
        return {"code": 2005, "message": "文本不能为空"}
    words = tokenize(text, get_stopwords())
    tags = pos_tag(text)
    return {"code": 0, "data": {"count": len(words), "tokens": words,
                                "pos": [{"word": w, "flag": f} for w, f in tags][:60]}}
