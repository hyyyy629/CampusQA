# 启明智答 CampusQA · 校园智能知识问答系统

《自然语言处理》课程期末项目。系统围绕高校校园事务咨询场景，实现 **语料库构建 → 混合语义检索 → RAG 智能问答** 三条链路，前端原生 HTML/CSS/JS，后端 FastAPI，数据存储 SQLite。

## 一、环境要求

| 项目 | 版本 / 说明 |
|---|---|
| 操作系统 | Windows 10/11（也支持 macOS、Linux） |
| Python | 3.11（3.10–3.12 均可） |
| 依赖 | 见 `requirements.txt`（fastapi、uvicorn、jieba、numpy、joblib、requests、python-multipart） |
| 浏览器 | Chrome / Edge（答辩演示用） |

> 说明：TF-IDF 与 LSA（SVD）均基于 numpy 自实现，不依赖 scikit-learn / scipy 的编译扩展，避免在机房受限环境出现 DLL 加载失败。

## 二、安装与启动

```bat
:: 1. 进入项目目录
cd CampusQA

:: 2. 创建虚拟环境并安装依赖（首次执行）
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

:: 3. 构建知识库（采集→清洗→切分→入库→建索引，约 1.5 秒）
python backend\scripts\build_kb.py

:: 4. 启动服务
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

浏览器打开 <http://127.0.0.1:8000> 即为系统界面；<http://127.0.0.1:8000/docs> 为 Swagger 接口文档。

### 最简单的启动方式（Windows）

双击项目根目录的 `start.bat` 即可：脚本会自动检查虚拟环境与依赖、缺索引时自动构建，然后启动服务并打开浏览器，全程无需手动敲命令。关闭那个命令行窗口即停止服务。

启动成功的标志是窗口里出现 `Uvicorn running on http://127.0.0.1:8000`；随后浏览器会自动跳到系统首页。若窗口一闪而过，请在该目录按住 Shift 右键选“在此处打开 PowerShell”，执行 `cmd /c start.bat` 查看具体报错。

**常见误区：** 不要双击 `frontend\index.html` 用本地文件方式打开——页面需要后端提供 `/api/*` 接口与 `/static/*` 静态资源，必须通过 `http://127.0.0.1:8000` 访问。若 8000 端口被占用，`start.py` 会自动改用 8010 并在窗口内提示实际地址。

## 三、目录结构

```
CampusQA/
├─ backend/
│  ├─ app/
│  │  ├─ main.py            # FastAPI 入口、静态资源挂载、统一异常
│  │  ├─ config.py          # 路径与算法参数（切分、权重、阈值）
│  │  ├─ db.py              # SQLite 建表与连接管理
│  │  ├─ security.py        # PBKDF2 口令哈希 + HMAC 令牌
│  │  ├─ pipeline.py        # 知识库构建流水线
│  │  ├─ state.py           # 索引单例（重建后热替换）
│  │  ├─ nlp/
│  │  │  ├─ cleaner.py      # 规范化、去噪、指纹去重
│  │  │  ├─ chunker.py      # 分句、滑窗切块、jieba 分词/词性
│  │  │  ├─ indexer.py      # BM25、字符 TF-IDF、LSA、查询表示
│  │  │  ├─ retriever.py    # 三路召回、加权融合、置信度
│  │  │  ├─ generator.py    # 上下文构造、大模型调用、抽取式兜底
│  │  │  └─ evaluator.py    # Recall@k、MRR、拒答准确率
│  │  └─ routers/           # auth / corpus / qa / eval 路由
│  └─ scripts/
│     ├─ build_kb.py        # 命令行构建知识库
│     ├─ eval_retrieval.py  # 检索评测
│     ├─ tune_weights.py    # 融合权重网格搜索
│     └─ probe_conf.py      # 拒答阈值分布探查
├─ frontend/                # index.html + css + js（原生实现）
├─ data/
│  ├─ raw_docs/             # 50 篇校园语料（txt）
│  ├─ golden_qa.json        # 24 条领域内 + 3 条域外评测问题
│  ├─ stopwords.txt         # 停用词表
│  ├─ processed/chunks.jsonl
│  ├─ index/kb_index.joblib # 三路索引（含 BM25 统计量、TF-IDF 词表、SVD 投影矩阵）
│  └─ campus_qa.db          # SQLite 数据库
├─ tests/run_api_tests.py   # 28 条接口测试（正常/异常/边界）
├─ tools/                   # 语料生成、界面截图、图表生成脚本
├─ figures/                 # 报告与 PPT 使用的截图
└─ requirements.txt
```

