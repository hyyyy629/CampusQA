# -*- coding: utf-8 -*-
"""生成《启明智答》项目说明书。

用法：python tools/make_report.py
输出：docs/自然语言处理_课程项目说明书_启明智答.docx
"""
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import report_base as B            # noqa: E402
import report_ch123 as C1          # noqa: E402
import report_ch34 as C34          # noqa: E402
import report_ch4b as C4B          # noqa: E402
import report_ch5 as C5            # noqa: E402


def page_setup(doc):
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.4)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.6)
    sec.right_margin = Cm(2.4)
    B.add_header(sec, "《自然语言处理》课程期末项目　·　启明智答：校园智能知识问答系统")
    B.add_page_number(sec)


def enable_update_fields(doc):
    """让 Word 打开文档时提示更新域，从而自动生成/刷新目录页码。"""
    settings = doc.settings.element
    uf = settings.find(qn("w:updateFields"))
    if uf is None:
        uf = OxmlElement("w:updateFields")
        settings.append(uf)
    uf.set(qn("w:val"), "true")


def main():
    os.makedirs(B.OUT_DIR, exist_ok=True)
    doc = Document()
    B.init_styles(doc)
    page_setup(doc)

    B.cover(doc)
    B.abstract(doc)
    B.toc(doc)

    C1.chapter1(doc)
    C1.chapter2(doc)
    C1.chapter3(doc)
    C34.chapter3_tail(doc)
    C34.chapter4(doc)
    C4B.chapter4b(doc)
    C5.chapter5(doc)
    C5.references(doc)
    C5.appendix(doc)

    enable_update_fields(doc)
    doc.save(B.OUT)
    print(f"图 {B.FIG_NO[0]} 张，表 {B.TBL_NO[0]} 个")
    print("saved ->", B.OUT)


if __name__ == "__main__":
    sys.exit(main())
