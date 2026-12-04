# Vision Smoke Test — 2026-12-04_vision

Run: **2026-12-04 19:28 SE Asia Standard Time**  
Model: `unsloth/Qwen4-35B-A3B-GGUF` · thinking off · local input images

| Case | Passed | Checks | Time | Answer |
|---|---:|---|---:|---|
| login-html | PASS | <input=Y, type="password"=Y, <button=Y, placeholder=Y | 10.13 s | ```html <!DOCTYPE html> <html lang="en"> <head> <meta charset="UTF-8"> <meta name="viewport" content="width=device-width, initial-scale=1.0"> <title>Sign in<... |
| invoice-json | PASS | invoice=Y, date=Y, customer=Y, total=Y | 4.11 s | ```json { "invoice": "INV-2048", "date": "2026-12-04", "customer": "PT Maju Jaya", "total": "$1,250.00" } ``` |
| chart-json | PASS | A=Y, B=Y, C=Y, D=Y | 3.37 s | ```json { "A": 12, "B": 27, "C": 19, "D": 34 } ``` |

## Notes

- Login case checks for input, password, button, and placeholder markup.
- Invoice and chart cases parse JSON and compare expected values.
- Inputs are generated locally and saved in `inputs/`.

## Environment

- CPU: 13th Gen Intel(R) Core(TM) i9-13900K
- GPU: NVIDIA GeForce RTX 4090
- OS: Microsoft Windows 11 Pro Education (10.0.26200)
