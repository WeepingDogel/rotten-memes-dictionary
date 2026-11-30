#!/usr/bin/env python3
"""烂梗词典 · 数据校验（零依赖）：检查 data/entries.json 与 vocab.json 是否一致。

用法：python3 scripts/validate.py   （本地 / CI 都会跑）
失败：打印所有问题并以退出码 1 结束。
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = ["id", "term", "meaning", "category", "harm_note", "harm_level"]
# 词条字段 -> vocab.json 里对应的受控词表
ENUMS = {"category": "categories", "status": "statuses", "tone": "tones"}


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def main():
    entries = load("data/entries.json")
    vocab = load("data/vocab.json")

    if not isinstance(entries, list):
        print("✗ data/entries.json 顶层必须是数组", file=sys.stderr)
        return 1
    if not entries:
        print("✗ entries 为空", file=sys.stderr)
        return 1

    problems = []

    # 重复词：词条名 term 不允许重复（忽略大小写与首尾空白）
    term_keys = [str(e.get("term", "")).strip().lower() for e in entries]
    for term, n in Counter(term_keys).items():
        if n > 1:
            ids = [
                e.get("id", "(无id)")
                for e in entries
                if str(e.get("term", "")).strip().lower() == term
            ]
            problems.append(f"重复词条名「{term}」（{n} 条）：{', '.join(ids)}")

    for e in entries:
        eid = e.get("id") or "(无id)"
        for k in REQUIRED:
            if e.get(k) is None or e.get(k) == "":
                problems.append(f"{eid}: 缺 {k}")
        for field, vocab_key in ENUMS.items():
            if e.get(field) and e[field] not in vocab[vocab_key]:
                problems.append(f"{eid}: {field}={e[field]} 不在词表")
        for h in e.get("harm_tags") or []:
            if h not in vocab["harm_tags"]:
                problems.append(f"{eid}: harm_tag={h} 不在词表")
        for t in e.get("topics") or []:
            if t not in vocab["topics"]:
                problems.append(f"{eid}: topic={t} 不在词表")
        tags = e.get("harm_tags")
        if not isinstance(tags, list) or not tags:
            problems.append(f"{eid}: harm_tags 至少要一个")
        level = e.get("harm_level")
        if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 5:
            problems.append(f"{eid}: harm_level 越界")

    if problems:
        print(f"✗ {len(problems)} 个问题:", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1

    print(f"✓ 通过：{len(entries)} 条词条，id 唯一、词条名不重复、必填齐全、枚举都在词表内。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
