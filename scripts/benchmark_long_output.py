"""
Long-output stability: 2k / 4k / 6k token generations.

Measures speed, finish reason, and 8-gram repetition.
"""

import argparse
import json
import re
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from benchmark_speed import find_api_key, find_base_url, http_json, system_info  # noqa: E402

ROOT = SCRIPT_DIR.parent


def repetition(text: str) -> dict:
    words = re.findall(r"\w+", text.lower())
    grams = [tuple(words[i:i + 8]) for i in range(max(0, len(words) - 7))]
    counts = Counter(grams)
    repeated = sum(c - 1 for c in counts.values() if c > 1)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    dup_lines = len(lines) - len(set(lines))
    return {
        "words": len(words),
        "unique_8grams": len(counts),
        "total_8grams": len(grams),
        "repeat_8gram_ratio": round(repeated / len(grams), 4) if grams else 0,
        "duplicate_lines": dup_lines,
    }


def run(target: int, base_url: str, model: str, key: str | None) -> dict:
    prompt = (f"Write a long, detailed, coherent story of about {target} words. "
              "Keep the narrative moving and avoid repeating sentences.")
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": target + 256,
        "temperature": 0.7,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=900)
    wall = time.perf_counter() - t0
    choice = data["choices"][0]
    text = choice["message"].get("content") or ""
    usage = data.get("usage", {})
    timings = data.get("timings", {})
    return {
        "target": target,
        "completion_tokens": usage.get("completion_tokens"),
        "finish_reason": choice.get("finish_reason"),
        "wall_sec": round(wall, 2),
        "decode_tps": round(timings.get("predicted_per_second", 0), 1),
        "repetition": repetition(text),
    }


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default="unsloth/Qwen4-35B-A3B-GGUF")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--targets", default="2048,4096,6144")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()
    base_url = find_base_url(args.base_url)
    key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("long-output-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)
    targets = [int(x) for x in args.targets.split(",") if x.strip()]

    rows = []
    for target in targets:
        r = run(target, base_url, args.model, key)
        rows.append(r)
        print(f"target={target}: {r['completion_tokens']} tok · {r['finish_reason']} · "
              f"{r['wall_sec']}s · repeat={r['repetition']['repeat_8gram_ratio']}")

    env = system_info()
    lines = [f"# Long Output Stability — {tag}", "",
             f"Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  ",
             f"Model: `{args.model}` · thinking off · temperature 0.7", "",
             "| Target | Tokens | Finish | Time | Decode tok/s | 8-gram repeat | Dup lines |",
             "|---:|---:|---|---:|---:|---:|---:|"]
    for r in rows:
        rep = r["repetition"]
        lines.append(f"| {r['target']} | {r['completion_tokens']} | {r['finish_reason']} | "
                     f"{r['wall_sec']} s | {r['decode_tps']} | {rep['repeat_8gram_ratio']} | {rep['duplicate_lines']} |")
    lines += ["", "## Environment", "", f"- CPU: {env.get('cpu')}",
              f"- GPU: {env.get('gpu_name') or env.get('gpu')}", f"- OS: {env.get('os')}", ""]
    report = "\n".join(lines)
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({"tag": tag, "rows": rows, "environment": env}, indent=2), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()