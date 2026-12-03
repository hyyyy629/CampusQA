# -*- coding: utf-8 -*-
"""生成答辩 PPT（16:9，白底蓝主色），素材全部使用 figures/ 下的真实截图。

用法：python tools/make_ppt.py
输出：docs/启明智答_答辩PPT.pptx
"""
import os
import sys

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "docs", "启明智答_答辩PPT.pptx")

W, H = 13.333, 7.5
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
NAVY = RGBColor(0x0F, 0x17, 0x2A)
INK = RGBColor(0x1E, 0x29, 0x3B)
GRAY = RGBColor(0x64, 0x74, 0x8B)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
BORDER = RGBColor(0xDB, 0xE2, 0xEC)
GREEN = RGBColor(0x05, 0x96, 0x69)
ORANGE = RGBColor(0xD9, 0x77, 0x06)
RED = RGBColor(0xDC, 0x26, 0x26)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "微软雅黑"


def set_font(run, size=16, bold=False, color=INK, name=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", name)


def textbox(slide, x, y, w, h, text, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, line=1.35, space_after=6):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = ln
        set_font(run, size, bold, color)
    return box


def rect(slide, x, y, w, h, fill=LIGHT, line=None, radius=False):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    if radius:
        shp.adjustments[0] = 0.08
    return shp


def pic(slide, x, y, max_w, max_h, name):
    path = os.path.join(FIG, name)
    if not os.path.exists(path):
        rect(slide, x, y, max_w, max_h, fill=RGBColor(0xE2, 0xE8, 0xF0), line=BORDER)
        textbox(slide, x + 0.2, y + max_h / 2 - 0.2, max_w - 0.4, 0.4, f"缺少图片 {name}", 12, color=GRAY)
        return
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    slide.shapes.add_picture(path, Inches(x + (max_w - w) / 2), Inches(y + (max_h - h) / 2),
                             Inches(w), Inches(h))


def head(slide, title, kicker="", sub=""):
    rect(slide, 0.9, 0.62, 0.09, 0.55, fill=BLUE)
    if kicker:
        textbox(slide, 1.16, 0.55, 9.0, 0.3, kicker, 12, color=BLUE, bold=True)
        textbox(slide, 1.16, 0.86, 10.6, 0.55, title, 27, bold=True, color=NAVY)
    else:
        textbox(slide, 1.16, 0.62, 10.6, 0.6, title, 27, bold=True, color=NAVY)
    if sub:
        textbox(slide, 1.16, 1.44, 11.0, 0.4, sub, 14, color=GRAY)


def foot(slide, idx, text="启明智答 · 校园智能知识问答系统"):
    textbox(slide, 0.9, 6.95, 8.0, 0.3, text, 11, color=GRAY)
    textbox(slide, 11.9, 6.95, 0.6, 0.3, str(idx), 11, color=GRAY, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def bullets(slide, x, y, w, items, size=16, gap=0.72, dot=BLUE):
    for i, (t, d) in enumerate(items):
        yy = y + i * gap
        rect(slide, x, yy + 0.06, 0.09, 0.09, fill=dot)
        textbox(slide, x + 0.28, yy - 0.04, w - 0.28, 0.34, t, size, bold=True, color=NAVY)
        textbox(slide, x + 0.28, yy + 0.28, w - 0.28, 0.36, d, size - 2, color=GRAY)


def table(slide, x, y, w, rows, headers, col_w=None, size=13, row_h=0.36):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y),
                                   Inches(w), Inches(row_h * (len(rows) + 1)))
    tbl = shape.table
    if col_w:
        total = sum(col_w)
        for i, cw in enumerate(col_w):
            tbl.columns[i].width = Emu(int(Inches(w) * cw / total))
    for i, h in enumerate(headers):
        cell = tbl.cell(0, i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = BLUE
        cell.margin_left = Inches(0.1)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.paragraphs[0].text = ""
        r = tf.paragraphs[0].add_run()
        r.text = h
        set_font(r, size, True, WHITE)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if ri % 2 else RGBColor(0xF8, 0xFA, 0xFC)
            cell.margin_left = Inches(0.1)
            cell.margin_right = Inches(0.06)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            tf.paragraphs[0].text = ""
            r = tf.paragraphs[0].add_run()
            r.text = str(val)
            set_font(r, size, ci == 0, INK if ci else NAVY)
    for r in tbl.rows:
        r.height = Inches(row_h)
    return tbl


def slide_blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    n = [0]

    def new():
        n[0] += 1
        s = slide_blank(prs)
        bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = WHITE
        bg.line.fill.background()
        bg.shadow.inherit = False
        return s

    # ---------------------------------------------------------------- 1 封面
    s = new()
    rect(s, 0, 0, W, 0.18, fill=BLUE)
    textbox(s, 0.9, 1.15, 6.6, 0.4, "《自然语言处理》课程期末项目 · 小组答辩", 14, color=BLUE, bold=True)
    textbox(s, 0.9, 1.62, 6.4, 1.0, "启明智答", 52, bold=True, color=NAVY)
    textbox(s, 0.9, 2.62, 6.4, 0.9, "校园智能知识问答系统", 30, bold=True, color=BLUE)
    textbox(s, 0.9, 3.55, 6.2, 1.4,
            "语料库构建 · 混合语义检索 · RAG 智能问答\n50 篇校园制度语料，答得准、有出处、答不了就拒答",
            15, color=GRAY, line=1.5)
    rect(s, 0.9, 5.1, 4.6, 0.02, fill=BORDER)
    textbox(s, 0.9, 5.25, 6.2, 1.0,
            "组　长：贺云　2024900331\n组　员：＿＿＿、＿＿＿　　指导教师：＿＿＿\n2026 年 12 月",
            13, color=INK, line=1.6)
    pic(s, 7.6, 1.1, 5.1, 5.3, "fig04_qa_answer.png")
    notes(s, "各位老师好，我们是三人小组，项目叫“启明智答”，做一个面向本校学生的校园制度问答系统。"
             "右边这张就是系统的真实运行界面：问“转专业需要什么条件”，系统给出带引用的答案。"
             "接下来我按背景、设计、三个核心功能、测试结果、分工的顺序汇报，全程控制在 10 分钟以内。")

    # ---------------------------------------------------------------- 2 目录
    s = new()
    head(s, "汇报路线", "目录")
    items = [("01　为什么做", "校园信息分散、词面鸿沟、大模型编造风险"),
             ("02　做成什么样", "系统架构、功能分解、技术选型"),
             ("03　三个核心功能", "语料库构建、混合语义检索、RAG 问答"),
             ("04　效果怎么样", "27 条评测集、28 条接口用例、拒答表现"),
             ("05　分工与改进", "成员分工、不足与后续计划")]
    for i, (t, d) in enumerate(items):
        y = 1.95 + i * 0.92
        rect(s, 1.1, y, 11.1, 0.76, fill=LIGHT if i % 2 == 0 else WHITE, line=BORDER, radius=True)
        textbox(s, 1.4, y + 0.12, 2.6, 0.4, t, 18, bold=True, color=BLUE)
        textbox(s, 4.0, y + 0.16, 7.8, 0.4, d, 15, color=GRAY)
    foot(s, n[0])
    notes(s, "汇报分五部分。前两部分讲为什么做、系统长什么样，第三部分是重点，三个人各讲一个核心功能，"
             "第四部分给测试和评测数据，最后是分工和改进方向。")

    # ---------------------------------------------------------------- 3 背景
    s = new()
    head(s, "校园制度信息分散，学生问不清、搜索找不到", "01 · 项目背景")
    cols = [("信息分散", "学籍、奖助、图书馆、后勤分属十余个部门，\n学生要在几十份制度文件之间反复查找", BLUE),
            ("词面鸿沟", "“借书能借几本”“饭卡丢了咋办”与制度原文\n“借阅数量”“挂失补办”对不上，站内搜索命中率低", ORANGE),
            ("编造风险", "通用大模型能答得通顺，但金额、时限、条件\n容易编造，校园场景不能接受", RED)]
    for i, (t, d, c) in enumerate(cols):
        x = 0.95 + i * 4.05
        rect(s, x, 1.95, 3.75, 2.5, fill=WHITE, line=BORDER, radius=True)
        rect(s, x, 1.95, 3.75, 0.09, fill=c)
        textbox(s, x + 0.3, 2.2, 3.2, 0.4, t, 19, bold=True, color=c)
        textbox(s, x + 0.3, 2.72, 3.2, 1.5, d, 14, color=INK, line=1.55)
    rect(s, 0.95, 4.75, 11.8, 1.5, fill=LIGHT, radius=True)
    textbox(s, 1.25, 4.95, 11.2, 1.1,
            "项目定位：把分散的制度文本收敛成一个自然语言入口 —— 答得出、答得准、答得可溯源、答不了就拒答",
            17, bold=True, color=NAVY, line=1.4)
    foot(s, n[0])
    notes(s, "先讲三个痛点。第一是信息分散，学生找一个流程要跨很多部门网站。第二是词面鸿沟，学生口语化问法"
             "和制度书面语对不上，关键词搜索经常搜不到。第三是直接调大模型的风险，政策金额时限它敢编，这在校园场景不可接受。"
             "所以我们的定位是：答得出、答得准、可溯源、答不了就拒答。")

    # ---------------------------------------------------------------- 4 功能全景
    s = new()
    head(s, "三个核心功能 + 五个辅助功能，构成一条完整业务链", "02 · 目标与功能")
    cores = [("核心功能一", "校园语料库构建", "采集清洗 → 切分 → 入库 → 建索引", BLUE),
             ("核心功能二", "混合语义检索", "BM25 + 字符 TF-IDF + LSA 三路融合", GREEN),
             ("核心功能三", "RAG 智能问答", "检索 Top-5 → 生成 / 回退 → 引用 → 拒答", ORANGE)]
    for i, (k, t, d, c) in enumerate(cores):
        x = 0.95 + i * 4.05
        rect(s, x, 1.8, 3.75, 1.72, fill=WHITE, line=c, radius=True)
        textbox(s, x + 0.3, 1.95, 3.2, 0.3, k, 13, bold=True, color=c)
        textbox(s, x + 0.3, 2.26, 3.2, 0.4, t, 20, bold=True, color=NAVY)
        textbox(s, x + 0.3, 2.74, 3.2, 0.7, d, 13, color=GRAY, line=1.45)
    textbox(s, 0.95, 3.66, 11.8, 0.3, "辅助功能：注册登录鉴权 · 问答与检索历史 · 语料上传与重建索引 · 分词词性演示 · 检索评测看板",
            13, color=GRAY)
    pic(s, 0.95, 4.02, 11.8, 2.8, "fig12_modules.png")
    foot(s, n[0])
    notes(s, "按要求三个核心功能对应三个人。功能一是把原始 txt 变成可检索知识库，功能二是三路召回融合排序，"
             "功能三是基于检索结果生成带引用的回答。下面这条灰色是辅助功能，不计入核心功能数量，但支撑了操作入口。")

    # ---------------------------------------------------------------- 5 技术选型
    s = new()
    head(s, "FastAPI + SQLite + 原生前端，零构建依赖、答辩现场可跑", "02 · 技术选型")
    table(s, 1.0, 1.95, 11.3,
          [["前端", "HTML5 / CSS3 / 原生 JS + fetch", "免 npm 安装，双击即用"],
           ["后端", "FastAPI 0.165 + Uvicorn", "自动 Swagger、Pydantic 校验"],
           ["算法", "jieba 0.42 + numpy 2.4 + joblib", "BM25 / TF-IDF / SVD 全部自实现"],
           ["生成", "OpenAI 兼容大模型（可选）", "未配置密钥时自动抽取式兜底"],
           ["存储", "SQLite 7 张表 + joblib 索引", "满足数据库要求，零安装"]],
          ["层次", "选型", "理由"], col_w=[1.4, 5.2, 5.4], size=14, row_h=0.62)
    rect(s, 1.0, 5.7, 11.3, 0.85, fill=LIGHT, radius=True)
    textbox(s, 1.25, 5.85, 10.9, 0.6,
            "为什么自实现算法：本机安全策略拦截 sklearn / scipy 编译扩展，且自实现后每个公式都能讲清楚、参数可查",
            13, color=INK)
    foot(s, n[0])
    notes(s, "技术栈刻意选得轻。前端原生 JS，是为了答辩现场不用装 node；后端 FastAPI 自带 Swagger，"
             "可以现场调接口；算法层没有用 sklearn，一方面是本机安全策略会拦 scipy 的 DLL，"
             "另一方面自实现之后 BM25 和 SVD 的每个参数我们都能解释，符合课程要求。")

    # ---------------------------------------------------------------- 6 架构
    s = new()
    head(s, "五层架构：展示、服务、算法、数据与可选大模型", "02 · 系统设计")
    pic(s, 0.95, 1.9, 8.1, 4.6, "fig11_arch.png")
    steps = [("①", "前端提问", "携带令牌调用 /api/qa"),
             ("②", "检索取证", "三路打分融合，取 Top-5 知识块"),
             ("③", "拼装资料", "编号上下文，控制 1500 字内"),
             ("④", "生成答案", "大模型或抽取式兜底，标注 [n]"),
             ("⑤", "返回落库", "回答 + 引用 + 置信度写入 SQLite")]
    for i, (k, t, d) in enumerate(steps):
        y = 1.95 + i * 0.92
        textbox(s, 9.35, y, 0.4, 0.35, k, 15, bold=True, color=BLUE)
        textbox(s, 9.7, y - 0.02, 3.0, 0.32, t, 15, bold=True, color=NAVY)
        textbox(s, 9.7, y + 0.3, 3.0, 0.4, d, 12, color=GRAY, line=1.3)
    foot(s, n[0])
    notes(s, "架构分五层。上面是前端四个页面，中间是 FastAPI 路由，下面是算法层和数据层，最右是可选的模型服务。"
             "右边这五步就是一次问答的真实数据流：提问、检索、拼资料、生成、返回并落库。")

    # ---------------------------------------------------------------- 7 功能一
    s = new()
    head(s, "功能一：把 50 篇制度文本变成可检索的知识库", "03 · 核心功能一　贺云")
    stats = [("50", "篇制度文档"), ("52", "个知识块"), ("12558", "字语料"), ("1.27", "秒构建")]
    for i, (v, k) in enumerate(stats):
        x = 0.95 + i * 2.95
        rect(s, x, 1.75, 2.7, 0.95, fill=LIGHT, radius=True)
        textbox(s, x, 1.83, 2.7, 0.5, v, 22, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
        textbox(s, x, 2.33, 2.7, 0.3, k, 12, color=GRAY, align=PP_ALIGN.CENTER)
    bullets(s, 0.95, 3.05, 6.0, [("清洗：只转全角数字字母，保留中文标点", "NFKC 会把“；：”变 ASCII，导致分句失效"),
                                 ("切分：按句聚合 + 60 字重叠", "320 字一块，跨块条款各有上下文"),
                                 ("去重：正文前 800 字 MD5 指纹", "整篇转载直接判重，O(1) 复杂度")], size=14, gap=0.78)
    pic(s, 7.15, 2.95, 5.4, 3.75, "fig40_term_build.png")
    foot(s, n[0])
    notes(s, "功能一我负责。四个数字：50 篇、52 块、12558 字、构建 1.27 秒。三件事最关键：清洗不能全角转半角，"
             "否则标点就毁了；切分要按句聚合加重叠，不然条款会被切断；去重用指纹，整篇转载一秒判重。"
             "右边是构建流水线的真实终端输出。")

    # ---------------------------------------------------------------- 8 功能二
    s = new()
    head(s, "功能二：BM25 + 字符 TF-IDF + LSA 三路召回融合", "03 · 核心功能二　＿＿＿")
    rect(s, 0.95, 1.9, 6.2, 2.5, fill=WHITE, line=BORDER, radius=True)
    textbox(s, 1.2, 2.05, 5.7, 0.35, "融合公式", 14, bold=True, color=BLUE)
    textbox(s, 1.2, 2.45, 5.7, 1.85,
            "fused = 0.60·BM25 + 0.20·TF-IDF + 0.20·LSA\n"
            "        + 0.15·RRF + 0.12·标题覆盖率\n"
            "confidence = 0.6·词项覆盖率 + 0.4·语义余弦",
            13, color=INK, line=1.6)
    table(s, 0.95, 4.6, 6.2,
          [["0.60", "BM25", "关键词命中，长文档长度惩罚"],
           ["0.20", "字符 TF-IDF", "2–3 元字符，抗错字与词形变化"],
           ["0.20", "LSA 51 维", "同义不同词，SVD 降维后余弦"]],
          ["权重", "通道", "作用"], col_w=[1.1, 2.2, 4.3], size=12, row_h=0.5)
    pic(s, 7.05, 1.9, 5.4, 4.4, "fig06_search.png")
    foot(s, n[0])
    notes(s, "功能二由＿＿＿负责。三路通道各有分工：BM25 看关键词，字符 n-gram 抗错字和词形变化，LSA 处理同义不同词。"
             "权重不是拍脑袋，是网格搜索出来的 0.6/0.2/0.2，指标最高。右边是混合检索的真实结果，每条都能看到三路分项得分。")

    # ---------------------------------------------------------------- 9 效果对比
    s = new()
    head(s, "混合检索与关键词打平，但保留了语义泛化能力", "03 · 检索效果")
    table(s, 0.95, 1.95, 11.4,
          [["BM25 关键词", "0.9167", "1.0000", "0.9583", "1.0000", "34.6 ms*"],
           ["LSA 语义", "0.9167", "1.0000", "0.9514", "1.0000", "0.74 ms"],
           ["混合融合", "0.9167", "1.0000", "0.9583", "1.0000", "1.07 ms"]],
          ["检索模式", "Recall@1", "Recall@5", "MRR", "拒答准确率", "平均延迟"], col_w=[2.6, 1.7, 1.7, 1.6, 1.8, 1.7], size=14, row_h=0.5)
    bullets(s, 0.95, 4.0, 11.3, [("评测集：24 条领域内 + 3 条域外，人工标注正确文档",
                                   "域外问题最高置信度 0.233，领域内最低 0.392，阈值 0.30 分离干净"),
                                 ("语义通道的价值在看不懂的词面上",
                                   "“借钱上学”“饭卡丢了”这类口语问法，关键词通道排不进前列，语义通道能召回"),
                                 ("* 关键词模式 34.6 ms 含首轮 jieba 词典加载",
                                   "稳态延迟约 1 ms，见混合模式 1.07 ms")], size=13, gap=0.72)
    foot(s, n[0])
    notes(s, "这是 27 条评测集的指标。混合检索 R@1 0.9167，和纯关键词持平，但语义通道的价值在口语问法上体现出来了。"
             "拒答准确率是 1.0，因为我们用未归一化的置信度，域外最高 0.233，域内最低 0.392，阈值 0.3 分得很开。")

    # ---------------------------------------------------------------- 10 功能三
    s = new()
    head(s, "功能三：RAG 问答，先取证再作答，答不了就拒答", "03 · 核心功能三　＿＿＿")
    pipe = [("检索", "Top-5 知识块"), ("拼装", "编号资料 1500 字内"), ("生成", "大模型 / 抽取式"),
            ("引用", "每句标 [n]"), ("拒答", "置信度 < 0.30")]
    for i, (t, d) in enumerate(pipe):
        x = 0.95 + i * 2.4
        rect(s, x, 1.9, 2.1, 0.95, fill=WHITE, line=BLUE if i < 3 else ORANGE, radius=True)
        textbox(s, x, 1.98, 2.1, 0.35, t, 16, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        textbox(s, x, 2.35, 2.1, 0.4, d, 12, color=GRAY, align=PP_ALIGN.CENTER)
        if i < 4:
            textbox(s, x + 2.1, 2.18, 0.3, 0.3, "›", 18, color=BLUE, align=PP_ALIGN.CENTER)
    pic(s, 0.95, 3.05, 7.3, 3.6, "fig04_qa_answer.png")
    rect(s, 8.45, 3.05, 4.0, 1.7, fill=LIGHT, radius=True)
    textbox(s, 8.7, 3.2, 3.5, 0.35, "抽取式兜底（无密钥也能演示）", 13, bold=True, color=BLUE)
    textbox(s, 8.7, 3.6, 3.5, 1.0,
            "只用置信度最高的 1–2 篇文档\n句内按 0.75 覆盖率 + 0.25 句首位置打分\n按原文顺序拼接，逐句标引用",
            12, color=INK, line=1.5)
    rect(s, 8.45, 4.95, 4.0, 1.6, fill=WHITE, line=BORDER, radius=True)
    textbox(s, 8.7, 5.1, 3.5, 0.35, "关键约束", 13, bold=True, color=ORANGE)
    textbox(s, 8.7, 5.5, 3.5, 0.95, "top2 置信度 < 0.95×top1 时不并入\n避免转专业答案混进辅修、奖学金条款",
            12, color=INK, line=1.5)
    foot(s, n[0])
    notes(s, "功能三由＿＿＿负责，也是必选的文本生成功能。流程是检索、拼资料、生成、标引用、置信度判断。"
             "没有大模型密钥时走抽取式：只在最相关的文档里挑句子，按原文顺序拼，每个字都来自制度原文，不可能编造。"
             "这里有个坑：早期跨文档取句，转专业答案里混进了辅修条款，后来加了 top2 置信度门槛才修好。")

    # ---------------------------------------------------------------- 11 拒答与回退
    s = new()
    head(s, "两种异常状态都有可验证的表现", "03 · 拒答与回退")
    textbox(s, 0.95, 1.85, 5.7, 0.35, "域外问题：置信度 0，直接拒答并给出咨询指引", 13, bold=True, color=RED)
    pic(s, 0.95, 2.3, 5.7, 3.5, "fig05_qa_refuse.png")
    textbox(s, 7.0, 1.85, 5.4, 0.35, "大模型不可用：捕获异常，自动回退并标注", 13, bold=True, color=ORANGE)
    pic(s, 7.0, 2.3, 5.4, 3.5, "fig21_llm_fallback.png")
    textbox(s, 0.95, 6.0, 11.4, 0.6,
            "拒答发生在生成之前，不浪费调用；回退发生在生成之中，用户始终能看到“走了哪条路径”",
            13, color=GRAY)
    foot(s, n[0])
    notes(s, "左边是域外问题，问天气，置信度 0，直接拒答并告诉学生该问哪个部门。右边是我们把大模型地址故意配成不可达，"
             "接口抛异常后自动回退抽取式，并打出“大模型不可用，已回退”的提示。这两个状态都能现场演示。")

    # ---------------------------------------------------------------- 12 测试
    s = new()
    head(s, "28 条接口用例全过，评测看板现场可复现", "04 · 测试结果")
    pic(s, 0.95, 1.9, 6.6, 4.4, "fig10_eval.png")
    table(s, 7.8, 1.95, 4.7,
          [["接口用例", "28 / 28"],
           ["召回 R@5", "1.0000"],
           ["拒答准确率", "1.0000"],
           ["首条命中", "22 / 24"],
           ["构建耗时", "1.27 s"]],
          ["指标", "结果"], col_w=[2.4, 2.3], size=14, row_h=0.55)
    textbox(s, 7.8, 5.3, 4.7, 1.2,
            "用例覆盖正常、异常与边界：\n空问题、301 字超长、top_k 越界、\n非 txt 上传、正文过短、未登录访问历史",
            12, color=GRAY, line=1.45)
    foot(s, n[0])
    notes(s, "测试分两块：28 条接口用例覆盖正常、异常、边界，全部通过；检索评测在页面上可以一键复现。"
             "24 条领域内问题里 22 条首条命中，剩下两条在不足里会说。")

    # ---------------------------------------------------------------- 13 不足
    s = new()
    head(s, "三条未命中问题暴露了词面与语义的盲区", "04 · 不足与改进")
    table(s, 0.95, 1.9, 11.4,
          [["Q02 补考不及格怎么办", "“补考”在多篇出现，BM25 排到重修条款", "查询改写 + 条款级结构化抽取"],
           ["Q03 本科生最长读几年", "问法无“学制/年限”词面线索", "引入句向量模型替代 51 维 LSA"],
           ["Q24 处分不服去哪申诉", "“处分”在纪律处分规定中密度更高", "标题与正文分字段加权、意图识别"]],
          ["未首条命中的问题", "原因分析", "改进方向"], col_w=[3.6, 4.6, 3.4], size=13, row_h=0.72)
    bullets(s, 0.95, 4.75, 11.3, [("其他局限", "抽取式答案偏条款罗列；语料仅 50 篇且类别不均衡；单轮问答不支持指代追问"),
                                  ("已想清楚的下一步", "查询改写 → 句向量 → 多轮上下文，三步都在现有接口上扩展，不改架构")],
            size=13, gap=0.75)
    foot(s, n[0])
    notes(s, "不足我们如实说：三条问题首条没命中，原因分别是词面歧义、缺少词面线索、词频密度误导。"
             "改进方向是查询改写、换句向量、再做多轮。另外抽取式答案偏罗列，这是没有大模型密钥时的取舍。")

    # ---------------------------------------------------------------- 14 分工
    s = new()
    head(s, "三人各管一个核心功能，接口与代码边界清晰", "05 · 小组分工")
    table(s, 0.95, 1.9, 11.4,
          [["贺云（组长）", "2024900331", "语料库构建", "清洗切分、SQLite 表结构、索引、系统集成"],
           ["＿＿＿", "＿＿＿", "混合语义检索", "三路召回与融合、评测集、指标分析"],
           ["＿＿＿", "＿＿＿", "RAG 智能问答", "上下文与提示词、抽取式、拒答、问答前端"]],
          ["姓名", "学号", "负责功能", "具体工作"], col_w=[2.4, 2.2, 2.6, 4.8], size=14, row_h=0.7)
    textbox(s, 0.95, 4.9, 11.4, 0.4, "答辩分工：每人讲自己功能的算法与代码，并回答对应提问", 13, bold=True, color=BLUE)
    textbox(s, 0.95, 5.4, 11.4, 1.2,
            "贺云 → 清洗规则、切分参数、表结构与索引热替换　　＿＿＿ → BM25 公式、权重搜索、RRF 与置信度　　"
            "＿＿＿ → 上下文构造、抽取式打分、拒答阈值",
            12, color=GRAY, line=1.6)
    foot(s, n[0])
    notes(s, "分工按功能切，每人一个核心功能的全流程，代码、测试、报告、答辩都是自己那份。"
             "老师可能会指定某个人讲某段代码，我们三个人都能独立讲自己那部分。")

    # ---------------------------------------------------------------- 15 结语
    s = new()
    rect(s, 0, 0, W, 0.18, fill=BLUE)
    textbox(s, 0.95, 1.5, 7.6, 0.4, "谢谢各位老师", 20, bold=True, color=BLUE)
    textbox(s, 0.95, 2.0, 7.4, 1.6, "启明智答\n让校园制度查得到、答得准、信得过",
            26, bold=True, color=NAVY, line=1.4)
    rect(s, 0.95, 4.0, 4.2, 0.02, fill=BORDER)
    textbox(s, 0.95, 4.2, 7.4, 1.8,
            "现场演示入口：http://127.0.0.1:8000　（接口文档 /docs）\n"
            "一键启动：start.bat　　示例语料与评测集已随源码提交\n"
            "源码、README、项目说明书与讲稿见提交包",
            14, color=GRAY, line=1.7)
    pic(s, 8.7, 1.9, 4.0, 4.2, "fig22_grant_answer.png")
    textbox(s, 0.95, 6.3, 8.0, 0.3, "恳请各位老师批评指正", 13, color=GRAY)
    foot(s, n[0])
    notes(s, "最后一句总结：让校园制度查得到、答得准、信得过。演示入口是 127.0.0.1:8000，start.bat 一键启动，"
             "示例语料和评测集都在提交包里。谢谢老师，请提问。")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print("slides:", len(prs.slides.__iter__.__self__._sldIdLst), "->", OUT)


if __name__ == "__main__":
    sys.exit(build())
