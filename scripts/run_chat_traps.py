"""
Chat-trap subtest for Qwen4-35B-A3B (or any OpenAI-compatible endpoint).

Runs ten short questions where the wrong answer is the attractive one:
tokenization, version-number numbering, physical common sense, memorized
riddles, and relational reasoning. Each case has a small regex grader and a
"FINAL: <answer>" contract so the final answer can be extracted reliably.

Examples:
  python scripts/run_chat_traps.py
  python scripts/run_chat_traps.py --base-url http://127.0.0.1:64653/v1 \
      --model unsloth/Qwen4-35B-A3B-GGUF --tag chat-traps-awal
  python scripts/run_chat_traps.py --only strawberry,decimal
"""

import argparse
import csv
import json
import re
import sys
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_speed import find_api_key, find_base_url, get_props, http_json, system_info  # noqa: E402

ROOT = SCRIPT_DIR.parent
CASES_FILE = ROOT / "prompts" / "chat_traps.json"

SYSTEM_PROMPT = (
    "Answer the user's question. End your reply with a final line exactly in "
    "this format: FINAL: <answer>"
)

FINAL_RE = re.compile(r"^\s*(?:\*\*)?FINAL\s*:\s*(?:\*\*)?\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


def normalize(text: str) -> str:
    return (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )


def extract_final(content: str, reasoning: str = "") -> str:
    """Return the last FINAL: line, else the tail of the visible answer."""
    content = normalize(content or "")
    matches = FINAL_RE.findall(content)
    if matches:
        answer = matches[-1].strip()
    else:
        lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
        answer = lines[-1] if lines else ""
        if not answer and reasoning:
            tail = normalize(reasoning).strip().splitlines()
            answer = tail[-1] if tail else ""
    return answer.strip(" *`_\"'").strip()


def grade_lipogram(case: dict, content: str) -> tuple[str, str]:
    rules = case["grader"]
    text = normalize(content or "")
    forbidden = rules.get("forbidden", "e")
    hits = re.findall(re.escape(forbidden), text, re.IGNORECASE)
    if hits:
        return "FAIL", f"contains {len(hits)} forbidden '{forbidden}' character(s)"
    endings = re.findall(r"[.!?](?:\s|$)", text)
    needed = int(rules.get("min_sentences", 2))
    if len(endings) < needed:
        return "FAIL", f"only {len(endings)} sentence ending(s); expected at least {needed}"
    if len(text.split()) < 6:
        return "REVIEW", "answer is too short to judge"
    return "PASS", f"no '{forbidden}' and at least {needed} sentences"


def grade(case: dict, answer: str, content: str = "") -> tuple[str, str]:
    """Return (verdict, reason) where verdict is PASS / FAIL / REVIEW."""
    rules = case["grader"]
    if rules.get("type") == "lipogram":
        return grade_lipogram(case, content)
    text = answer or ""

    def first_match(patterns: list[str]) -> str | None:
        for pat in patterns:
            if re.search(pat, text, re.IGNORECASE):
                return pat
        return None

    if rules.get("wrong_first"):
        wrong = first_match(rules.get("wrong", []))
        if wrong:
            return "FAIL", f"matched trap pattern: {wrong}"
        correct = first_match(rules.get("correct", []))
        if correct:
            return "PASS", f"matched correct pattern: {correct}"
    else:
        correct = first_match(rules.get("correct", []))
        if correct:
            return "PASS", f"matched correct pattern: {correct}"
        wrong = first_match(rules.get("wrong", []))
        if wrong:
            return "FAIL", f"matched trap pattern: {wrong}"

    if not text:
        return "REVIEW", "no final answer could be extracted"
    return "REVIEW", "answer matched neither rule; inspect manually"


def run_case(case: dict, base_url: str, model: str, api_key: str | None,
             max_tokens: int, thinking: str, timeout: int,
             reasoning_effort: str | None = None) -> dict:
    system_prompt = case["system_prompt"] if "system_prompt" in case else SYSTEM_PROMPT
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": case["prompt"]})

    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": False,
    }
    kwargs = {}
    if thinking == "on":
        kwargs["enable_thinking"] = True
    elif thinking == "off":
        kwargs["enable_thinking"] = False
    if reasoning_effort:
        kwargs["reasoning_effort"] = reasoning_effort
    if kwargs:
        payload["chat_template_kwargs"] = kwargs

    t0 = time.perf_counter()
    try:
        data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, api_key, timeout=timeout)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:800]
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc
    elapsed = time.perf_counter() - t0

    choice = data.get("choices", [{}])[0]
    message = choice.get("message", {}) or {}
    content = message.get("content") or ""
    reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
    if case["grader"].get("type") == "lipogram":
        answer = content.strip()
    else:
        answer = extract_final(content, reasoning)
    verdict, reason = grade(case, answer, content)
    usage = data.get("usage", {})
    timings = data.get("timings", {})

    return {
        "id": case["id"],
        "name": case["name"],
        "category": case["category"],
        "prompt": case["prompt"],
        "expected": case["correct_answer"],
        "trap": case["trap"],
        "final_answer": answer,
        "verdict": verdict,
        "reason": reason,
        "content": content,
        "reasoning": reasoning,
        "reasoning_effort": reasoning_effort,
        "reasoning_chars": len(reasoning),
        "content_chars": len(content),
        "finish_reason": choice.get("finish_reason"),
        "elapsed_sec": round(elapsed, 2),
        "completion_tokens": usage.get("completion_tokens"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "decode_tps": round(timings["predicted_per_second"], 1) if timings.get("predicted_per_second") else None,
    }


def make_report(tag: str, env: dict, props: dict, results: list[dict],
                thinking: str, max_tokens: int, reasoning_effort: str | None = None) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    failed = sum(1 for r in results if r["verdict"] == "FAIL")
    review = sum(1 for r in results if r["verdict"] == "REVIEW")
    total = len(results)
    lines = [
        f"# Chat Traps Subtest — {tag}",
        "",
        f"Run: **{now}**  ",
        f"Backend: Unsloth Studio Desktop (llama.cpp)  ",
        f"Model: `{props.get('model_alias')}` ({props.get('model_ftype')})  ",
        f"Thinking: **{thinking}** · reasoning effort: **{reasoning_effort or 'server default'}** · max output: {max_tokens} token · temperature 0",
        "",
        "## Score",
        "",
        f"**{passed}/{total} pass** · {failed} fail · {review} needs review",
        "",
        "| # | Test | Category | Expected | Model final answer | Verdict |",
        "|---:|---|---|---|---|---|",
    ]
    for i, r in enumerate(results, 1):
        answer = " ".join((r["final_answer"] or "").split()).replace("|", "\\|")
        if len(answer) > 140:
            answer = answer[:137] + "..."
        lines.append(
            f"| {i} | {r['name']} | {r['category']} | {r['expected']} | {answer} | **{r['verdict']}** |"
        )

    missed = [r for r in results if r["verdict"] == "FAIL"]
    lines += ["", "## What the traps test", ""]
    for i, r in enumerate(results, 1):
        answer = " ".join((r["final_answer"] or "").split())
        lines.append(f"{i}. **{r['name']}** — {r['trap']}")
        lines.append(f"   - Prompt: *{r['prompt']}*")
        lines.append(f"   - Expected: **{r['expected']}** · got: `{answer}` · {r['verdict']}")

    if missed:
        lines += ["", "## Traps that caught the model", ""]
        for r in missed:
            lines.append(f"- **{r['name']}** — expected {r['expected']}, answered `{r['final_answer']}`")
    else:
        lines += ["", "## Traps that caught the model", "", "None. All cases passed the automatic grader."]

    lines += [
        "",
        "## Method and caveats",
        "",
        "- Prompts are sent verbatim. A neutral system prompt asks for a `FINAL: <answer>` line,",
        "  except the lipogram case, which has no system prompt so the raw response can be checked.",
        "- Thinking is enabled by default to measure deliberate chat behavior, not reflex-only mode.",
        "- Traps use conservative regex grading. `REVIEW` means the answer matched neither the",
        "  correct nor the trap pattern, so it needs a human look.",
        "- The lipogram is graded by scanning the visible response for any `e`/`E` and counting",
        "  sentence endings; it never inspects the hidden reasoning trace.",
        "- A pass means the final answer meets the rule; it does not prove the reasoning was sound.",
        "",
        "## Environment",
        "",
        f"- CPU: {env.get('cpu')} ({env.get('cpu_cores')}C/{env.get('cpu_threads')}T)",
        f"- RAM: {env.get('ram_gib')} GiB",
        f"- GPU: {env.get('gpu_name') or env.get('gpu')} · {env.get('vram_mib', 0):.0f} MiB VRAM · driver {env.get('gpu_driver')}",
        f"- OS: {env.get('os')}",
        f"- Context: {props.get('n_ctx')} token · slots: {props.get('total_slots')}",
        "",
        "Raw responses, reasoning traces, timings, and regex rules are in `results.json`.",
    ]
    return "\n".join(lines) + "\n"


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="Run the chat-traps subtest")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default="unsloth/Qwen4-35B-A3B-GGUF")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--thinking", choices=["on", "off", "default"], default="on")
    ap.add_argument("--reasoning-effort", choices=["low", "high", "xhigh"], default=None)
    ap.add_argument("--only", default=None, help="comma-separated case ids")
    ap.add_argument("--timeout", type=int, default=900)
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
    tag = args.tag or time.strftime("chat-traps-%Y%m%d-%H%M%S")
    outdir = Path(args.outdir) / tag
    outdir.mkdir(parents=True, exist_ok=True)

    props = get_props(base_url, api_key)
    env = system_info()
    print(f"Backend : {base_url}")
    print(f"Model   : {args.model} ({props.get('model_ftype')})")
    print(f"Thinking: {args.thinking} · effort={args.reasoning_effort or 'default'} · max_tokens={args.max_tokens}")
    print(f"Cases   : {len(cases)} · output: {outdir}\n")

    results = []
    for i, case in enumerate(cases, 1):
        r = run_case(case, base_url, args.model, api_key,
                     args.max_tokens, args.thinking, args.timeout, args.reasoning_effort)
        results.append(r)
        print(f"[{i:02d}/{len(cases):02d}] {r['verdict']:6s} {case['id']:16s} "
              f"expected={r['expected']!r} got={r['final_answer']!r} ({r['elapsed_sec']}s)")

    passed = sum(1 for r in results if r["verdict"] == "PASS")
    print(f"\nScore: {passed}/{len(results)} pass")

    report = make_report(tag, env, props, results, args.thinking, args.max_tokens,
                         args.reasoning_effort)
    (outdir / "report.md").write_text(report, encoding="utf-8")
    (outdir / "results.json").write_text(
        json.dumps({
            "tag": tag,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "base_url": base_url,
            "model": args.model,
            "thinking": args.thinking,
            "reasoning_effort": args.reasoning_effort,
            "max_tokens": args.max_tokens,
            "environment": env,
            "server_props": props,
            "summary": {
                "total": len(results),
                "pass": passed,
                "fail": sum(1 for r in results if r["verdict"] == "FAIL"),
                "review": sum(1 for r in results if r["verdict"] == "REVIEW"),
            },
            "results": results,
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (outdir / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["id", "name", "category", "expected", "final_answer", "verdict", "elapsed_sec"]
        )
        writer.writeheader()
        for r in results:
            writer.writerow({k: r[k] for k in writer.fieldnames})

    print(f"\nReport: {outdir / 'report.md'}")


if __name__ == "__main__":
    main()
