import os, glob, subprocess as sp, sys, re

from mvwork_config import load as _load_config
_cfg = _load_config()

SONG_DIR = _cfg["song_dir"]
STILL_DIR = _cfg["still_dir"]
PROJECT_DIR = _cfg["project_dir"]
MAKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_synced_mv.py")

def recent(pattern, n=12):
    files = glob.glob(pattern)
    files.sort(key=os.path.getmtime, reverse=True)
    return files[:n]

def read_project_title(folder):
    y = os.path.join(folder, "video.yaml")
    if os.path.exists(y):
        try:
            for line in open(y, encoding="utf-8", errors="ignore"):
                m = re.match(r"^title:\s*(.+)\s*$", line)
                if m:
                    return m.group(1).strip().strip('"\'')
        except Exception:
            pass
    return os.path.basename(folder)

def list_projects():
    if not os.path.isdir(PROJECT_DIR):
        return []
    items = []
    for name in os.listdir(PROJECT_DIR):
        p = os.path.join(PROJECT_DIR, name)
        if os.path.isdir(p):
            items.append(p)
    items.sort(key=os.path.getmtime, reverse=True)
    return items[:20]

def pick(prompt, items, show_title=None):
    for i, p in enumerate(items, 1):
        size = os.path.getsize(p) if os.path.isfile(p) else 0
        label = os.path.basename(p)
        extra = f"   ({size/1024/1024:.2f} MB)" if os.path.isfile(p) else ""
        title = show_title(p) if show_title else None
        if title and title != label:
            print(f"  {i:2d}. {label}{extra}")
            print(f"      Title: {title}")
        else:
            print(f"  {i:2d}. {label}{extra}")
        print(f"      {p}")
    print("   0. Paste a custom path")
    while True:
        v = input(prompt).strip()
        if v == "0":
            p = input("Path: ").strip().strip('"')
            if os.path.exists(p): return p
            print("Not found.")
            continue
        try:
            idx = int(v)
            if 1 <= idx <= len(items):
                return items[idx-1]
        except Exception:
            pass
        if os.path.exists(v.strip('"')):
            return v.strip('"')
        print("Invalid choice.")

def main():
    print("=== Music Maker -> Synced MV (hybrid) ===")
    print()

    projects = list_projects()
    selected_project = None
    if projects:
        print("Recent Music Maker projects:")
        for i, p in enumerate(projects[:15], 1):
            title = read_project_title(p)
            print(f"  {i:2d}. {os.path.basename(p)}")
            print(f"      Title: {title}")
            print(f"      {p}")
        print("   0. Skip project selection")
        while True:
            v = input("Select project # (or 0 to skip): ").strip()
            if v == "0" or v == "":
                break
            try:
                idx = int(v)
                if 1 <= idx <= min(len(projects),15):
                    selected_project = projects[idx-1]
                    print(f"Selected project: {read_project_title(selected_project)}")
                    print()
                    break
            except Exception:
                pass
            print("Invalid choice.")

    songs = recent(os.path.join(SONG_DIR, "song_*.flac")) + recent(os.path.join(SONG_DIR, "song_*.mp3")) + recent(os.path.join(SONG_DIR, "*.wav"))
    seen=set(); songs2=[]
    for s in songs:
        if s.lower() not in seen:
            seen.add(s.lower()); songs2.append(s)
    songs=songs2[:15]
    stills = recent(os.path.join(STILL_DIR, "still_*.png"))[:25]

    if not songs:
        print("No songs found in", SONG_DIR)
    if not stills:
        print("No stills found in", STILL_DIR)
    if not songs or not stills:
        sys.exit(1)

    print("Recent songs:")
    song = pick("Select song #: ", songs)
    print()
    print("Recent stills:")
    still = pick("Select still #: ", stills)

    print()
    print("Selected:")
    if selected_project:
        print("  Project:", read_project_title(selected_project))
        print("  Project folder:", selected_project)
    print("  Song :", song)
    print("  Still:", still)
    print()

    try:
        os.startfile(still)
    except Exception as e:
        print("Could not open still:", e)
    try:
        os.startfile(song)
    except Exception as e:
        print("Could not open song:", e)

    print("Opened still + song for audit.")
    ans = input("Proceed to make synced MV? (yes/no): ").strip().lower()
    if ans not in ("y","yes"):
        print("Canceled.")
        return

    default_name = os.path.basename(selected_project) if selected_project else "synced_mv"
    name = input(f"Output name (default: {default_name}): ").strip() or default_name
    chunk = input("Chunk seconds (default 30): ").strip() or "30"
    outdir = input(f"Output dir (default {_cfg['out_dir']}): ").strip() or _cfg["out_dir"]

    cmd = [sys.executable, MAKER, "--image", still, "--audio", song, "--outdir", outdir, "--chunk", str(chunk), "--name", name]
    print()
    print("Running:", " ".join(cmd))
    raise SystemExit(sp.call(cmd))

if __name__ == "__main__":
    main()
