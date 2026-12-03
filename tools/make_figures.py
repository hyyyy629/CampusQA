# -*- coding: utf-8 -*-
"""生成报告/PPT 用图：系统架构图、功能分解图、算法流程图、数据库表、代码截图、终端输出截图。

所有“代码截图”与“运行截图”均由真实源码与真实运行日志渲染，保证与提交源码一致。
"""
import os
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
HTML_DIR = os.path.join(FIG, "_html")
os.makedirs(HTML_DIR, exist_ok=True)

BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: "Microsoft YaHei", "PingFang SC", sans-serif; background: #fff; padding: 18px; }
"""

DIAGRAM_CSS = BASE_CSS + """
body { width: 1080px; }
.box { border-radius: 10px; padding: 10px 12px; font-size: 13px; line-height: 1.5; }
.layer { border: 1.5px solid; border-radius: 14px; padding: 14px; margin-bottom: 10px; }
.layer-title { font-size: 13px; font-weight: 700; margin-bottom: 8px; letter-spacing: .5px; }
.row { display: flex; gap: 10px; }
.col { flex: 1; }
.arrow { text-align: center; color: #93a4c3; font-size: 18px; line-height: 1.1; }
.arrow small { display: block; font-size: 11px; color: #7c8cab; }
.blue { border-color: #bcd3ff; background: #f3f7ff; }
.blue .box { background: #fff; border: 1px solid #d8e5ff; color: #24406e; }
.green { border-color: #bbe8d4; background: #f2fcf7; }
.green .box { background: #fff; border: 1px solid #cceedd; color: #1c5c43; }
.orange { border-color: #fbdcaa; background: #fff9ef; }
.orange .box { background: #fff; border: 1px solid #f6e0b6; color: #7a5213; }
.gray { border-color: #dde3ee; background: #f7f9fc; }
.gray .box { background: #fff; border: 1px solid #e5eaf3; color: #35425c; }
.dash { border-style: dashed; }
code { font-family: Consolas, "Cascadia Mono", monospace; font-size: 12px; }
"""


def html_page(name, body, css):
    path = os.path.join(HTML_DIR, name + ".html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head>"
                f"<body>{body}</body></html>")
    return path


ARCH = """
<div class="layer blue">
  <div class="layer-title">① 展示层 · 前端（原生 HTML / CSS / JavaScript，fetch 调用 REST 接口）</div>
  <div class="row">
    <div class="box col">智能问答页<br><code>question / mode / top_k / temperature</code></div>
    <div class="box col">语义检索页<br><code>三路得分可视化</code></div>
    <div class="box col">语料库页<br><code>统计 / 文档 / 分词 / 上传</code></div>
    <div class="box col">评测看板<br><code>Recall@k · MRR</code></div>
  </div>
</div>
<div class="arrow">↓ ↑<small>HTTP / JSON　Authorization: Bearer &lt;token&gt;</small></div>

<div class="layer green">
  <div class="layer-title">② 服务层 · FastAPI（backend/app）</div>
  <div class="row">
    <div class="box col">鉴权路由<br><code>auth.py</code></div>
    <div class="box col">问答 / 检索路由<br><code>qa.py</code></div>
    <div class="box col">语料库路由<br><code>corpus.py</code></div>
    <div class="box col">评测路由<br><code>eval.py</code></div>
  </div>
</div>
<div class="arrow">↓ ↑<small>函数调用 / 进程内索引单例（state.py）</small></div>

<div class="layer orange">
  <div class="layer-title">③ NLP 算法层（backend/app/nlp）</div>
  <div class="row">
    <div class="box col">清洗 cleaner<br>规范化·去噪·指纹去重</div>
    <div class="box col">切分 chunker<br>分句·滑窗知识块·jieba</div>
    <div class="box col">索引 indexer<br>BM25 · 字符 TF-IDF · LSA</div>
    <div class="box col">检索 retriever<br>三路加权 + RRF + 标题加权</div>
    <div class="box col">生成 generator<br>上下文构造·抽取式·拒答</div>
  </div>
</div>
<div class="arrow">↓ ↑<small>读写</small></div>

<div class="row">
  <div class="layer gray col" style="margin-bottom:0">
    <div class="layer-title">④ 数据层</div>
    <div class="box">SQLite <code>campus_qa.db</code><br>documents · chunks · users · qa_logs · search_logs · eval_runs</div>
    <div class="box" style="margin-top:8px">原始语料 <code>data/raw_docs/*.txt</code><br>处理产物 <code>chunks.jsonl</code>　索引 <code>kb_index.joblib</code></div>
  </div>
  <div class="layer gray col dash" style="margin-bottom:0; margin-left:12px">
    <div class="layer-title">⑤ 外部服务（可选）</div>
    <div class="box">OpenAI 兼容大模型接口<br><code>LLM_BASE_URL / LLM_API_KEY / LLM_MODEL</code></div>
    <div class="box" style="margin-top:8px">未配置或调用失败时<br>自动回退本地抽取式生成</div>
  </div>
</div>
"""

MODULES = """
<div class="layer gray" style="margin-bottom:8px">
  <div class="box" style="text-align:center; font-weight:700">启明校园智能问答系统（CampusQA）</div>
</div>
<div class="arrow">↓</div>
<div class="row">
  <div class="col layer blue">
    <div class="layer-title">核心功能一<br>语料库构建</div>
    <div class="box">原始文档采集</div><div class="box" style="margin-top:6px">清洗与去重</div>
    <div class="box" style="margin-top:6px">知识块切分</div><div class="box" style="margin-top:6px">结构化入库</div>
    <div class="box" style="margin-top:6px">三路索引构建</div>
  </div>
  <div class="col layer green">
    <div class="layer-title">核心功能二<br>混合语义检索</div>
    <div class="box">查询分词与表示</div><div class="box" style="margin-top:6px">BM25 关键词召回</div>
    <div class="box" style="margin-top:6px">字符 TF-IDF 召回</div><div class="box" style="margin-top:6px">LSA 语义召回</div>
    <div class="box" style="margin-top:6px">加权融合与排序</div>
  </div>
  <div class="col layer orange">
    <div class="layer-title">核心功能三<br>RAG 智能问答</div>
    <div class="box">上下文拼装</div><div class="box" style="margin-top:6px">提示词构造</div>
    <div class="box" style="margin-top:6px">大模型生成 / 抽取式兜底</div>
    <div class="box" style="margin-top:6px">引用标注与拒答</div>
    <div class="box" style="margin-top:6px">问答结果展示</div>
  </div>
  <div class="col layer gray">
    <div class="layer-title">辅助功能</div>
    <div class="box">注册 / 登录 / 令牌鉴权</div>
    <div class="box" style="margin-top:6px">问答与检索历史</div>
    <div class="box" style="margin-top:6px">语料上传 / 重建索引</div>
    <div class="box" style="margin-top:6px">分词与词性标注</div>
    <div class="box" style="margin-top:6px">评测看板</div>
  </div>
</div>
<p style="font-size:12px;color:#6b7a94;margin-top:10px">说明：蓝色 / 绿色 / 橙色为本组三位成员各自独立负责的核心功能，灰色为辅助功能。</p>
"""

FLOW = """
<div class="layer blue">
  <div class="layer-title">用户提问</div>
  <div class="box">“图书馆本科生能借几本书，借多久？”</div>
</div>
<div class="arrow">↓</div>
<div class="layer orange">
  <div class="layer-title">① 查询表示</div>
  <div class="box">jieba 搜索模式分词 + 停用词过滤 → BM25 词项 / 字符 n-gram TF-IDF 向量 / LSA 投影向量</div>
</div>
<div class="arrow">↓</div>
<div class="layer orange">
  <div class="layer-title">② 三路召回</div>
  <div class="row">
    <div class="box col">BM25：词频饱和 + 文档长度惩罚</div>
    <div class="box col">TF-IDF：字符 2-3 元余弦相似度</div>
    <div class="box col">LSA：SVD 低维语义余弦</div>
  </div>
</div>
<div class="arrow">↓</div>
<div class="layer orange">
  <div class="layer-title">③ 融合排序</div>
  <div class="box">min-max 归一化 → 0.6 / 0.2 / 0.2 加权 + RRF 排名融合 + 0.12 标题覆盖率奖励</div>
</div>
<div class="arrow">↓</div>
<div class="layer green">
  <div class="layer-title">④ 置信度判断（拒答阈值 τ = 0.30）</div>
  <div class="box">置信度 = 0.6 × 词项覆盖率 + 0.4 × 语义余弦</div>
</div>
<div class="row">
  <div class="col layer gray" style="margin-top:8px">
    <div class="layer-title">置信度 &lt; τ</div>
    <div class="box">拒答：提示知识库未收录 + 指引咨询部门</div>
  </div>
  <div class="col layer green" style="margin-top:8px">
    <div class="layer-title">置信度 ≥ τ</div>
    <div class="box">Top-1 文档内句子抽取（无大模型）<br>或大模型基于编号资料生成（有 API）</div>
    <div class="box" style="margin-top:6px">输出答案 + [n] 引用 + 召回证据 + 耗时</div>
  </div>
</div>
"""

DB = """
<table style="border-collapse:collapse; width:100%; font-size:12.5px">
<tr style="background:#f2f6fd"><th style="padding:8px;border:1px solid #dbe4f2;text-align:left">表名</th>
<th style="padding:8px;border:1px solid #dbe4f2;text-align:left">主要字段</th>
<th style="padding:8px;border:1px solid #dbe4f2;text-align:left">作用</th></tr>
<tr><td style="padding:8px;border:1px solid #e5eaf3"><b>documents</b></td>
<td style="padding:8px;border:1px solid #e5eaf3">doc_id, title, category, unit, pub_date, source, content, char_count</td>
<td style="padding:8px;border:1px solid #e5eaf3">清洗后的整篇校园制度文档</td></tr>
<tr><td style="padding:8px;border:1px solid #e5eaf3"><b>chunks</b></td>
<td style="padding:8px;border:1px solid #e5eaf3">chunk_id, doc_id, title, category, seq, text, token_count</td>
<td style="padding:8px;border:1px solid #e5eaf3">检索与引用的最小知识单元</td></tr>
<tr><td style="padding:8px;border:1px solid #e5eaf3"><b>users</b></td>
<td style="padding:8px;border:1px solid #e5eaf3">username, password_hash(PBKDF2), name, student_no, role</td>
<td style="padding:8px;border:1px solid #e5eaf3">账号与鉴权</td></tr>
<tr><td style="padding:8px;border:1px solid #e5eaf3"><b>qa_logs</b></td>
<td style="padding:8px;border:1px solid #e5eaf3">question, answer, mode, citations(JSON), latency_ms</td>
<td style="padding:8px;border:1px solid #e5eaf3">问答历史与效果分析</td></tr>
<tr><td style="padding:8px;border:1px solid #e5eaf3"><b>search_logs</b></td>
<td style="padding:8px;border:1px solid #e5eaf3">query, mode, top_k, hits(JSON), latency_ms</td>
<td style="padding:8px;border:1px solid #e5eaf3">检索历史与命中分布</td></tr>
<tr><td style="padding:8px;border:1px solid #e5eaf3"><b>eval_runs</b></td>
<td style="padding:8px;border:1px solid #e5eaf3">created_at, metrics(JSON), detail(JSON)</td>
<td style="padding:8px;border:1px solid #e5eaf3">评测结果留存与对比</td></tr>
<tr><td style="padding:8px;border:1px solid #e5eaf3"><b>kb_meta</b></td>
<td style="padding:8px;border:1px solid #e5eaf3">key, value(JSON)</td>
<td style="padding:8px;border:1px solid #e5eaf3">知识库统计缓存</td></tr>
</table>
"""

CODE_CSS = BASE_CSS + """
body { width: 1120px; padding: 0; background: #f6f8fb; }
.header { background: #16233c; color: #dfe9ff; padding: 9px 14px; font-size: 12.5px;
          font-family: Consolas, "Microsoft YaHei", monospace; border-radius: 10px 10px 0 0; }
.header b { color: #fff; }
.code { background: #fff; border: 1px solid #e3e9f4; border-top: 0; border-radius: 0 0 10px 10px; padding: 12px 8px; }
.code table { border-collapse: collapse; width: 100%; }
.code td { vertical-align: top; }
.ln { color: #b3bfd4; text-align: right; padding: 0 10px 0 4px; font-family: Consolas, monospace;
      font-size: 12.5px; user-select: none; width: 36px; }
.code pre { margin: 0; font-family: "Cascadia Mono", Consolas, "Microsoft YaHei", monospace;
            font-size: 13px; line-height: 1.55; white-space: pre; }
"""

TERM_CSS = BASE_CSS + """
body { width: 1080px; padding: 0; background: #0f1729; }
.bar { background: #1c2740; padding: 7px 12px; display: flex; gap: 7px; align-items: center; }
.dot { width: 9px; height: 9px; border-radius: 50%; }
.t { color: #9fb3d6; font-size: 12px; margin-left: 8px; font-family: Consolas, monospace; }
pre { margin: 0; padding: 14px 16px; color: #d7e3f8; font-family: "Cascadia Mono", Consolas, "Microsoft YaHei", monospace;
      font-size: 12.5px; line-height: 1.6; white-space: pre-wrap; }
"""


def grab_snippet(rel_path, start_re, max_lines=64, end_re=r"^(def |class |@app|@router)"):
    path = os.path.join(ROOT, rel_path)
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    start = next((i for i, ln in enumerate(lines) if re.search(start_re, ln)), None)
    if start is None:
        raise SystemExit(f"未找到起始行：{rel_path} / {start_re}")
    end = min(len(lines), start + max_lines)
    for j in range(start + 1, min(len(lines), start + max_lines)):
        if re.search(end_re, lines[j]) and lines[j].strip():
            end = j
            break
    body = lines[start:end]
    while body and not body[-1].strip():
        body.pop()
    return body, start + 1


def code_body(rel_path, start_re, max_lines=64, end_re=r"^(def |class |@app|@router)"):
    body, first = grab_snippet(rel_path, start_re, max_lines, end_re)
    return body, first


def code_html_file(rel_path, caption, max_lines=30, pretty_json=False):
    """把真实数据文件（原始语料 / chunks.jsonl）渲染成带行号的截图。"""
    import json
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import JsonLexer, TextLexer

    path = os.path.join(ROOT, rel_path)
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    if pretty_json:
        first = raw.splitlines()[0]
        raw = json.dumps(json.loads(first), ensure_ascii=False, indent=2)
    lines = raw.splitlines()[:max_lines]
    lexer = JsonLexer() if pretty_json else TextLexer()
    frag = highlight("\n".join(lines), lexer, HtmlFormatter(nowrap=True))
    rows = frag.split("\n")
    cells = "".join(f"<tr><td class='ln'>{i + 1}</td><td><pre>{rows[i]}</pre></td></tr>"
                    for i in range(len(lines)))
    return (f"<div class='header'><b>{rel_path}</b>　·　{caption}</div>"
            f"<div class='code'><table>{cells}</table></div>")


def code_html(rel_path, start_re, caption, max_lines=64):
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import PythonLexer
    body, first = code_body(rel_path, start_re, max_lines)
    text = "\n".join(body)
    frag = highlight(text, PythonLexer(), HtmlFormatter(nowrap=True))
    rows = frag.split("\n")
    n = len(body)
    cells = "".join(
        f"<tr><td class='ln'>{first + i}</td><td><pre>{rows[i] if i < len(rows) else ''}</pre></td></tr>"
        for i in range(n))
    return (f"<div class='header'><b>{rel_path}</b>　·　{caption}　·　第 {first}–{first + n - 1} 行</div>"
            f"<div class='code'><table>{cells}</table></div>")


def term_html(title, text, max_lines=None):
    from html import escape
    text = text.strip("\n")
    if max_lines:
        text = "\n".join(text.splitlines()[:max_lines])
    return (f"<div class='bar'><span class='dot' style='background:#ff5f57'></span>"
            f"<span class='dot' style='background:#febc2e'></span>"
            f"<span class='dot' style='background:#28c840'></span>"
            f"<span class='t'>{escape(title)}</span></div><pre>{escape(text)}</pre>")


def shot(page, name, selector="body"):
    el = page.query_selector(selector)
    el.screenshot(path=os.path.join(FIG, name))
    print("  figure:", name)


def main():
    shots = [
        ("fig11_arch.png", ARCH, DIAGRAM_CSS),
        ("fig12_modules.png", MODULES, DIAGRAM_CSS),
        ("fig13_flow.png", FLOW, DIAGRAM_CSS),
        ("fig14_db.png", DB, DIAGRAM_CSS),
    ]

    code_specs = [
        ("fig20_code_clean1.png", "backend/app/nlp/cleaner.py", r"def normalize", "文本规范化与噪声行过滤", 40),
        ("fig21_code_clean2.png", "backend/app/nlp/cleaner.py", r"def load_and_clean", "目录遍历清洗与指纹去重", 34),
        ("fig22_code_chunk.png", "backend/app/nlp/chunker.py", r"def build_chunks", "滑动窗口知识块切分", 34),
        ("fig23_code_store.png", "backend/app/pipeline.py", r"# 3\) 入库", "结构化入库（documents / chunks）", 26),
        ("fig24_code_bm25.png", "backend/app/nlp/indexer.py", r"class BM25", "BM25 打分实现", 44),
        ("fig25_code_tfidf.png", "backend/app/nlp/indexer.py", r"class CharTfidf", "字符 n-gram TF-IDF 与 LSA", 58),
        ("fig26_code_query.png", "backend/app/nlp/indexer.py", r"def transform_query", "查询三路表示", 16),
        ("fig27_code_fuse.png", "backend/app/nlp/retriever.py", r"def search", "三路融合检索与置信度计算", 66),
        ("fig28_code_genctx.png", "backend/app/nlp/generator.py", r"def build_context", "RAG 上下文与提示词构造", 24),
        ("fig29_code_llm.png", "backend/app/nlp/generator.py", r"def call_llm", "大模型调用与异常处理", 26),
        ("fig30_code_extract.png", "backend/app/nlp/generator.py", r"def extractive_answer", "抽取式兜底生成与拒答", 46),
        ("fig31_code_api_qa.png", "backend/app/routers/qa.py", r"def qa_api", "问答接口封装", 34),
        ("fig32_code_front.png", "frontend/js/app.js", r"async function ask", "前端问答交互", 30),
        ("fig33_code_eval.png", "backend/app/nlp/evaluator.py", r"def evaluate", "Recall@k / MRR 评测", 48),
        ("fig35_code_search_api.png", "backend/app/routers/qa.py", r"def search_api", "检索接口封装与日志落库", 30),
        ("fig36_code_answer.png", "backend/app/nlp/generator.py", r"def answer_question", "问答生成统一入口与回退逻辑", 34),
        ("fig37_code_security.png", "backend/app/security.py", r"def hash_password", "口令哈希与令牌签发", 24),
    ]

    file_specs = [
        ("fig15_raw_doc.png", "data/raw_docs/KB002_本科生转专业实施细则.txt",
         "原始语料文件：头部元数据 + 正文", 16, False),
        ("fig16_chunks.png", "data/processed/chunks.jsonl",
         "切分产物 chunks.jsonl（首条记录格式化）", 16, True),
    ]

    term_specs = [
        ("fig40_term_build.png", "知识库构建流水线输出（python backend/scripts/build_kb.py）",
         "logs/build_kb.log", 24),
        ("fig41_term_test.png", "接口测试输出（python tests/run_api_tests.py）", "logs/api_tests.txt", 40),
        ("fig42_term_eval.png", "检索评测输出（python backend/scripts/eval_retrieval.py）",
         "logs/eval_output.txt", 60),
        ("fig17_term_db.png", "SQLite 数据校验（documents / chunks / users）", "logs/db_query.log", 20),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1180, "height": 900}, device_scale_factor=2)

        for name, body, css in shots:
            path = html_page(name.replace(".png", ""), body, css)
            page.goto("file://" + path)
            page.wait_for_timeout(200)
            shot(page, name)

        for name, rel, start, cap, maxl in code_specs:
            body = code_html(rel, start, cap, maxl)
            path = html_page(name.replace(".png", ""), body, CODE_CSS)
            page.goto("file://" + path)
            page.wait_for_timeout(150)
            shot(page, name)

        for name, rel, caption, maxl, pretty in file_specs:
            body = code_html_file(rel, caption, maxl, pretty)
            path = html_page(name.replace(".png", ""), body, CODE_CSS)
            page.goto("file://" + path)
            page.wait_for_timeout(150)
            shot(page, name)

        for name, title, logfile, maxl in term_specs:
            path_log = os.path.join(ROOT, logfile)
            if not os.path.exists(path_log):
                print("  skip (缺日志):", logfile)
                continue
            text = open(path_log, "r", encoding="utf-8", errors="ignore").read()
            body = term_html(title, text, maxl)
            path = html_page(name.replace(".png", ""), body, TERM_CSS)
            page.goto("file://" + path)
            page.wait_for_timeout(150)
            shot(page, name)

        browser.close()
    print("done ->", FIG)


if __name__ == "__main__":
    sys.exit(main())
