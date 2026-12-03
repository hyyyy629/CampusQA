# -*- coding: utf-8 -*-
"""用 Playwright + 本机 Edge 抓取系统真实运行截图（答辩/报告素材）。"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = os.getenv("CQA_BASE", "http://127.0.0.1:8000")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "figures")
os.makedirs(OUT, exist_ok=True)


def shot(page, name, full=False):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=full)
    print(f"  saved {name}")
    return path


def main():
    user = f"demo{int(time.time()) % 100000}"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(800)
        shot(page, "fig01_home.png")

        # 登录注册弹窗 → 注册并登录
        page.click("#loginBtn")
        page.wait_for_selector("#loginModal.show")
        shot(page, "fig02_register.png")
        page.click(".tab[data-auth='register']")
        page.fill("#authUser", user)
        page.fill("#authPwd", "campus123")
        page.fill("#authName", "何云")
        page.fill("#authNo", "2024900331")
        shot(page, "fig03_register_form.png")
        page.click("#authSubmit")
        page.wait_for_timeout(3600)   # 等 toast 消失，界面干净

        # 问答：正常问题
        page.fill("#question", "转专业需要满足什么条件？")
        page.click("#askBtn")
        page.wait_for_function(
            "document.querySelector('#answerCard').innerText.includes('引用来源')", timeout=60000)
        page.wait_for_timeout(600)
        shot(page, "fig04_qa_answer.png")

        # 问答：域外问题触发拒答
        page.fill("#question", "今天重庆天气怎么样？")
        page.click("#askBtn")
        page.wait_for_function(
            "document.querySelector('#answerCard').innerText.includes('超出知识库范围')", timeout=60000)
        page.wait_for_timeout(400)
        shot(page, "fig05_qa_refuse.png")

        # 语义检索（三种模式各截一张，用于对比）
        page.click(".nav-item[data-tab='search']")
        page.fill("#searchInput", "助学金 档次 金额")
        page.select_option("#searchMode", "keyword")
        page.click("#searchBtn")
        page.wait_for_timeout(700)
        shot(page, "fig18_keyword_search.png")
        page.select_option("#searchMode", "vector")
        page.click("#searchBtn")
        page.wait_for_timeout(700)
        shot(page, "fig19_vector_search.png")
        page.select_option("#searchMode", "hybrid")
        page.click("#searchBtn")
        page.wait_for_timeout(900)
        shot(page, "fig06_search.png")

        # 语料库
        page.click(".nav-item[data-tab='corpus']")
        page.wait_for_timeout(1200)
        shot(page, "fig07_corpus.png")
        page.click(".doc-row")
        page.wait_for_selector("#docModal.show")
        page.wait_for_timeout(400)
        shot(page, "fig08_doc_detail.png")
        page.click("#closeDocModal")
        page.click("#tokBtn")
        page.wait_for_timeout(600)
        shot(page, "fig09_tokenize.png")

        # 评测看板
        page.click(".nav-item[data-tab='eval']")
        page.click("#evalBtn")
        page.wait_for_function("document.querySelector('.metric-table') !== null", timeout=60000)
        page.wait_for_timeout(600)
        shot(page, "fig10_eval.png")

        # Swagger 接口文档（接口联调证据）
        page.goto(BASE + "/docs", wait_until="networkidle")
        page.wait_for_timeout(900)
        shot(page, "fig34_swagger.png")

        browser.close()
    print(f"figures -> {OUT}")


if __name__ == "__main__":
    sys.exit(main())
