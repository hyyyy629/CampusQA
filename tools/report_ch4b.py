# -*- coding: utf-8 -*-
"""项目说明书 4.2–4.4 与第 5 章、附录。"""
from report_base import (API_TESTS, FIGURE, H, METRICS, P, PL, TABLE, BULLET,
                         CODE_TEXT)

M = METRICS or {}


def chapter4b(doc):
    # ---------------- 4.2
    H(doc, 2, "4.2　混合语义检索功能实现")
    P(doc, "本功能负责“把问题变成排序结果”，由五步组成：查询表示、BM25 召回、字符 TF-IDF 与 LSA 语义召回、"
           "融合排序与置信度计算、检索接口封装。对应代码位于 backend/app/nlp/retriever.py 与 indexer.py，"
           "界面入口为“语义检索”页。")

    H(doc, 3, "4.2.1　步骤一：查询分词与三路表示")
    PL(doc, "① 功能描述：", "把用户查询转成三种表示：jieba 搜索模式切出的词项（供 BM25）、字符 n-gram TF-IDF 向量、"
                            "以及投影到 LSA 空间的稠密向量。输入是查询字符串与停用词表，输出是词项列表与两个归一化向量。")
    FIGURE(doc, "fig20_search_tokens.png", "检索页的查询输入与真实分词结果：助学 / 贷款 / 额度 / 还款（混合模式，52 个知识块参与排序）", 15.0)
    PL(doc, "③ 代码分析：", "transform_query 复用离线索引里的 TF-IDF 词表做 transform，保证查询与文档在同一特征空间；"
                            "LSA 投影用 q·V_k 得到稠密向量后做 L2 归一化，归一化后点积即余弦相似度。"
                            "分词时对_query 保留单字英文与数字（如“4月”“15册”），因为这些在制度文本里是有信息量的；"
                            "而对文档建索引时过滤单字虚词，降低噪声。两层处理差异是刻意设计的。")
    FIGURE(doc, "fig26_code_query.png", "查询三路表示（backend/app/nlp/indexer.py：transform_query）", 14.6)

    H(doc, 3, "4.2.2　步骤二：BM25 关键词召回")
    PL(doc, "① 功能描述：", "对每个知识块计算 BM25 得分，得到 52 维得分向量；输入是查询词项，输出是每块的原始分。"
                            "在关键词模式下直接用该分数排序，在混合模式下参与加权。")
    FIGURE(doc, "fig18_keyword_search.png", "关键词（BM25）模式检索结果：首条命中 KB014《国家励志奖学金与国家助学金评审说明》", 15.2)
    PL(doc, "③ 代码分析：", "BM25 类在构建阶段预存每篇文档的词频 Counter、文档长度、平均长度与 IDF 表；"
                            "查询阶段只遍历“查询里出现过的词项”，对每个词项再遍历所有文档，双重循环规模是 |q|×N。"
                            "分母中的 k1·(1-b+b·|d|/avgdl) 实现对长文档的惩罚，避免“条款多所以分高”；"
                            "idf 采用 log(1 + (N-n+0.5)/(n+0.5)) 的平滑形式，保证未登录词不会产生负分。")
    FIGURE(doc, "fig24_code_bm25.png", "BM25 打分实现（backend/app/nlp/indexer.py：class BM25）", 14.4)

    H(doc, 3, "4.2.3　步骤三：字符 n-gram TF-IDF 与 LSA 语义召回")
    PL(doc, "① 功能描述：", "用字符 2–3 元组构建 TF-IDF 向量并计算余弦相似度（词形通道），同时把文档与查询投影到 51 维 LSA 空间"
                            "（语义通道）。输入是文本，输出是两路 52 维相似度向量。")
    FIGURE(doc, "fig19_vector_search.png", "语义（LSA）模式：同一查询下排序与关键词模式不同，三路分项条显示词形与语义得分的差异", 15.2)
    PL(doc, "③ 代码分析：", "CharTfidf._grams 先去掉所有空白再滑窗取 2–3 字，避免空格切断 n-gram；"
                            "transform 用子线性词频 1+ln(c) 抑制高频 n-gram，再乘 IDF 并做行归一化，"
                            "使余弦可直接由点积得到。lsa_fit 对 TF-IDF 矩阵做 full SVD 后取前 k 个奇异向量，"
                            "文档向量取 U_k·S_k（保留奇异值能量），查询向量只取投影（不再乘 S），这是 LSA 的标准做法，"
                            "保证查询与文档在同一度量下可比。")
    FIGURE(doc, "fig25_code_tfidf.png", "字符 n-gram TF-IDF 与 LSA 分解（backend/app/nlp/indexer.py：CharTfidf / lsa_fit）", 14.6)

    H(doc, 3, "4.2.4　步骤四：三路融合排序与置信度计算")
    PL(doc, "① 功能描述：", "把三路得分归一化后加权融合，叠加 RRF 与标题覆盖率奖励，按文档去重后取 Top-k；"
                            "同时用未归一化的原始信号计算置信度，供问答模块判断是否拒答。输入是查询与模式，"
                            "输出是命中列表（含分项得分、置信度、命中词）与耗时。")
    FIGURE(doc, "fig06_search.png", "混合检索结果：融合分排序、三路分项得分与置信度并列展示", 15.2)
    PL(doc, "③ 代码分析：", "search 先按模式决定使用哪几路分数：keyword 只用 BM25，vector 只用 LSA，"
                            "hybrid 用 0.60/0.20/0.20 加权并叠加 0.15 的 RRF 归一化分；"
                            "标题奖励只加在 keyword 与 hybrid 上，因为语义通道本身不依赖词面。"
                            "置信度刻意不使用 fused：fused 经过 min-max，任何查询的第一名都接近 1，阈值会失效；"
                            "改为 0.6×词项覆盖率 + 0.4×语义余弦后，域外问题与领域内问题出现明显间隔。"
                            "max_per_doc=1 保证 Top-5 是 5 篇不同制度，引用更具多样性。")
    FIGURE(doc, "fig27_code_fuse.png", "三路融合、标题奖励与置信度计算（backend/app/nlp/retriever.py：search）", 14.6)

    H(doc, 3, "4.2.5　步骤五：检索接口封装与前端联动")
    PL(doc, "① 功能描述：", "把检索器封装为 POST /api/search，做参数校验（query 非空、top_k 1–20、mode 枚举）、"
                            "调用检索、写入 search_logs，并把结果返回前端渲染。输入是请求体，输出是统一响应结构。")
    FIGURE(doc, "fig34_swagger.png", "Swagger 接口文档：14 个接口可在浏览器直接调试，用于前后端联调与答辩演示", 15.2)
    PL(doc, "③ 代码分析：", "search_api 依赖 Pydantic 模型做边界校验（空串、超范围 top_k、非法 mode 均返回 422），"
                            "路由函数本身不写 if 校验，减少重复代码；日志写入放在检索之后，记录 query、mode、top_k、"
                            "命中文档与分数、耗时，既支撑历史功能，也为后续分析“哪些问题检索不到”提供数据。"
                            "索引未构建时返回 2006 而不是抛 500，前端据此提示“请先重建索引”。")
    FIGURE(doc, "fig35_code_search_api.png", "检索接口封装与日志落库（backend/app/routers/qa.py：search_api）", 14.6)

    P(doc, "测试结果：检索功能在 24 条领域内问题与 3 条域外问题上完成评测，"
           f"混合检索 Recall@1={M.get('hybrid', {}).get('recall@1', 0.9167)}、Recall@5={M.get('hybrid', {}).get('recall@5', 1.0)}、"
           f"MRR={M.get('hybrid', {}).get('mrr', 0.9583)}，域外拒答准确率 1.0000；"
           "边界用例“空查询”“top_k=99”均返回 422，“类别过滤”只返回指定类别文档。"
           "值得说明的是，关键词模式平均 34.6 ms 中包含首轮 jieba 词典加载成本，稳态延迟约 1 ms（见混合模式 1.07 ms）。")

    # ---------------- 4.3
    H(doc, 2, "4.3　RAG 智能问答功能实现")
    P(doc, "本功能负责“把检索结果变成可溯源的答案”，由五步组成：上下文与提示词构造、大模型调用与异常回退、"
           "抽取式生成与引用标注、置信度拒答、问答接口与前端交互。对应代码位于 backend/app/nlp/generator.py 与 routers/qa.py，"
           "界面入口为“智能问答”页。")

    H(doc, 3, "4.3.1　步骤一：上下文构造与提示词设计")
    PL(doc, "① 功能描述：", "把 Top-k 命中知识块拼成带编号的参考资料，每条形如“[1]《标题》（类别，文档号）：正文片段”，"
                            "总长控制在 1500 字以内；系统提示词约束模型只能依据资料回答、标注引用编号、资料不足时明确说明未收录。"
                            "输入是命中列表与问题，输出是 messages 列表。")
    FIGURE(doc, "fig04_qa_answer.png", "问答结果页：模式标签、置信度、耗时、答案正文（含 [1] 引用）与召回知识块区", 15.2)
    PL(doc, "③ 代码分析：", "build_context 按顺序累加长度，超过 1500 字即停止拼接，保证不会把长文档整篇塞进上下文而挤掉其他证据；"
                            "每块只截前 520 字，因为知识块本身平均 239 字，截断只对超长块生效。"
                            "编号与最终 citations 的下标严格一致，模型输出 [2] 时前端就能对应到第 2 条来源，"
                            "这是“可溯源”的关键。提示词把“不得编造”“300 字以内”“先结论后流程”写成硬约束，"
                            "减少模型的自由发挥。")
    FIGURE(doc, "fig28_code_genctx.png", "上下文拼接与提示词构造（backend/app/nlp/generator.py：build_context / build_messages）", 14.6)

    H(doc, 3, "4.3.2　步骤二：大模型调用与异常回退")
    PL(doc, "① 功能描述：", "通过环境变量读取 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL，向 {base}/chat/completions 发送"
                            "包含系统提示与用户消息的请求，携带温度与最大 token 数；网络异常、鉴权失败、限流或超时统一记为"
                            "LLMError，由上层捕获后回退到抽取式生成，并在界面标注“大模型不可用，已回退”。")
    FIGURE(doc, "fig21_llm_fallback.png", "大模型不可用时的真实运行效果：接口异常被捕获，自动回退抽取式生成并标注提示", 15.2)
    PL(doc, "③ 代码分析：", "call_llm 只在配置齐全时才发起请求，未配置直接抛 LLMError(“LLM 未配置”)，"
                            "避免空密钥请求产生难以理解的 401；异常统一包装为业务异常，路由层不需要判断 HTTP 细节；"
                            "超时默认 30 秒，防止答辩现场因外部服务卡住整页。"
                            "接口按 OpenAI 风格实现，因此 DashScope、DeepSeek、vLLM 自部署都可以直接换 base_url 使用。")
    FIGURE(doc, "fig29_code_llm.png", "大模型调用与异常包装（backend/app/nlp/generator.py：call_llm）", 14.6)

    H(doc, 3, "4.3.3　步骤三：抽取式兜底生成与引用标注")
    PL(doc, "① 功能描述：", "在没有可用大模型时，从置信度最高的 1–2 篇文档中按句子打分抽取 1–3 句，"
                            "按原文顺序拼接为答案，并为每句标注来源编号；答案开头给出制度名称，结尾提示以最新通知为准。"
                            "输入是问题、命中列表与查询词项，输出是答案文本。")
    FIGURE(doc, "fig22_grant_answer.png", "抽取式生成的另一例：国家奖学金问题，答案逐句来自 KB013 并标注 [1]", 15.2)
    PL(doc, "③ 代码分析：", "句子打分 = 0.75×（按词长加权的词项覆盖率）+ 0.25×句首位置奖励：长词命中更能说明主题，"
                            "句首位置则利用制度文本“第一条/一、”的写作习惯。只保留达到最高分 55% 的句子，"
                            "避免把弱相关条款拼进来；覆盖率低于 0.12 的句子直接丢弃。"
                            "关键取舍是只允许使用与首条置信度相差不超过 5% 的第二篇文档，"
                            "否则会出现“转专业问题里混进辅修条款”这类跨制度拼接——这正是迭代过程中发现的错误，"
                            "加上该约束后答案全部落在同一制度内。")
    FIGURE(doc, "fig30_code_extract.png", "抽取式生成与引用拼接（backend/app/nlp/generator.py：extractive_answer）", 14.6)

    H(doc, 3, "4.3.4　步骤四：置信度判定与域外拒答")
    PL(doc, "① 功能描述：", "在生成前先判断首条命中的置信度：低于阈值 0.30 直接返回拒答话术（说明知识库未收录、"
                            "建议换用更具体说法或咨询对应部门），不调用生成；高于阈值才进入生成流程。"
                            "输入是命中列表，输出是是否拒答的标记与答案。")
    FIGURE(doc, "fig05_qa_refuse.png", "域外问题“今天重庆天气怎么样？”：置信度 0、触发拒答并给出咨询指引", 15.2)
    PL(doc, "③ 代码分析：", "answer_question 先算 citations 与 confidence，再决定走大模型还是抽取式；"
                            "拒答发生在生成之前而不是之后，既省调用成本，也杜绝模型“硬编一个答案”。"
                            "阈值 0.30 来自 probe_conf.py 的分布探查：3 条域外问题最高 0.233，24 条领域内问题最低 0.392，"
                            "间隔足够，取中间值可同时满足拒答与不误伤。若后续扩充语料导致分布变化，重跑该脚本即可重新定标。")
    FIGURE(doc, "fig36_code_answer.png", "问答统一入口：置信度判断、模式选择与拒答（backend/app/nlp/generator.py：answer_question）", 14.6)

    H(doc, 3, "4.3.5　步骤五：问答接口封装与前端交互")
    PL(doc, "① 功能描述：", "POST /api/qa 接收问题与参数，先检索再生成，返回答案、模式、置信度、引用、召回证据与耗时，"
                            "并写入 qa_logs；前端把答案中的 [n] 渲染为高亮引用，展示引用来源与召回知识块，"
                            "同时刷新右侧历史列表。")
    FIGURE(doc, "fig23_history.png", "登录后右侧历史提问自动加载，点击条目可重放该问题", 15.2)
    PL(doc, "③ 代码分析：", "qa_api 的职责是编排而不是计算：检索与生成分别由两个模块完成，路由只做参数裁剪"
                            "（top_k 不超过 5）、异常兜底与日志落库。前端 ask() 用按钮禁用表示加载态，"
                            "用 wait_for 式条件判断渲染时机；renderAnswer 把 [n] 替换为带样式的角标，"
                            "并根据 mode/refused/llm_error 组合出不同标签，使“用了哪条路径、是否拒答、是否回退”一目了然。")
    FIGURE(doc, "fig31_code_api_qa.png", "问答接口编排（backend/app/routers/qa.py：qa_api）", 14.6)
    FIGURE(doc, "fig32_code_front.png", "前端问答交互与加载态（frontend/js/app.js：ask）", 14.6)

    P(doc, "测试结果：问答功能在“转专业条件”“图书馆借阅”“国家奖学金”“宿舍用电”等问题上均给出与制度原文一致、"
           "带引用的答案；域外问题（天气、股票代码、写诗）3/3 正确拒答；大模型不可用时自动回退且界面有明确提示。"
           "首轮问答的检索耗时约 1.8 秒，其中绝大部分是 jieba 首次加载词典的开销，稳定后检索与抽取式生成均在毫秒级。")

    # ---------------- 4.4
    H(doc, 2, "4.4　系统集成与联调")
    P(doc, "三个核心功能不是并列的三个页面，而是一条串联的业务链：语料库构建产出 documents/chunks 与索引文件，"
           "检索模块直接读取内存索引单例，问答模块又消费检索结果；前端四个页面共用同一套令牌、统一响应结构与异常提示。"
           "联调阶段重点解决三类问题：接口契约、索引热替换与状态一致性。")
    P(doc, "接口契约上，全部接口统一返回 {code, message, data}，前端 api() 统一处理非 200 与业务错误码；"
           "参数校验交给 Pydantic（如 question 长度 1–300、top_k 1–10、mode 枚举），前端只做轻量前置校验（空值、"
           "用户名长度），避免两层校验规则不一致。索引热替换上，重建接口先落盘再替换 state 中的单例，"
           "重建期间旧索引继续服务，前端在重建完成后自动刷新统计卡片。状态一致性上，上传语料只落盘不立即入库，"
           "界面明确提示“需重建索引生效”，避免用户以为上传即可检索。")
    FIGURE(doc, "fig41_term_test.png", "接口测试真实输出：28 条用例覆盖正常、异常与边界输入，全部通过", 14.0)
    TABLE(doc, ["检索模式", "Recall@1", "Recall@3", "Recall@5", "MRR", "命中率@5", "拒答准确率", "平均延迟(ms)"], [
        ["BM25 关键词", M.get("keyword", {}).get("recall@1", 0), M.get("keyword", {}).get("recall@3", 0),
         M.get("keyword", {}).get("recall@5", 0), M.get("keyword", {}).get("mrr", 0),
         M.get("keyword", {}).get("hit_rate@5", 0), M.get("keyword", {}).get("refuse_acc", 0),
         M.get("keyword", {}).get("avg_latency_ms", 0)],
        ["LSA 语义", M.get("vector", {}).get("recall@1", 0), M.get("vector", {}).get("recall@3", 0),
         M.get("vector", {}).get("recall@5", 0), M.get("vector", {}).get("mrr", 0),
         M.get("vector", {}).get("hit_rate@5", 0), M.get("vector", {}).get("refuse_acc", 0),
         M.get("vector", {}).get("avg_latency_ms", 0)],
        ["混合融合", M.get("hybrid", {}).get("recall@1", 0), M.get("hybrid", {}).get("recall@3", 0),
         M.get("hybrid", {}).get("recall@5", 0), M.get("hybrid", {}).get("mrr", 0),
         M.get("hybrid", {}).get("hit_rate@5", 0), M.get("hybrid", {}).get("refuse_acc", 0),
         M.get("hybrid", {}).get("avg_latency_ms", 0)],
    ], "三种检索模式在 27 条评测问题上的指标对比（24 条领域内 + 3 条域外）", widths=[2.8, 1.9, 1.9, 1.9, 1.6, 1.9, 2.0, 2.2])
    FIGURE(doc, "fig10_eval.png", "评测看板：一键运行三模式评测并展示逐条命中结果（Q02、Q03 为首条未命中案例）", 15.2)
    P(doc, "整体联调结果：28 条接口用例全部通过；24 条领域内问题中 22 条在首条命中正确文档，全部问题的正确文档都进入 Top-3；"
           "3 条域外问题全部正确拒答；页面在无索引、未登录、大模型不可用、非法参数四种异常场景下均给出可理解的提示。"
           "系统可在答辩环境从零启动：建库 1.3 秒、启动 3 秒、页面首屏 < 1 秒。")
