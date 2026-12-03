# -*- coding: utf-8 -*-
"""用 Edge 打开导出的 PDF，按页号截图，用于版式抽查。"""
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(ROOT, "docs", "preview_v2.pdf")
OUT = os.path.join(ROOT, "docs", "_preview")
os.makedirs(OUT, exist_ok=True)

PAGES = [1, 2, 3, 5, 7, 10, 14, 18, 22, 26, 30, 34, 38, 42]


def main():
    url = "file:///" + PDF.replace("\\", "/")
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 900, "height": 1180}, device_scale_factor=1.4)
        for n in PAGES:
            page.goto(f"{url}#page={n}&zoom=100", wait_until="load")
            page.wait_for_timeout(1200)
            page.screenshot(path=os.path.join(OUT, f"p{n:02d}.png"))
            print("page", n)
        b.close()


if __name__ == "__main__":
    sys.exit(main())
