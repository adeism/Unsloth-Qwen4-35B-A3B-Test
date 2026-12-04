"""
Reasoning-effort trade-off on the chat-trap suite.

Runs the same 20 prompts at low / high / xhigh reasoning effort and compares
quality (pass rate) against cost (completion tokens, latency, tokens per pass).
All runs use the same model and the same server, so the only variable is the
thinking budget.

Example:
  python scripts/benchmark_reasoning_effort.py --tag 2026-12-04_reasoning-effort
"""

import argparse
import csv
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_speed import find_api_key, find_base_url, get_props, system_info  # noqa: E402
from run_chat_traps import CASES_FILE, run_case  # noqa: E402

ROOT = SCRIPT_DIR.parent


def summarize_effort(effort: str, results: list[dict]) -> dict:
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    tokens = [r["completion_tokens"] or 0 for r in results]
    latencies = [r["elapsed_sec"] for r in results]
    decode = [r["decode_tps"] for r in results if r.get("decode_tps")]
    truncated = sum(1 for r in results if r.get("finish_reason") == "length")
    return {
        "effort": effort,
        "total": len(results),
        "pass": passed,
        "fail": sum(1 for r in results if r["verdict"] == "FAIL"),
        "review": sum(1 for r in results if r["verdict"] == "REVIEW"),
        "pass_rate": round(100 * passed / len(results), 1) if results else 0,
        "total_completion_tokens": sum(tokens),
        "median_completion_tokens": round(statistics.median(tokens), 0) if tokens else 0,
        "median_latency_sec": round(statistics.median(latencies), 2) if latencies else 0,
        "total_latency_sec": round(sum(latencies), 1),
        "median_decode_tps": round(statistics.median(decode), 1) if decode else 0,
        "tokens_per_pass": round(sum(tokens) / passed, 0) if passed else None,
        "truncated": truncated,
    }


