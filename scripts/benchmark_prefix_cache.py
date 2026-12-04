"""
Prefix-cache / follow-up latency probe.

Sends the same long prompt twice and compares cold vs warm prefill.
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from benchmark_speed import find_api_key, find_base_url, http_json, system_info  # noqa: E402

ROOT = SCRIPT_DIR.parent
FILLER = ("The quick brown fox jumps over the lazy dog while a calm river runs "
          "through the valley and the morning light falls on the old stone bridge. ")


def run(prompt: str, base_url: str, model: str, key: str | None) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 16,
        "temperature": 0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=300)
    wall = time.perf_counter() - t0
    t = data.get("timings", {})
    return {
        "wall_sec": round(wall, 3),
        "prompt_tokens": t.get("prompt_n"),
        "cache_n": t.get("cache_n"),
        "prompt_ms": round(t.get("prompt_ms", 0), 1),
        "prefill_tps": round(t.get("prompt_per_second", 0), 1),
        "answer": (data["choices"][0]["message"].get("content") or "").strip(),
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
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()
    base_url = find_base_url(args.base_url)
    key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("prefix-cache-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)

    prefix = (FILLER * 40).strip()
    prompt = f"Reference text:\n{prefix}\n\nQuestion: What is the capital of France? Reply with only the city."
    cold = run(prompt, base_url, args.model, key)
    warm = run(prompt, base_url, args.model, key)
    speedup = round(cold["prompt_ms"] / warm["prompt_ms"], 2) if warm["prompt_ms"] else None

    env = system_info()
    report = f"""# Prefix Cache Probe — {tag}

Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  
Model: `{args.model}` · thinking off · same prompt twice

| Run | Prompt tok | Cached tok | Prefill ms | Prefill tok/s | Wall s | Answer |
|---|---:|---:|---:|---:|---:|---|
| cold | {cold['prompt_tokens']} | {cold['cache_n']} | {cold['prompt_ms']} | {cold['prefill_tps']} | {cold['wall_sec']} | `{cold['answer']}` |
| warm | {warm['prompt_tokens']} | {warm['cache_n']} | {warm['prompt_ms']} | {warm['prefill_tps']} | {warm['wall_sec']} | `{warm['answer']}` |

**Prefill speedup: {speedup}x** (cold {cold['prompt_ms']} ms → warm {warm['prompt_ms']} ms).

## Environment
- CPU: {env.get('cpu')}
- GPU: {env.get('gpu_name') or env.get('gpu')}
- OS: {env.get('os')}
"""
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({"tag": tag, "cold": cold, "warm": warm,
        "speedup": speedup, "environment": env}, indent=2), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()