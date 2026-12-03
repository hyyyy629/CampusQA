# -*- coding: utf-8 -*-
"""第 5 章、参考文献与附录。"""
from docx.shared import Cm, Pt

from report_base import (API_TESTS, FIGURE, H, METRICS, P, TABLE, BULLET,
                         CODE_TEXT, set_run_font)

M = METRICS or {}


def chapter5(doc):
    doc.add_page_break()
    H(doc, 1, "5　项目总结")

    H(doc, 2, "5.1　项目完成情况")
    P(doc, "对照第 2 章的需求分析，三个核心功能与五个辅助功能均已在系统中实现并可在界面操作，"
           "文本生成（RAG 问答中的答案生成）满足课程“至少一个文本生成功能”的要求。完成情况如下表。")
    TABLE(doc, ["需求项", "完成程度", "验证方式", "结论"], [
        ["F1 校园语料库构建", "全部完成", "语料库页统计与文档详情；构建脚本终端输出", "50 篇 / 52 块 / 三路索引，1.3 s"],
        ["F2 混合语义检索", "全部完成", "语义检索页三模式对比；评测看板指标", "R@1 0.9167、R@5 1.0000、MRR 0.9583"],
        ["F3 RAG 智能问答", "全部完成", "问答页正常、拒答、回退三种状态", "答案带引用；域外 3/3 拒答"],
        ["必选文本生成", "全部完成", "问答页答案 + 引用来源", "大模型 / 抽取式双路径"],
        ["A1 注册登录鉴权", "全部完成", "登录弹窗；历史接口 1003 用例", "PBKDF2 + HMAC 令牌"],
        ["A2 问答与检索历史", "全部完成", "问答页右栏历史列表", "登录后自动加载"],
        ["A3 上传与重建索引", "全部完成", "语料库页上传区 + 重建按钮", "含 2003/2004 格式与长度校验"],
        ["A4 分词与词性标注", "全部完成", "语料库页分词演示", "jieba 搜索模式 + 词性"],
        ["A5 评测看板", "全部完成", "评测页一键运行", "三模式指标 + 逐条结果"],
        ["前后端交互", "全部完成", "各页面实际操作 + Swagger 调试", "REST + fetch，真实数据流"],
        ["数据库使用", "全部完成", "SQLite 7 张表 + 数据校验截图", "文档、知识块、日志、评测均落库"],
    ], "需求完成情况对照", widths=[4.2, 2.4, 6.4, 5.0])

    H(doc, 2, "5.2　技术成果与不足")
    P(doc, "技术成果方面，主要有三点。第一，用 numpy 自实现了 BM25、字符 n-gram TF-IDF 与截断 SVD 三路召回，"
           "在 24 条领域内问题上混合检索 Recall@1 达到 0.9167、Recall@5 达到 1.0000、MRR 0.9583，"
           "与纯关键词检索持平，同时保留了语义通道对同义问法的覆盖能力——在三模式对比中，"
           "语义模式把“借钱上学”“饭卡丢了”这类口语问法也召回到了正确制度，这是关键词通道单独做不到的。")
    P(doc, "第二，把“可溯源”做成了硬约束：答案中的每个 [n] 都对应到具体文档与知识块，前端可直接展开原文；"
           "抽取式兜底路径下答案的每个字都来自制度原文，从根本上消除了编造风险。第三，拒答机制可用且可复现："
           "置信度改用未归一化的词项覆盖率与语义余弦后，域外问题与领域内问题出现 0.233 / 0.392 的清晰间隔，"
           "阈值 0.30 使拒答准确率达到 1.0000。")
    P(doc, "不足同样明确。其一，检索仍有 3 条问题首条未命中：Q02“补考不及格之后怎么办”（正确文档为课程考核与成绩管理办法，"
           "但“补考”一词在多篇文档中出现，BM25 把它排到了重修条款）、Q03“本科生最长可以读几年”（问法里没有“学制”“年限”等词面线索，"
           "语义通道的 51 维表示不足以区分）、Q24“对处分结果不服去哪里申诉”（正确文档是学生申诉处理办法，"
           "但“处分”在纪律处分规定中密度更高）。这说明词面与语义两条通道都存在盲区，后续可以引入查询改写或更强的句向量模型。")
    P(doc, "其二，抽取式生成的答案偏“条款罗列”，不如大模型凝练；在未配置大模型密钥的演示环境下，答案可读性一般。"
           "其三，受安全策略限制无法使用 sklearn/scipy，LSA 维度只能取 51，语义表达能力受限；语料规模仅 50 篇，"
           "类别不均衡（教务管理与学籍学位合计占 46%），对长尾问题的覆盖不足。其四，系统目前是单轮问答，"
           "不支持“那研究生呢”这类指代式追问，需要在前端维护会话上下文并改造检索查询构造。")

    H(doc, 2, "5.3　问题与解决方案")
    TABLE(doc, ["序号", "问题现象", "原因分析", "解决方案"], [
        ["1", "启动时报“应用程序控制策略已阻止此文件”，scipy/sklearn 无法导入",
         "本机 WDAC 策略拦截未签名的编译扩展 DLL", "改为 numpy 自实现 BM25、TF-IDF、SVD，依赖仅保留纯 Python/纯 numpy 包"],
        ["2", "答案里中文标点变成英文逗号、分号，分句也失效",
         "清洗时用了 unicodedata.NFKC，把全角标点转成 ASCII", "改为定向映射，只转全角数字、字母与空格，保留中文标点"],
        ["3", "域外问题从不拒答，域内问题偶尔被误拒",
         "用 min-max 归一后的融合分做阈值，任何查询 top1 都接近 1", "改用未归一化的 0.6×词项覆盖率 + 0.4×语义余弦，并用脚本探查分布定阈值"],
        ["4", "答案串制度：转专业问题里混入辅修、励志奖学金条款",
         "抽取时跨 3 篇文档取句，不同制度的条款被拼在一起", "限制为 top1 文档，仅当 top2 置信度 ≥ 0.95×top1 才并入，并按原文顺序拼接"],
        ["5", "登录后右侧历史一直显示“登录后可查看”",
         "后端 /api/auth/me 的形参写成 user=Header(None)，取不到 Authorization", "改为 authorization: str = Header(None) 并统一在依赖中解析 Bearer"],
        ["6", "检索结果里三路分项条恒为 100%", "分项得分在后端又做了一次 min-max，单条结果自然为 1", "分项返回原始信号：BM25 相对分、TF-IDF 余弦、语义余弦、词项覆盖率"],
        ["7", "首轮检索耗时 30 ms 以上，之后降到 1 ms", "jieba 首次调用需加载词典并建前缀树", "服务启动时预热分词器，报告中说明冷启动与稳态延迟的差异"],
        ["8", "部分文档切分后出现半句，检索命中却读不懂", "固定字数硬切会切断条款", "改为按句聚合 + 60 字重叠，并从尾部回取完整句子"],
    ], "开发过程中的典型问题与解决方案", widths=[1.2, 5.6, 5.4, 5.8])
    P(doc, "这些问题大多不是“写错一行代码”，而是设计层面的判断失误，例如用归一化分数做阈值、跨文档拼接证据。"
           "排查方式统一为“先复现、再定位、后量化验证”：例如拒答问题通过 probe_conf.py 打印 27 条问题的置信度分布，"
           "用数据确认阈值可行后才改代码；检索效果则通过评测脚本对比修改前后的 R@1 与 MRR，避免凭感觉调参。")

    H(doc, 2, "5.4　小组成员总结")
    P(doc, "贺云（组长，核心功能一）：负责语料库构建与数据层，包括清洗规则、切分策略、SQLite 表结构、索引序列化与系统骨架，"
           "并统筹三个功能的联调。最大的收获是理解了“数据质量决定检索上限”：最初切分过碎、标点被转码，"
           "导致后续无论怎么调权重效果都上不去，直到把清洗和切分修好，指标才稳定在 0.91。"
           "后续希望补充真实校园语料，并把切分长度做成按文档类型自适应。")
    P(doc, "＿＿＿（核心功能二）：负责三路召回与融合排序，实现了 BM25、字符 n-gram TF-IDF、LSA 与 RRF 融合，"
           "构建了 27 条评测集并完成权重网格搜索与指标分析。认识到稀疏检索与稠密检索是互补而非替代关系，"
           "也第一次体会到“评测集决定优化方向”——标注偏差会直接误导调参。后续计划引入句向量模型与查询改写，"
           "针对未命中的三类问题分别做优化。")
    P(doc, "＿＿＿（核心功能三）：负责 RAG 生成链路，包括上下文与提示词设计、大模型调用与回退、抽取式生成、"
           "引用标注与拒答，以及问答页的前端交互。最大的体会是生成任务的核心不在“让模型写得好看”，"
           "而在“约束模型只说资料里的话”，因此把引用、拒答、回退三件事做成了硬机制。"
           "后续希望加入多轮对话与答案要点化改写，并在有 GPU 的条件下对比本地小模型与在线大模型的效果差异。")


