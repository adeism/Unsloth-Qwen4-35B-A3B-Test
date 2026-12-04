# Setup: Unsloth Studio Desktop + Qwen4-35B-A3B

This documents the configuration that actually produced the results in this
repo. It is a record of a running instance, not a generic install guide.

## Summary

| Item | Value |
|---|---|
| App | Unsloth Studio Desktop `0.1.929-beta` |
| Inference backend | `llama-server` (llama.cpp), build `b12966-8c5da94e7` |
| Model | `unsloth/Qwen4-35B-A3B-GGUF` |
| Quantization | `UD-Q4_K_XL` (file type `Q4_K - Medium`) |
| File size | ~36.2 GB (2 shards) |
| Parameters | 56.4 B total (MoE, ~3 B active per token) |
| Modalities | text, image, video |
| Total context | 149,248 tokens (current load; Studio recalculates) |
| Parallel slots | 4 |
| API | OpenAI-compatible at `http://127.0.0.1:<port>/v1` |

## Model files

Downloaded from Hugging Face Hub into the local cache:

```
C:\Users\MSI\.cache\huggingface\hub\models--unsloth--Qwen4-35B-A3B-GGUF\
  snapshots\<hash>\UD-Q4_K_XL\Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf
  snapshots\<hash>\UD-Q4_K_XL\Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf
  snapshots\<hash>\mmproj-F16.gguf
```

`mmproj-F16.gguf` is the vision projector. Without it the model still does text,
but cannot read images or video.

## Observed llama-server flags

Command line of the running `llama-server` process during the benchmark
(shortened):

```
llama-server.exe
  -m ...\UD-Q4_K_XL\Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf
  --port 64653
  --parallel 4
  --flash-attn on
  --no-context-shift
  -c 149248
  --ubatch-size 2048
  --cache-ram 14180
  --alias unsloth/Qwen4-35B-A3B-GGUF
  --fit on
  --metrics
  --kv-unified
  --jinja
  --spec-type none
  --reasoning on
  --chat-template-kwargs "{\"preserve_thinking\": true}"
  --mmproj ...\mmproj-F16.gguf
  --no-mmproj-offload
  --moe-cache-mib auto
```

Notes that matter for reading the numbers:

- **`-c 149248` is total context.** With `--parallel 4`, each request gets about
  37,312 tokens. For a single-user chat, that is the effective per-conversation
  context. Studio recalculated this value on load; the earlier speed run used
  145,152, which is why the two reports differ slightly.
- **The model is 36.2 GB, larger than 24 GB VRAM.** Studio uses `--fit on` and a
  host MoE cache (`--cache-ram 14180` MiB). The sparse MoE architecture keeps
  decode fast even with part of the weights outside VRAM.
- **`--reasoning on` + `preserve_thinking`** makes the model emit a reasoning
  block. Speed runs disable thinking per request with
  `chat_template_kwargs: {"enable_thinking": false}` so every run measures the
  same thing.
- **`--flash-attn on`** enables flash attention.
- **`--spec-type none`** means no speculative decoding. All decode numbers come
  from the main model.

## Accessing the API

Studio exposes a local port that can change between sessions. Check it first:

```powershell
Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
  Select-Object ProcessId, CommandLine

Get-NetTCPConnection -State Listen |
  Where-Object OwningProcess -in (Get-Process llama-server).Id |
  Select-Object LocalAddress, LocalPort
```

The API key is stored by Studio at:

```
C:\Users\MSI\.unsloth\studio\auth\llama_api_key_*
```

`scripts/benchmark_speed.py`, `scripts/benchmark_context.py`,
`scripts/benchmark_reasoning_effort.py`, and `scripts/run_chat_traps.py`
automatically read the newest key from that folder and detect the active
`llama-server` port. The key is never written into the repo. On another machine,
pass `--api-key-file <path>` or set `LLAMA_API_KEY`.

Quick health check:

```powershell
$key = Get-Content (Get-ChildItem "$HOME\.unsloth\studio\auth\llama_api_key_*" |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName -Raw

Invoke-RestMethod -Uri "http://127.0.0.1:64653/v1/models" `
  -Headers @{ Authorization = "Bearer $($key.Trim())" }
```

## Reasoning effort

The Qwen4 chat template accepts `reasoning_effort` values `low`, `high`, and
`xhigh` (default `high`). Pass it through `chat_template_kwargs`:

```json
{"chat_template_kwargs": {"enable_thinking": true, "reasoning_effort": "low"}}
```

On the 20-trap suite on this machine, `low` was fastest and cheapest but missed
one trap; `high` and `xhigh` both scored 20/20, with `high` using slightly fewer
tokens. Turning thinking off entirely scores 17/20 while using ~60% fewer
tokens; see the [reasoning effort report](../benchmarks/2026-12-04_reasoning-effort/report.md)
and [thinking off vs on report](../benchmarks/2026-12-04_thinking-off-vs-on/report.md).

## Reproducing on another machine

1. Install **Unsloth Studio Desktop**.
2. Download `unsloth/Qwen4-35B-A3B-GGUF` and select `UD-Q4_K_XL` (drop to
   `UD-Q3_K_XL` or `Q4_K_M` if VRAM is below 24 GB).
3. Enable vision if needed (`mmproj-F16.gguf`).
4. Set context to suit the workload. This machine currently uses 149,248 total;
   if there is only one user, reduce `--parallel` to give each request more
   context.
5. Run `python scripts/benchmark_speed.py` with the matching `--base-url` and
   `--model`.

Speed will vary with GPU, quantization, context size, and whether all layers fit
in VRAM or some run from system RAM.
