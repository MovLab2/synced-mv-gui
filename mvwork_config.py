"""Shared path configuration for Synced MV GUI.

All scripts in this folder (gui.py, make_synced_mv.py, pick_and_make_mv.py)
read their paths from here. Settings come from mvwork_config.json next to
this file (written by install.bat); anything not set there falls back to
auto-detection or a sensible default.

Keys understood in mvwork_config.json (all optional):
  comfyui_shared  - path to the ComfyUI-Shared folder (auto-detected if unset)
  song_dir        - where Music Maker writes songs   (default: <shared>/output/musicvideo)
  still_dir       - where Music Maker writes stills  (default: <shared>/output/mvmaker)
  project_dir     - Music Maker projects folder      (default: ~/sapphire/user/musicvideo)
  out_dir         - where rendered MVs go            (default: <this folder>/output)
  comfy_url       - ComfyUI server URL               (default: http://127.0.0.1:8188)
"""
import json
import os

_DIR = os.path.dirname(os.path.abspath(__file__))

_CANDIDATE_SHARED = [
    r"D:\Comfy-Desktop\ComfyUI-Shared",
    os.path.expandvars(r"%LOCALAPPDATA%\ComfyUI-Shared"),
    os.path.expandvars(r"%APPDATA%\ComfyUI-Shared"),
    os.path.expandvars(r"%LOCALAPPDATA%\Comfy-Desktop\ComfyUI-Shared"),
]


def _detect_shared():
    for c in _CANDIDATE_SHARED:
        if os.path.isdir(c):
            return c
    return _CANDIDATE_SHARED[0]


def load():
    cfg = {}
    p = os.path.join(_DIR, "mvwork_config.json")
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            pass
    shared = cfg.get("comfyui_shared") or _detect_shared()
    project = cfg.get("project_dir") or os.path.join(
        os.path.expanduser("~"), "sapphire", "user", "musicvideo")
    out = cfg.get("out_dir") or os.path.join(_DIR, "output")
    comfy = cfg.get("comfy_url") or "http://127.0.0.1:8188"
    return {
        "app_dir": _DIR,
        "comfyui_shared": shared,
        "song_dir": cfg.get("song_dir") or os.path.join(shared, "output", "musicvideo"),
        "still_dir": cfg.get("still_dir") or os.path.join(shared, "output", "mvmaker"),
        "input_dir": os.path.join(shared, "input"),
        "video_out_dir": os.path.join(shared, "output", "video"),
        "project_dir": project,
        "out_dir": out,
        "comfy_url": comfy,
    }