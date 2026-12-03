# -*- coding: utf-8 -*-
"""项目说明书 3.4 之后各章内容。"""
from docx.shared import Pt

from report_base import (API_TESTS, FIGURE, H, METRICS, P, PL, TABLE, BULLET,
                         CODE_TEXT)

M = METRICS or {"keyword": {}, "vector": {}, "hybrid": {}}


def chapter3_tail(doc):
    H(doc, 2, "3.4　接口与数据设计")
    P(doc, "前后端之间通过 REST 接口交互，统一响应格式为 {code, message, data}：code=0 表示成功，"
           "1xxx 为鉴权类错误，2xxx 为业务类错误（如文档不存在、索引未构建），参数校验失败由 FastAPI 返回 422。"
           "除注册与登录外，其余接口均可携带 Authorization: Bearer <token>，未登录也可问答与检索，"
           "但历史记录接口会拒绝。")
    TABLE(doc, ["方法", "路径", "主要入参", "主要出参", "说明"], [
        ["POST", "/api/auth/register", "username, password, name, student_no", "token, user_id", "注册并自动登录"],
        ["POST", "/api/auth/login", "username, password", "token, user", "登录签发令牌"],
        ["GET", "/api/auth/me", "Header: Authorization", "id, username, name, role", "当前用户"],
        ["GET", "/api/corpus/stats", "—", "doc_count, chunk_count, vocab_size, categories", "知识库统计"],
        ["GET", "/api/corpus/docs", "page, size, category, q", "total, items[]", "文档分页与筛选"],
        ["GET", "/api/corpus/docs/{doc_id}", "doc_id", "文档元数据 + chunks[]", "文档详情与知识块"],
        ["POST", "/api/corpus/upload", "file(txt), category", "doc_id, chars", "上传语料"],
        ["POST", "/api/corpus/rebuild", "—", "doc_count, chunk_count, elapsed_ms", "重建索引并热替换"],
        ["POST", "/api/corpus/tokenize", "text", "tokens[], pos[]", "分词与词性标注"],
        ["POST", "/api/search", "query, top_k, mode, category", "hits[], tokens, latency_ms", "检索"],
        ["POST", "/api/qa", "question, top_k, mode, use_llm, temperature", "answer, citations, hits, confidence", "RAG 问答"],
        ["GET", "/api/history", "type(qa/search), limit", "记录列表", "历史查询（需登录）"],
        ["POST", "/api/eval/run", "modes[]", "metrics, details", "运行评测"],
        ["GET", "/api/eval/latest", "—", "最近一次评测结果", "评测看板初始化"],
    ], "主要接口清单", widths=[1.5, 4.6, 4.6, 4.6, 3.2])

    P(doc, "以问答接口为例，请求与响应实例如下（响应已省略部分召回细节）：")
    CODE_TEXT(doc, '请求  POST /api/qa\n'
                   '{"question": "转专业需要满足什么条件？", "top_k": 5, "mode": "hybrid",\n'
                   ' "use_llm": false, "temperature": 0.2}\n\n'
                   '响应  {"code": 0, "data": {\n'
                   '  "answer": "根据《本科生转专业实施细则》等规定：一、申请条件：……[1]",\n'
                   '  "mode": "extractive", "refused": false, "confidence": 0.6122,\n'
                   '  "citations": [{"index": 1, "doc_id": "KB002", "title": "本科生转专业实施细则"}],\n'
                   '  "hits": [{"chunk_id": "KB002#000", "score": 0.9640, "score_detail": {...}}],\n'
                   '  "retrieval_ms": 1, "latency_ms": 0}}')

    P(doc, "数据存储采用 SQLite，共 7 张表：documents 存整篇文档，chunks 存知识块并建立 doc_id 索引，"
           "users 存账号（口令为 PBKDF2 哈希），qa_logs 与 search_logs 存问答与检索日志（引用与命中结果以 JSON 文本保存），"
           "eval_runs 存历次评测指标，kb_meta 存知识库统计缓存。表结构与字段含义如下：")
    FIGURE(doc, "fig14_db.png", "数据库表结构设计（SQLite：documents / chunks / users / qa_logs / search_logs / eval_runs / kb_meta）", 15.4)
    P(doc, "向量索引不落数据库，而是序列化为 kb_index.joblib，内含四部分：知识块列表（含 chunk_id、doc_id、标题、类别、正文）、"
           "BM25 统计量（文档词频 Counter、文档长度、平均长度、IDF 表）、TF-IDF 词表与 16135 维 IDF 数组、"
           "LSA 投影矩阵 V_k（51×16135）。这样索引只依赖 numpy 与 joblib，加载时无需重建，"
           "也避免了把高维稀疏矩阵塞进关系表的存储浪费。重建索引时先写文件再整体替换内存单例，"
           "正在处理的请求不会读到半成品索引。")

    H(doc, 2, "3.5　界面与交互设计")
    P(doc, "界面采用左侧固定导航 + 右侧内容区的布局，四个页面共用一套配色与组件，降低学习成本。"
           "左侧导航标明四个功能入口与当前知识库状态（在线/未构建），底部显示登录身份；"
           "右侧每个页面都遵循“标题与说明 → 操作区 → 结果区”的顺序。")
    P(doc, "智能问答页：问题输入框支持 Ctrl+Enter 提交，下方提供四个示例问句（含一条专门用于演示拒答的域外问题）；"
           "参数区包含检索模式、召回条数、是否启用大模型、温度四项，均有默认值；回答卡片按“模式标签—置信度—耗时—答案正文—"
           "引用来源—召回知识块”的顺序展示，域外问题会额外出现红色“超出知识库范围·已拒答”标签，"
           "大模型调用失败时出现“大模型不可用，已回退”标签。")
    P(doc, "语义检索页：输入框 + 模式选择 + 类别筛选，结果卡片显示标题、文档号、融合分与置信度，"
           "并用四条进度条分别展示 BM25 相对分、TF-IDF 余弦、语义余弦与词项覆盖率，命中词在正文中高亮。"
           "语料库页：八个统计卡片 + 文档清单（支持标题/正文搜索与分页）+ 文档详情弹窗 + 分词演示 + 上传区。"
           "评测看板：一键运行三模式评测，输出指标表与 27 条逐条命中结果。")
    FIGURE(doc, "fig02_register.png", "登录 / 注册弹窗（未登录时点击左下角按钮弹出，注册与登录共用同一表单）", 11.0)
    P(doc, "交互细节上，所有请求都有加载态（按钮禁用并改文案），失败以顶部 toast 提示；"
           "历史记录在登录后自动加载，点击历史条目可直接重放该问题；文档清单点击行即弹出全文与知识块信息。"
           "这些设计保证了答辩现场即使出现异常输入，界面也能给出明确反馈而不是白屏。")


