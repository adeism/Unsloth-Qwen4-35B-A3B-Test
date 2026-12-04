"""
Concurrency benchmark: 1 / 2 / 4 simultaneous requests.

Measures aggregate throughput and latency percentiles on the 4-slot server.
"""

import argparse
import json
import statistics
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from benchmark_speed import find_api_key, find_base_url, http_json, system_info  # noqa: E402

ROOT = SCRIPT_DIR.parent


def one_request(base_url: str, model: str, key: str | None, max_tokens: int) -> dict:
    prompt = (f"[req {uuid.uuid4().hex}]\n\nWrite a short, coherent paragraph about "
              "distributed systems. Keep it under 120 words.")
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=300)
    wall = time.perf_counter() - t0
    usage = data.get("usage", {})
    return {"wall_sec": wall, "tokens": usage.get("completion_tokens") or 0}


def run_level(n: int, rounds: int, base_url: str, model: str, key: str | None,
              max_tokens: int) -> dict:
    all_rows = []
    level_t0 = time.perf_counter()
    for _ in range(rounds):
        with ThreadPoolExecutor(max_workers=n) as ex:
            futs = [ex.submit(one_request, base_url, model, key, max_tokens) for _ in range(n)]
            rows = [f.result() for f in futs]
        all_rows.extend(rows)
    level_wall = time.perf_counter() - level_t0
    lat = sorted(r["wall_sec"] for r in all_rows)
    total_tokens = sum(r["tokens"] for r in all_rows)
    p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))]
    return {
        "concurrency": n,
        "rounds": rounds,
        "requests": len(all_rows),
        "total_tokens": total_tokens,
        "level_wall_sec": round(level_wall, 2),
        "aggregate_tok_s": round(total_tokens / level_wall, 1),
        "median_latency_sec": round(statistics.median(lat), 2),
        "p95_latency_sec": round(p95, 2),
        "min_latency_sec": round(min(lat), 2),
        "max_latency_sec": round(max(lat), 2),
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
    ap.add_argument("--levels", default="1,2,4")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()
    base_url = find_base_url(args.base_url)
    key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("concurrency-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)
    levels = [int(x) for x in args.levels.split(",") if x.strip()]

    rows = []
    for n in levels:
        r = run_level(n, args.rounds, base_url, args.model, key, args.max_tokens)
        rows.append(r)
        print(f"N={n}: {r['aggregate_tok_s']} tok/s aggregate · median {r['median_latency_sec']}s "
              f"· p95 {r['p95_latency_sec']}s")

    env = system_info()
    lines = [f"# Concurrency Benchmark — {tag}", "",
             f"Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  ",
             f"Model: `{args.model}` · thinking off · {args.max_tokens} max tokens · {args.rounds} rounds/level", "",
             "| Concurrency | Requests | Aggregate tok/s | Median latency | p95 latency | Total time |",
             "|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {r['concurrency']} | {r['requests']} | {r['aggregate_tok_s']} | "
                     f"{r['median_latency_sec']} s | {r['p95_latency_sec']} s | {r['level_wall_sec']} s |")
    lines += ["", "## Notes", "",
              "- Aggregate tok/s = total completion tokens / wall time for the level.",
              "- Each request uses a unique nonce to avoid prefix-cache effects.",
              "- The server has 4 slots; 4 concurrent requests should use all of them.",
              "", "## Environment", "", f"- CPU: {env.get('cpu')}",
              f"- GPU: {env.get('gpu_name') or env.get('gpu')}", f"- OS: {env.get('os')}", ""]
    report = "\n".join(lines)
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({"tag": tag, "rows": rows, "environment": env}, indent=2), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()