# I am LAZY. — v0.3
**Made for tamad na gaya mo**

Free local video clipping and translated captions for Windows. No paid AI API, account, API token, or Codex subscription is needed to run the editor. It uses Python, Faster-Whisper, FFmpeg, NumPy and CustomTkinter. Public model and Python dependency downloads require internet initially and may be rate-limited. Input videos are processed locally.

## Upgrade or install
1. Keep your v0.1/v0.2 folders and videos. Extract this ZIP into a new folder, e.g. `D:\I-am-LAZY-v0.3`. Do not delete the old folder.
2. Python 3.12 x64 with the `py` launcher is required. Double-click `START.bat`. It installs the dependencies in this folder's own `.venv` on first launch. PyAV is constrained to `<19` for compatibility.
3. In **Settings**, browse to the old `models` directory (e.g. `D:\I-am-LAZY-v0.2\models`) to reuse your downloads. You can also select a local CTranslate2 model folder with `model.bin`, `config.json`, and `tokenizer.json`. Set your preferred output directory.
4. In **Studio**, choose a video, source language, model, clip count, duration, aspect ratio, and device. Select **MAKE ME CONTENT**.
5. Use **Cancel** to terminate the active worker and its FFmpeg children. Finished clips are retained. Incomplete temporary files are cleaned up when possible. The model cache may retain partial downloads for a later retry.

## Local models and offline use
- Start with `small` for testing. `medium` and `large-v3` are larger and more resource intensive; they may improve Korean-to-English translation but accuracy is not guaranteed.
- **Settings → Download / verify selected model** downloads the chosen public model only if the selected cache does not already contain it. Select the model in Studio first. Turn off Offline mode during the initial download.
- An unauthenticated Hugging Face warning is not a billing warning. Anonymous downloads can be throttled or fail. No token is required by this application. Retry later or point Settings to a complete local CTranslate2 model folder. There is no guarantee that a public download is available at all times.
- Once installed and cached, switch on **Offline mode**. The worker uses local-only model lookup, refuses incomplete models, and does not contact Hugging Face. Dependency installation still requires internet when packages are missing.
- Whisper translates supported languages into English; uncheck translation to keep original speech language. Other target languages are not supported yet.

## GPU mode (optional, NVIDIA only)
- **Studio → Processing device**: Auto (GPU if available), CPU, NVIDIA GPU (CUDA).
- Auto checks CTranslate2's CUDA device count. GPU runs Whisper using FP16; CPU uses INT8. Optional CPU fallback retries on ordinary GPU errors. Native library crashes may require restarting in CPU mode.
- Install an up-to-date NVIDIA driver and compatible CUDA 12 cuBLAS and cuDNN 9 libraries; the required DLLs must be on PATH. No CUDA libraries are bundled. See [Faster-Whisper GPU installation guide](https://github.com/SYSTRAN/faster-whisper#gpu). Use `nvidia-smi` in Command Prompt to check your GPU and driver. GPU speed depends on card and VRAM. Large models may exceed VRAM; use a smaller model or CPU.
- AMD/Intel GPU inference is not supported in this version. FFmpeg rendering still uses CPU for all devices. GPU selection only accelerates speech recognition and translation.

## Captions
Precise mode (default) re-extracts and transcribes the audio of each selected clip on its own timeline instead of relying only on long-video timestamps. This can improve timing, but it adds processing time and translated sentence timing can still be imperfect. If captions appear late, set **Captions → offset** to `-0.3` or `-0.5` seconds and export again. Positive values delay captions. Four color presets are available. In **Captions**, adjust the font size (16–120 pixels at a 1280-pixel long edge). Click **Load video frame** to preview the first frame of the selected video with the chosen crop/fit layout and aspect ratio. Drag the sample caption inside the frame, or click a new position, and use **Reset position** to restore the default lower-center placement. These settings are applied to all captions on the next export. Font size scales proportionally at 1080p. Avoid placing the text too close to edges: long captions may extend past the frame. The preview uses sample text, not the actual translated transcript, and the rendering font may differ slightly. SRT does not store the styling or position. SRT files accompany MP4s; you may open them from My Clips and edit externally, but that does not change already burned-in captions. No word-by-word animation, per-caption positioning, or full built-in caption editor yet.

## Features and limits
- Dark/yellow desktop UI with a tiny looping pixel-art cat GIF, Instagram feedback link, updated Filipino tagline, Studio, My Clips, Captions and Settings; file browsing, optional drag/drop, saved preferences, live logs, a busy indicator, and clip list with external playback. There is no invented time estimate.
- Audio energy and dialogue cue based highlight scoring, not a true laughter classifier or multimodal humor model. It may select loud rather than funny moments. No AI face tracking; use fit or center crop. Aspect ratios 9:16, 1:1, 16:9; 1280 or 1920 long edge.
- Uses no online model inference. Model files can be large and temporary WAVs require disk space. Only publish footage you have rights to use.
- Git repository excludes cache, output, input and preferences. Included Agent Skill is optional; the app does not need an agent or token.

## Troubleshooting
- Missing Python: install Python 3.12 x64 and launcher. Run `py -3.12 --version`.
- Dependencies: delete `.venv\ready-v03.txt` and rerun START.bat; this forces dependency verification/installation, not deletion of models.
- GPU error: enable CPU fallback or select CPU. Check official NVIDIA dependencies above.
- Model download error: retry, select smaller model, or use an existing complete cache/local folder.
- Check the Studio log for errors.

## CLI
```
.venv\Scripts\python.exe engine.py "D:\vlog.mp4" "D:\clips\test" --language ko --count 3 --length 30 --model small --device auto --offset -0.3
```
Add `--offline` for cached-only operation, `--cache "D:\I-am-LAZY\models"` to reuse old downloads, or `--fast-captions` to skip clip-level reanalysis. Use `--font-size 60 --caption-x 0.5 --caption-y 0.7` to customize the caption anchor (0–1 normalized coordinates from top-left). Use `--help` for all options.

## Testing
Run `.venv\Scripts\python.exe -m unittest discover -s tests -v`. This release was checked for Python syntax, nine unit tests, and six FFmpeg exports using synthetic footage (two sizes/positions across all three aspect ratios); full Windows GUI, CUDA execution and real Korean speech translation require testing on the target PC.

## Feedback
For bugs and improvement opportunities, shoot me a DM @celopant. [Instagram](https://www.instagram.com/celophant/).
