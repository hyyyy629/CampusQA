# -*- coding: utf-8 -*-
"""命令行构建知识库：python scripts/build_kb.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.pipeline import build  # noqa: E402

if __name__ == "__main__":
    meta, _ = build()
    print(json.dumps(meta, ensure_ascii=False, indent=2))
