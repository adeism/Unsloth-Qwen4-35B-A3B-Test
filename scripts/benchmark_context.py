"""
Context scaling and needle-in-a-haystack on a single llama.cpp slot.

Measures prefill speed and retrieval accuracy at 4k / 8k / 16k / 32k tokens,
with the needle placed near the start (10%), middle (50%), and end (90%) of the
context. A random sample label per probe prevents memorized answers.

This machine runs `--parallel 4` with a 149,248-token total context, so each
request gets about 37k tokens. 32k is therefore the largest safe target without
restarting the server.

Example:
  python scripts/benchmark_context.py --tag 2026-12-04_context-32k
"""

import argparse
import csv
import json
import random
import re
import statistics
import string
import sys
import time
import urllib.error
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_speed import (  # noqa: E402
    GpuMonitor, find_api_key, find_base_url, get_props, http_json,
    nvidia_smi_available, system_info,
)

ROOT = SCRIPT_DIR.parent
FILLER = (
    "The quick brown fox jumps over the lazy dog while a calm river runs "
    "through the valley and the morning light falls on the old stone bridge. "
)


def make_code() -> str:
    word = "".join(random.choices(string.ascii_uppercase, k=5))
    digits = "".join(random.choices(string.digits, k=4))
    return f"SAMPLE-{word}-{digits}"


def build_prompt(target_tokens: int, depth: float, code: str) -> tuple[str, int]:
    # The filler tokenizes at roughly 1.05 tokens per word on this model.
    words = max(64, int(target_tokens / 1.05))
    filler = (FILLER * (words // len(FILLER.split()) + 1)).split()[:words]
    cut = max(1, min(len(filler) - 1, int(len(filler) * depth)))
    needle = f"\n\nImportant note: the mineral sample is labeled {code}.\n\n"
    passage = " ".join(filler[:cut]) + needle + " ".join(filler[cut:])
    prompt = (
        f"[probe {uuid.uuid4().hex}]\n\n"
        "Reference text:\n"
        f"{passage}\n\n"
        "Question: What is the label on the mineral sample? Reply with only the label."
    )
    return prompt, words


def run_probe(base_url: str, model: str, api_key: str | None, prompt: str,
              timeout: int, gpu: GpuMonitor | None) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 32,
        "temperature": 0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    wall0 = time.time()
    try:
        data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, api_key, timeout=timeout)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:600]
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc
    wall = time.perf_counter() - t0
    wall1 = time.time()

    choice = data.get("choices", [{}])[0]
    content = (choice.get("message", {}) or {}).get("content") or ""
    usage = data.get("usage", {})
    timings = data.get("timings", {})
    prompt_n = timings.get("prompt_n") or usage.get("prompt_tokens")
    prefill_ms = timings.get("prompt_ms")
    prefill_tps = timings.get("prompt_per_second")
    if prefill_tps is None and prompt_n and prefill_ms:
        prefill_tps = prompt_n / (prefill_ms / 1000)

    out = {
        "prompt_tokens": prompt_n,
        "prefill_ms": round(prefill_ms, 1) if prefill_ms is not None else None,
        "prefill_tps": round(prefill_tps, 1) if prefill_tps else None,
        "wall_sec": round(wall, 2),
        "answer": content.strip(),
        "finish_reason": choice.get("finish_reason"),
        "cache_n": timings.get("cache_n"),
    }
    if gpu:
        out["gpu"] = gpu.window(wall0, wall1)
    return out


