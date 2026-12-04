"""
Energy and cost per 1M tokens (GPU board power only).

Runs one fixed generation while sampling nvidia-smi, then extrapolates.
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from benchmark_speed import (  # noqa: E402
    GpuMonitor, find_api_key, find_base_url, http_json, nvidia_smi_available, system_info,
)

ROOT = SCRIPT_DIR.parent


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
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--rate-idr-per-kwh", type=float, default=1500.0)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()
    base_url = find_base_url(args.base_url)
    key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("energy-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)

    gpu = GpuMonitor() if nvidia_smi_available() else None
    if gpu:
        gpu.start()
    payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": "Explain how a CPU cache works in detail."}],
        "max_tokens": args.max_tokens,
        "temperature": 0.7,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    wall0 = time.time()
    data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=900)
    wall = time.perf_counter() - t0
    wall1 = time.time()
    if gpu:
        gpu.stop()
    usage = data.get("usage", {})
    tokens = usage.get("completion_tokens") or 0
    stats = gpu.window(wall0, wall1) if gpu else {}
    avg_w = stats.get("power_w_avg")
    energy_wh = (avg_w * wall / 3600) if avg_w else None
    kwh_per_m = (energy_wh / 1000 / tokens * 1_000_000) if energy_wh and tokens else None
    cost_per_m = (kwh_per_m * args.rate_idr_per_kwh) if kwh_per_m else None

    env = system_info()
    lines = [f"# Energy and Cost per 1M Tokens — {tag}", "",
             f"Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  ",
             f"Model: `{args.model}` · thinking off · {tokens} output tokens · {wall:.1f} s", "",
             "| Metric | Value |", "|---|---:|",
             f"| Avg GPU power | {avg_w or 'n/a'} W |",
             f"| Peak GPU power | {stats.get('power_w_max', 'n/a')} W |",
             f"| Energy used | {energy_wh:.3f} Wh |" if energy_wh else "| Energy used | n/a |",
             f"| kWh per 1M tokens | {kwh_per_m:.4f} |" if kwh_per_m else "| kWh per 1M tokens | n/a |",
             f"| Cost per 1M tokens | Rp {cost_per_m:,.0f} |" if cost_per_m else "| Cost per 1M tokens | n/a |",
             f"| Assumed rate | Rp {args.rate_idr_per_kwh:,.0f}/kWh |", "",
             "## Caveats", "",
             "- GPU board power only; PSU efficiency, CPU, RAM, and display are not included.",
             "- One short run; longer runs amortize startup and sampling overhead differently.",
             "", "## Environment", "", f"- CPU: {env.get('cpu')}",
             f"- GPU: {env.get('gpu_name') or env.get('gpu')}", f"- OS: {env.get('os')}", ""]
    report = "\n".join(lines)
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({
        "tag": tag, "tokens": tokens, "wall_sec": round(wall, 2), "gpu": stats,
        "energy_wh": energy_wh, "kwh_per_m": kwh_per_m, "cost_idr_per_m": cost_per_m,
        "rate_idr_per_kwh": args.rate_idr_per_kwh, "environment": env,
    }, indent=2), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()