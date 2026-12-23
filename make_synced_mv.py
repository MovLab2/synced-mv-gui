import argparse, json, time, urllib.request, shutil, os, subprocess as sp, sys, glob

from mvwork_config import load as _load_config
_cfg = _load_config()

COMFY = _cfg["comfy_url"]
# Frizzy API workflow (shipped next to this script).
API_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frizzy_api.json")
INPUT_DIR = _cfg["input_dir"]
OUT_VIDEO = _cfg["video_out_dir"]

DEFAULT_PROMPT = (
    "A medium shot of a beautiful woman singing in a simple studio with soft gray background and gentle side lighting. "
    "Natural lip movement in sync with singing, gentle expression, stable camera, smooth lifelike motion, cinematic realistic detail."
)

def song_seconds(path):
    out = sp.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",path], text=True).strip()
    return float(out)

def find_output(prefix, started_after):
    candidates = glob.glob(os.path.join(OUT_VIDEO, prefix + "*.mp4"))
    candidates = [c for c in candidates if os.path.getmtime(c) >= started_after - 5]
    if not candidates:
        return None
    candidates.sort(key=os.path.getmtime)
    return candidates[-1]

def run_prompt(wf):
    data = json.dumps({"prompt": wf}).encode("utf-8")
    req = urllib.request.Request(COMFY+"/prompt", data=data, headers={"Content-Type":"application/json"})
    res = json.loads(urllib.request.urlopen(req).read())
    pid = res["prompt_id"]
    while True:
        try:
            r = json.loads(urllib.request.urlopen(COMFY+"/history/"+pid).read())
        except Exception:
            time.sleep(3); continue
        if pid in r:
            return pid, r[pid]
        time.sleep(3)

def get_duration(path):
    out = sp.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",path], text=True).strip()
    return float(out)

