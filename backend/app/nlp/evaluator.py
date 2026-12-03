# -*- coding: utf-8 -*-
"""检索与问答评测：Recall@k、MRR、命中率、拒答准确率、平均延迟。"""
import json
import os
import time

from ..config import CONF_THRESHOLD, DATA_DIR
from .retriever import search


def load_golden(path: str = None):
    path = path or os.path.join(DATA_DIR, "golden_qa.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)["items"]


def evaluate(index, stopwords, modes=("keyword", "vector", "hybrid"), ks=(1, 3, 5)):
    items = load_golden()
    metrics, details = {}, []
    for mode in modes:
        rec = {f"recall@{k}": 0.0 for k in ks}
        hit_at_5 = 0
        rr_sum = 0.0
        lat_sum = 0
        n_domain = sum(1 for it in items if it["in_domain"])
        refuse_ok = 0
        n_ood = sum(1 for it in items if not it["in_domain"])

        for it in items:
            t0 = time.perf_counter()
            res = search(index, it["question"], stopwords, top_k=5, mode=mode)
            lat_sum += int((time.perf_counter() - t0) * 1000)
            doc_rank = [h["doc_id"] for h in res["hits"]]

            if it["in_domain"]:
                for k in ks:
                    if any(g in doc_rank[:k] for g in it["gold"]):
                        rec[f"recall@{k}"] += 1
                if it["gold"] and it["gold"][0] in doc_rank[:5]:
                    hit_at_5 += 1
                rr = 0.0
                for r, d in enumerate(doc_rank, start=1):
                    if d in it["gold"]:
                        rr = 1.0 / r
                        break
                rr_sum += rr
            else:
                top_conf = res["hits"][0]["confidence"] if res["hits"] else 0.0
                ok = top_conf < CONF_THRESHOLD
                refuse_ok += int(ok)
                rr = 1.0

            details.append({"qid": it["qid"], "mode": mode, "question": it["question"],
                            "top5_docs": doc_rank[:5], "gold": it["gold"], "rr": round(rr, 4)})

        metrics[mode] = {
            **{k: round(v / n_domain, 4) for k, v in rec.items()},
            "hit_rate@5": round(hit_at_5 / n_domain, 4),
            "mrr": round(rr_sum / n_domain, 4),
            "refuse_acc": round(refuse_ok / n_ood, 4) if n_ood else None,
            "avg_latency_ms": round(lat_sum / len(items), 2),
            "n_domain": n_domain, "n_ood": n_ood,
        }
    return {"metrics": metrics, "details": details}
