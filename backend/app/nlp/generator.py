# -*- coding: utf-8 -*-
"""RAG 生成：优先调用 OpenAI 兼容大模型；无密钥/调用失败时回退到抽取式生成。"""
import re
import time

import requests

from ..config import (CONF_THRESHOLD, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL,
                      LLM_TIMEOUT)

MAX_CONTEXT_CHARS = 1500

SYSTEM_PROMPT = (
    "你是启明大学校园事务助手。只能依据【参考资料】回答，不得编造。"
    "回答要求：1) 先给结论，再给办理流程或条件，条理清晰；2) 每个关键结论后用[编号]标注来源；"
    "3) 资料中没有的信息直接说明“知识库中暂未收录”，并提示可咨询的部门；4) 使用中文，控制在 300 字以内。"
)


def build_context(hits, max_chars: int = MAX_CONTEXT_CHARS):
    """把检索结果拼成带编号的参考资料，控制总长度防止超出上下文窗口。"""
    blocks, total = [], 0
    for i, h in enumerate(hits, start=1):
        snippet = h["text"][:520]
        block = f"[{i}]《{h['title']}》（{h['category']}，{h.get('doc_id', '')}）：{snippet}"
        if total + len(block) > max_chars:
            break
        blocks.append(block)
        total += len(block)
    return "\n\n".join(blocks)


def build_messages(question: str, hits):
    ctx = build_context(hits)
    user = f"【参考资料】\n{ctx}\n\n【用户问题】{question}\n\n请依据上述资料作答，并标注引用编号。"
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user}]


class LLMError(RuntimeError):
    pass


def call_llm(messages, temperature: float = 0.2, max_tokens: int = 512):
    """POST {base}/chat/completions，兼容 DashScope/DeepSeek/vLLM 等 OpenAI 风格接口。"""
    if not (LLM_BASE_URL and LLM_API_KEY):
        raise LLMError("LLM 未配置")
    url = LLM_BASE_URL.rstrip("/") + "/chat/completions"
    payload = {"model": LLM_MODEL, "messages": messages,
               "temperature": temperature, "max_tokens": max_tokens}
    try:
        resp = requests.post(url, json=payload, timeout=LLM_TIMEOUT,
                             headers={"Authorization": f"Bearer {LLM_API_KEY}"})
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:  # 网络、鉴权、限流统一转成业务异常
        raise LLMError(f"大模型调用失败：{type(e).__name__}: {e}") from e


_SPLIT = re.compile(r"(?<=[。！？])")   # 只在句末标点切分，保留“；”连接的并列条款


def _sentence_score(sent: str, terms, idx: int, total_len: int):
    """抽取式打分：按词长加权的词项覆盖率(0.75) + 句首位置(0.25)。"""
    if not terms or total_len == 0:
        return 0.0
    covered = sum(len(t) for t in terms if t in sent.lower())
    cover = covered / total_len
    position = 1.0 if idx <= 2 else 0.6 if idx <= 4 else 0.25
    return 0.75 * cover + 0.25 * position


def extractive_answer(question: str, hits, tokens, top_sent: int = 3):
    """无大模型时的兜底生成：只在最相关的两篇文档内做句子抽取，按原文顺序组织。"""
    if not hits or hits[0].get("confidence", 0) < CONF_THRESHOLD:
        return {
            "answer": "知识库中暂未收录与该问题直接相关的内容。建议换用更具体的说法，"
                      "或咨询教务处（023-6288xxxx）、学生工作部等相关业务部门。",
            "refused": True,
        }
    terms = list(dict.fromkeys(tokens))
    total_len = sum(len(t) for t in terms) or 1

    # 只用置信度与首条接近（≥90%）的文档，避免跨制度拼凑答案
    used = hits[:1]
    if len(hits) > 1 and hits[1].get("confidence", 0) >= 0.95 * hits[0].get("confidence", 0):
        used = hits[:2]

    cands = []
    for ci, h in enumerate(used, start=1):
        for si, sent in enumerate(s for s in _SPLIT.split(h["text"]) if s.strip()):
            s = sent.strip()
            if not (8 <= len(s) <= 210):
                continue
            cov = sum(len(t) for t in terms if t in s.lower()) / total_len
            if cov < 0.12:          # 与问题几乎无关的句子直接丢弃
                continue
            cands.append((_sentence_score(s, terms, si, total_len), cov, ci, si, s))

    if not cands:
        cands = [(1.0, 0.0, 1, 0, hits[0]["text"][:120])]

    best = max(c[0] for c in cands)
    picked = [c for c in sorted(cands, key=lambda x: -x[0]) if c[0] >= 0.55 * best][:top_sent]
    # 保证首选文档至少贡献一句，避免答案全部来自次要文档
    if all(c[2] != 1 for c in picked):
        picked.append(next(c for c in cands if c[2] == 1))
    picked.sort(key=lambda x: (x[2], x[3]))

    body, seen = [], set()
    for _, _, ci, _, s in picked:
        key = s[:16]
        if key in seen:
            continue
        seen.add(key)
        body.append(f"{s if s.endswith(('。', '！', '？', '；')) else s + '。'}[{ci}]")

    title = hits[0]["title"]
    answer = f"根据《{title}》等规定：\n" + "\n".join(body)
    answer += "\n\n如需办理，请以对应部门最新通知为准，也可携带学生证到一站式服务大厅咨询。"
    return {"answer": answer, "refused": False}


def answer_question(question: str, hits, tokens, use_llm: bool = True,
                    temperature: float = 0.2):
    """统一入口：返回 answer、mode、citations、confidence、latency。"""
    t0 = time.perf_counter()
    citations = [{"index": i, "doc_id": h.get("doc_id"), "title": h["title"],
                  "category": h.get("category", ""), "score": h["score"]}
                 for i, h in enumerate(hits, start=1)]
    confidence = hits[0].get("confidence", 0.0) if hits else 0.0
    result = {"mode": "extractive", "llm_error": None}

    if use_llm and LLM_BASE_URL and LLM_API_KEY and hits:
        try:
            text = call_llm(build_messages(question, hits), temperature=temperature)
            result.update({"answer": text, "mode": "llm", "refused": False})
        except LLMError as e:
            result["llm_error"] = str(e)

    if "answer" not in result:
        result.update(extractive_answer(question, hits, tokens))

    result.update({
        "citations": citations,
        "confidence": round(float(confidence), 4),
        "latency_ms": int((time.perf_counter() - t0) * 1000),
        "prompt_preview": build_context(hits)[:400],
    })
    return result