## 四、核心功能与算法要点

1. **校园语料库构建**
   - 采集：扫描 `data/raw_docs`，解析“标题/类别/发布单位/发布日期/来源 + 正文”头部字段；
   - 清洗：全角转半角（保留中文标点）、去零宽字符、去页眉页脚与分隔线、正文前 800 字 MD5 指纹去重、短文本过滤；
   - 切分：按 `。！？；` 分句后滑窗聚合（目标 320 字、重叠 60 字），生成 `chunk_id = 文档号#序号`；
   - 入库：`documents` 存整篇、`chunks` 存知识块，均落 SQLite；
   - 索引：BM25 统计量、字符 2–3 元 TF-IDF（16135 维）、SVD 降维语义向量（51 维，累计解释方差 0.990）。

2. **混合语义检索**
   - 三路召回：BM25（k1=1.5, b=0.75）、字符 n-gram TF-IDF 余弦、LSA 语义余弦；
   - 融合：min-max 归一化后按 0.60 / 0.20 / 0.20 加权，叠加 RRF 排名融合（k=60）与 0.12 标题覆盖率奖励；
   - 支持关键词 / 语义 / 混合三种模式与类别过滤，返回三路分项得分，便于对比分析。

3. **RAG 智能问答**
   - 检索 Top-5 → 拼接带编号参考资料（≤1500 字）；
   - 若配置了大模型 API（`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`）则调用生成，并要求标注 `[n]` 引用；
   - 未配置或调用失败时自动回退“抽取式生成”：只在置信度最高的 1–2 篇文档内做句子级打分抽取，按原文顺序组织答案并标注来源；
   - 置信度 = 0.6×词项覆盖率 + 0.4×语义余弦，低于阈值 0.30 直接拒答，避免编造。

## 五、数据来源与权限

- 语料为课程演示用**虚构院校“启明大学”**（域名 `qiming.edu.cn`）的校园制度文本，共 50 篇、12558 字，由本组按高校常见办事流程改写生成，不含任何真实个人信息；
- 语料以纯文本存放于 `data/raw_docs/`，可追溯、可替换；生产环境替换为教务/图书馆公开网页采集即可，采集器接口保持不变；
- 上传入口仅接受 `.txt`，单篇少于 30 字直接拒绝入库，上传后需“重建索引”才生效。

## 六、测试方法

```bat
:: 接口测试（需先启动服务）：28 条用例，覆盖正常、异常与边界输入
python tests\run_api_tests.py

:: 检索评测：24 条领域内问题 + 3 条域外问题
python backend\scripts\eval_retrieval.py

:: 融合权重网格搜索
python backend\scripts\tune_weights.py
```

当前结果：

| 检索模式 | Recall@1 | Recall@3 | Recall@5 | MRR | 拒答准确率 | 平均延迟 |
|---|---|---|---|---|---|---|
| BM25 关键词 | 0.9167 | 1.0000 | 1.0000 | 0.9583 | 1.0000 | 35.0 ms |
| LSA 语义 | 0.9167 | 1.0000 | 1.0000 | 0.9514 | 1.0000 | 0.37 ms |
| 混合融合 | 0.9167 | 1.0000 | 1.0000 | 0.9583 | 1.0000 | 0.74 ms |

界面内“评测看板”可直接复现上述指标；接口测试通过率 28/28。

## 七、大模型 API 配置（可选）

```bat
set LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
set LLM_API_KEY=sk-xxxx
set LLM_MODEL=qwen-plus
```

兼容任何 OpenAI Chat Completions 风格接口（DashScope、DeepSeek、vLLM 自部署等）。**仓库中不包含任何真实密钥**；未配置时系统使用本地抽取式生成，功能完整可演示。

## 八、已知限制

- 语料规模较小（50 篇），LSA 语义空间的区分度受限，Q02、Q03 两条问题首条命中偏差（详见报告 5.2）；
- 抽取式生成只做句子级抽取，不做改写，长条款答案可能不够凝练；
- 未做多轮对话与用户反馈闭环，后续可扩展查询改写、重排序模型（bge-reranker）与反馈学习。
