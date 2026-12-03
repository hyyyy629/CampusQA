# -*- coding: utf-8 -*-
"""全局配置：路径、模型参数、可选大模型 API。"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw_docs")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
INDEX_DIR = os.path.join(DATA_DIR, "index")
DB_PATH = os.path.join(DATA_DIR, "campus_qa.db")
STOPWORD_PATH = os.path.join(DATA_DIR, "stopwords.txt")

# 切分参数（报告中作为“关键参数”说明）
CHUNK_SIZE = 320       # 单个知识块目标字数
CHUNK_OVERLAP = 60     # 相邻知识块重叠字数
MIN_DOC_LEN = 30       # 清洗后短于该长度的文档视为无效

# 检索参数
SVD_DIM = 128          # LSA 语义向量维度
W_BM25, W_TFIDF, W_SVD = 0.60, 0.20, 0.20   # 混合检索权重（见 tune_weights.py 网格搜索结果）
TITLE_BOOST = 0.12     # 标题词项覆盖率奖励
RRF_K = 60             # RRF 平滑常数

# 生成参数
TOP_K = 5
CONF_THRESHOLD = 0.30  # 最高相关分低于该值触发“拒答”

# 可选大模型（OpenAI 兼容接口）。留空则自动使用本地抽取式生成器。
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5-7b-instruct")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "30"))

SECRET_KEY = os.getenv("CQA_SECRET", "campus-qa-2026-demo-secret")
