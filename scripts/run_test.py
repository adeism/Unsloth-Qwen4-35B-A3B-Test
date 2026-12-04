"""
Harness testing model Qwen4-35B-A3B untuk task generatif (SVG).

Dua backend yang didukung:
  1) Ollama (default):  python scripts/run_test.py --backend ollama --model qwen4:35b-a3b
  2) OpenAI-compatible (unsloth studio / vLLM / LM Studio / server lain):
     python scripts/run_test.py --backend openai --base-url http://localhost:8000/v1 --model qwen4-35b-a3b

Semua output disimpan ke results/ lalu divalidasi otomatis.
Hanya memakai standard library (tanpa dependency tambahan).
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = ROOT / "prompts"
RESULTS_DIR = ROOT / "results"


def http_post(url: str, payload: dict, timeout: int = 600) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_api_key(explicit: str | None, key_file: str | None) -> str | None:
    """Cari API key: argumen, file, folder auth Unsloth Studio, lalu env."""
    if explicit:
        return explicit
    if key_file:
        return Path(key_file).read_text(encoding="utf-8").strip()
    auth_dir = Path.home() / ".unsloth" / "studio" / "auth"
    if auth_dir.is_dir():
        keys = sorted(auth_dir.glob("llama_api_key_*"), key=lambda p: p.stat().st_mtime, reverse=True)
        if keys:
            return keys[0].read_text(encoding="utf-8").strip()
    return os.environ.get("LLAMA_API_KEY")


def call_ollama(model: str, prompt: str, base_url: str) -> tuple[str, dict]:
    payload = {"model": model, "prompt": prompt, "stream": False}
    data = http_post(f"{base_url}/api/generate", payload)
    stats = {
        "eval_count": data.get("eval_count"),
        "eval_duration": data.get("eval_duration"),
        "prompt_eval_count": data.get("prompt_eval_count"),
        "total_duration": data.get("total_duration"),
    }
    return data.get("response", ""), stats


def call_openai(model: str, prompt: str, base_url: str, api_key: str) -> tuple[str, dict]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant that follows instructions exactly."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return text, usage


def extract_svg(text: str) -> str | None:
    """Ambil blok SVG dari respons model (bisa terbungkus markdown fence)."""
    fence = re.search(r"```(?:svg|xml|html)?\s*(<svg.*?</svg>)", text, re.DOTALL | re.IGNORECASE)
    if fence:
        return fence.group(1)
    raw = re.search(r"(<svg.*?</svg>)", text, re.DOTALL | re.IGNORECASE)
    if raw:
        return raw.group(1)
    return None


def main():
    ap = argparse.ArgumentParser(description="Test model dengan prompt task")
    ap.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    ap.add_argument("--base-url", default=None,
                    help="ollama: http://localhost:11434 | openai: http://localhost:8000/v1")
    ap.add_argument("--model", default="qwen4:35b-a3b")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--prompt-file", default=str(PROMPTS_DIR / "01_pelican_bicycle.txt"))
    ap.add_argument("--tag", default=None, help="Label run, mis. gguf-f16")
    args = ap.parse_args()

    if args.backend == "ollama":
        base_url = args.base_url or "http://localhost:11434"
    else:
        base_url = args.base_url or "http://localhost:8000/v1"

    prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    stem = Path(args.prompt_file).stem
    api_key = find_api_key(args.api_key, args.api_key_file) if args.backend == "openai" else None

    t0 = time.time()
    if args.backend == "ollama":
        response, stats = call_ollama(args.model, prompt, base_url)
    else:
        response, stats = call_openai(args.model, prompt, base_url, api_key or "")
    elapsed = time.time() - t0

    RESULTS_DIR.mkdir(exist_ok=True)
    tag = args.tag or time.strftime("%Y%m%d-%H%M%S")
    run_dir = RESULTS_DIR / tag
    run_dir.mkdir(exist_ok=True)

    (run_dir / "response_raw.txt").write_text(response, encoding="utf-8")
    (run_dir / "meta.json").write_text(
        json.dumps({"backend": args.backend, "model": args.model, "base_url": base_url,
                    "prompt_file": str(Path(args.prompt_file).name), "elapsed_sec": round(elapsed, 2),
                    "stats": stats}, indent=2),
        encoding="utf-8",
    )

    svg = extract_svg(response)
    ok = False
    if svg:
        svg_path = run_dir / f"{stem}.svg"
        svg_path.write_text(svg, encoding="utf-8")

        sys.path.insert(0, str(ROOT / "scripts"))
        from check_svg import validate_svg
        report = validate_svg(svg)
        (run_dir / "validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        ok = report["valid"]

    print(f"Waktu total   : {elapsed:.1f} detik")
    print(f"Stats         : {json.dumps(stats)}")
    print(f"SVG ditemukan : {'ya' if svg else 'TIDAK'}")
    if svg:
        print(f"Valid SVG     : {'YA ✓' if ok else 'TIDAK ✗'}")
        print(f"Hasil di      : {run_dir}")
    else:
        print("Respons tidak mengandung <svg>. Lihat response_raw.txt")
        print(f"Hasil di      : {run_dir}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