def join_with_crossfade(clips, out_path, crossfade):
    if len(clips) == 1:
        shutil.copyfile(clips[0], out_path)
        return
    inputs = []
    for c in clips:
        inputs += ["-i", c]
    durations = [get_duration(c) for c in clips]
    # Use duration-preserving fade-out/fade-in at boundaries (no overlap) to keep audio sync.
    max_cf = max(0.0, min((d/2.0)-0.1 for d in durations))
    cf = max(0.0, min(float(crossfade), max_cf))
    if cf <= 0:
        listfile = out_path + ".txt"
        with open(listfile,"w",encoding="utf-8") as f:
            for c in clips: f.write(f"file '{c.replace(os.sep,'/')}'\n")
        sp.check_call(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",listfile,"-c","copy",out_path])
        try: os.remove(listfile)
        except Exception: pass
        return
    filters = []
    faded = []
    for i, d in enumerate(durations):
        vf = []
        if i > 0:
            vf.append(f"fade=t=in:st=0:d={cf:.3f}")
        if i < len(durations)-1:
            vf.append(f"fade=t=out:st={max(0.0, d-cf):.3f}:d={cf:.3f}")
        if vf:
            filters.append(f"[{i}:v]{','.join(vf)}[v{i}]")
            faded.append(f"[v{i}]")
        else:
            faded.append(f"[{i}:v]")
    filter_complex = ";".join(filters) + (";" if filters else "") + "".join(faded) + f"concat=n={len(clips)}:v=1:a=0[vout]"
    cmd = ["ffmpeg","-y","-v","error", *inputs, "-filter_complex", filter_complex, "-map", "[vout]", "-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p", out_path]
    sp.check_call(cmd)

def main():
    ap = argparse.ArgumentParser(description="Make synced music video from 1 still + 1 audio track (Frizzy LTX I2V audio-latent).")
    ap.add_argument("--image", required=True, help="Path to still image (png/jpg)")
    ap.add_argument("--audio", required=True, help="Path to song audio (flac/wav/mp3)")
    ap.add_argument("--outdir", default=_cfg["out_dir"], help="Output folder")
    ap.add_argument("--name", default="synced_mv", help="Output base name")
    ap.add_argument("--chunk", type=float, default=30.0, help="Seconds per clip (30 recommended on 16GB)")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT, help="Base visual/singing prompt")
    ap.add_argument("--seed", type=int, default=10000, help="Base seed")
    ap.add_argument("--width_aspect", default="16:9 (Widescreen)")
    ap.add_argument("--megapixels", type=float, default=0.9)
    ap.add_argument("--crossfade", type=float, default=0.0, help="Video crossfade seconds between clips (0=off, e.g. 0.5)")
    ap.add_argument("--camera", default="", help="Optional camera/motion direction appended to prompt")
    args = ap.parse_args()

    image = os.path.abspath(args.image)
    audio = os.path.abspath(args.audio)
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)
    if not os.path.exists(image): raise SystemExit(f"Image not found: {image}")
    if not os.path.exists(audio): raise SystemExit(f"Audio not found: {audio}")
    if not os.path.exists(API_JSON): raise SystemExit(f"Frizzy API workflow not found: {API_JSON}")

    total = song_seconds(audio)
    plan=[]; t=0.0
    while t < total-0.5:
        dur=min(args.chunk,total-t)
        if dur < 2.0: break
        plan.append((t,dur)); t+=dur
    print(f"Song: {audio}")
    print(f"Image: {image}")
    print(f"Duration: {total:.2f}s  Clips: {len(plan)}  Chunk: {args.chunk}s")
    print(f"Output dir: {outdir}")

    # Clean old artifacts for this output name to avoid mixing runs.
    for pat in [f"{args.name}_clip_*.mp4", f"{args.name}_seg_*.flac", f"{args.name}_src_*.mp4", f"{args.name}_list.txt", f"{args.name}_joined.mp4", f"{args.name}_final.mp4", f"{args.name}_joined_fadefix.mp4", f"{args.name}_final_fadefix.mp4"]:
        for fp in glob.glob(os.path.join(outdir, pat)):
            try: os.remove(fp)
            except Exception: pass

    clips=[]
    for i,(start,dur) in enumerate(plan,1):
        dst=os.path.join(outdir,f"{args.name}_clip_{i:02d}.mp4")

        seg=os.path.join(outdir,f"{args.name}_seg_{i:02d}.flac")
        src=os.path.join(outdir,f"{args.name}_src_{i:02d}.mp4")
        img_name=f"sync_{args.name}_still.png"
        shutil.copyfile(image, os.path.join(INPUT_DIR,img_name))
        sp.check_call(["ffmpeg","-y","-v","error","-ss",str(start),"-t",str(dur),"-i",audio,"-c:a","flac",seg])
        sp.check_call(["ffmpeg","-y","-v","error","-loop","1","-framerate","25","-i",image,"-i",seg,
                       "-vf","scale=trunc(iw/2)*2:trunc(ih/2)*2",
                       "-c:v","libx264","-tune","stillimage","-pix_fmt","yuv420p","-r","25","-c:a","aac","-b:a","192k","-shortest",src])
        shutil.copyfile(src, os.path.join(INPUT_DIR, os.path.basename(src)))

        wf = json.load(open(API_JSON, encoding="utf-8"))
        # I2V mode (important: set index too)
        wf["168:98"]["inputs"]["choice"] = "I2V (first frame)"
        wf["168:98"]["inputs"]["index"] = 1
        prompt = args.prompt
        cam = (args.camera or "").strip()
        if cam:
            prompt = prompt.rstrip() + " Camera: " + cam
        wf["168:102"]["inputs"]["value"] = prompt
        wf["168:103"]["inputs"]["value"] = int(round(dur)) if abs(dur-round(dur)) < 0.2 else round(dur,2)
        wf["168:104"]["inputs"]["value"] = int(args.seed) + i
        wf["168:42"]["inputs"]["aspect_ratio"] = args.width_aspect
        wf["168:42"]["inputs"]["megapixels"] = float(args.megapixels)
        # image
        wf["1"]["inputs"]["image"] = img_name
        wf["43"]["inputs"]["image"] = img_name
        # source video (audio source for GetVideoComponents)
        wf["89"]["inputs"]["file"] = os.path.basename(src)
        wf["130"]["inputs"]["file"] = os.path.basename(src)
        # audio-driven latent wiring (the fix)
        wf["168:164:22"]["inputs"]["audio_latent"] = ["168:166:113", 0]
        wf["168:164:41"]["inputs"]["audio"] = ["168:166:110", 0]
        prefix = f"video/{args.name}_{i:02d}"
        wf["2"]["inputs"]["filename_prefix"] = prefix

        print(f"Queueing {i}/{len(plan)} start={start:.2f}s dur={dur:.2f}s")
        started_after = time.time()
        pid, hist = run_prompt(wf)
        status = hist.get("status",{})
        if status.get("status_str") == "error":
            print("ERROR", json.dumps(status)[:2000]); sys.exit(1)
        out=None
        for node_id, node_out in hist.get("outputs", {}).items():
            for key in ("videos","gifs","images"):
                for it in (node_out.get(key) or []):
                    fn=it.get("filename"); sub=it.get("subfolder","" )
                    if fn:
                        out=os.path.join(r"D:\Comfy-Desktop\ComfyUI-Shared\output", sub, fn)
        if not out or not os.path.exists(out):
            out = find_output(f"{args.name}_{i:02d}", started_after)
        if not out or not os.path.exists(out):
            print("NO OUTPUT"); sys.exit(1)
        shutil.copyfile(out,dst)
        clips.append(dst)
        print("DONE", dst)

    joined=os.path.join(outdir,f"{args.name}_joined.mp4")
    crossfade = float(getattr(args, 'crossfade', 0.0) or 0.0)
    if crossfade > 0 and len(clips) > 1:
        print(f"Joining with video crossfade: {crossfade}s")
        join_with_crossfade(clips, joined, crossfade)
        final=os.path.join(outdir,f"{args.name}_final.mp4")
        sp.check_call(["ffmpeg","-y","-v","error","-i",joined,"-i",audio,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-shortest",final])
    else:
        listfile=os.path.join(outdir,f"{args.name}_list.txt")
        with open(listfile,"w",encoding="utf-8") as f:
            for c in clips: f.write(f"file '{c.replace(os.sep,'/')}'\n")
        sp.check_call(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",listfile,"-c","copy",joined])
        final=os.path.join(outdir,f"{args.name}_final.mp4")
        sp.check_call(["ffmpeg","-y","-v","error","-i",joined,"-i",audio,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-shortest",final])
    print("FINAL", final)

if __name__ == "__main__":
    main()
