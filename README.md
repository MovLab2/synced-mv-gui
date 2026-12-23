# Synced MV GUI

A small standalone Windows app that turns **1 still image + 1 song** into a **synced music video** using [ComfyUI](https://github.com/comfyanonymous/ComfyUI) and the LTX-2.5 audio-latent video workflow ("Frizzy" workflow). It is the companion tool for the **Sapphire Music Maker** plugin, but it works with any files Music Maker (or anything else) has produced.

The app is a local web GUI on `http://127.0.0.1:8765/`. It lists your songs and stills, lets you pick one of each, then renders the video in chunks through ComfyUI, crossfades the chunks together, and muxes the full song on top — all with **Python standard library only** (no pip installs required).

## What it does

1. **Scans** the folders Music Maker writes to: songs (`output/musicvideo`), stills (`output/mvmaker`), and Music Maker project folders.
2. You pick **1 still + 1 song** in the browser GUI (or use the `Make Synced MV (Pick).bat` CLI picker).
3. `make_synced_mv.py` sends the Frizzy LTX-2.5 workflow to ComfyUI (`http://127.0.0.1:8188`), generating ~30 s image-to-video clips with lip-sync driven by an audio latent.
4. **ffmpeg** crossfades and concatenates the clips, then muxes the full song (AAC 192k) onto the final video.
5. Finished videos land in the app's `output\` folder.

## Requirements

| What | Notes |
|---|---|
| Windows 10/11 | The app and installer are Windows-only. |
| Python 3.10+ | Standard library only — no packages to install. |
| ffmpeg + ffprobe on PATH | `winget install Gyan.FFmpeg` |
| ComfyUI running on `http://127.0.0.1:8188` | ComfyUI Desktop works out of the box. |
| LTX-2.5 models (see below) | Already in your ComfyUI models folders if you run the Frizzy workflow. |

**No custom nodes required.** Every node type in the bundled `frizzy_api.json` workflow (LTXV*, ComfyMathExpression, ComfySwitchNode, PrimitiveInt, CustomCombo, ResolutionSelector, RTDETR_detect, SDPoseKeypointExtractor, VSR nodes, etc.) ships with recent ComfyUI core (`comfy_extras`). A current ComfyUI Desktop install is enough.

## Models

The workflow loads these files (subfolder = where ComfyUI expects them under `ComfyUI-Shared\models`):

| File | Folder |
|---|---|
| `ltx-2.5-22b-distilled-transformer-nvfp4.safetensors` | `diffusion_models` |
| `ltx-2.5-video-vae-bf16.safetensors` | `vae` |
| `ltx-2.5-audio-vae-bf16.safetensors` | `vae` |
| `gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors` | `clip` |
| `ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors` | `latent_upscale_models` |
| `ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors` | `loras` |
| `ltx-2.5-22b-lora-cinemagraph-0.9.safetensors` | `loras` |
| `ltx-2.5-22b-lora-slow-motion-control-1.0.safetensors` | `loras` |
| `ltx-2.5-22b-lora-layout-to-render-1.0.safetensors` | `loras` |
| `ltx-2.5-22b-lora-ingredients-0.9.safetensors` | `loras` |
| `relayvsr_x2_lightx2v_int8_convrot.safetensors` | `diffusion_models` |
| `relayvsr_flash_vae_x2_fp32.safetensors` | `vae` |
| `sdpose_wholebody_fp16.safetensors` | `checkpoints` |
| `rt_detr_v4-x-hgnet_fp16.safetensors` | `diffusion_models` |

## Install

1. Extract this package anywhere (e.g. `D:\mv_work`).
2. Run **`install.bat`**. It:
   - checks Python / ffmpeg / ComfyUI,
   - copies the app files to your chosen folder (default `D:\mv_work`),
   - writes `mvwork_config.json` with auto-detected paths,
   - creates the **"Synced MV GUI"** desktop shortcut (plus a CLI picker shortcut).
3. Start with the desktop shortcut or `Synced MV GUI.bat` → browser opens `http://127.0.0.1:8765/`.

To remove: run **`uninstall.bat`** (optionally deletes the folder and rendered videos).

## Configuration

Edit `mvwork_config.json` in the install folder (the installer creates it). Every key is optional — unset keys are auto-detected or use defaults:

```json
{
  "comfyui_shared": "D:\\Comfy-Desktop\\ComfyUI-Shared",
  "project_dir": "C:\\Users\\you\\sapphire\\user\\musicvideo",
  "out_dir": "D:\\mv_work\\output",
  "comfy_url": "http://127.0.0.1:8188"
}
```

| Key | Meaning | Default |
|---|---|---|
| `comfyui_shared` | ComfyUI-Shared folder (contains `input`, `output`, `models`) | auto-detected (ComfyUI Desktop locations) |
| `song_dir` | songs from Music Maker | `<comfyui_shared>\output\musicvideo` |
| `still_dir` | stills from Music Maker | `<comfyui_shared>\output\mvmaker` |
| `project_dir` | Music Maker project folders | `~\sapphire\user\musicvideo` |
| `out_dir` | where finished MVs are written | `<app folder>\output` |
| `comfy_url` | ComfyUI server | `http://127.0.0.1:8188` |

Port: the GUI listens on **8765**; set environment variable `MV_GUI_PORT` to change it.

## Usage tips

- **Start ComfyUI before rendering** — the GUI queues work against it; if it is off you will get connection errors in the job log.
- 30 s chunks are the default; on 16 GB VRAM keep it at 30, smaller chunks = more clips = more crossfades but lower memory.
- The GUI only reads paths inside the configured folders (path sandbox) — it will not browse your whole disk.
- `MV_SYNC_COMPLETE_GUIDE.md` and `COMFYUI_WORKFLOW_README.md` contain older/extra notes about the workflow internals.

## Troubleshooting

| Problem | Fix |
|---|---|
| Browser shows nothing / port in use | Set `MV_GUI_PORT=8766` (or another port) and relaunch. |
| `ffmpeg not found` | `winget install Gyan.FFmpeg`, then reopen the terminal/GUI. |
| ComfyUI errors about missing model | Check the model table above against your `models` subfolders. |
| No songs/stills listed | Fix `song_dir` / `still_dir` in `mvwork_config.json`. |
| Job fails instantly | Read the job log in the GUI — it shows the exact ComfyUI/ffmpeg error. |

## License

MIT — see [LICENSE](LICENSE).

---

Companion project: [Sapphire Music Video plugin](https://github.com/MovLab2/sapphire-musicvideo) — the Music Maker plugin that produces the songs and stills this app consumes.