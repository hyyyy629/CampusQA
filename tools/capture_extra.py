# -*- coding: utf-8 -*-
"""补充截图：检索分词、抽取式答案、历史记录、大模型回退。

用法：python tools/capture_extra.py normal|llm
"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = os.getenv("CQA_BASE", "http://127.0.0.1:8000")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "figures")


def shot(page, name, full=False, clip=None):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=full, clip=clip)
    print(f"  saved {name}")


def register(page, name="何云"):
    user = f"demo{int(time.time()) % 100000}"
    page.click("#loginBtn")
    page.wait_for_selector("#loginModal.show")
    page.click(".tab[data-auth='register']")
    page.fill("#authUser", user)
    page.fill("#authPwd", "campus123")
    page.fill("#authName", name)
    page.fill("#authNo", "2024900331")
    page.click("#authSubmit")
    page.wait_for_timeout(3600)


def normal(page):
    register(page)
    # 1) 检索页：分词结果与三路得分
    page.click(".nav-item[data-tab='search']")
    page.fill("#searchInput", "助学贷款 额度 还款")
    page.select_option("#searchMode", "hybrid")
    page.click("#searchBtn")
    page.wait_for_timeout(800)
    box = page.locator("#searchInput").bounding_box()
    meta = page.locator("#searchMeta").bounding_box()
    clip = {"x": box["x"] - 18, "y": box["y"] - 26,
            "width": 1440 - (box["x"] - 18) - 22,
            "height": (meta["y"] + meta["height"] + 10) - (box["y"] - 26)}
    shot(page, "fig20_search_tokens.png", clip=clip)

    # 2) 抽取式答案（国家奖学金）
    page.click(".nav-item[data-tab='qa']")
    page.uncheck("#useLLM")
    page.fill("#question", "国家奖学金的金额和申请条件是什么？")
    page.click("#askBtn")
    page.wait_for_function(
        "document.querySelector('#answerCard').innerText.includes('引用来源')", timeout=60000)
    page.wait_for_timeout(500)
    shot(page, "fig22_grant_answer.png")

    # 3) 历史记录（再问一条后回到问答页）
    page.fill("#question", "宿舍可以使用哪些电器？")
    page.click("#askBtn")
    page.wait_for_function(
        "document.querySelector('#answerCard').innerText.includes('引用来源')", timeout=60000)
    page.click(".nav-item[data-tab='qa']")
    page.wait_for_timeout(500)
    page.click(".nav-item[data-tab='search']")
    page.wait_for_timeout(300)
    page.click(".nav-item[data-tab='qa']")
    page.wait_for_timeout(900)
    shot(page, "fig23_history.png")


def llm(page):
    register(page)
    page.check("#useLLM")
    page.fill("#question", "图书馆本科生能借几本书，借多久？")
    page.click("#askBtn")
    page.wait_for_function(
        "document.querySelector('#answerCard').innerText.includes('已回退')", timeout=60000)
    page.wait_for_timeout(400)
    shot(page, "fig21_llm_fallback.png")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "normal"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(800)
        normal(page) if mode == "normal" else llm(page)
        browser.close()
    print("done", mode)


if __name__ == "__main__":
    sys.exit(main())
