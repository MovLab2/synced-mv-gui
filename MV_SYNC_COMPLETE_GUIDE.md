# Synced MV — Complete Guide (Local Setup)

This document explains the local “Synced MV” workflow: make a song + still in **Sapphire Music Maker**, then render an **audio-synced music video** using **ComfyUI (Frizzy LTX 2.5 I2V audio-latent workflow)**.

It is written for this local Windows setup.

---

## 1) What this system does

### Goal
Create a full-song music video from:
- **1 still image** (best frame/still)
- **1 song audio file** (FLAC/MP3/WAV)

The render is driven by the song audio (audio-latent) so motion/lips follow the music better than silent image-to-video.

### What it is (and is not)
- ✅ Audio-driven motion/lip movement (good in tests)
- ✅ Full-song rendering by chunking (default 30s clips)
- ✅ Local GUI for picking still + song, setting name/fade/camera prompt, rendering, and archiving outputs
- ⚠️ Not guaranteed perfect word-by-word phoneme lip-sync

---

## 2) Main components (what’s installed)

### A. `D:\mv_work\` (the actual MV app)
Main files:
- `gui.py` — local web GUI (picker + render launcher + outputs/archive)
- `gui.bat` — starts GUI (uses `.venv` Python if present)
- `make_synced_mv.py` — core renderer (chunks audio, builds ComfyUI prompts, queues renders, joins/muxes)
- `make_synced_mv.bat` — CLI render wrapper
- `pick_and_make_mv.py` / `pick_and_make_mv.bat` — local picker helper
- `frizzy_api.json` — **working ComfyUI API workflow JSON** (Frizzy LTX 2.5 12GB I2V)
- `setup_mv_work.bat` — creates local venv, checks Python/ffmpeg/ComfyUI/files
- `requirements.txt` — Python deps (currently stdlib-only; kept for env consistency/future deps)
- `README.md` — quick usage notes
- `output\` — rendered clips/finals (and `archive\`)

### B. Sapphire plugins (local)
Installed in `C:\Users\mosas.ASUS-GAMING\sapphire\user\plugins\...`

1. **`musicvideo` (v0.9.2, local modified)**
   - Sapphire Music Maker plugin (makes song/stills/project assets)
   - Local modification: adds **“Send to MV Sync”** button in Music Maker UI (`app/index.js`)
   - This is a modified/tampered local copy (not a clean signed original)

2. **`mvsync` (v1.0.0)**
   - Small Sapphire launcher plugin
   - Opens/launches the MV Sync GUI (`D:\mv_work\gui.bat`) via plugin route
   - Unsigned local plugin

3. **`mvwork_installer` (v1.0.1)**
   - Local installer/repair plugin
   - Copies `D:\mv_work` payload files, can run setup (venv), can launch GUI
   - Unsigned local plugin

### C. Backup bundle
`D:\mv_work\plugin_backups\`
- `musicvideo_0.9.2_modified_local_2026-03-13.zip`
- `mvsync_1.0.0_local_2026-03-13.zip`
- `mvwork_installer_1.0.1_local_2026-03-13.zip`
- `mv_plugins_bundle_local_2026-03-13.zip` (all 3)

---

## 3) How the workflow works (end-to-end)

1. **Create song + stills in Music Maker** (Sapphire)
2. **Pick the best still** (MV uses 1 still) and the song
3. **Open MV Sync GUI** (`gui.bat` or Music Maker button)
4. GUI runs `make_synced_mv.py` which:
   - splits song into chunks (default 30s)
   - for each chunk creates a short source mp4 (still + that audio chunk)
   - uploads/copies inputs into ComfyUI input context as needed
   - patches `frizzy_api.json` prompt for I2V + audio-latent sync
   - queues prompt to ComfyUI (`/prompt`) and polls `/history/{id}`
   - downloads rendered clip
   - joins clips with duration-preserving fade-out/fade-in boundaries
   - muxes final video with original full song audio
5. Final output saved in `D:\mv_work\output\`

---

## 4) Install / reinstall

## Option A — Use the bundle (local)
1. Unzip plugin(s) into:
   `C:\Users\mosas.ASUS-GAMING\sapphire\user\plugins\`
   (resulting folders like `...\plugins\musicvideo`, `...\plugins\mvsync`, `...\plugins\mvwork_installer`)
2. Ensure `D:\mv_work\` exists (or use `mvwork_installer` to copy/repair files)
3. Restart Sapphire
4. Run `D:\mv_work\setup_mv_work.bat` (or installer “Setup Env”)

## Option B — Manual app only (no Sapphire plugin integration)
- Keep/use `D:\mv_work\`
- Run `setup_mv_work.bat`
- Start `gui.bat`

### Important local caveats
- These plugins are **local unsigned/modified** plugins (not clean signed store plugins)
- Sapphire must allow unsigned/tampered local plugins (this machine is already configured/patched for that)
- `mvsync` and the Music Maker button depend on `D:\mv_work` being present
- Music Maker original plugin was modified locally; reinstalling stock Music Maker will remove the button

---

## 5) Setup (own env) and requirements

## Local env
`setup_mv_work.bat`:
- creates `D:\mv_work\.venv` if missing
- upgrades pip
- installs `requirements.txt`
- checks Python / ffmpeg / ComfyUI reachability / required files

The `.bat` launchers prefer:
`D:\mv_work\.venv\Scripts\python.exe`
and fall back to system `python` if venv is missing.

## Requirements
- **Windows**
- **Python 3.10+** (works with local Python install)
- **ffmpeg** in PATH (required for segmenting/joining/muxing)
- **ComfyUI running locally** at `http://127.0.0.1:8188`
- **Frizzy LTX 2.5 workflow + required models/nodes** available in ComfyUI

