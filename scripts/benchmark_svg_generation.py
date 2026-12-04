"""
SVG generation benchmark: thinking off vs xhigh reasoning.

Runs six zero-shot/structured SVG prompts, saves raw answers and extracted SVGs,
checks structural properties, and renders PNG previews with headless Chrome.

Example:
  python scripts/benchmark_svg_generation.py --tag 2026-12-04_svg-off-vs-xhigh
  python scripts/benchmark_svg_generation.py --only bicycle --tag tmp-svg
"""

import argparse
import csv
import json
import re
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_speed import find_api_key, find_base_url, get_props, http_json, system_info  # noqa: E402

ROOT = SCRIPT_DIR.parent
PROMPTS_FILE = ROOT / "prompts" / "svg_bench.json"
SYSTEM_PROMPT = "Return only the raw SVG code. No markdown fences, no explanation, no commentary."

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

SVG_RE = re.compile(r"(<svg\b.*?</svg>)", re.DOTALL | re.IGNORECASE)
FENCE_RE = re.compile(r"```(?:svg|xml)?\s*(<svg\b.*?</svg>)\s*```", re.DOTALL | re.IGNORECASE)


def find_browser() -> str | None:
    for path in CHROME_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def extract_svg(text: str) -> str | None:
    fenced = FENCE_RE.search(text or "")
    if fenced:
        return fenced.group(1).strip()
    raw = SVG_RE.search(text or "")
    if raw:
        return raw.group(1).strip()
    return None


def parse_dimension(value: str | None) -> int | None:
    if not value:
        return None
    match = re.match(r"\s*([0-9.]+)", value)
    if not match:
        return None
    try:
        return int(float(match.group(1)))
    except ValueError:
        return None


def validate_svg(svg: str, prompt: dict) -> dict:
    out = {
        "parse_ok": False,
        "root_svg": False,
        "width": None,
        "height": None,
        "viewbox": None,
        "bytes": len(svg.encode("utf-8")),
        "counts": {},
        "no_script": False,
        "no_external": False,
        "checks": {},
        "score": 0,
        "total_checks": len(prompt.get("checks", [])),
    }
    try:
        root = ET.fromstring(svg)
        out["parse_ok"] = True
    except ET.ParseError as exc:
        out["parse_error"] = str(exc)
        return out

    out["root_svg"] = root.tag.split("}")[-1].lower() == "svg"
    out["width"] = parse_dimension(root.attrib.get("width"))
    out["height"] = parse_dimension(root.attrib.get("height"))
    out["viewbox"] = root.attrib.get("viewBox")

    counts = Counter(elem.tag.split("}")[-1] for elem in root.iter())
    out["counts"] = dict(counts)
    text_content = " ".join((elem.text or "") for elem in root.iter() if elem.tag.split("}")[-1] in ("text", "tspan"))
    upper_text = text_content.upper()

    no_script = "<script" not in svg.lower()
    no_external = not re.search(r'(?:href|xlink:href)\s*=\s*["\']https?://', svg, re.IGNORECASE)
    no_external = no_external and "@import" not in svg and "url(http" not in svg.lower()
    no_handlers = not re.search(r"\son[a-z]+\s*=", svg, re.IGNORECASE)
    out["no_script"] = no_script and no_handlers
    out["no_external"] = no_external

    circle = counts.get("circle", 0)
    ellipse = counts.get("ellipse", 0)
    path = counts.get("path", 0)
    line = counts.get("line", 0)
    poly = counts.get("polyline", 0) + counts.get("polygon", 0)
    rect = counts.get("rect", 0)
    text_elems = counts.get("text", 0)
    gradients = counts.get("linearGradient", 0) + counts.get("radialGradient", 0)
    filters = counts.get("filter", 0)
    width, height = out["width"], out["height"]
    viewbox = out["viewbox"] or ""

    checks = {
        "two_wheels": circle + ellipse >= 2,
        "frame_paths": path + line + poly >= 4,
        "abxy_labels": all(re.search(rf"\b{ch}\b", upper_text) for ch in ("A", "B", "X", "Y")),
        "sticks_or_buttons": circle + ellipse >= 4,
        "canvas_800": (width == 800 and height == 800) or "0 0 800 800" in viewbox,
        "three_planets": circle + ellipse >= 4,
        "animate_transform": counts.get("animateTransform", 0) >= 3,
        "clip_path": counts.get("clipPath", 0) >= 1,
        "no_script": out["no_script"] and out["no_external"],
        "body_parts": rect + path >= 5,
        "gradients_or_shadows": gradients + filters >= 2,
        "canvas_400": (width == 400 and height == 400) or "0 0 400 400" in viewbox,
        "uses_pattern": counts.get("pattern", 0) >= 1,
        "few_rects": rect <= 5,
        "layers": rect + path >= 10,
        "gradients": gradients >= 2,
        "glow_filter": filters >= 1,
        "canvas_600_400": (width == 600 and height == 400) or "0 0 600 400" in viewbox,
        "exactly_three_paths": path == 3,
        "no_polygon": counts.get("polygon", 0) == 0,
        "sky_gradient": counts.get("linearGradient", 0) >= 1,
        "reflection_detail": path >= 8 or ellipse >= 4,
        "gaussian_blur": counts.get("feGaussianBlur", 0) >= 1,
        "line_detail": path + line >= 10,
        "beam_shape": poly + path >= 3,
        "stars": circle >= 10,
        "window_detail": rect >= 20 or counts.get("pattern", 0) >= 1,
        "layers_paths": path >= 5,
    }
    wanted = prompt.get("checks", [])
    out["checks"] = {name: bool(checks.get(name)) for name in wanted}
    out["score"] = sum(out["checks"].values())
    return out


