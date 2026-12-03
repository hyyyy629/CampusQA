# -*- coding: utf-8 -*-
"""FastAPI 入口：初始化数据库、挂载静态前端、统一异常响应。"""
import os
import sys

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import init_db  # noqa: E402
from app.routers import auth, corpus, eval as eval_router, qa  # noqa: E402
from app.state import get_index  # noqa: E402

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "frontend")

app = FastAPI(title="启明校园智能问答系统 API", version="1.0.0",
              description="语料库构建 / 混合语义检索 / RAG 问答")

app.include_router(auth.router)
app.include_router(corpus.router)
app.include_router(qa.router)
app.include_router(eval_router.router)


@app.on_event("startup")
def _startup():
    init_db()
    get_index()


@app.exception_handler(Exception)
async def _unhandled(request: Request, exc: Exception):
    return JSONResponse(status_code=200, content={
        "code": 5000, "message": f"服务内部错误：{type(exc).__name__}: {exc}"})


@app.get("/api/health")
def health():
    idx = get_index()
    return {"code": 0, "data": {"status": "ok", "kb_loaded": idx is not None,
                                "chunks": len(idx["chunks"]) if idx else 0}}


if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index_page():
    path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(path):
        return FileResponse(path)
    return JSONResponse({"message": "前端未找到，请访问 /docs 调试接口"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
