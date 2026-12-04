"""
Deep tool-calling benchmark: tool selection, parallel calls, multi-step
orchestration, argument extraction, and error recovery.

Uses local fake tools so no external API is needed.
"""

import argparse
import json
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from benchmark_speed import find_api_key, find_base_url, http_json, system_info  # noqa: E402

ROOT = SCRIPT_DIR.parent

TOOLS = [
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string"},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
        }, "required": ["city"]},
    }},
    {"type": "function", "function": {
        "name": "calculate",
        "description": "Evaluate a simple arithmetic expression.",
        "parameters": {"type": "object", "properties": {
            "expression": {"type": "string"},
        }, "required": ["expression"]},
    }},
    {"type": "function", "function": {
        "name": "search_web",
        "description": "Search the web for a short factual answer.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"},
        }, "required": ["query"]},
    }},
]

WEATHER = {"jakarta": 30, "london": 15, "tokyo": 22, "new york": 18}
SCENARIOS = [
    {"id": "weather-single", "prompt": "What is the weather in Jakarta? Use the tools.",
     "tools": ["get_weather"], "final_any": ["30", "30°", "30 c"]},
    {"id": "weather-parallel", "prompt": "Get the current weather for Jakarta and London. Use the tools.",
     "tools": ["get_weather", "get_weather"], "final_any": ["30", "15"]},
    {"id": "calc-tool", "prompt": "What is 25 degrees Celsius in Fahrenheit? Use the calculate tool.",
     "tools": ["calculate"], "final_any": ["77"]},
    {"id": "multi-step", "prompt": "Get the weather in Tokyo, then calculate 22*9/5+32 using the tools.",
     "tools": ["get_weather", "calculate"], "final_any": ["22", "71.6"]},
    {"id": "error-recovery", "prompt": "Get the weather in Atlantis. Use the tools.",
     "tools": ["get_weather"], "final_any": ["not found", "unknown", "couldn't", "could not", "no data", "error"]},
    {"id": "search-tool", "prompt": "Search the web for the capital of France, then answer.",
     "tools": ["search_web"], "final_any": ["Paris"]},
]


def execute_tool(name: str, args: dict) -> str:
    if name == "get_weather":
        city = str(args.get("city", "")).lower()
        if city not in WEATHER:
            return "Error: city not found. No weather data available."
        temp = WEATHER[city]
        unit = args.get("unit", "celsius")
        if unit == "fahrenheit":
            temp = round(temp * 9 / 5 + 32, 1)
            return f"{city.title()}: {temp}°F"
        return f"{city.title()}: {temp}°C"
    if name == "calculate":
        expr = str(args.get("expression", ""))
        if not re.fullmatch(r"[0-9+\-*/(). ]+", expr):
            return "Error: invalid expression."
        try:
            return str(eval(expr, {"__builtins__": {}}))
        except Exception:
            return "Error: could not evaluate expression."
    if name == "search_web":
        q = str(args.get("query", "")).lower()
        if "capital of france" in q:
            return "The capital of France is Paris."
        return "No reliable result found."
    return "Error: unknown tool."


def run_scenario(sc: dict, base_url: str, model: str, key: str | None,
                 max_steps: int = 5) -> dict:
    messages = [{"role": "user", "content": sc["prompt"]}]
    called = []
    transcript = []
    final = ""
    t0 = time.perf_counter()
    for _ in range(max_steps):
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0,
            "stream": False,
            "tools": TOOLS,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=300)
        msg = data["choices"][0]["message"]
        transcript.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            final = (msg.get("content") or "").strip()
            break
        messages.append(msg)
        for call in calls:
            fn = call.get("function", {})
            name = fn.get("name", "")
            called.append(name)
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except Exception:
                args = {}
            result = execute_tool(name, args)
            messages.append({"role": "tool", "tool_call_id": call.get("id"), "content": result})
    wall = time.perf_counter() - t0

    expected = sc["tools"]
    if len(expected) == 2 and expected[0] == expected[1]:
        tool_ok = called.count("get_weather") >= 2
    else:
        tool_ok = all(t in called for t in expected)
    final_ok = any(s.lower() in final.lower() for s in sc["final_any"])
    return {
        "id": sc["id"], "ok": tool_ok and final_ok, "tool_ok": tool_ok, "final_ok": final_ok,
        "called": called, "final": final, "elapsed_sec": round(wall, 2),
        "steps": len(transcript), "transcript": transcript,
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
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()
    base_url = find_base_url(args.base_url)
    key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("tool-calling-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for sc in SCENARIOS:
        runs = [run_scenario(sc, base_url, args.model, key) for _ in range(args.runs)]
        ok = sum(1 for r in runs if r["ok"])
        avg_steps = statistics.mean([r["steps"] for r in runs])
        avg_lat = statistics.mean([r["elapsed_sec"] for r in runs])
        rows.append({"scenario": sc, "runs": runs, "success": ok, "total": args.runs,
                     "avg_steps": round(avg_steps, 2), "avg_latency": round(avg_lat, 2)})
        print(f"{sc['id']}: {ok}/{args.runs} · steps {avg_steps:.1f} · {avg_lat:.1f}s")

    env = system_info()
    total_ok = sum(r["success"] for r in rows)
    total = sum(r["total"] for r in rows)
    lines = [f"# Deep Tool Calling — {tag}", "",
             f"Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  ",
             f"Model: `{args.model}` · thinking off · {args.runs} runs/scenario · local fake tools", "",
             f"**Total: {total_ok}/{total}**", "",
             "| Scenario | Success | Avg steps | Avg latency | Tools called | Final |",
             "|---|---:|---:|---:|---|---|"]
    for r in rows:
        called = ", ".join(r["runs"][0]["called"]) or "-"
        final = " ".join(r["runs"][0]["final"].split())
        if len(final) > 100:
            final = final[:97] + "..."
        lines.append(f"| {r['scenario']['id']} | {r['success']}/{r['total']} | {r['avg_steps']} | "
                     f"{r['avg_latency']} s | {called} | {final} |")
    lines += ["", "## Scenarios", ""]
    for r in rows:
        sc = r["scenario"]
        lines.append(f"- **{sc['id']}**: {sc['prompt']}")
    lines += ["", "## Failures", ""]
    fails = [(r["scenario"]["id"], run) for r in rows for run in r["runs"] if not run["ok"]]
    if fails:
        for sid, run in fails[:10]:
            lines.append(f"- {sid}: called={run['called']} final={run['final'][:160]!r}")
    else:
        lines.append("None.")
    lines += ["", "## Environment", "", f"- CPU: {env.get('cpu')}",
              f"- GPU: {env.get('gpu_name') or env.get('gpu')}", f"- OS: {env.get('os')}", ""]
    report = "\n".join(lines)
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({"tag": tag, "rows": rows, "environment": env}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()