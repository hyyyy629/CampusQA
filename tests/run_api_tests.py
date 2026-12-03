# -*- coding: utf-8 -*-
"""接口测试：覆盖正常输入、异常输入与边界输入，输出真实响应。

运行：python tests/run_api_tests.py（需先启动服务）
结果写入 logs/api_tests.txt 与 logs/api_tests.json，供报告截图与统计引用。
"""
import json
import os
import sys
import time

import requests

BASE = os.getenv("CQA_BASE", "http://127.0.0.1:8000")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(ROOT, "logs")
results = []
TOKEN = {"t": ""}


def call(name, expect, method, path, body=None, token=None, files=None, note=""):
    url = BASE + path
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    t0 = time.perf_counter()
    try:
        if files:
            r = requests.post(url, files=files, data=body or {}, timeout=30)
            payload = r.json()
        elif method == "GET":
            r = requests.get(url, headers=headers, timeout=30)
            payload = r.json()
        else:
            r = requests.post(url, json=body, headers=headers, timeout=30)
            payload = r.json()
    except Exception as e:
        payload = {"error": str(e)}
    cost = int((time.perf_counter() - t0) * 1000)
    code = payload.get("code", "HTTP422" if "detail" in payload else "ERR")
    ok = (code == expect)
    results.append({"case": name, "expect": expect, "actual": code, "ok": ok,
                    "cost_ms": cost, "note": note,
                    "resp": json.dumps(payload, ensure_ascii=False)[:600]})
    flag = "PASS" if ok else "FAIL"
    print(f"[{flag}] {name:<28} expect={expect:<8} actual={code}  {cost}ms  {note}")
    return payload


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    print(f"=== 接口测试开始 @ {BASE} ===")

    call("健康检查", 0, "GET", "/api/health")
    uname = f"stu{int(time.time()) % 100000}"
    call("注册-正常", 0, "POST", "/api/auth/register",
         {"username": uname, "password": "campus123", "name": "测试学生", "student_no": "2024900331"})
    call("注册-用户名已存在", 1001, "POST", "/api/auth/register",
         {"username": uname, "password": "campus123"}, note="重复注册")
    call("注册-密码过短", "HTTP422", "POST", "/api/auth/register",
         {"username": uname + "x", "password": "123"}, note="边界：5 位密码")
    call("登录-密码错误", 1002, "POST", "/api/auth/login",
         {"username": uname, "password": "wrong123"})
    login = call("登录-正常", 0, "POST", "/api/auth/login",
                 {"username": uname, "password": "campus123"})
    TOKEN["t"] = login.get("data", {}).get("token", "")

    call("问答-正常（转专业）", 0, "POST", "/api/qa",
         {"question": "转专业需要满足什么条件？", "top_k": 5, "mode": "hybrid", "use_llm": False})
    call("问答-域外问题拒答", 0, "POST", "/api/qa",
         {"question": "今天重庆天气怎么样？", "use_llm": False}, note="应触发拒答")
    call("问答-空问题", "HTTP422", "POST", "/api/qa", {"question": "", "use_llm": False}, note="边界：空串")
    call("问答-超长问题", "HTTP422", "POST", "/api/qa",
         {"question": "转" * 301, "use_llm": False}, note="边界：301 字")
    call("问答-非法模式", "HTTP422", "POST", "/api/qa",
         {"question": "转专业流程", "mode": "invalid", "use_llm": False}, note="枚举校验")

    call("检索-BM25", 0, "POST", "/api/search", {"query": "助学金 档次", "mode": "keyword"})
    call("检索-语义向量", 0, "POST", "/api/search", {"query": "助学金 档次", "mode": "vector"})
    call("检索-类别过滤", 0, "POST", "/api/search",
         {"query": "借阅", "mode": "hybrid", "category": "图书馆"})
    call("检索-空查询", "HTTP422", "POST", "/api/search", {"query": ""}, note="边界：空串")
    call("检索-top_k 越界", "HTTP422", "POST", "/api/search",
         {"query": "宿舍", "top_k": 99}, note="边界：超出 20")

    call("语料统计", 0, "GET", "/api/corpus/stats")
    call("文档列表-分页", 0, "GET", "/api/corpus/docs?page=1&size=5")
    call("文档详情-存在", 0, "GET", "/api/corpus/docs/KB002")
    call("文档详情-不存在", 2001, "GET", "/api/corpus/docs/KB999")
    call("分词-正常", 0, "POST", "/api/corpus/tokenize",
         {"text": "本科生申请转专业须在每年4月第2周提交申请。"})
    call("分词-空文本", 2005, "POST", "/api/corpus/tokenize", {"text": ""}, note="边界：空串")
    call("上传-非 txt 文件", 2003, "POST", "/api/corpus/upload", {"category": "教务管理"},
         files={"file": ("test.md", "# 说明\n这是 markdown。".encode("utf-8"), "text/markdown")},
         note="异常：格式校验")
    call("上传-正文过短", 2004, "POST", "/api/corpus/upload", {"category": "教务管理"},
         files={"file": ("short.txt", "太短。".encode("utf-8"), "text/plain")}, note="边界：少于 30 字")

    call("历史-未登录", 1003, "GET", "/api/history?type=qa", note="未携带令牌")
    call("历史-已登录", 0, "GET", "/api/history?type=qa", token=TOKEN["t"])
    call("评测-三模式", 0, "POST", "/api/eval/run", {"modes": ["keyword", "vector", "hybrid"]})
    call("评测-最近一次", 0, "GET", "/api/eval/latest")

    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    print(f"\n=== 结果：{passed}/{total} 通过，通过率 {passed / total:.1%} ===")

    with open(os.path.join(LOG_DIR, "api_tests.json"), "w", encoding="utf-8") as f:
        json.dump({"base": BASE, "passed": passed, "total": total, "cases": results},
                  f, ensure_ascii=False, indent=2)
    with open(os.path.join(LOG_DIR, "api_tests.txt"), "w", encoding="utf-8") as f:
        f.write(f"接口测试报告  目标：{BASE}  时间：{time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"用例数 {total}，通过 {passed}，通过率 {passed / total:.1%}\n\n")
        for r in results:
            f.write(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['case']} | 期望 {r['expect']} "
                    f"实际 {r['actual']} | {r['cost_ms']}ms | {r['note']}\n")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