## Notes on Python deps
Current scripts use Python stdlib only (no `requests` required). `requirements.txt` is included for env consistency/future deps.

---

## 6) Models to get (ComfyUI / Frizzy LTX 2.5 workflow)

These are the model filenames referenced by `frizzy_api.json` in this setup. Put them in the normal ComfyUI model folders (ComfyUI Desktop shared models folders work).

### Diffusion / transformer
- `diffusion_models/ltx-2.5-22b-distilled-transformer-nvfp4.safetensors`  *(main model used in this setup)*
- `diffusion_models/rt_detr_v4-x-hgnet_fp16.safetensors` *(used by workflow nodes)*
- `diffusion_models/relayvsr_x2_lightx2v_int8_convrot.safetensors` *(present in workflow; used by relay/related nodes)*

### VAE / upscaler / checkpoint
- `vae/ltx-2.5-video-vae-bf16.safetensors`
- `vae/ltx-2.5-audio-vae-bf16.safetensors`
- `vae/relayvsr_flash_vae_x2_fp32.safetensors`
- `latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors`
- `checkpoints/sdpose_wholebody_fp16.safetensors` *(workflow dependency; SDPose/pose nodes)*

### Text encoder / CLIP (LTX 2.5)
- `text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors` (loader type `ltxv`)

### LoRAs (LTX 2.5 / 2.3 IC/control LoRAs referenced by workflow)
- `loras/ltx-2.5-22b-lora-cinemagraph-0.9.safetensors`
- `loras/ltx-2.5-22b-lora-slow-motion-control-1.0.safetensors`
- `loras/ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors`
- `loras/ltx-2.5-22b-ic-lora-ingredients-0.9.safetensors`
- `loras/ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors`

### Notes
- Some LTX models/LoRAs may be **gated**; download from the official/model-provider sources you have access to.
- Folder names may vary slightly by ComfyUI install, but use the matching ComfyUI model type folders.
- The main known-good transformer in this setup was: `ltx-2.5-22b-distilled-transformer-nvfp4.safetensors` (full distilled NVFP4).
- If a node complains about a missing model, match the exact filename from `frizzy_api.json`.

## 7) Using the GUI

Start:
- `D:\mv_work\gui.bat`
- or, if installed/present: Sapphire Music Maker **“Send to MV Sync”** button (modified `musicvideo 0.9.2`) — launches/opens the MV Sync GUI and can prefill the project

GUI URL:
- `http://127.0.0.1:8765/`

### GUI features
- Pick **one still** and **one song**
- Search/filter stills and songs
- Shows still thumbnails and song folder/path/project label (when detectable)
- Enter output name, chunk seconds, fade seconds
- Optional camera/motion prompt note (appended to prompt)
- Render and monitor status
- Saved outputs list, open/play, archive old finals

### Recommended defaults
- **Chunk:** `30` seconds (good quality/speed balance on 16GB)
- **Fade:** `0.8` seconds (smooth boundaries)
- **Same still for all clips** (cleanest in tests)

---

## 8) ComfyUI / Frizzy workflow details (important)

## ComfyUI API
- Base: `http://127.0.0.1:8188`
- Queue prompt: `POST /prompt`
- Poll result: `GET /history/{prompt_id}`

## Working workflow JSON
The working API workflow is:
- `D:\mv_work\frizzy_api.json` (local app copy)
- Original reference copy also existed at `D:\Downloads\frizzy_api.json`

This is the JSON the renderer patches per clip.

## Critical I2V + audio-sync wiring (the fix)
The key fix that made the right character + audio-driven motion work:

