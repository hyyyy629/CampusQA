# -*- coding: utf-8 -*-
"""鉴权路由：注册、登录、当前用户。"""
from fastapi import APIRouter, Header

from ..db import get_conn, now_str
from ..schemas import LoginIn, RegisterIn
from ..security import create_token, hash_password, parse_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def current_user(authorization: str = Header(None)):
    """从 Authorization: Bearer <token> 中解析用户；未登录访问历史等接口时返回 None。"""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    uid = parse_token(authorization[7:])
    if not uid:
        return None
    with get_conn() as conn:
        row = conn.execute("SELECT id, username, name, student_no, role FROM users WHERE id=?",
                           (uid,)).fetchone()
    return dict(row) if row else None


@router.post("/register")
def register(body: RegisterIn):
    with get_conn() as conn:
        if conn.execute("SELECT 1 FROM users WHERE username=?", (body.username,)).fetchone():
            return {"code": 1001, "message": "用户名已存在"}
        conn.execute(
            "INSERT INTO users(username,password_hash,name,student_no,role,created_at) "
            "VALUES(?,?,?,?,?,?)",
            (body.username, hash_password(body.password), body.name or body.username,
             body.student_no, "student", now_str()))
        uid = conn.execute("SELECT id FROM users WHERE username=?", (body.username,)).fetchone()["id"]
    return {"code": 0, "message": "注册成功", "data": {"token": create_token(uid), "user_id": uid}}


@router.post("/login")
def login(body: LoginIn):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (body.username,)).fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        return {"code": 1002, "message": "用户名或密码错误"}
    return {"code": 0, "message": "登录成功",
            "data": {"token": create_token(row["id"]),
                     "user": {"id": row["id"], "username": row["username"],
                              "name": row["name"], "role": row["role"]}}}


@router.get("/me")
def me(authorization: str = Header(None)):
    u = current_user(authorization)
    if not u:
        return {"code": 1003, "message": "未登录或登录已过期"}
    return {"code": 0, "data": u}
