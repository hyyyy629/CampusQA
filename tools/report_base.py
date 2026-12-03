# -*- coding: utf-8 -*-
"""生成《启明智答》项目说明书（Word）。

用法：python tools/make_report.py
输出：docs/自然语言处理_课程项目说明书_启明智答.docx
"""
import json
import os
import sqlite3
import time

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
OUT_DIR = os.path.join(ROOT, "docs")
OUT = os.path.join(OUT_DIR, "自然语言处理_课程项目说明书_启明智答.docx")

FIG_NO = [0]
TBL_NO = [0]

GROUP = [
    ("贺云", "2024900331", "核心功能一：校园语料库构建", "语料清洗、切分、入库与索引；数据层与整体架构；系统集成"),
    ("＿＿＿", "＿＿＿＿＿＿", "核心功能二：混合语义检索", "BM25/TF-IDF/LSA 三路召回与融合；评测集构建与指标分析"),
    ("＿＿＿", "＿＿＿＿＿＿", "核心功能三：RAG 智能问答", "上下文构造、提示词、抽取式兜底与拒答；问答前端交互"),
]


def load_json(path, default=None):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return default
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


METRICS = load_json("logs/metrics.json", {}).get("metrics", {})
API_TESTS = load_json("logs/api_tests.json", {})
CATS = []
try:
    conn = sqlite3.connect(os.path.join(ROOT, "data", "campus_qa.db"))
    CATS = conn.execute("SELECT category, COUNT(*) FROM documents GROUP BY category "
                        "ORDER BY COUNT(*) DESC").fetchall()
    conn.close()
except Exception:
    CATS = []


# ---------------------------------------------------------------- 基础排版
def set_run_font(run, name="宋体", size=12, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def init_styles(doc):
    st = doc.styles["Normal"]
    st.font.name = "宋体"
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    pf = st.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)

    for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
        h = doc.styles[name]
        h.font.name = "黑体"
        h.font.size = Pt(size)
        h.font.bold = True
        h.font.color.rgb = RGBColor(0, 0, 0)
        h.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        h.paragraph_format.space_before = Pt(12 if size >= 14 else 8)
        h.paragraph_format.space_after = Pt(6)
        h.paragraph_format.line_spacing = 1.25


