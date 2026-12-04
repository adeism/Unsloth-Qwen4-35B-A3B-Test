"""
Benchmark kecepatan (speedtest) untuk model yang dilayani lewat API
OpenAI-compatible, default-nya Unsloth Studio Desktop (llama-server).

Yang diukur per run:
  - prefill / prompt processing  : token/detik saat memproses prompt
  - decode / generation           : token/detik saat menghasilkan output
  - latency total (wall clock)    : detik
  - TTFT proxy (server-side)      : prompt_ms dari timings llama.cpp

Metodologi singkat:
  - temperature 0, output dipaksa tepat N token (ignore_eos) supaya adil.
  - thinking dimatikan (enable_thinking=false) supaya yang diukur murni
    kecepatan prefill + decode, bukan panjang reasoning yang berubah-ubah.
  - tiap run diberi nonce unik di awal prompt agar prefix cache tidak
    membuat prefill run berikutnya terlihat lebih cepat.
  - 1 warmup per skenario (dibuang), lalu N run terukur.

Hanya memakai standard library. Contoh:

  python scripts/benchmark_speed.py
  python scripts/benchmark_speed.py --base-url http://127.0.0.1:64653/v1 \
      --model unsloth/Qwen4-35B-A3B-GGUF --repeats 3 --tag speedtest-awal
"""

import argparse
import csv
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# target prompt dalam kata (bukan token); token asli dilaporkan server.
SCENARIOS = {
    "short":  {"desc": "Prompt pendek, output 128 token",   "prompt_words": 24,    "max_tokens": 128},
    "medium": {"desc": "Prompt sedang, output 256 token",   "prompt_words": 400,   "max_tokens": 256},
    "long":   {"desc": "Prompt panjang, output 256 token",  "prompt_words": 1600,  "max_tokens": 256},
    "xlong":  {"desc": "Prompt sangat panjang, output 128", "prompt_words": 6400,  "max_tokens": 128},
}

FILLER = (
    "The quick brown fox jumps over the lazy dog while a calm river runs "
    "through the valley and the morning light falls on the old stone bridge. "
)


def find_api_key(explicit: str | None, key_file: str | None) -> str | None:
    if explicit:
        return explicit
    if key_file:
        return Path(key_file).read_text(encoding="utf-8").strip()
    auth_dir = Path.home() / ".unsloth" / "studio" / "auth"
    if auth_dir.is_dir():
        candidates = sorted(auth_dir.glob("llama_api_key_*"), key=lambda p: p.stat().st_mtime, reverse=True)
        if candidates:
            return candidates[0].read_text(encoding="utf-8").strip()
    return os.environ.get("LLAMA_API_KEY")


def find_base_url(explicit: str | None) -> str:
    """Pakai URL eksplisit, atau deteksi port llama-server Unsloth yang aktif."""
    if explicit:
        return explicit
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Process -Filter \"Name='llama-server.exe'\").CommandLine"],
            capture_output=True, text=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        match = re.search(r"--port\s+(\d+)", out.stdout or "")
        if match:
            return f"http://127.0.0.1:{match.group(1)}/v1"
    except Exception:
        pass
    return "http://127.0.0.1:8000/v1"


