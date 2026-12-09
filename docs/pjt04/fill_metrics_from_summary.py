#!/usr/bin/env python3
"""summarize.py の標準出力テキストから説明 md/pdf の TBD を埋める補助。

使い方:
  python docs/pjt04/fill_metrics_from_summary.py \\
    --baseline evals/promptfoo/output/bedrock_baseline_summary.txt \\
    --improved evals/promptfoo/output/bedrock_improved_summary.txt
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def parse_summary(text: str) -> dict[str, dict[str, str]]:
    """粗く『全体』行と主要言語行を拾う（summarize.py の表形式に依存）。"""
    rows: dict[str, dict[str, str]] = {}
    for line in text.splitlines():
        # 例: 全体 354 ... あるいは markdown 表
        m = re.match(
            r"^\s*(全体|ja|en|zh|ar|fr|sw|mixed)\s+"
            r".*?取りこぼし[=:\s]+(\d+).*?誤検知[=:\s]+(\d+).*?再現率[=:\s]+([0-9.—-]+).*?適合率[=:\s]+([0-9.—-]+)",
            line,
        )
        if m:
            rows[m.group(1)] = {
                "fn": m.group(2),
                "fp": m.group(3),
                "recall": m.group(4),
                "precision": m.group(5),
            }
            continue
        # summarize.py のデフォルト表: language, n, fn, fp, recall, precision ...
        parts = re.split(r"\s{2,}|\t|\|", line.strip().strip("|"))
        parts = [p.strip() for p in parts if p.strip()]
        if len(parts) >= 6 and parts[0] in {"全体", "ja", "en", "zh", "ar", "fr", "sw", "mixed"}:
            # try positions: lang n tp fp fn tn recall precision OR lang n fn fp recall precision
            rows[parts[0]] = {"raw": " | ".join(parts)}
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", type=Path, required=True)
    ap.add_argument("--improved", type=Path, required=True)
    ap.add_argument("--md", type=Path, default=HERE / "PJT04_explanation.md")
    a = ap.parse_args()
    b = a.baseline.read_text(encoding="utf-8")
    i = a.improved.read_text(encoding="utf-8")
    out = a.md.read_text(encoding="utf-8")
    out += "\n\n## 追記: 評価ログ（自動）\n\n### ベースライン\n\n```\n" + b[:8000] + "\n```\n"
    out += "\n### 改善版\n\n```\n" + i[:8000] + "\n```\n"
    dest = HERE / "PJT04_explanation_filled.md"
    dest.write_text(out, encoding="utf-8")
    print("wrote", dest)
    print("baseline langs", list(parse_summary(b)))
    print("improved langs", list(parse_summary(i)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
