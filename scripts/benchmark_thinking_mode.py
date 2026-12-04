"""
Thinking off vs on on the 20 chat-trap cases.

`off` sends `enable_thinking=false`; `on` uses the server default reasoning
effort (high). Both use the same model, temperature, and output cap, so the
difference is the reasoning budget.

Example:
  python scripts/benchmark_thinking_mode.py --tag 2026-12-04_thinking-off-vs-on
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


def summarize(mode: str, results: list[dict]) -> dict:
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    tokens = [r["completion_tokens"] or 0 for r in results]
    latencies = [r["elapsed_sec"] for r in results]
    decode = [r["decode_tps"] for r in results if r.get("decode_tps")]
    truncated = sum(1 for r in results if r.get("finish_reason") == "length")
    return {
        "mode": mode,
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
        "total_reasoning_chars": sum(r.get("reasoning_chars", 0) for r in results),
    }


def make_report(tag: str, env: dict, props: dict, max_tokens: int,
                summaries: list[dict], by_mode: dict) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    off = next(s for s in summaries if s["mode"] == "off")
    on = next(s for s in summaries if s["mode"] == "on")
    lines = [
        f"# Thinking Off vs On — {tag}",
        "",
        f"Run: **{now}**  ",
        "Backend: Unsloth Studio Desktop (llama.cpp)  ",
        f"Model: `{props.get('model_alias')}` ({props.get('model_ftype')})  ",
        f"Max output: {max_tokens} token · temperature 0 · {off['total']} cases per mode",
        "",
        "## Summary",
        "",
        "| Mode | Score | Total tokens | Median tokens | Median latency | Total time | Tokens per pass | Reasoning chars |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summaries:
        per_pass = f"{s['tokens_per_pass']:,.0f}" if s["tokens_per_pass"] is not None else "n/a"
        lines.append(
            f"| {s['mode']} | {s['pass']}/{s['total']} | {s['total_completion_tokens']:,} | "
            f"{s['median_completion_tokens']:,.0f} | {s['median_latency_sec']} s | "
            f"{s['total_latency_sec']} s | {per_pass} | {s['total_reasoning_chars']:,} |"
        )

    lines += [
        "",
        f"Delta: thinking on costs **{on['total_completion_tokens'] - off['total_completion_tokens']:,} "
        f"more tokens** and adds **{on['median_latency_sec'] - off['median_latency_sec']:.2f} s** "
        f"at the median, for **+{on['pass'] - off['pass']} pass(es)**.",
        "",
        "## Verdict changes",
        "",
        "| Case | Off | On |",
        "|---|---|---|",
    ]
    changed = 0
    for r_off in by_mode["off"]:
        r_on = next(x for x in by_mode["on"] if x["id"] == r_off["id"])
        if r_off["verdict"] != r_on["verdict"]:
            changed += 1
            lines.append(f"| {r_off['id']} | {r_off['verdict']} | {r_on['verdict']} |")
    if not changed:
        lines.append("| - | no change | no change |")

    lines += ["", "## Per-case results", "",
              "| Case | Off | On |", "|---|---|---|"]
    for r_off in by_mode["off"]:
        r_on = next(x for x in by_mode["on"] if x["id"] == r_off["id"])
        lines.append(
            f"| {r_off['id']} | {r_off['verdict']} ({r_off['completion_tokens']} tok, "
            f"{r_off['elapsed_sec']}s) | {r_on['verdict']} ({r_on['completion_tokens']} tok, "
            f"{r_on['elapsed_sec']}s) |"
        )

    lines += [
        "",
        "## How to read this",
        "",
        "- `off` disables the visible reasoning trace; `on` is the server default (high effort).",
        "- Completion tokens include the reasoning trace for the `on` mode.",
        "- A higher token count is only worth it if it buys a pass; compare the verdict column.",
        "- One run per case is a smoke test, not a statistical estimate.",
        "- The lipogram case has no system prompt in either mode, so the raw answer can be checked.",
        "",
        "## Truncation check",
        "",
        f"- off: {off['truncated']} truncated answer(s)",
        f"- on: {on['truncated']} truncated answer(s)",
        "",
        "## Environment",
        "",
        f"- CPU: {env.get('cpu')} ({env.get('cpu_cores')}C/{env.get('cpu_threads')}T)",
        f"- RAM: {env.get('ram_gib')} GiB",
        f"- GPU: {env.get('gpu_name') or env.get('gpu')} · {env.get('vram_mib', 0):.0f} MiB VRAM · driver {env.get('gpu_driver')}",
        f"- OS: {env.get('os')}",
        f"- Context: {props.get('n_ctx')} token · slots: {props.get('total_slots')}",
        "",
        "Raw answers, timings, and token counts are in `results.json`.",
    ]
    return "\n".join(lines) + "\n"


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="Compare thinking off vs on")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default="unsloth/Qwen4-35B-A3B-GGUF")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--max-tokens", type=int, default=6144)
    ap.add_argument("--only", default=None, help="comma-separated case ids")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()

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
    tag = args.tag or time.strftime("thinking-mode-%Y%m%d-%H%M%S")
    outdir = Path(args.outdir) / tag
    outdir.mkdir(parents=True, exist_ok=True)
    props = get_props(base_url, api_key)
    env = system_info()

    print(f"Backend : {base_url}")
    print(f"Model   : {args.model} ({props.get('model_ftype')})")
    print(f"Modes   : off, on · max_tokens={args.max_tokens}")
    print(f"Output  : {outdir}\n")

    by_mode = {}
    summaries = []
    for mode in ["off", "on"]:
        print(f"== thinking={mode} ==")
        results = []
        for i, case in enumerate(cases, 1):
            r = run_case(case, base_url, args.model, api_key,
                         args.max_tokens, mode, args.timeout, None)
            results.append(r)
            print(f"  [{i:02d}/{len(cases):02d}] {r['verdict']:6s} {case['id']:18s} "
                  f"{r['completion_tokens']} tok · {r['elapsed_sec']}s")
        by_mode[mode] = results
        s = summarize(mode, results)
        summaries.append(s)
        print(f"  -> {s['pass']}/{s['total']} pass · {s['total_completion_tokens']:,} tokens · "
              f"{s['total_latency_sec']}s\n")

    report = make_report(tag, env, props, args.max_tokens, summaries, by_mode)
    (outdir / "report.md").write_text(report, encoding="utf-8")
    (outdir / "results.json").write_text(
        json.dumps({
            "tag": tag,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "base_url": base_url,
            "model": args.model,
            "max_tokens": args.max_tokens,
            "environment": env,
            "server_props": props,
            "summaries": summaries,
            "by_mode": by_mode,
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