def render_svg(browser: str, svg_path: Path, png_path: Path, width: int, height: int) -> bool:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    width = max(64, min(width, 1920))
    height = max(64, min(height, 1920))
    temp_dir = tempfile.mkdtemp(prefix="svg-render-")
    cmd = [
        browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={width},{height}", "--force-device-scale-factor=1",
        "--default-background-color=FFFFFFFF", f"--user-data-dir={temp_dir}",
        f"--screenshot={png_path.resolve()}", svg_path.resolve().as_uri(),
    ]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        return png_path.exists() and png_path.stat().st_size > 0
    except Exception:
        return False
    finally:
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)


def run_one(mode: str, prompt: dict, base_url: str, model: str, api_key: str | None,
             max_tokens: int, timeout: int, system_prompt: str = SYSTEM_PROMPT,
             effort: str | None = None) -> dict:
    if mode == "off":
        kwargs = {"enable_thinking": False}
    else:
        kwargs = {"enable_thinking": True, "reasoning_effort": effort or "xhigh"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt["prompt"]},
        ],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": False,
        "chat_template_kwargs": kwargs,
    }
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
    reasoning = message.get("reasoning_content") or ""
    usage = data.get("usage", {})
    svg = extract_svg(content)
    return {
        "id": prompt["id"],
        "title": prompt["title"],
        "prompt": prompt["prompt"],
        "focus": prompt["focus"],
        "checks": prompt.get("checks", []),
        "mode": mode,
        "content": content,
        "reasoning": reasoning,
        "svg": svg,
        "finish_reason": choice.get("finish_reason"),
        "completion_tokens": usage.get("completion_tokens"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "elapsed_sec": round(elapsed, 2),
        "validation": validate_svg(svg, prompt) if svg else None,
    }


def make_report(tag: str, env: dict, props: dict, results: list[dict],
                max_tokens: int, browser: str | None, modes: list[str]) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    title = "SVG Generation: Thinking Off" if modes == ["off"] else "SVG Generation: Thinking Off vs xhigh"
    lines = [
        f"# {title} — {tag}",
        "",
        f"Run: **{now}**  ",
        "Backend: Unsloth Studio Desktop (llama.cpp)  ",
        f"Model: `{props.get('model_alias')}` ({props.get('model_ftype')})  ",
        f"Max output: {max_tokens} token · temperature 0 · one sample per prompt/mode",
        "",
        "## Summary",
        "",
        "| Mode | Valid SVG | Avg structural score | Total tokens | Median latency | Total time |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for mode in modes:
        rows = [r for r in results if r["mode"] == mode]
        valid = sum(1 for r in rows if r["validation"] and r["validation"]["parse_ok"])
        scores = [
            (r["validation"]["score"] / r["validation"]["total_checks"])
            if r["validation"] and r["validation"]["total_checks"] else 0
            for r in rows
        ]
        tokens = [r["completion_tokens"] or 0 for r in rows]
        lines.append(
            f"| {mode} | {valid}/{len(rows)} | {statistics.mean(scores) * 100:.0f}% | "
            f"{sum(tokens):,} | {statistics.median([r['elapsed_sec'] for r in rows]):.2f} s | "
            f"{sum(r['elapsed_sec'] for r in rows):.1f} s |"
        )

    lines += [
        "",
        "## Structural checks",
        "",
        "| Prompt | Check | " + " | ".join(modes) + " |",
        "|---|---|" + "---|" * len(modes),
    ]
    by_id = {}
    for r in results:
        by_id.setdefault(r["id"], {})[r["mode"]] = r
    for pid, modes_map in by_id.items():
        prompt = next(iter(modes_map.values()))
        for check in prompt.get("checks", []):
            cells = []
            for mode in modes:
                r = modes_map.get(mode)
                ok = r and r["validation"] and r["validation"]["checks"].get(check)
                cells.append("PASS" if ok else "FAIL")
            lines.append(f"| {prompt['title']} | {check} | " + " | ".join(cells) + " |")

    lines += ["", "## Per-prompt results", ""]
    for pid, modes_map in by_id.items():
        prompt = next(iter(modes_map.values()))
        lines += [f"### {prompt['title']}", "", f"*Prompt:* `{prompt['prompt']}`", "",
                  f"*Focus:* {prompt['focus']}", "",
                  "| Mode | Valid | Score | Tokens | Time | Finish | SVG size |",
                  "|---|---:|---:|---:|---:|---|---:|"]
        for mode in modes:
            r = modes_map.get(mode)
            v = r["validation"] if r else None
            valid = "yes" if v and v["parse_ok"] else "NO"
            score = f"{v['score']}/{v['total_checks']}" if v else "-"
            size = f"{v['bytes']:,}" if v else "-"
            lines.append(
                f"| {mode} | {valid} | {score} | {r['completion_tokens']} | {r['elapsed_sec']} s | "
                f"{r['finish_reason']} | {size} |"
            )
        if browser:
            lines += ["", "| " + " | ".join(("Thinking off" if m == "off" else m) for m in modes) + " |",
                      "|" + "---|" * len(modes)]
            imgs = []
            for mode in modes:
                r = modes_map.get(mode)
                rel = f"previews/{mode}/{pid}.png"
                if not (r and r.get("svg")):
                    imgs.append("no SVG generated")
                elif (ROOT / "benchmarks" / tag / rel).exists():
                    imgs.append(f"![{pid} {mode}]({rel})")
                else:
                    imgs.append(f"[{mode} SVG](svg/{mode}/{pid}.svg)")
            lines.append("| " + " | ".join(imgs) + " |")
        lines.append("")

    lines += [
        "## Method and caveats",
        "",
        "- `off` disables the reasoning trace; `xhigh` uses `reasoning_effort=xhigh`.",
        "- The model is asked for raw SVG only; the extractor also handles markdown fences.",
        "- Structural checks are rule-based: wheels, labels, animateTransform, pattern usage, etc.",
        "  They measure presence, not aesthetic quality.",
        "- SVG previews are rendered with headless Chrome. Animations are captured at their first frame.",
        "- One sample per prompt/mode; this is a qualitative smoke test, not a statistical benchmark.",
        "",
        "## Environment",
        "",
        f"- CPU: {env.get('cpu')} ({env.get('cpu_cores')}C/{env.get('cpu_threads')}T)",
        f"- RAM: {env.get('ram_gib')} GiB",
        f"- GPU: {env.get('gpu_name') or env.get('gpu')} · {env.get('vram_mib', 0):.0f} MiB VRAM · driver {env.get('gpu_driver')}",
        f"- OS: {env.get('os')}",
        f"- Context: {props.get('n_ctx')} token · slots: {props.get('total_slots')}",
        "",
        "Raw answers and extracted SVGs are in `raw/` and `svg/`.",
    ]
    return "\n".join(lines) + "\n"


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="SVG generation benchmark: off vs xhigh")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default="unsloth/Qwen4-35B-A3B-GGUF")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--max-tokens", type=int, default=12288)
    ap.add_argument("--system-prompt", default=SYSTEM_PROMPT)
    ap.add_argument("--effort", choices=["low", "high", "xhigh"], default=None)
    ap.add_argument("--only", default=None, help="comma-separated prompt ids")
    ap.add_argument("--modes", default="off,xhigh", help="comma-separated: off,xhigh")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()

    data = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    prompts = data["prompts"]
    if args.only:
        wanted = {s.strip() for s in args.only.split(",") if s.strip()}
        prompts = [p for p in prompts if p["id"] in wanted]
        missing = wanted - {p["id"] for p in prompts}
        if missing:
            ap.error(f"unknown prompt ids: {sorted(missing)}")

    modes = [s.strip() for s in args.modes.split(",") if s.strip()]
    if any(m not in ("off", "xhigh") for m in modes):
        ap.error("modes must be off and/or xhigh")

    base_url = find_base_url(args.base_url)
    api_key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("svg-%Y%m%d-%H%M%S")
    outdir = Path(args.outdir) / tag
    outdir.mkdir(parents=True, exist_ok=True)
    props = get_props(base_url, api_key)
    env = system_info()
    browser = None if args.no_render else find_browser()

    print(f"Backend : {base_url}")
    print(f"Model   : {args.model} ({props.get('model_ftype')})")
    print(f"Prompts : {len(prompts)} · modes: {', '.join(modes)} · max_tokens={args.max_tokens}")
    print(f"Browser : {browser or 'not found (SVG only)'}")
    print(f"Output  : {outdir}\n")

    results = []
    for mode in modes:
        print(f"== mode={mode} ==")
        for i, prompt in enumerate(prompts, 1):
            r = run_one(mode, prompt, base_url, args.model, api_key, args.max_tokens, args.timeout,
                        args.system_prompt, args.effort)
            results.append(r)
            raw_path = outdir / "raw" / mode / f"{prompt['id']}.txt"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_text(r["content"], encoding="utf-8")
            if r["svg"]:
                svg_path = outdir / "svg" / mode / f"{prompt['id']}.svg"
                svg_path.parent.mkdir(parents=True, exist_ok=True)
                svg_path.write_text(r["svg"], encoding="utf-8")
                if browser:
                    v = r["validation"]
                    w = v["width"] or 800
                    h = v["height"] or 800
                    render_svg(browser, svg_path, outdir / "previews" / mode / f"{prompt['id']}.png", w, h)
            v = r["validation"]
            status = f"{v['score']}/{v['total_checks']}" if v else "no-svg"
            print(f"  [{i:02d}/{len(prompts):02d}] {prompt['id']:18s} {status:>6s} · "
                  f"{r['completion_tokens']} tok · {r['elapsed_sec']}s · {r['finish_reason']}")
        print()

    report = make_report(tag, env, props, results, args.max_tokens, browser, modes)
    (outdir / "report.md").write_text(report, encoding="utf-8")

    slim = []
    for r in results:
        item = {k: v for k, v in r.items() if k not in ("content", "reasoning", "svg")}
        slim.append(item)
    (outdir / "results.json").write_text(
        json.dumps({
            "tag": tag,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "base_url": base_url,
            "model": args.model,
            "max_tokens": args.max_tokens,
            "environment": env,
            "server_props": props,
            "summary": {
                mode: {
                    "valid_svg": sum(1 for r in results if r["mode"] == mode and r["validation"] and r["validation"]["parse_ok"]),
                    "total": sum(1 for r in results if r["mode"] == mode),
                } for mode in modes
            },
            "results": slim,
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (outdir / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "id", "mode", "valid", "score", "total_checks", "completion_tokens",
            "elapsed_sec", "finish_reason", "bytes",
        ])
        writer.writeheader()
        for r in results:
            v = r["validation"]
            writer.writerow({
                "id": r["id"], "mode": r["mode"],
                "valid": bool(v and v["parse_ok"]),
                "score": v["score"] if v else 0,
                "total_checks": v["total_checks"] if v else 0,
                "completion_tokens": r["completion_tokens"],
                "elapsed_sec": r["elapsed_sec"],
                "finish_reason": r["finish_reason"],
                "bytes": v["bytes"] if v else 0,
            })

    print(report)
    print(f"\nSelesai. Hasil di: {outdir}")


if __name__ == "__main__":
    main()
