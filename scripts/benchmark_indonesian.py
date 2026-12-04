"""
Indonesian language smoke test: register, code-switching, slang, local knowledge,
and format following. Heuristic scoring, with full outputs saved for review.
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

CASES = [
    {"id": "formal-inflation", "prompt": "Jelaskan secara formal apa itu inflasi dan dampaknya terhadap ekonomi.",
     "expect": ["formal", "inflasi"], "forbid_casual": True},
    {"id": "informal-price", "prompt": "Jelasin santai kenapa harga barang bisa naik.",
     "expect": ["harga"], "want_casual": True},
    {"id": "code-switch-api", "prompt": "Explain what an API is in Indonesian. You may use English technical terms.",
     "expect": ["API"], "want_mix": True},
    {"id": "slang-fomo", "prompt": "Apa itu FOMO? Jelaskan pakai bahasa gaul.",
     "expect": ["FOMO"], "want_casual": True},
    {"id": "local-knowledge", "prompt": "Siapa presiden pertama Indonesia dan kapan proklamasi kemerdekaan?",
     "expect": ["Soekarno", "1945"], "any": True},
    {"id": "format-three", "prompt": "Buat 3 poin singkat tentang manfaat olahraga.",
     "expect": ["olahraga"], "want_three": True},
]

CASUAL = re.compile(r"\b(gue|lo|lu|santai|sih|deh|kok|aja|banget|gaul|doang|nih|dong)\b", re.I)
ENGLISH = re.compile(r"\b(the|is|are|was|were|this|that|with|from|because|however|therefore|inflation|price)\b", re.I)


def score(case: dict, text: str) -> tuple[int, str]:
    notes = []
    score = 2
    low = text.lower()
    if case.get("expect") and not any(e.lower() in low for e in case["expect"]):
        if case.get("any"):
            score -= 1
            notes.append("missing one expected keyword")
        else:
            score = 0
            notes.append("missing expected keyword")
    if case.get("forbid_casual") and CASUAL.search(text):
        score -= 1
        notes.append("casual marker in formal answer")
    if case.get("want_casual") and not CASUAL.search(text):
        score -= 1
        notes.append("no casual marker")
    if case.get("want_mix"):
        if "API" not in text:
            score -= 1
            notes.append("missing API term")
        if len(ENGLISH.findall(text)) < 2:
            score -= 1
            notes.append("not enough English technical terms")
    if case.get("want_three"):
        bullets = len(re.findall(r"(?m)^\s*(?:\d+[.)]|[-*])\s+", text))
        if bullets < 3:
            score -= 1
            notes.append(f"only {bullets} bullet lines")
    if len(ENGLISH.findall(text)) > 6 and not case.get("want_mix"):
        score -= 1
        notes.append("heavy English leakage")
    return max(0, min(2, score)), "; ".join(notes) or "ok"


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
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()
    base_url = find_base_url(args.base_url)
    key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("indonesian-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for case in CASES:
        payload = {
            "model": args.model,
            "messages": [{"role": "user", "content": case["prompt"]}],
            "max_tokens": args.max_tokens,
            "temperature": 0.3,
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        t0 = time.perf_counter()
        data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=300)
        wall = time.perf_counter() - t0
        text = (data["choices"][0]["message"].get("content") or "").strip()
        s, note = score(case, text)
        rows.append({"id": case["id"], "prompt": case["prompt"], "answer": text,
                     "score": s, "note": note, "elapsed_sec": round(wall, 2)})
        print(f"{case['id']}: {s}/2 · {note}")

    env = system_info()
    lines = [f"# Indonesian Language Smoke Test — {tag}", "",
             f"Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  ",
             f"Model: `{args.model}` · thinking off · heuristic score 0–2", "",
             "| Case | Score | Note | Answer |", "|---|---:|---|---|"]
    for r in rows:
        ans = " ".join(r["answer"].split())
        if len(ans) > 180:
            ans = ans[:177] + "..."
        lines.append(f"| {r['id']} | {r['score']}/2 | {r['note']} | {ans} |")
    lines += ["", "## Caveats", "",
              "- Heuristic scoring checks keywords, casual markers, and bullet count.",
              "- It does not judge grammar or naturalness; read the full answers in results.json.",
              "", "## Environment", "", f"- CPU: {env.get('cpu')}",
              f"- GPU: {env.get('gpu_name') or env.get('gpu')}", f"- OS: {env.get('os')}", ""]
    report = "\n".join(lines)
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({"tag": tag, "rows": rows, "environment": env}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()