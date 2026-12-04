# Hardware

Machine used for every number in this repo. Collected with
`scripts/collect_specs.ps1`; raw output is in [`benchmarks/specs.json`](../benchmarks/specs.json).

## Summary

| Component | Detail |
|---|---|
| CPU | Intel Core i9-13900K, 24 cores / 32 threads, 3.0 GHz base |
| Motherboard | MSI MEG Z790 ACE (MS-7D86) |
| RAM | 128 GB (4 × 32 GB) Corsair CMK64GX5M2B5200C40 DDR5 |
| RAM speed | 4000 MT/s configured (modules are rated for 5200) |
| GPU | NVIDIA GeForce RTX 4090, 24,564 MiB VRAM |
| GPU driver | 616.92 (Game Ready / Studio branch as reported by `nvidia-smi`) |
| GPU power limit | 450 W |
| Compute capability | 8.9 (Ada Lovelace) |
| OS | Windows 11 Pro Education, build 26200 |
| Storage | MSI M480 PRO 2 TB, MSI M461 4 TB, V-GEN 256 GB, Toshiba USB 1 TB |
| Inference app | Unsloth Studio Desktop 0.1.929-beta |
| Inference backend | llama.cpp `llama-server`, build `b12966-8c5da94e7` |

The two virtual displays (`USB Mobile Monitor Virtual Display` and
`Meta Virtual Monitor`) are not used for inference.

## Why these parts matter for this model

**RTX 4090, 24 GB.** The Q4_K_XL GGUF is about 36.2 GB, so the model does not
fit in VRAM. Unsloth Studio runs it with automatic fitting (`--fit on`) and a
host-side MoE cache (`--cache-ram 14004` MiB). Decode still reaches roughly
90-100 tok/s because the model is sparse: about 3 B parameters are active per
token even though the checkpoint holds 56.4 B.

**128 GB DDR5.** The RAM is not just for the OS here. With expert weights
cached on the host, memory capacity and bandwidth are part of the inference
path. 128 GB leaves plenty of headroom for the 36.2 GB checkpoint, the 14 GB
MoE cache, the KV cache, and the desktop.

**RAM running at 4000 MT/s.** The four Corsair sticks are rated for 5200 MT/s
but were configured at 4000 MT/s during this test (no XMP/EXPO profile active).
Because part of the model runs from host memory, this is a plausible bottleneck
for decode speed. Enabling the rated profile in BIOS may improve throughput,
but it is a manual, machine-specific change and was not done for this report.

**i9-13900K.** The CPU feeds the host-side expert cache and handles tokenization
and sampling. It is not the main decode bottleneck at these speeds.

**NVMe storage.** Model load time is dominated by reading roughly 36 GB from
disk. Keeping the GGUF on the M480 PRO NVMe avoids adding a slow external drive
to startup.

## What was not measured

- Cold model load time (the server was already running).
- Multi-user / 4-slot concurrent throughput. The benchmark sends one request at
  a time even though the server has `--parallel 4`.
- Power draw at the wall (only GPU board power from `nvidia-smi`).
- RAM bandwidth with a synthetic benchmark.
