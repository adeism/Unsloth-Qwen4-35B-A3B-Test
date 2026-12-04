# test-qwen4 — Testing Qwen4-35B-A3B

Repo kecil untuk menguji kualitas output model **Qwen4-35B-A3B** pada task
generatif dengan instruksi eksplisit. Task pertama: **generate SVG dari teks**
("pelican riding a bicycle") — test klasik yang bagus untuk menilai apakah
model mengikuti instruksi format (SVG valid, bukan cuma mendeskripsikan SVG).

## Struktur

```
prompts/                  # Kumpulan prompt test (satu file = satu task)
  01_pelican_bicycle.txt
reference/                # Jawaban baseline manual (pembanding kualitas)
  pelican_bicycle.svg
  pelican_bicycle_preview.png
scripts/
  run_test.py             # Harness: kirim prompt ke model, simpan hasil
  check_svg.py            # Validator otomatis (XML well-formed, ada <svg>, dll.)
results/                  # Output per-run (di-gitignore, kecuali .gitkeep)
```

## Cara pakai

### 1. Via Ollama

```bash
ollama pull qwen4:35b-a3b   # atau model yang tersedia di mesinmu
python scripts/run_test.py --backend ollama --model qwen4:35b-a3b
```

### 2. Via server OpenAI-compatible (vLLM / Unsloth Studio / LM Studio)

```bash
python scripts/run_test.py --backend openai \
  --base-url http://localhost:8000/v1 \
  --model qwen4-35b-a3b \
  --tag vllm-fp16
```

### 3. Cek SVG manual

```bash
python scripts/check_svg.py reference/pelican_bicycle.svg
```

## Alur test

1. `run_test.py` membaca prompt dari `prompts/`.
2. Respons mentah + metadata (waktu, token, backend) disimpan ke `results/<tag>/`.
3. SVG diekstrak (mendukung balutan markdown code fence), divalidasi oleh
   `check_svg.py`, hasilnya ditulis ke `results/<tag>/validation.json`.
4. Exit code: `0` = SVG valid, `1` = gagal (buat automasi perbandingan antar model/kuantisasi).

## Kriteria penilaian (usulan)

| Kriteria | Bobot |
|---|---|
| SVG well-formed & bisa dirender | wajib |
| Mengikuti instruksi (pelican + sepeda, dua objek ada) | tinggi |
| Komposisi masuk akal (roda bulat, proporsi) | sedang |
| Estetika (subjektif, buka `results/<tag>/*.svg` di browser) | rendah |
| Kecepatan & token/second dari `meta.json` | dicatat |