def http_json(url: str, payload: dict | None, api_key: str | None, timeout: int = 900) -> dict:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_prompt(scenario: str, prompt_words: int) -> str:
    nonce = uuid.uuid4().hex[:12]
    body = (FILLER * ((prompt_words // len(FILLER.split())) + 1)).split()
    body = " ".join(body[:prompt_words])
    return (
        f"[benchmark-id {nonce}]\n\n"
        f"Reference text:\n{body}\n\n"
        "Task: write a detailed, coherent technical explanation in plain English. "
        "Start directly with the explanation and keep going until you are stopped."
    )


def nvidia_smi_available() -> bool:
    return shutil.which("nvidia-smi") is not None


def gpu_sample() -> dict | None:
    query = "utilization.gpu,memory.used,temperature.gpu,power.draw,clocks.sm"
    try:
        out = subprocess.run(
            ["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        line = out.stdout.strip().splitlines()[0]
        vals = [v.strip() for v in line.split(",")]
        parsed = []
        for v in vals:
            try:
                parsed.append(float(v))
            except ValueError:
                parsed.append(None)
        return {
            "gpu_util_pct": parsed[0],
            "vram_used_mib": parsed[1],
            "temp_c": parsed[2],
            "power_w": parsed[3],
            "clock_mhz": parsed[4],
        }
    except Exception:
        return None


class GpuMonitor(threading.Thread):
    def __init__(self, interval: float = 0.5):
        super().__init__(daemon=True)
        self.interval = interval
        self.samples: list[tuple[float, dict]] = []
        self._stop_event = threading.Event()

    def run(self):
        while not self._stop_event.is_set():
            s = gpu_sample()
            if s:
                self.samples.append((time.time(), s))
            self._stop_event.wait(self.interval)

    def stop(self):
        self._stop_event.set()
        self.join(timeout=5)

    def window(self, t0: float, t1: float) -> dict:
        rows = [s for ts, s in self.samples if t0 <= ts <= t1]
        if not rows:
            return {}
        out = {}
        for key in rows[0]:
            vals = [r[key] for r in rows if r.get(key) is not None]
            if vals:
                out[f"{key}_avg"] = round(statistics.mean(vals), 1)
                out[f"{key}_max"] = round(max(vals), 1)
        return out


def get_props(base_url: str, api_key: str | None) -> dict:
    root = base_url.rstrip("/")
    if root.endswith("/v1"):
        root = root[:-3]
    try:
        props = http_json(f"{root}/props", None, api_key, timeout=30)
        d = props.get("default_generation_settings", {})
        return {
            "model_alias": props.get("model_alias"),
            "model_path": props.get("model_path"),
            "model_ftype": props.get("model_ftype"),
            "n_ctx": d.get("n_ctx"),
            "total_slots": props.get("total_slots"),
            "build_info": props.get("build_info"),
        }
    except Exception as exc:
        return {"error": str(exc)}


def system_info() -> dict:
    info = {
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "python": platform.python_version(),
        "cpu": platform.processor() or "unknown",
        "ram_gib": None,
    }
    # Spesifikasi detail lewat PowerShell CIM (Windows).
    ps = (
        "$cs=Get-CimInstance Win32_ComputerSystem;"
        "$cpu=Get-CimInstance Win32_Processor;"
        "$os=Get-CimInstance Win32_OperatingSystem;"
        "$gpu=Get-CimInstance Win32_VideoController | Where-Object {$_.Name -match 'NVIDIA'};"
        "[pscustomobject]@{"
        "os=$os.Caption;os_version=$os.Version;"
        "cpu=$cpu.Name;cores=$cpu.NumberOfCores;threads=$cpu.NumberOfLogicalProcessors;"
        "ram_gib=[math]::Round($cs.TotalPhysicalMemory/1GB,1);"
        "board=((Get-CimInstance Win32_BaseBoard).Manufacturer+' '+(Get-CimInstance Win32_BaseBoard).Product);"
        "gpu=$gpu.Name;driver=$gpu.DriverVersion"
        "} | ConvertTo-Json -Compress"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        data = json.loads(out.stdout)
        info.update({
            "os": f"{data.get('os')} ({data.get('os_version')})",
            "cpu": data.get("cpu"),
            "cpu_cores": data.get("cores"),
            "cpu_threads": data.get("threads"),
            "ram_gib": data.get("ram_gib"),
            "motherboard": data.get("board"),
            "gpu": data.get("gpu"),
            "gpu_driver": data.get("driver"),
        })
    except Exception as exc:
        info["spec_error"] = str(exc)

    if nvidia_smi_available():
        try:
            out = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total,driver_version,power.limit",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=10,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            vals = [v.strip() for v in out.stdout.strip().splitlines()[0].split(",")]
            info["gpu_name"] = vals[0]
            info["vram_mib"] = float(vals[1])
            info["gpu_driver"] = vals[2]
            info["gpu_power_limit_w"] = float(vals[3])
        except Exception:
            pass
    return info


def run_once(base_url: str, model: str, api_key: str | None, prompt: str,
             max_tokens: int, timeout: int, gpu: GpuMonitor | None) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": False,
        "ignore_eos": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    wall0 = time.time()
    try:
        data = http_json(f"{base_url.rstrip('/')}/chat/completions", payload, api_key, timeout=timeout)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:800]
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc
    wall = time.perf_counter() - t0
    wall1 = time.time()

    usage = data.get("usage", {})
    timings = data.get("timings", {})
    prompt_n = timings.get("prompt_n", usage.get("prompt_tokens"))
    gen_n = timings.get("predicted_n", usage.get("completion_tokens"))
    prompt_ms = timings.get("prompt_ms")
    decode_ms = timings.get("predicted_ms")
    prefill_tps = timings.get("prompt_per_second")
    decode_tps = timings.get("predicted_per_second")

    # Fallback kalau server tidak mengirim timings.
    if prefill_tps is None and prompt_n and prompt_ms:
        prefill_tps = prompt_n / (prompt_ms / 1000)
    if decode_tps is None and gen_n and decode_ms:
        decode_tps = gen_n / (decode_ms / 1000)

    result = {
        "prompt_tokens": prompt_n,
        "completion_tokens": gen_n,
        "prompt_ms": round(prompt_ms, 1) if prompt_ms is not None else None,
        "decode_ms": round(decode_ms, 1) if decode_ms is not None else None,
        "prefill_tps": round(prefill_tps, 1) if prefill_tps else None,
        "decode_tps": round(decode_tps, 1) if decode_tps else None,
        "wall_sec": round(wall, 3),
        "ttft_proxy_ms": round(prompt_ms, 1) if prompt_ms is not None else None,
        "cache_n": timings.get("cache_n"),
    }
    if gpu:
        result["gpu"] = gpu.window(wall0, wall1)
    return result


def make_markdown(tag: str, env: dict, props: dict, rows: list[dict], summary: list[dict],
                  repeats: int) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    lines = [
        f"# Speedtest — {tag}",
        "",
        f"Dijalankan: **{now}**  ",
        f"Backend: Unsloth Studio Desktop (llama.cpp)  ",
        f"Model: `{props.get('model_alias')}` ({props.get('model_ftype')})  ",
        f"Context: {props.get('n_ctx')} token · slot paralel: {props.get('total_slots')}  ",
        f"Build: `{props.get('build_info')}`  ",
        "",
        "## Spesifikasi mesin",
        "",
        f"- CPU: {env.get('cpu')} ({env.get('cpu_cores')}C/{env.get('cpu_threads')}T)",
        f"- RAM: {env.get('ram_gib')} GiB",
        f"- Motherboard: {env.get('motherboard')}",
        f"- GPU: {env.get('gpu_name') or env.get('gpu')} — {env.get('vram_mib', 0):.0f} MiB VRAM, driver {env.get('gpu_driver')}",
        f"- OS: {env.get('os')}",
        "",
        "## Metodologi",
        "",
        f"- {repeats} run terukur per skenario, 1 warmup dibuang.",
        "- `temperature=0`, `ignore_eos=true` (output tepat sepanjang `max_tokens`).",
        "- Thinking dimatikan (`enable_thinking=false`) agar murni mengukur prefill + decode.",
        "- Nonce unik di awal prompt mencegah prefix cache memalsukan hasil prefill.",
        "- Metrik diambil dari `timings` llama.cpp (`prompt_per_second`, `predicted_per_second`).",
        "",
        "## Ringkasan (median)",
        "",
        "| Skenario | Prompt tok | Output tok | Prefill tok/s | Decode tok/s | Latency (s) | TTFT (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['scenario']} | {s['prompt_tokens_median']} | {s['completion_tokens_median']} | "
            f"{s['prefill_tps_median']} | {s['decode_tps_median']} | {s['wall_sec_median']} | "
            f"{s['ttft_proxy_ms_median']} |"
        )
    lines += ["", "## Semua run", "",
              "| # | Skenario | Prompt tok | Output tok | Prefill tok/s | Decode tok/s | Latency (s) |",
              "|---:|---|---:|---:|---:|---:|---:|"]
    for i, r in enumerate(rows, 1):
        lines.append(
            f"| {i} | {r['scenario']} | {r['prompt_tokens']} | {r['completion_tokens']} | "
            f"{r['prefill_tps']} | {r['decode_tps']} | {r['wall_sec']} |"
        )
    gpu_rows = [r["gpu"] for r in rows if r.get("gpu")]
    if gpu_rows:
        peak = max((g.get("vram_used_mib_max", 0) for g in gpu_rows), default=0)
        pwr = max((g.get("power_w_max", 0) for g in gpu_rows), default=0)
        temp = max((g.get("temp_c_max", 0) for g in gpu_rows), default=0)
        util = statistics.mean([g["gpu_util_pct_avg"] for g in gpu_rows if g.get("gpu_util_pct_avg") is not None] or [0])
        lines += ["", "## GPU selama benchmark", "",
                  f"- VRAM puncak: **{peak:.0f} MiB**",
                  f"- Power puncak: **{pwr:.0f} W**",
                  f"- Suhu puncak: **{temp:.0f} °C**",
                  f"- Utilisasi rata-rata: **{util:.0f}%**"]
    lines += ["", "---", "",
              "File mentah: `benchmark.json` (semua run + spec) dan `summary.csv` (ringkasan)."]
    return "\n".join(lines) + "\n"


def summarize(rows: list[dict]) -> list[dict]:
    out = []
    for name in SCENARIOS:
        rs = [r for r in rows if r["scenario"] == name]
        if not rs:
            continue
        out.append({
            "scenario": name,
            "prompt_tokens_median": int(statistics.median([r["prompt_tokens"] for r in rs])),
            "completion_tokens_median": int(statistics.median([r["completion_tokens"] for r in rs])),
            "prefill_tps_median": round(statistics.median([r["prefill_tps"] for r in rs]), 1),
            "prefill_tps_min": round(min(r["prefill_tps"] for r in rs), 1),
            "prefill_tps_max": round(max(r["prefill_tps"] for r in rs), 1),
            "decode_tps_median": round(statistics.median([r["decode_tps"] for r in rs]), 1),
            "decode_tps_min": round(min(r["decode_tps"] for r in rs), 1),
            "decode_tps_max": round(max(r["decode_tps"] for r in rs), 1),
            "wall_sec_median": round(statistics.median([r["wall_sec"] for r in rs]), 2),
            "ttft_proxy_ms_median": round(statistics.median([r["ttft_proxy_ms"] for r in rs]), 1),
            "runs": len(rs),
        })
    return out


def main():
    ap = argparse.ArgumentParser(description="Speedtest model via API OpenAI-compatible")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default="unsloth/Qwen4-35B-A3B-GGUF")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--scenarios", default="short,medium,long,xlong")
    ap.add_argument("--no-warmup", action="store_true")
    ap.add_argument("--no-gpu-monitor", action="store_true")
    ap.add_argument("--outdir", default=str(ROOT / "benchmarks"))
    args = ap.parse_args()

    names = [s.strip() for s in args.scenarios.split(",") if s.strip()]
    unknown = [s for s in names if s not in SCENARIOS]
    if unknown:
        ap.error(f"skenario tidak dikenal: {unknown}. Pilih dari {list(SCENARIOS)}")

    base_url = find_base_url(args.base_url)
    api_key = find_api_key(args.api_key, args.api_key_file)
    tag = args.tag or time.strftime("speedtest-%Y%m%d-%H%M%S")
    outdir = Path(args.outdir) / tag
    outdir.mkdir(parents=True, exist_ok=True)

    print(f"Backend : {base_url}")
    print(f"Model   : {args.model}")
    print(f"API key : {'ada' if api_key else 'TIDAK ADA (server mungkin menolak)'}")
    print(f"Output  : {outdir}")
    props = get_props(base_url, api_key)
    env = system_info()
    print(f"GPU     : {env.get('gpu_name', env.get('gpu'))} / {env.get('vram_mib', 0):.0f} MiB")
    print(f"Model ctx={props.get('n_ctx')} ftype={props.get('model_ftype')} build={props.get('build_info')}\n")

    gpu = None
    if not args.no_gpu_monitor and nvidia_smi_available():
        gpu = GpuMonitor()
        gpu.start()

    rows = []
    try:
        for name in names:
            sc = SCENARIOS[name]
            print(f"== {name}: {sc['desc']} ==")
            if not args.no_warmup:
                t0 = time.perf_counter()
                run_once(base_url, args.model, api_key,
                         build_prompt(name, sc["prompt_words"]), sc["max_tokens"],
                         args.timeout, None)
                print(f"  warmup {time.perf_counter() - t0:.2f}s (dibuang)")
            for i in range(1, args.repeats + 1):
                prompt = build_prompt(name, sc["prompt_words"])
                r = run_once(base_url, args.model, api_key, prompt,
                             sc["max_tokens"], args.timeout, gpu)
                r["scenario"] = name
                r["run"] = i
                rows.append(r)
                print(f"  run {i}: prefill {r['prefill_tps']} tok/s · decode {r['decode_tps']} tok/s "
                      f"· {r['wall_sec']}s · prompt {r['prompt_tokens']} tok · out {r['completion_tokens']} tok")
    finally:
        if gpu:
            gpu.stop()

    summary = summarize(rows)
    report = make_markdown(tag, env, props, rows, summary, args.repeats)
    (outdir / "report.md").write_text(report, encoding="utf-8")
    (outdir / "benchmark.json").write_text(
        json.dumps({"tag": tag, "timestamp": datetime.now(timezone.utc).isoformat(),
                    "base_url": base_url, "model": args.model,
                    "environment": env, "server_props": props,
                    "scenarios": {k: SCENARIOS[k] for k in names},
                    "repeats": args.repeats, "runs": rows, "summary": summary},
                   indent=2),
        encoding="utf-8",
    )
    with (outdir / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()) if summary else [])
        if summary:
            w.writeheader()
            w.writerows(summary)

    print("\n" + report)
    print(f"\nSelesai. Hasil di: {outdir}")


if __name__ == "__main__":
    main()
