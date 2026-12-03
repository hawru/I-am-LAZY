---
name: i-am-lazy
description: Create locally processed short-form clips from long videos, with English translations or original-language captions. No paid APIs.
---
# I am LAZY
Use engine.py with the local virtual environment after dependencies are installed. Example: `.venv\Scripts\python.exe engine.py "VIDEO" "OUTPUT" --language ko --count 3 --length 30 --device auto --model small`. Use unique output directories. `--offline` uses complete cached models only. Reuse models with `--cache`; no token is needed. `--device cpu` or `--device cuda` explicitly selects the speech processing hardware. Default clip-level speech analysis improves caption timing; try `--offset -0.3` if captions appear late. Use `--original` for original-language captions and `--ratio 9:16`, `--style Yellow` or other options listed in `--help`. Review all generated clips, translations and heuristic scores. Do not upload private videos, model weights or output files to external services or Git. GPU mode needs compatible NVIDIA libraries, and humor detection remains heuristic. Never imply that optional agent use is necessary for the standalone app.

Use `--font-size 48 --caption-x 0.5 --caption-y 0.85` to control burned-in caption size (pixels at a 1280px long edge) and normalized position. Confirm the caption stays legible and within the exported frame.