def make_report(tag: str, env: dict, props: dict, efforts: list[str],
                summaries: list[dict], by_effort: dict, max_tokens: int) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    base = summaries[0] if summaries else {}
    lines = [
        f"# Reasoning Effort Trade-off — {tag}",
        "",
        f"Run: **{now}**  ",
        "Backend: Unsloth Studio Desktop (llama.cpp)  ",
        f"Model: `{props.get('model_alias')}` ({props.get('model_ftype')})  ",
        f"Thinking: on · max output: {max_tokens} token · temperature 0  ",
        f"Efforts: {', '.join(efforts)} · cases per effort: {base.get('total', 0)}",
        "",
        "## Summary",
        "",
        "| Effort | Pass | Pass rate | Total tokens | Median tokens | Median latency | Total time | Tokens per pass |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summaries:
        per_pass = f"{s['tokens_per_pass']:,.0f}" if s["tokens_per_pass"] is not None else "n/a"
        lines.append(
            f"| {s['effort']} | {s['pass']}/{s['total']} | {s['pass_rate']}% | "
            f"{s['total_completion_tokens']:,} | {s['median_completion_tokens']:,.0f} | "
            f"{s['median_latency_sec']} s | {s['total_latency_sec']} s | "
            f"{per_pass} |"
        )

    lines += ["", "## Per-case results", ""]
    header = "| Case | " + " | ".join(efforts) + " |"
    sep = "|---|" + "---|" * len(efforts)
    lines += [header, sep]
    case_ids = [r["id"] for r in by_effort[efforts[0]]]
    for case_id in case_ids:
        cells = []
        for effort in efforts:
            r = next(x for x in by_effort[effort] if x["id"] == case_id)
            cells.append(f"{r['verdict']} ({r['completion_tokens']} tok, {r['elapsed_sec']}s)")
        lines.append(f"| {case_id} | " + " | ".join(cells) + " |")

    lines += [
        "",
        "## How to read this",
        "",
        "- **Tokens per pass** is the key cost metric: total completion tokens divided by",
        "  passed cases. A higher effort that buys no extra passes is pure cost.",
        "- Completion tokens include the hidden reasoning trace, so this is the real budget",
        "  the server spends per answer.",
        "- Latency is wall-clock per request on a single slot. Concurrent requests share the",
        "  same GPU and will be slower per request.",
        "- `truncated` counts answers that hit the max output cap; any truncation makes that",
        "  row less trustworthy.",
        "",
        "## Truncation check",
        "",
    ]
    for s in summaries:
        lines.append(f"- {s['effort']}: {s['truncated']} truncated answer(s)")

    lines += [
        "",
        "## Environment",
        "",
        f"- CPU: {env.get('cpu')} ({env.get('cpu_cores')}C/{env.get('cpu_threads')}T)",
        f"- RAM: {env.get('ram_gib')} GiB",
        f"- GPU: {env.get('gpu_name') or env.get('gpu')} · {env.get('vram_mib', 0):.0f} MiB VRAM · driver {env.get('gpu_driver')}",
        f"- OS: {env.get('os')}",
        f"- Context: {props.get('n_ctx')} token · slots: {props.get('total_slots')}",
        "",
        "Raw per-case answers, reasoning traces, timings, and token counts are in `results.json`.",
    ]
    return "\n".join(lines) + "\n"


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="Compare reasoning effort on the chat-trap suite")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default="unsloth/Qwen4-35B-A3B-GGUF")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--efforts", default="low,high,xhigh")
    ap.add_argument("--max-tokens", type=int, default=6144)
    ap.add_argument("--only", default=None, help="comma-separated case ids")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()

    efforts = [s.strip() for s in args.efforts.split(",") if s.strip()]
    allowed = {"low", "high", "xhigh"}
    if any(e not in allowed for e in efforts):
        ap.error(f"efforts must be in {sorted(allowed)}")

    data = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    cases = data["cases"]
    if args.only:
        wanted = {s.strip() for s in args.only.split(",") if s.strip()}
        cases = [c for c in cases if c["id"] in wanted]
        missing = wanted - {c["id"] for c in cases}
        if missing:
            ap.error(f"unknown case ids: {sorted(missing)}")

    base_url = find_base_url(args.base_url)
    api_key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("reasoning-effort-%Y%m%d-%H%M%S")
    outdir = Path(args.outdir) / tag
    outdir.mkdir(parents=True, exist_ok=True)
    props = get_props(base_url, api_key)
    env = system_info()

    print(f"Backend : {base_url}")
    print(f"Model   : {args.model} ({props.get('model_ftype')})")
    print(f"Efforts : {', '.join(efforts)} · max_tokens={args.max_tokens}")
    print(f"Output  : {outdir}\n")

    by_effort = {}
    summaries = []
    for effort in efforts:
        print(f"== effort={effort} ==")
        results = []
        for i, case in enumerate(cases, 1):
            r = run_case(case, base_url, args.model, api_key,
                         args.max_tokens, "on", args.timeout, effort)
            results.append(r)
            print(f"  [{i:02d}/{len(cases):02d}] {r['verdict']:6s} {case['id']:18s} "
                  f"{r['completion_tokens']} tok · {r['elapsed_sec']}s")
        by_effort[effort] = results
        summary = summarize_effort(effort, results)
        summaries.append(summary)
        print(f"  -> {summary['pass']}/{summary['total']} pass · "
              f"{summary['total_completion_tokens']:,} tokens · {summary['total_latency_sec']}s\n")

    report = make_report(tag, env, props, efforts, summaries, by_effort, args.max_tokens)
    (outdir / "report.md").write_text(report, encoding="utf-8")
    (outdir / "results.json").write_text(
        json.dumps({
            "tag": tag,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "base_url": base_url,
            "model": args.model,
            "max_tokens": args.max_tokens,
            "thinking": "on",
            "efforts": efforts,
            "environment": env,
            "server_props": props,
            "summaries": summaries,
            "by_effort": by_effort,
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (outdir / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0].keys()))
        writer.writeheader()
        writer.writerows(summaries)

    print(report)
    print(f"\nSelesai. Hasil di: {outdir}")


if __name__ == "__main__":
    main()
