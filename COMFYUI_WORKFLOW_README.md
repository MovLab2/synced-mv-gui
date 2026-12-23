# ComfyUI Setup for Synced LTX 2.5 Workflow

This README covers the ComfyUI side for the `synced_ltx25_workflow_api.json` / `frizzy_api.json` workflow used by the Music Maker synced workflow and MV Sync app.

## What this workflow does
- LTX 2.5 **Image-to-Video (first frame)** using a still image
- Uses **source audio** to create an audio latent (audio-driven motion/lips)
- Outputs a video clip that is then joined/muxed by the scripts

It is **audio-latent driven** and follows the song closely (lip/motion sync looks word-by-word in our tests; we couldn't see any difference).

## 1) Install ComfyUI + required custom nodes
You need a working ComfyUI install and the custom nodes that provide the LTX/LTXV nodes used by this workflow, including:
- `LTXVImgToVideoInplace`
- `LTXVConditioning`
- `LTXVDualCFGGuider`
- `LTXVEmptyLatentAudio`
- `LTXVSeparateAVLatent`
- `LTXVConcatAVLatent`
- `LTXVPreprocess`
- `EmptyLTXVLatentVideo`
- `LTXVLatentUpsampler`
- `LTXVAudioVAEDecode`
- `LTXVBaseSampler` / `SamplerCustomAdvanced` flow used by the workflow
- `VHS_LoadVideo` / `VHS_VideoCombine` (Video Helper Suite nodes)

If ComfyUI shows "missing node type" when loading the workflow, install the node pack that provides that node, then restart ComfyUI.

## 2) Get the workflow JSON
Use the included workflow JSON:
- `workflow/synced_ltx25_workflow_api.json` (bundle copy)
- or `D:\mv_work\frizzy_api.json` (working local copy)

In Music Maker, set **Video workflow** to the full path of this JSON.
For MV Sync (`D:\mv_work`), the script uses `frizzy_api.json` by default.

## 3) Download required model files (names must match)
Place files in your ComfyUI model folders (folder names may vary slightly by install, but use the matching ComfyUI model type).

### Core (required for this synced I2V setup)
- `diffusion_models/ltx-2.5-22b-distilled-transformer-nvfp4.safetensors`  (main LTX 2.5 transformer)
- `text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors` (Gemma text encoder, loader type `ltxv`)
- `vae/ltx-2.5-video-vae-bf16.safetensors`
- `vae/ltx-2.5-audio-vae-bf16.safetensors`
- `latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors`

### Also referenced by this workflow JSON (install to avoid missing-model errors)
- `diffusion_models/rt_detr_v4-x-hgnet_fp16.safetensors`
- `diffusion_models/relayvsr_x2_lightx2v_int8_convrot.safetensors`
- `vae/relayvsr_flash_vae_x2_fp32.safetensors`
- `checkpoints/sdpose_wholebody_fp16.safetensors`
- `loras/ltx-2.5-22b-lora-cinemagraph-0.9.safetensors`
- `loras/ltx-2.5-22b-lora-slow-motion-control-1.0.safetensors`
- `loras/ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors`
- `loras/ltx-2.5-22b-ic-lora-ingredients-0.9.safetensors`
- `loras/ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors`

## 4) Important workflow wiring (already set in the JSON)
These are the key settings/nodes used by the working sync setup:
- `168:98` (LTXVImgToVideoInplace): `choice = "I2V (first frame)"`, `index = 1`
- `168:164:22` (LTXVEmptyLatentAudio): `audio_latent` connected from `168:166:113` (Set VAE Decoder)
- `168:164:41` (VHS_VideoCombine): `audio` connected from `168:166:110` (Set Video/audio source)
- Chunking: 30s clips recommended on 16GB VRAM (40s may OOM on `SamplerCustomAdvanced` / node `168:164:37`)

## 5) Quick test
1. Start ComfyUI (`http://127.0.0.1:8188`).
2. Load/run the workflow in ComfyUI once to confirm no missing nodes/models.
3. In Music Maker, select the workflow JSON path and render a short test.
4. If it fails, check ComfyUI console for the exact missing node/model filename.

## Notes
- Some LTX/Gemma model downloads may be gated; get them from the official sources you have access to.
- If ComfyUI uses different folder names, place each file in the folder type matching its loader.
- The workflow JSON is the source of truth for exact filenames.