def H(doc, level, text):
    p = doc.add_heading(level=level)
    run = p.add_run(text)
    set_run_font(run, "黑体", {1: 16, 2: 14, 3: 12}[level], bold=True, color=(0, 0, 0))
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def P(doc, text, indent=True, size=12, align=None, space_after=0, bold=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(24) if indent else Pt(0)
    pf.space_after = Pt(space_after)
    if align:
        p.alignment = align
    run = p.add_run(text)
    set_run_font(run, "宋体", size, bold=bold)
    return p


def PL(doc, label, text, indent=True):
    """带加粗小标签的段落，用于“① 功能描述：……”这类格式。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(0)
    pf.space_after = Pt(2)
    r1 = p.add_run(label)
    set_run_font(r1, "黑体", 12, bold=True)
    r2 = p.add_run(text)
    set_run_font(r2, "宋体", 12)
    return p


def BULLET(doc, text, size=12):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    set_run_font(run, "宋体", size)
    return p


def FIGURE(doc, filename, caption, width=15.2):
    path = os.path.join(FIG, filename)
    if not os.path.exists(path):
        P(doc, f"【缺少图片 {filename}】", indent=False)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width))
    FIG_NO[0] += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    run = cap.add_run(f"图{FIG_NO[0]}　{caption}")
    set_run_font(run, "宋体", 10.5)
    return FIG_NO[0]


def TABLE(doc, headers, rows, caption, widths=None, size=9.5):
    TBL_NO[0] += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(3)
    run = cap.add_run(f"表{TBL_NO[0]}　{caption}")
    set_run_font(run, "宋体", 10.5)

    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = para.add_run(h)
        set_run_font(r, "黑体", size, bold=True)
        shade(cell, "EEF3FB")
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            para.paragraph_format.line_spacing = 1.15
            r = para.add_run(str(val))
            set_run_font(r, "宋体", size)
    if widths:
        total_w = sum(widths)
        if total_w > 16.0:                      # 正文可用宽度 16cm，超宽时按比例压缩
            widths = [w * 16.0 / total_w for w in widths]
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    return TBL_NO[0]


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def CODE_TEXT(doc, text, size=9):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    set_run_font(run, "Consolas", size)
    return p


def add_field(paragraph, instr, placeholder=""):
    r = paragraph.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (fld, it, sep, t, end):
        r._r.append(el)
    return r


def add_page_number(section):
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("第 ")
    set_run_font(r, "宋体", 9)
    add_field(footer, "PAGE", "1")
    r2 = footer.add_run(" 页")
    set_run_font(r2, "宋体", 9)


def add_header(section, text):
    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = hp.add_run(text)
    set_run_font(run, "宋体", 9, color=(110, 120, 140))


# ---------------------------------------------------------------- 封面与目录
def cover(doc):
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("《自然语言处理》课程期末项目")
    set_run_font(r, "黑体", 16, bold=True)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("启明智答：校园智能知识问答系统")
    set_run_font(r, "黑体", 26, bold=True, color=(29, 78, 216))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("设计与实现")
    set_run_font(r, "黑体", 26, bold=True, color=(29, 78, 216))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("——项目说明书（实验报告）")
    set_run_font(r, "楷体", 15)

    for _ in range(3):
        doc.add_paragraph()

    info = [("课程名称", "自然语言处理"),
            ("项目名称", "启明智答：校园智能知识问答系统"),
            ("班　　级", "＿＿＿＿＿＿＿＿"),
            ("小组人数", "3 人"),
            ("组　　长", "贺云　2024900331"),
            ("小组成员", "＿＿＿（学号＿＿＿）、＿＿＿（学号＿＿＿）"),
            ("指导教师", "＿＿＿＿＿＿"),
            ("完成日期", time.strftime("%Y 年 %m 月"))]
    t = doc.add_table(rows=0, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for k, v in info:
        cells = t.add_row().cells
        cells[0].text = ""
        cells[1].text = ""
        p0 = cells[0].paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r0 = p0.add_run(k + "：")
        set_run_font(r0, "宋体", 12)
        p1 = cells[1].paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r1 = p1.add_run(v)
        set_run_font(r1, "宋体", 12)
        cells[0].width = Cm(4.6)
        cells[1].width = Cm(9.4)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def abstract(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("摘　要")
    set_run_font(r, "黑体", 15, bold=True)
    P(doc, "针对高校校园事务信息分散、口语化提问难以命中制度原文、通用大模型回答政策问题容易"
           "编造细节等问题，本组设计并实现了校园智能知识问答系统“启明智答”。系统以 50 篇、约 1.26 万字的"
           "校园制度语料为基础，构建了“语料库构建—混合语义检索—RAG 智能问答”的完整业务链路，"
           "并实现三个可独立讲解、可交互验证的核心功能。")
    P(doc, "算法上，系统自行实现 Okapi BM25 稀疏检索、字符 2–3 元 TF-IDF 与基于 SVD 的潜在语义分析"
           "（LSA）三路召回，按 0.60∶0.20∶0.20 加权并叠加倒数排名融合（RRF）与标题覆盖率奖励；"
           "生成环节优先调用 OpenAI 兼容大模型并强制标注引用，未配置密钥或调用失败时自动回退到"
           "文档内句子级抽取式生成；同时以“词项覆盖率 0.6 + 语义余弦 0.4”的置信度实现域外问题拒答。")
    P(doc, "系统采用 FastAPI + SQLite + 原生前端实现，具备语料上传、索引重建、问答历史与评测看板等辅助功能。"
           "在 27 条自建评测集上，混合检索 Recall@1 为 0.9167、Recall@5 为 1.0000、MRR 为 0.9583，"
           "域外问题拒答准确率 1.0000；28 条接口测试全部通过，检索平均耗时低于 2 ms。")
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    r = p.add_run("关键词：")
    set_run_font(r, "黑体", 12, bold=True)
    r = p.add_run("自然语言处理；检索增强生成；BM25；潜在语义分析；智能问答")
    set_run_font(r, "宋体", 12)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def toc(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("目　　录")
    set_run_font(r, "黑体", 15, bold=True)
    para = doc.add_paragraph()
    add_field(para, 'TOC \\o "1-3" \\h \\z \\u', "（在 Word 中按 Ctrl+A 后 F9，或右键“更新域”，即可生成目录）")
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
