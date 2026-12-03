# -*- coding: utf-8 -*-
"""评测路由：跑评测集，落库并返回指标。"""
import json

from fastapi import APIRouter

from ..db import get_conn, now_str
from ..nlp.evaluator import evaluate
from ..state import get_index, get_stopwords
from ..schemas import EvalIn

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.post("/run")
def run_eval(body: EvalIn):
    index = get_index()
    if index is None:
        return {"code": 2006, "message": "知识库尚未构建"}
    modes = [m for m in body.modes if m in ("keyword", "vector", "hybrid")] or ["hybrid"]
    result = evaluate(index, get_stopwords(), modes=tuple(modes))
    with get_conn() as conn:
        conn.execute("INSERT INTO eval_runs(created_at, metrics, detail) VALUES(?,?,?)",
                     (now_str(), json.dumps(result["metrics"], ensure_ascii=False),
                      json.dumps(result["details"], ensure_ascii=False)))
    return {"code": 0, "data": result}


@router.get("/latest")
def latest():
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM eval_runs ORDER BY id DESC LIMIT 1").fetchone()
    if not row:
        return {"code": 0, "data": None}
    return {"code": 0, "data": {"created_at": row["created_at"],
                                "metrics": json.loads(row["metrics"]),
                                "details": json.loads(row["detail"] or "[]")}}
