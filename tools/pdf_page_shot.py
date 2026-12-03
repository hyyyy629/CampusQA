# -*- coding: utf-8 -*-
"""把 docs/_preview/page_XX.pdf 逐页截图，便于抽查版式。"""
import glob
import os

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "_preview")


def main():
    files = sorted(glob.glob(os.path.join(OUT, "page_*.pdf")))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 1000, "height": 1300}, device_scale_factor=2)
        for f in files:
            page.goto("file:///" + f.replace("\\", "/"), wait_until="load")
            page.wait_for_timeout(1200)
            for _ in range(4):
                page.keyboard.press("Control+-")
                page.wait_for_timeout(250)
            png = f.replace(".pdf", ".png")
            page.screenshot(path=png)
            print("shot", os.path.basename(png))
        b.close()


if __name__ == "__main__":
    main()