def chapter4(doc):
    doc.add_page_break()
    H(doc, 1, "4　项目实施")
    P(doc, "本章按三个核心功能分别说明实现步骤，每个步骤严格包含功能描述、功能效果截图、代码分析与代码截图四项内容。"
           "截图均来自本组实际运行结果，代码截图与提交源码行号一致。")

    # ---------------- 4.1
    H(doc, 2, "4.1　校园语料库构建功能实现")
    P(doc, "本功能负责把“原始制度 txt”变成“可检索的知识库”，由四步组成：采集解析、清洗去重、切分、入库与建索引。"
           "对应代码位于 backend/app/nlp/ 与 backend/app/pipeline.py，界面入口为“语料库”页。")

    H(doc, 3, "4.1.1　步骤一：原始语料采集与元数据解析")
    PL(doc, "① 功能描述：", "扫描 data/raw_docs 目录下的 txt 文件，解析文件头部的标题、类别、发布单位、发布日期、"
                            "来源五个字段，把正文与元数据组装成统一记录；输入是目录路径，输出是记录列表与采集统计"
                            "（文件数、空文件数、过短数、重复数）。若目录为空则抛出异常终止构建。")
    FIGURE(doc, "fig15_raw_doc.png", "原始语料文件结构：头部五项元数据 + 分隔线 + 正文（KB002 转专业实施细则）", 14.0)
    PL(doc, "③ 代码分析：", "parse_raw_file 用 partition(\"----\") 把文件切成头部与正文，再按“键：值”逐行解析，"
                            "把中文键映射为英文字段，缺字段时留空而不报错，保证少量格式不规范的文档也能入库。"
                            "load_and_clean 负责遍历目录，只接受 .txt/.md，编码固定 UTF-8 且 errors=ignore，"
                            "避免个别文件编码异常中断整批采集；文档号取自文件名前缀（KB001），"
                            "保证与人工整理的编号一致，也是后续引用的锚点。")
    FIGURE(doc, "fig21_code_clean2.png", "语料遍历与清洗主流程（backend/app/nlp/cleaner.py：load_and_clean）", 14.6)

    H(doc, 3, "4.1.2　步骤二：文本规范化、去噪与指纹去重")
    PL(doc, "① 功能描述：", "把解析出的正文做三级处理：字符级规范化（全角数字字母转半角、去零宽字符、统一空白）、"
                            "行级去噪（删除页码行、分隔线、版权行、纯链接行）、文档级去重（正文前 800 字 MD5 指纹相同即判重）。"
                            "输入为原始正文，输出为清洗后文本及长度，长度小于 30 字的文档被丢弃。")
    FIGURE(doc, "fig40_term_build.png", "知识库构建流水线的真实运行输出：50 个文件全部保留，0 重复、0 过短", 15.0)
    PL(doc, "③ 代码分析：", "normalize 只对全角数字、字母和全角空格做映射，刻意不使用 unicodedata.NFKC——"
                            "NFKC 会把中文全角标点“，；：（）”转成 ASCII 符号，导致后续按“。！？”分句失效、"
                            "界面展示出现中英标点混排，这是开发中实际踩到的坑。strip_noise 用四条正则匹配噪声行，"
                            "按行过滤而不是全文替换，避免误删正文中的网址引用。fingerprint 取前 800 字并去掉空白后做 MD5，"
                            "对“整篇转载”这类重复足够敏感，复杂度 O(1)，比 SimHash 更简单。")
    FIGURE(doc, "fig20_code_clean1.png", "字符规范化与噪声行过滤（backend/app/nlp/cleaner.py：normalize / strip_noise）", 14.6)

    H(doc, 3, "4.1.3　步骤三：句子切分与滑动窗口知识块构建")
    PL(doc, "① 功能描述：", "把一篇文档切成若干知识块：先按“。！？”分句并保留标点，再按 320 字目标长度聚合，"
                            "相邻块之间回取 60 字重叠；每块生成 chunk_id（文档号#序号），并携带标题与类别。"
                            "输入是清洗后的文档，输出是知识块列表。")
    FIGURE(doc, "fig16_chunks.png", "切分产物 chunks.jsonl 首条记录：chunk_id、doc_id、标题、类别、序号与正文", 13.6)
    FIGURE(doc, "fig08_doc_detail.png", "文档详情弹窗：KB002 的元数据、切块数量与正文，可用于核对切分结果", 14.6)
    PL(doc, "③ 代码分析：", "build_chunks 的核心是缓冲区策略：逐句入栈并累计长度，达到阈值立即输出；"
                            "随后从尾部回取不超过 overlap 字的完整句子作为下一块前缀，这样跨块的条款（如“第五条…第六条…”）"
                            "在相邻块中各有一份上下文，检索命中任一 block 都能看到完整语义。"
                            "选择 320/60 是因为实测单篇制度 240–340 字，320 字可让多数文档只产生 1 块，"
                            "避免同一文档多块挤占 Top-k；60 字重叠约等于一个完整短句，冗余可控。"
                            "tokenize 使用 jieba.lcut_for_search，比精确模式多切出“图书/图书馆”这类子词，"
                            "对短查询的召回更友好，同时过滤单字虚词与停用词。")
    FIGURE(doc, "fig22_code_chunk.png", "滑动窗口知识块切分（backend/app/nlp/chunker.py：build_chunks）", 14.6)

    H(doc, 3, "4.1.4　步骤四：结构化入库与三路索引构建")
    PL(doc, "① 功能描述：", "把文档与知识块写入 SQLite 的 documents、chunks 两张表（覆盖式重建，保证与磁盘语料一致），"
                            "然后构建 BM25 统计量、字符 2–3 元 TF-IDF 矩阵与 LSA 语义向量，序列化为索引文件；"
                            "同时把统计信息写入 kb_meta，供前端展示。输入是知识块列表，输出是索引对象与构建统计。")
    FIGURE(doc, "fig07_corpus.png", "语料库页：50 篇文档、52 个知识块、12558 字、BM25 词表 1847、TF-IDF 16135 维、LSA 51 维", 15.2)
    FIGURE(doc, "fig17_term_db.png", "SQLite 数据校验：documents 前 6 条记录与三表计数（docs=50、chunks=52）", 13.2)
    PL(doc, "③ 代码分析：", "入库前先 DELETE 再逐条 INSERT，避免重建时残留旧文档；chunks 表以 chunk_id 为主键，"
                            "并建 doc_id 索引，文档详情页按 doc_id 取块时走索引。索引构建阶段把“标题重复两次 + 正文”"
                            "作为检索字段，相当于给标题做字段加权；BM25 与 TF-IDF 共用同一份字段文本，保证三路看到的信息一致。"
                            "索引对象整体 joblib 序列化，加载即用，重建时由 state.set_index 原子替换，"
                            "接口无需重启即可生效。")
    FIGURE(doc, "fig23_code_store.png", "结构化入库：documents 与 chunks 的写入（backend/app/pipeline.py）", 14.6)

    P(doc, "测试结果：功能一在 50 篇语料上运行正常，构建耗时 1.3 秒，产出 52 个知识块，BM25 词表 1847 项、"
           "TF-IDF 16135 维、LSA 51 维（累计解释方差 0.990）；异常用例覆盖“文档不存在”（返回 2001）、"
           "“上传非 txt 文件”（返回 2003）、“上传正文少于 30 字”（返回 2004）与“分词空串”（返回 2005），"
           "均按设计返回，达到预期目标。")