- Set I2V mode explicitly:
  - `168:98.inputs.choice = "I2V (first frame)"`
  - `168:98.inputs.index = 1`  (**important**; index 0 bypassed image path)
- Use source-audio-driven LTX audio latent:
  - `168:164:22.inputs.audio_latent = ["168:166:113", 0]`
- Use matching output audio path:
  - `168:164:41.inputs.audio = ["168:166:110", 0]`

## Other prompt fields patched by script
Per clip, `make_synced_mv.py` updates:
- `168:102.inputs.value` = prompt text (+ optional camera note)
- `168:103.inputs.value` = clip duration seconds
- `168:104.inputs.value` = seed + clip index
- `168:42.inputs.aspect_ratio` = width aspect (default `16:9`)
- `168:42.inputs.megapixels` = megapixels (default `0.9`)
- `1.inputs.image` = still filename
- `43.inputs.image` = still filename
- `89.inputs.file` = per-clip source mp4 filename (audio source)
- `130.inputs.file` = per-clip source mp4 filename
- `2.inputs.filename_prefix` = output prefix

## Clip source media creation
For each clip the script creates:
- a per-clip FLAC segment (`ffmpeg` cut from song)
- a per-clip source MP4 from still + segment audio (25 fps, AAC 192k, shortest)
- copies source/still into ComfyUI input folder as needed

This gives the workflow both the still and the clip-audio source.

---

## 9) Quality/sync lessons learned (from testing)

- **30s chunks** were the practical sweet spot on 16GB VRAM.
- **40s chunk** OOMed in testing (`SamplerCustomAdvanced` / node `168:164:37`).
- **Same still per clip** was cleaner than carry-frame chaining (less background drift / seam artifacts).
- **Overlap crossfade (`xfade`) caused A/V drift** (video shortened, audio stayed full).
  - Fix used: duration-preserving **fade-out/fade-in** at clip boundaries, then mux original full song audio.
- Better motion prompt style:
  - `singing naturally with hand gestures and gentle upper-body movement, feet planted in the same spot, do not walk forward, do not step closer to camera, stay in the same position...`
- Camera moves can work (example: slow pan left/right and return), but strong “no walking forward” constraints help.

---

## 10) Troubleshooting

## GUI won’t open
- Run `D:\mv_work\gui.bat`
- Check `http://127.0.0.1:8765/`
- If port is busy, stop old process or change setup

## “Send to MV Sync” button missing in Music Maker
- Music Maker must be the modified local copy (`musicvideo` 0.9.2)
- Sapphire may need restart / hard refresh
- Stock Music Maker reinstall removes the local button patch

## Button opens page but server doesn’t start
- `mvsync` plugin must be loaded in Sapphire
- unsigned/tampered local plugins must be allowed
- `D:\mv_work\gui.bat` must exist

## Render fails immediately
- Check ComfyUI is running (`http://127.0.0.1:8188`)
- Check ffmpeg in PATH
- Check models/nodes referenced by `frizzy_api.json` exist in ComfyUI
- Check output names don’t conflict with stale artifacts (script now cleans same-name clip artifacts before render)

## OOM / VRAM errors
- Reduce chunk length (try 20–30s)
- Keep resolution/aspect at known-good setting (`16:9`, ~0.9 MP / 1280x704 path)
- Avoid other GPU-heavy jobs while rendering

## Audio drifts out of sync
- Do not use overlap `xfade` join method
- Use the current duration-preserving fade join + final mux to original song

---

## 11) Files you should keep backed up

Minimum:
- `D:\mv_work\` (app + workflow json + guide)
- `D:\mv_work\plugin_backups\mv_plugins_bundle_local_2026-03-13.zip`

Also useful:
- ComfyUI model/workflow files used by Frizzy LTX 2.5
- Sapphire plugin folders (if not using the bundle)

---

## 12) Quick command reference

### Start GUI
```bat
D:\mv_work\gui.bat
```

### Setup env/checks
```bat
D:\mv_work\setup_mv_work.bat
```

### CLI render (example)
```bat
D:\mv_work\make_synced_mv.bat "D:\path\still.png" "D:\path\song.flac" "D:\mv_work\output" 30
```

---

## 13) Current local status (this setup)

- Music Maker modified plugin: `musicvideo 0.9.2`
- MV launcher plugin: `mvsync 1.0.0`
- MV installer plugin: `mvwork_installer 1.0.1`
- Working renderer: `D:\mv_work\make_synced_mv.py`
- Working workflow JSON: `D:\mv_work\frizzy_api.json`
- GUI: `D:\mv_work\gui.py` / `gui.bat` (port 8765)
- Recommended chunk/fade: `30s / 0.8s` (tested good default)

