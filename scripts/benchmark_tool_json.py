"""
Tool-calling and JSON-schema reliability.

20 tool calls + 20 structured JSON responses, with strict validation.
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from benchmark_speed import find_api_key, find_base_url, http_json, system_info  # noqa: E402

ROOT = SCRIPT_DIR.parent
TOOL = {"type": "function", "function": {
    "name": "get_weather",
    "description": "Get the current weather for a city.",
    "parameters": {"type": "object", "properties": {"city": {"type": "string"}},
                   "required": ["city"]},
}}
JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def tool_once(base_url: str, model: str, key: str | None) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "What is the weather in Jakarta? Use the tool."}],
        "max_tokens": 256,
        "temperature": 0,
        "stream": False,
        "tools": [TOOL],
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=300)
    wall = time.perf_counter() - t0
    msg = data["choices"][0]["message"]
    calls = msg.get("tool_calls") or []
    ok = False
    detail = "no tool_calls"
    if calls:
        fn = calls[0].get("function", {})
        try:
            args = json.loads(fn.get("arguments") or "{}")
            ok = fn.get("name") == "get_weather" and str(args.get("city", "")).lower() == "jakarta"
            detail = f"{fn.get('name')} {args}"
        except Exception as exc:
            detail = f"bad args: {exc}"
    return {"ok": ok, "detail": detail, "elapsed_sec": round(wall, 2)}


def json_once(base_url: str, model: str, key: str | None) -> dict:
    prompt = ('Return only a JSON object with keys: name (string), age (integer), '
              'city (string), tags (array of strings). Use name "Andi", age 30, '
              'city "Jakarta", tags ["alpha", "beta"].')
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 256,
        "temperature": 0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=300)
    wall = time.perf_counter() - t0
    text = data["choices"][0]["message"].get("content") or ""
    match = JSON_RE.search(text)
    ok = False
    detail = "no JSON object"
    if match:
        try:
            obj = json.loads(match.group(0))
            ok = (isinstance(obj.get("name"), str) and isinstance(obj.get("age"), int)
                  and isinstance(obj.get("city"), str) and isinstance(obj.get("tags"), list)
                  and all(isinstance(t, str) for t in obj["tags"]))
            detail = "schema ok" if ok else f"bad types: {obj}"
        except Exception as exc:
            detail = f"parse error: {exc}"
    return {"ok": ok, "detail": detail, "elapsed_sec": round(wall, 2)}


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
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()
    base_url = find_base_url(args.base_url)
    key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("tool-json-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)

    tools = [tool_once(base_url, args.model, key) for _ in range(args.runs)]
    jsons = [json_once(base_url, args.model, key) for _ in range(args.runs)]
    tool_ok = sum(1 for r in tools if r["ok"])
    json_ok = sum(1 for r in jsons if r["ok"])

    env = system_info()
    lines = [f"# Tool Calling and JSON Reliability — {tag}", "",
             f"Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  ",
             f"Model: `{args.model}` · thinking off · {args.runs} runs each", "",
             "| Test | Success | Rate | Median latency |", "|---|---:|---:|---:|",
             f"| Tool call | {tool_ok}/{args.runs} | {100*tool_ok/args.runs:.0f}% | {statistics_median(tools)} s |",
             f"| JSON schema | {json_ok}/{args.runs} | {100*json_ok/args.runs:.0f}% | {statistics_median(jsons)} s |",
             "", "## Failures", ""]
    fails = [r for r in tools if not r["ok"]] + [r for r in jsons if not r["ok"]]
    if fails:
        for r in fails[:10]:
            lines.append(f"- {r['detail']}")
    else:
        lines.append("None.")
    lines += ["", "## Environment", "", f"- CPU: {env.get('cpu')}",
              f"- GPU: {env.get('gpu_name') or env.get('gpu')}", f"- OS: {env.get('os')}", ""]
    report = "\n".join(lines)
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({"tag": tag, "tool": tools, "json": jsons,
        "environment": env}, indent=2), encoding="utf-8")
    print(report)


def statistics_median(rows: list[dict]) -> str:
    import statistics
    return f"{statistics.median([r['elapsed_sec'] for r in rows]):.2f}"


if __name__ == "__main__":
    main()