def references(doc):
    doc.add_page_break()
    H(doc, 1, "参考文献")
    refs = [
        "[1] Robertson S, Zaragoza H. The Probabilistic Relevance Framework: BM25 and Beyond[J]. "
        "Foundations and Trends in Information Retrieval, 2009, 3(4): 333-389.",
        "[2] Deerwester S, Dumais S T, Furnas G W, et al. Indexing by Latent Semantic Analysis[J]. "
        "Journal of the American Society for Information Science, 1990, 41(6): 391-407.",
        "[3] Cormack G V, Clarke C L A, Buettcher S. Reciprocal Rank Fusion Outperforms Condorcet and "
        "Individual Rank Learning Methods[C]//Proceedings of SIGIR 2009. ACM, 2009: 758-759.",
        "[4] Lewis P, Perez E, Piktus A, et al. Retrieval-Augmented Generation for Knowledge-Intensive "
        "NLP Tasks[C]//Advances in Neural Information Processing Systems 33 (NeurIPS 2020). 2020: 9459-9474.",
        "[5] Karpukhin V, Oğuz B, Min S, et al. Dense Passage Retrieval for Open-Domain Question Answering[C]"
        "//Proceedings of EMNLP 2020. 2020: 6769-6781.",
        "[6] 宗成庆. 统计自然语言处理（第 2 版）[M]. 北京: 清华大学出版社, 2013.",
        "[7] 李航. 统计学习方法（第 2 版）[M]. 北京: 清华大学出版社, 2019.",
        "[8] jieba 中文分词项目. https://github.com/fxsjy/jieba（访问日期 2026-11）.",
        "[9] FastAPI 官方文档. https://fastapi.tiangolo.com/（访问日期 2026-11）.",
        "[10] SQLite 官方文档. https://www.sqlite.org/docs.html（访问日期 2026-11）.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.9)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(r)
        set_run_font(run, "宋体", 10.5)


def appendix(doc):
    doc.add_page_break()
    H(doc, 1, "附录")
    H(doc, 2, "附录 A　数据集与第三方资源来源")
    BULLET(doc, "语料：data/raw_docs/ 下 50 篇虚构院校“启明大学”制度文本（KB001–KB050），由本组参照高校办事流程改写生成，"
                "UTF-8 编码，含标题、类别、发布单位、发布日期、来源五项元数据，共 12558 字，不含真实个人信息。")
    BULLET(doc, "评测集：data/golden_qa.json，27 条（24 条领域内 + 3 条域外），每条含问题、正确文档号、是否域内标记，由本组人工标注。")
    BULLET(doc, "停用词表：data/stopwords.txt，在常见中文停用词基础上补充了校园问答中无区分度的词（如“请问”“同学”）。")
    BULLET(doc, "分词：jieba 0.42.1（MIT 许可）。向量与矩阵运算：numpy 2.4.6。索引序列化：joblib 1.6.0。")
    BULLET(doc, "大模型接口：OpenAI 兼容的 /chat/completions 协议，通过环境变量 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL 配置，"
                "代码中不含任何真实密钥；未配置时自动使用本地抽取式生成，不影响功能演示。")

    H(doc, 2, "附录 B　关键参数配置")
    TABLE(doc, ["参数", "取值", "位置", "作用"], [
        ["CHUNK_SIZE", "320", "backend/app/config.py", "知识块目标字数"],
        ["CHUNK_OVERLAP", "60", "backend/app/config.py", "相邻知识块重叠字数"],
        ["MIN_DOC_LEN", "30", "backend/app/config.py", "文档有效长度下限"],
        ["SVD_DIM", "128（实际 51）", "backend/app/config.py", "LSA 目标维度，受文档数限制"],
        ["W_BM25 / W_TFIDF / W_SVD", "0.60 / 0.20 / 0.20", "backend/app/config.py", "混合检索三路权重"],
        ["RRF_K", "60", "backend/app/config.py", "RRF 平滑常数"],
        ["TITLE_BOOST", "0.12", "backend/app/config.py", "标题词项覆盖率奖励"],
        ["CONF_THRESHOLD", "0.30", "backend/app/config.py", "拒答阈值"],
        ["TOP_K", "5", "backend/app/config.py", "默认召回条数"],
        ["LLM_TIMEOUT", "30 s", "环境变量", "大模型请求超时"],
    ], "关键参数配置", widths=[4.6, 3.6, 5.4, 6.0])

    H(doc, 2, "附录 C　运行与测试命令")
    CODE_TEXT(doc, "① 安装依赖\n"
                   "   python -m venv .venv && .venv\\Scripts\\pip install -r requirements.txt\n\n"
                   "② 构建知识库（清洗、切分、入库、建索引）\n"
                   "   .venv\\Scripts\\python backend\\scripts\\build_kb.py\n\n"
                   "③ 启动服务（工作目录 backend）\n"
                   "   .venv\\Scripts\\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000\n"
                   "   浏览器访问 http://127.0.0.1:8000 ，接口文档 http://127.0.0.1:8000/docs\n\n"
                   "④ 接口测试（28 条用例）\n"
                   "   .venv\\Scripts\\python tests\\run_api_tests.py\n\n"
                   "⑤ 检索评测（输出三模式指标）\n"
                   "   .venv\\Scripts\\python backend\\scripts\\eval_retrieval.py\n\n"
                   "⑥ 一键启动（Windows）\n"
                   "   start.bat")

    H(doc, 2, "附录 D　项目目录结构")
    CODE_TEXT(doc, "CampusQA/\n"
                   "├─ backend/\n"
                   "│   ├─ app/\n"
                   "│   │   ├─ main.py            # FastAPI 入口、静态资源挂载\n"
                   "│   │   ├─ config.py          # 全部关键参数\n"
                   "│   │   ├─ db.py / security.py / state.py / schemas.py\n"
                   "│   │   ├─ pipeline.py        # 构建流水线：解析→清洗→切分→入库→索引\n"
                   "│   │   ├─ nlp/               # cleaner / chunker / indexer / retriever / generator / evaluator\n"
                   "│   │   └─ routers/           # auth / corpus / qa / eval\n"
                   "│   └─ scripts/               # build_kb / eval_retrieval / tune_weights / probe_conf\n"
                   "├─ frontend/                  # index.html + css/style.css + js/app.js\n"
                   "├─ data/\n"
                   "│   ├─ raw_docs/              # 50 篇原始语料\n"
                   "│   ├─ processed/chunks.jsonl # 知识块\n"
                   "│   ├─ index/kb_index.joblib  # 索引\n"
                   "│   └─ campus_qa.db           # SQLite 数据库\n"
                   "├─ tests/run_api_tests.py     # 28 条接口用例\n"
                   "├─ logs/                      # 构建、测试、评测日志\n"
                   "├─ tools/                     # 语料生成、截图与报告脚本\n"
                   "├─ requirements.txt / README.md / start.bat")
