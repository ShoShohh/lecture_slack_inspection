#!/usr/bin/env python3
"""promptfoo なしで Bedrock 判定を一括実行し、summarize.py が読める JSON を書く。

使い方（evals/promptfoo/ で、venv 有効化・AWS SSO ログイン後）:
    python run_bedrock_eval.py [--limit N] [--workers 2] [-o output/bedrock_baseline.json]

promptfoo の依存（native build）が使えない環境向け。本番の ViolationDetector は harness 経由で同じ。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import harness  # noqa: E402


def load_cases(path: Path, limit: int | None) -> list[dict]:
    cases = yaml.safe_load(path.read_text(encoding="utf-8"))
    if limit is not None:
        cases = cases[:limit]
    return cases


def one(case: dict, mode: str, model: str | None) -> dict:
    v = case["vars"]
    out = harness.detect(v["text"], mode=mode, model=model)
    return {
        "vars": v,
        "response": {"output": out},
        "error": out.get("error"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", type=Path, default=HERE / "datasets" / "testcases.yaml")
    ap.add_argument("-o", "--output", type=Path, default=HERE / "output" / "bedrock_baseline.json")
    ap.add_argument("--mode", default="bedrock")
    ap.add_argument("--model", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--sleep", type=float, default=0.4, help="1 件ごとの待機秒（スロットリング緩和）")
    a = ap.parse_args()

    cases = load_cases(a.dataset, a.limit)
    a.output.parent.mkdir(parents=True, exist_ok=True)

    results: list[dict] = [None] * len(cases)  # type: ignore
    done = 0
    if a.workers <= 1:
        for i, c in enumerate(cases):
            results[i] = one(c, a.mode, a.model)
            done += 1
            if done % 25 == 0 or done == len(cases):
                print(f"{done}/{len(cases)}", flush=True)
            if a.sleep > 0 and done < len(cases):
                time.sleep(a.sleep)
    else:
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            futs = {ex.submit(one, c, a.mode, a.model): i for i, c in enumerate(cases)}
            for fut in as_completed(futs):
                i = futs[fut]
                results[i] = fut.result()
                done += 1
                if done % 25 == 0 or done == len(cases):
                    print(f"{done}/{len(cases)}", flush=True)

    payload = {"results": {"results": results}}
    a.output.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {a.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
