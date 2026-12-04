"""
Vision smoke test: screenshot -> HTML, invoice OCR -> JSON, chart reading -> JSON.

Generates three input images locally, then sends them to the multimodal endpoint.
"""

import argparse
import base64
import json
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from benchmark_speed import find_api_key, find_base_url, http_json, system_info  # noqa: E402
from benchmark_svg_generation import find_browser, render_svg  # noqa: E402

ROOT = SCRIPT_DIR.parent
JSON_RE = re.compile(r"\{.*\}", re.DOTALL)

LOGIN_HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
body{font-family:Arial;background:#f3f5f9;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
.card{background:#fff;padding:32px;border-radius:12px;box-shadow:0 8px 30px #0002;width:320px}
h2{margin:0 0 20px;color:#1f2937}input{width:100%;padding:10px;margin:8px 0;border:1px solid #d1d5db;border-radius:6px}
button{width:100%;padding:10px;background:#2563eb;color:#fff;border:0;border-radius:6px;font-weight:bold}
</style></head><body><div class="card"><h2>Sign in</h2>
<input placeholder="Email"><input type="password" placeholder="Password"><button>Sign in</button></div></body></html>"""

INVOICE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600">
<rect width="800" height="600" fill="#fff"/><rect x="40" y="40" width="720" height="520" fill="none" stroke="#111" stroke-width="2"/>
<text x="80" y="110" font-family="Arial" font-size="34" font-weight="bold">INVOICE</text>
<text x="80" y="170" font-family="Arial" font-size="22">Invoice #: INV-2048</text>
<text x="80" y="220" font-family="Arial" font-size="22">Date: 2026-12-04</text>
<text x="80" y="270" font-family="Arial" font-size="22">Customer: PT Maju Jaya</text>
<line x1="80" y1="310" x2="720" y2="310" stroke="#111"/>
<text x="80" y="370" font-family="Arial" font-size="24">Total: $1,250.00</text>
<text x="80" y="430" font-family="Arial" font-size="18" fill="#555">Thank you for your business.</text>
</svg>"""

CHART_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="500">
<rect width="800" height="500" fill="#fff"/><text x="400" y="50" text-anchor="middle" font-family="Arial" font-size="26" font-weight="bold">Quarterly Sales</text>
<line x1="100" y1="420" x2="740" y2="420" stroke="#111" stroke-width="2"/>
<line x1="100" y1="80" x2="100" y2="420" stroke="#111" stroke-width="2"/>
<rect x="150" y="300" width="90" height="120" fill="#2563eb"/><text x="195" y="455" text-anchor="middle" font-family="Arial" font-size="20">A</text><text x="195" y="290" text-anchor="middle" font-family="Arial" font-size="18">12</text>
<rect x="290" y="150" width="90" height="270" fill="#16a34a"/><text x="335" y="455" text-anchor="middle" font-family="Arial" font-size="20">B</text><text x="335" y="140" text-anchor="middle" font-family="Arial" font-size="18">27</text>
<rect x="430" y="230" width="90" height="190" fill="#dc2626"/><text x="475" y="455" text-anchor="middle" font-family="Arial" font-size="20">C</text><text x="475" y="220" text-anchor="middle" font-family="Arial" font-size="18">19</text>
<rect x="570" y="80" width="90" height="340" fill="#9333ea"/><text x="615" y="455" text-anchor="middle" font-family="Arial" font-size="20">D</text><text x="615" y="70" text-anchor="middle" font-family="Arial" font-size="18">34</text>
</svg>"""


def make_inputs(out: Path, browser: str | None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    login_html = out / "login.html"
    login_html.write_text(LOGIN_HTML, encoding="utf-8")
    login_png = out / "login.png"
    if browser:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--window-size=800,500", f"--screenshot={login_png.resolve()}",
                        login_html.resolve().as_uri()], capture_output=True, text=True, timeout=90)
    invoice_svg = out / "invoice.svg"
    invoice_svg.write_text(INVOICE_SVG, encoding="utf-8")
    invoice_png = out / "invoice.png"
    chart_svg = out / "chart.svg"
    chart_svg.write_text(CHART_SVG, encoding="utf-8")
    chart_png = out / "chart.png"
    if browser:
        render_svg(browser, invoice_svg, invoice_png, 800, 600)
        render_svg(browser, chart_svg, chart_png, 800, 500)
    return {"login": login_png, "invoice": invoice_png, "chart": chart_png}


def ask_image(base_url: str, model: str, key: str | None, image: Path,
              question: str, max_tokens: int) -> dict:
    b64 = base64.b64encode(image.read_bytes()).decode()
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": question},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        ]}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, key, timeout=600)
    wall = time.perf_counter() - t0
    return {"answer": (data["choices"][0]["message"].get("content") or "").strip(),
            "elapsed_sec": round(wall, 2)}


def extract_json(text: str) -> dict | None:
    m = JSON_RE.search(text)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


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
    tag = args.tag or time.strftime("vision-%Y%m%d-%H%M%S")
    out = Path(args.outdir) / tag
    out.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    inputs = make_inputs(out / "inputs", browser)

    rows = []
    login = ask_image(base_url, args.model, key, inputs["login"],
                      "Convert this screenshot into a single HTML file. Output only HTML.", 4096)
    low = login["answer"].lower()
    login_checks = {k: (k in low) for k in ["<input", 'type="password"', "<button", "placeholder"]}
    rows.append({"id": "login-html", "answer": login["answer"], "elapsed_sec": login["elapsed_sec"],
                 "checks": login_checks, "passed": all(login_checks.values())})
    print("login-html:", all(login_checks.values()), login_checks)

    inv = ask_image(base_url, args.model, key, inputs["invoice"],
                    "Extract the invoice number, date, customer, and total as JSON with keys invoice, date, customer, total.", 512)
    obj = extract_json(inv["answer"]) or {}
    inv_checks = {
        "invoice": "INV-2048" in str(obj.get("invoice", "")),
        "date": "2026-12-04" in str(obj.get("date", "")),
        "customer": "Maju" in str(obj.get("customer", "")),
        "total": "1,250" in str(obj.get("total", "")),
    }
    rows.append({"id": "invoice-json", "answer": inv["answer"], "elapsed_sec": inv["elapsed_sec"],
                 "checks": inv_checks, "passed": all(inv_checks.values())})
    print("invoice-json:", all(inv_checks.values()), inv_checks)

    chart = ask_image(base_url, args.model, key, inputs["chart"],
                      "Read the bar chart and return JSON mapping each label to its value.", 512)
    cobj = extract_json(chart["answer"]) or {}
    expected = {"A": 12, "B": 27, "C": 19, "D": 34}
    chart_checks = {k: str(cobj.get(k)) == str(v) for k, v in expected.items()}
    rows.append({"id": "chart-json", "answer": chart["answer"], "elapsed_sec": chart["elapsed_sec"],
                 "checks": chart_checks, "passed": all(chart_checks.values())})
    print("chart-json:", all(chart_checks.values()), chart_checks)

    env = system_info()
    lines = [f"# Vision Smoke Test — {tag}", "",
             f"Run: **{datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')}**  ",
             f"Model: `{args.model}` · thinking off · local input images", "",
             "| Case | Passed | Checks | Time | Answer |", "|---|---:|---|---:|---|"]
    for r in rows:
        ans = " ".join(r["answer"].split())
        if len(ans) > 160:
            ans = ans[:157] + "..."
        checks = ", ".join(f"{k}={'Y' if v else 'N'}" for k, v in r["checks"].items())
        lines.append(f"| {r['id']} | {'PASS' if r['passed'] else 'FAIL'} | {checks} | {r['elapsed_sec']} s | {ans} |")
    lines += ["", "## Notes", "",
              "- Login case checks for input, password, button, and placeholder markup.",
              "- Invoice and chart cases parse JSON and compare expected values.",
              "- Inputs are generated locally and saved in `inputs/`.",
              "", "## Environment", "", f"- CPU: {env.get('cpu')}",
              f"- GPU: {env.get('gpu_name') or env.get('gpu')}", f"- OS: {env.get('os')}", ""]
    report = "\n".join(lines)
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "results.json").write_text(json.dumps({"tag": tag, "rows": rows, "environment": env}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()