def make_report(tag: str, env: dict, props: dict, rows: list[dict],
                sizes: list[int], depths: list[float]) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    lines = [
        f"# Context Scaling and Needle Recall — {tag}",
        "",
        f"Run: **{now}**  ",
        "Backend: Unsloth Studio Desktop (llama.cpp)  ",
        f"Model: `{props.get('model_alias')}` ({props.get('model_ftype')})  ",
        f"Total context: {props.get('n_ctx')} tokens across {props.get('total_slots')} slots "
        f"(~{int(props.get('n_ctx') or 0) // max(1, int(props.get('total_slots') or 1)):,} per request)  ",
        "Thinking: off · temperature 0 · one probe per size/depth",
        "",
        "## Accuracy by context size",
        "",
        "| Target | Prompt tokens (median) | Prefill tok/s | Prefill time | Recall |",
        "|---:|---:|---:|---:|---:|",
    ]
    for size in sizes:
        group = [r for r in rows if r["target"] == size]
        if not group:
            continue
        hit = sum(1 for r in group if r["passed"])
        lines.append(
            f"| {size:,} | {statistics.median([r['prompt_tokens'] for r in group]):,.0f} | "
            f"{statistics.median([r['prefill_tps'] for r in group]):,.0f} | "
            f"{statistics.median([r['prefill_ms'] for r in group]) / 1000:.2f} s | "
            f"{hit}/{len(group)} |"
        )

    lines += ["", "## Accuracy by needle depth", "",
              "| Target | " + " | ".join(f"{int(d * 100)}%" for d in depths) + " |",
              "|---:|" + "---|" * len(depths)]
    for size in sizes:
        cells = []
        for d in depths:
            r = next((x for x in rows if x["target"] == size and x["depth"] == d), None)
            cells.append("PASS" if r and r["passed"] else "FAIL")
        lines.append(f"| {size:,} | " + " | ".join(cells) + " |")

    lines += ["", "## Per-probe detail", "",
              "| Target | Depth | Prompt tok | Prefill tok/s | Prefill ms | Answer | Result |",
              "|---:|---:|---:|---:|---:|---|---|"]
    for r in rows:
        answer = " ".join((r["answer"] or "").split()).replace("|", "\\|")
        if len(answer) > 80:
            answer = answer[:77] + "..."
        lines.append(
            f"| {r['target']:,} | {int(r['depth'] * 100)}% | {r['prompt_tokens']:,} | "
            f"{r['prefill_tps']:,.0f} | {r['prefill_ms']:,.0f} | `{answer}` | "
            f"**{'PASS' if r['passed'] else 'FAIL'}** |"
        )

    gpu_rows = [r["gpu"] for r in rows if r.get("gpu")]
    if gpu_rows:
        peak = max((g.get("vram_used_mib_max", 0) for g in gpu_rows), default=0)
        lines += ["", "## GPU", "", f"- VRAM peak during probes: **{peak:,.0f} MiB**"]

    lines += [
        "",
        "## Method and caveats",
        "",
        "- Each probe inserts a random `SAMPLE-XXXXX-0000` label at 10%, 50%, or 90% of the passage.",
        "- A unique probe nonce defeats the server prefix cache, so prefill covers the whole prompt.",
        "- The question asks only for the label; a pass means the exact label appears in the answer.",
        "- Thinking is off, so the score measures retrieval, not reasoning.",
        "- The per-request limit follows from `--parallel 4`; 32k is near the safe ceiling on this setup.",
        "- One probe per cell is a smoke test, not a statistical estimate. Repeat with `--repeats` for confidence.",
        "",
        "## Environment",
        "",
        f"- CPU: {env.get('cpu')} ({env.get('cpu_cores')}C/{env.get('cpu_threads')}T)",
        f"- RAM: {env.get('ram_gib')} GiB",
        f"- GPU: {env.get('gpu_name') or env.get('gpu')} · {env.get('vram_mib', 0):.0f} MiB VRAM · driver {env.get('gpu_driver')}",
        f"- OS: {env.get('os')}",
        "",
        "Raw per-probe results are in `results.json`.",
    ]
    return "\n".join(lines) + "\n"


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="Context scaling + needle-in-a-haystack")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default="unsloth/Qwen4-35B-A3B-GGUF")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--sizes", default="4096,8192,16384,32768")
    ap.add_argument("--depths", default="0.1,0.5,0.9")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()

    sizes = [int(s) for s in args.sizes.split(",") if s.strip()]
    depths = [float(s) for s in args.depths.split(",") if s.strip()]
    base_url = find_base_url(args.base_url)
    api_key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("context-%Y%m%d-%H%M%S")
    outdir = Path(args.outdir) / tag
    outdir.mkdir(parents=True, exist_ok=True)
    props = get_props(base_url, api_key)
    env = system_info()

    print(f"Backend : {base_url}")
    print(f"Model   : {args.model} ({props.get('model_ftype')})")
    print(f"Sizes   : {sizes} · depths: {depths} · repeats: {args.repeats}")
    print(f"Output  : {outdir}\n")

    gpu = None
    if nvidia_smi_available():
        gpu = GpuMonitor()
        gpu.start()

    rows = []
    try:
        for repeat in range(1, args.repeats + 1):
            for size in sizes:
                for depth in depths:
                    code = make_code()
                    prompt, words = build_prompt(size, depth, code)
                    print(f"  probe target={size:>6,} depth={depth:.1f} repeat={repeat} ... ",
                          end="", flush=True)
                    r = run_probe(base_url, args.model, api_key, prompt,
                                  args.timeout, gpu)
                    r.update({
                        "target": size,
                        "depth": depth,
                        "repeat": repeat,
                        "expected": code,
                        "passed": code in (r["answer"] or "").upper(),
                        "words": words,
                    })
                    rows.append(r)
                    print(f"{r['prompt_tokens']:,} tok · {r['prefill_tps']:,.0f} tok/s · "
                          f"{'PASS' if r['passed'] else 'FAIL'} ({r['answer']!r})")
    finally:
        if gpu:
            gpu.stop()

    hits = sum(1 for r in rows if r["passed"])
    print(f"\nRecall: {hits}/{len(rows)}")

    report = make_report(tag, env, props, rows, sizes, depths)
    (outdir / "report.md").write_text(report, encoding="utf-8")
    (outdir / "results.json").write_text(
        json.dumps({
            "tag": tag,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "base_url": base_url,
            "model": args.model,
            "sizes": sizes,
            "depths": depths,
            "repeats": args.repeats,
            "environment": env,
            "server_props": props,
            "summary": {"total": len(rows), "pass": hits, "fail": len(rows) - hits},
            "results": rows,
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (outdir / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["target", "depth", "repeat", "prompt_tokens", "prefill_tps",
                           "prefill_ms", "wall_sec", "answer", "expected", "passed"]
        )
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r[k] for k in writer.fieldnames})

    print(f"\nReport: {outdir / 'report.md'}")


if __name__ == "__main__":
    main()
