import json, os, glob, subprocess as sp, threading, time, uuid, urllib.parse, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from mvwork_config import load as _load_config
_cfg = _load_config()

APP_DIR = _cfg["app_dir"]
SONG_DIR = _cfg["song_dir"]
STILL_DIR = _cfg["still_dir"]
PROJECT_DIR = _cfg["project_dir"]
MAKER = os.path.join(APP_DIR, "make_synced_mv.py")
OUT_DIR = _cfg["out_dir"]
ALLOWED_ROOTS = [os.path.abspath(p) for p in [SONG_DIR, STILL_DIR, PROJECT_DIR, OUT_DIR, APP_DIR, os.path.join(_cfg["comfyui_shared"], "output")]]

JOBS = {}
JOBS_LOCK = threading.Lock()

def allowed_path(path):
    try:
        p = os.path.abspath(path)
    except Exception:
        return None
    for root in ALLOWED_ROOTS:
        if p.lower() == root.lower() or p.lower().startswith(root.lower() + os.sep):
            return p
    return None

def list_files(patterns, limit=60):
    files=[]
    for pat in patterns:
        files.extend(glob.glob(pat))
    files = [f for f in files if os.path.isfile(f)]
    files.sort(key=os.path.getmtime, reverse=True)
    out=[]
    seen=set()
    for f in files:
        k=f.lower()
        if k in seen: continue
        seen.add(k)
        out.append({"name": os.path.basename(f), "path": f, "mtime": os.path.getmtime(f), "size": os.path.getsize(f)})
        if len(out)>=limit: break
    return out

def read_title(folder):
    y=os.path.join(folder,'video.yaml')
    if os.path.exists(y):
        try:
            for line in open(y,encoding='utf-8',errors='ignore'):
                if line.lower().startswith('title:'):
                    return line.split(':',1)[1].strip().strip('"\'')
        except Exception:
            pass
    return os.path.basename(folder)

def list_projects(limit=30):
    if not os.path.isdir(PROJECT_DIR): return []
    items=[os.path.join(PROJECT_DIR,n) for n in os.listdir(PROJECT_DIR) if os.path.isdir(os.path.join(PROJECT_DIR,n))]
    items.sort(key=os.path.getmtime, reverse=True)
    out=[]
    for p in items[:limit]:
        out.append({"name":os.path.basename(p), "title":read_title(p), "path":p, "mtime":os.path.getmtime(p)})
    return out

def list_outputs(limit=80):
    os.makedirs(OUT_DIR, exist_ok=True)
    files = glob.glob(os.path.join(OUT_DIR, '*.mp4')) + glob.glob(os.path.join(OUT_DIR, 'archive', '*.mp4'))
    files = [f for f in files if os.path.isfile(f)]
    files.sort(key=os.path.getmtime, reverse=True)
    out=[]
    for f in files[:limit]:
        out.append({"name":os.path.basename(f), "path":f, "mtime":os.path.getmtime(f), "size":os.path.getsize(f), "archived": os.path.basename(os.path.dirname(f)).lower()=='archive'})
    return out

def run_job(job_id, image, audio, chunk, name, mode, crossfade=0.0, camera=''):
    def set_status(**kw):
        with JOBS_LOCK:
            JOBS[job_id].update(kw)
    try:
        set_status(status='running', progress='Starting...')
        os.makedirs(OUT_DIR, exist_ok=True)
        cmd=[sys.executable, MAKER, '--image', image, '--audio', audio, '--outdir', OUT_DIR, '--chunk', str(chunk), '--name', name, '--crossfade', str(crossfade)]
        if camera:
            cmd += ['--camera', camera]
        set_status(progress='Running renderer...', cmd=' '.join(cmd))
        proc = sp.Popen(cmd, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, bufsize=1)
        lines=[]
        for line in proc.stdout:
            line=line.rstrip()
            lines.append(line)
            if len(lines)>200: lines=lines[-200:]
            set_status(log='\n'.join(lines[-60:]), progress=line[-200:] if line else JOBS[job_id].get('progress'))
        rc = proc.wait()
        final = os.path.join(OUT_DIR, f"{name}_final.mp4")
        if rc == 0 and os.path.exists(final):
            set_status(status='done', progress='Done', output=final, rc=rc, log='\n'.join(lines[-80:]))
        else:
            set_status(status='error', progress=f'Failed (rc={rc})', rc=rc, output=final if os.path.exists(final) else None, log='\n'.join(lines[-120:]))
    except Exception as e:
        set_status(status='error', progress=str(e), log=str(e))

HTML = r'''<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Synced MV Picker</title>
<style>
  body { font-family: Arial, sans-serif; margin: 0; background:#111; color:#eee; }
  header { padding: 12px 16px; background:#1c1c1c; border-bottom:1px solid #333; }
  .wrap { display:grid; grid-template-columns: 1.1fr 1fr 1.1fr; gap:12px; padding:12px; }
  .panel { background:#1a1a1a; border:1px solid #333; border-radius:8px; min-height: 75vh; display:flex; flex-direction:column; }
  .panel h2 { margin:0; padding:10px 12px; font-size:16px; border-bottom:1px solid #333; }
  .list { overflow:auto; padding:8px; flex:1; }
  .item { border:1px solid #333; border-radius:6px; padding:8px; margin-bottom:8px; cursor:pointer; background:#151515; }
  .item:hover { border-color:#666; }
  .item.selected { border-color:#7cc7ff; background:#102030; }
  .name { font-size:13px; font-weight:bold; word-break:break-word; }
  .meta { font-size:11px; color:#aaa; word-break:break-word; margin-top:4px; }
  .center { padding:12px; overflow:auto; }
  .preview img { max-width:100%; max-height:38vh; border-radius:6px; border:1px solid #333; background:#000; }
  audio, video { width:100%; margin-top:8px; }
  .row { margin-bottom:10px; }
  label { display:block; font-size:12px; color:#bbb; margin-bottom:4px; }
  input, select, button { width:100%; padding:8px; border-radius:6px; border:1px solid #444; background:#0f0f0f; color:#eee; box-sizing:border-box; }
  button { cursor:pointer; background:#1f5f99; border-color:#2f7fc2; font-weight:bold; }
  button:hover { background:#2a73b5; }
  .small { font-size:12px; color:#bbb; }
  pre { white-space:pre-wrap; word-break:break-word; background:#0b0b0b; padding:8px; border-radius:6px; border:1px solid #333; max-height:22vh; overflow:auto; }
  .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
</style>
</head>
<body>
<header>
  <div style="font-size:18px;font-weight:bold;">Music Maker → Synced MV (Hybrid)</div>
  <div class="small">Pick a still (left) + song (right), audit, then render. Uses the same-still audio-synced method.</div>
</header>
<div class="wrap">
  <div class="panel">
    <h2>Stills</h2>
    <div style="padding:8px;border-bottom:1px solid #333;display:grid;gap:6px;">
      <input id="stillFilter" placeholder="Filter stills..." />
      <select id="stillSource"><option value="all">All sources</option><option value="mvmaker">mvmaker</option><option value="musicvideo">musicvideo</option><option value="project">project folders</option></select>
    </div>
    <div class="list" id="stills"></div>
  </div>
  <div class="panel">
    <h2>Selection / Result</h2>
    <div class="center">
      <div class="row"><label>Selected still</label><div id="selStill" class="small">None</div></div>
      <div class="row preview"><img id="stillImg" src="" alt="" /></div>
      <div class="row"><label>Selected song</label><div id="selSong" class="small">None</div></div>
      <div class="row"><audio id="songPlayer" controls src=""></audio></div>
      <div class="grid2">
        <div class="row"><label>Chunk seconds</label><input id="chunk" value="30" /></div>
        <div class="row"><label>Output name</label><input id="name" value="synced_mv" /></div>
      </div>
      <div class="row"><label>Fade at clip joins seconds (0 = off)</label><input id="crossfade" value="0.5" /></div>
      <div class="row"><label>Camera / motion (optional)</label><input id="camera" placeholder="e.g. slow pan left, gentle camera drift, static locked-off" /></div>
      <div class="row"><button id="makeBtn">Make Synced Video</button></div>
      <div class="row small" id="status">Idle</div>
      <div class="row"><label>Result</label><video id="resultVideo" controls src=""></video></div>
      <div class="row" style="display:flex;gap:8px;align-items:center;">
        <label style="margin:0;flex:1;">Saved outputs</label>
        <button id="refreshOutBtn" style="width:auto;padding:6px 10px;">Refresh</button>
      </div>
      <div id="outputs" style="max-height:22vh;overflow:auto;border:1px solid #333;border-radius:6px;padding:6px;background:#0b0b0b;margin-bottom:10px;"></div>
      <pre id="log"></pre>
    </div>
  </div>
  <div class="panel">
    <h2>Songs</h2>
    <div style="padding:8px;border-bottom:1px solid #333;display:grid;gap:6px;">
      <input id="songFilter" placeholder="Filter songs..." />
    </div>
    <div class="list" id="songs"></div>
  </div>
</div>
<script>
let stills=[], songs=[], selectedStill=null, selectedSong=null, currentJob=null;
function esc(s){ return (s||'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'); }
function mediaUrl(p){ return '/media?path=' + encodeURIComponent(p); }
function stillSourceOf(path){
  const p=(path||'').toLowerCase().replaceAll('\\','/');
  if(p.includes('/output/mvmaker/')) return 'mvmaker';
  if(p.includes('/output/musicvideo/')) return 'musicvideo';
  if(p.includes('/sapphire/user/musicvideo/')) return 'project';
  return 'other';
}
function renderStills(){
  const el=document.getElementById('stills'); el.innerHTML='';
  const q=(document.getElementById('stillFilter').value||'').toLowerCase().trim();
  const src=document.getElementById('stillSource').value;
  stills.filter(s=>{
    const hay=(s.name+' '+s.path).toLowerCase();
    if(q && !hay.includes(q)) return false;
    const ss=stillSourceOf(s.path);
    if(src!=='all' && ss!==src) return false;
    return true;
  }).forEach((s,i)=>{
    const d=document.createElement('div'); d.className='item'+(selectedStill&&selectedStill.path===s.path?' selected':'');
    d.innerHTML=`<img loading="lazy" src="${mediaUrl(s.path)}" style="width:100%;max-height:180px;object-fit:contain;background:#000;border-radius:4px;margin-bottom:6px;border:1px solid #333;display:block;" /><div class="name">${esc(s.name)}</div><div class="meta">${esc(s.path)}</div>`;
    d.onclick=()=>{ selectedStill=s; document.getElementById('selStill').textContent=s.path; document.getElementById('stillImg').src=mediaUrl(s.path); renderStills(); };
    el.appendChild(d);
  });
}
function songFolderLabel(path){
  const p=(path||'').replaceAll('\\','/');
  const parts=p.split('/');
  if(parts.length>=2) return parts.slice(0,-1).join('/');
  return path;
}
function songProjectLabel(path){
  const p=(path||'').replaceAll('\\','/').toLowerCase();
  const marker='/sapphire/user/musicvideo/';
  const idx=p.indexOf(marker);
  if(idx>=0){
    const rest=p.slice(idx+marker.length);
    const proj=rest.split('/')[0];
    return proj || '';
  }
  return '';
}
function renderSongs(){
  const el=document.getElementById('songs'); el.innerHTML='';
  const q=((document.getElementById('songFilter') && document.getElementById('songFilter').value) || '').toLowerCase().trim();
  songs.filter(s=>{
    const hay=(s.name+' '+s.path).toLowerCase();
    if(q && !hay.includes(q)) return false;
    return true;
  }).forEach((s,i)=>{
    const d=document.createElement('div'); d.className='item'+(selectedSong&&selectedSong.path===s.path?' selected':'');
    const folder = songFolderLabel(s.path);
    const project = songProjectLabel(s.path);
    const projLine = project ? `<div class="meta"><b>Project:</b> ${esc(project)}</div>` : '';
    d.innerHTML=`<div class="name">${esc(s.name)}</div>${projLine}<div class="meta"><b>Folder:</b> ${esc(folder)}</div><div class="meta" style="opacity:.8">${esc(s.path)}</div>`;
    d.onclick=()=>{ selectedSong=s; document.getElementById('selSong').textContent=s.path; document.getElementById('songPlayer').src=mediaUrl(s.path); renderSongs(); };
    el.appendChild(d);
  });
}
function pickFromQuery() {
  const q = new URLSearchParams(location.search);
  const proj = (q.get('project') || '').toLowerCase().trim();
  const songQ = (q.get('song') || '').toLowerCase().trim();
  const stillQ = (q.get('still') || '').toLowerCase().trim();
  if (proj) {
    const sf = document.getElementById('songFilter'); if (sf && !sf.value) sf.value = proj;
    const stf = document.getElementById('stillFilter'); if (stf && !stf.value) stf.value = proj;
  }
  if (songQ) {
    const m = songs.find(x => (x.path||'').toLowerCase().includes(songQ) || (x.name||'').toLowerCase().includes(songQ));
    if (m) { selectedSong = m; document.getElementById('selSong').textContent = m.path; document.getElementById('songPlayer').src = mediaUrl(m.path); }
  } else if (proj) {
    const m = songs.find(x => (x.path||'').toLowerCase().includes('/'+proj+'/') || (x.path||'').toLowerCase().includes('\\'+proj+'\\') || (x.name||'').toLowerCase().includes(proj));
    if (m) { selectedSong = m; document.getElementById('selSong').textContent = m.path; document.getElementById('songPlayer').src = mediaUrl(m.path); }
    else if (songs.length) { const m2 = songs[0]; selectedSong = m2; document.getElementById('selSong').textContent = m2.path + ' (latest auto-pick)'; document.getElementById('songPlayer').src = mediaUrl(m2.path); }
  }
  if (stillQ) {
    const m = stills.find(x => (x.path||'').toLowerCase().includes(stillQ) || (x.name||'').toLowerCase().includes(stillQ));
    if (m) { selectedStill = m; document.getElementById('selStill').textContent = m.path; document.getElementById('stillPreview').src = mediaUrl(m.path); }
  } else if (proj) {
    const m = stills.find(x => (x.path||'').toLowerCase().includes('/'+proj+'/') || (x.path||'').toLowerCase().includes('\\'+proj+'\\'));
    if (m) { selectedStill = m; document.getElementById('selStill').textContent = m.path; document.getElementById('stillPreview').src = mediaUrl(m.path); }
    else if (stills.length) { const m2 = stills[0]; selectedStill = m2; document.getElementById('selStill').textContent = m2.path + ' (latest auto-pick)'; document.getElementById('stillPreview').src = mediaUrl(m2.path); }
  }
  const nameEl = document.getElementById('name');
  if (proj && nameEl && !nameEl.value) nameEl.value = proj.replace(/[^A-Za-z0-9 _-]+/g,'_');
  renderStills(); renderSongs();
}
async function loadAll(){
  try {
    stills = await (await fetch('/api/stills')).json();
    songs = await (await fetch('/api/songs')).json();
    renderStills(); renderSongs();
  } catch(e) {
    document.getElementById('status').textContent = 'Load error: ' + e;
  }
  try { await loadOutputs(); } catch(e) { console.log('outputs load failed', e); }
  try { pickFromQuery(); } catch(e) { console.log('pickFromQuery failed', e); }
}
async function loadOutputs(){
  const outs = await (await fetch('/api/outputs')).json();
  const el = document.getElementById('outputs'); el.innerHTML='';
  outs.forEach(o=>{
    const d=document.createElement('div');
    d.style.cssText='display:flex;gap:8px;align-items:center;padding:6px 0;border-bottom:1px solid #222;';
    const left=document.createElement('div'); left.style.flex='1';
    left.innerHTML=`<div class="name" style="cursor:pointer;color:${o.archived?'#aaa':'#7cc7ff'}">${esc(o.name)} ${o.archived?'<span class="small">(archived)</span>':''}</div><div class="meta">${esc(o.path)}</div>`;
    left.onclick=()=>{ document.getElementById('resultVideo').src = mediaUrl(o.path); document.getElementById('status').textContent='Loaded: '+o.name; };
    const btn=document.createElement('button'); btn.textContent=o.archived?'Archived':'Archive'; btn.style.width='auto'; btn.style.padding='4px 8px'; btn.disabled=!!o.archived;
    btn.onclick=async (ev)=>{ ev.stopPropagation(); await fetch('/api/archive',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path:o.path})}); loadOutputs(); };
    d.appendChild(left); d.appendChild(btn); el.appendChild(d);
  });
  const rv = document.getElementById('resultVideo');
  if (rv && !rv.getAttribute('src')) {
    const latestFinal = (outs||[]).find(o => /_final\.mp4$/i.test((o.name||o.path||'')));
    if (latestFinal) rv.src = mediaUrl(latestFinal.path);
  }
}
async function pollJob(id){
  const r = await fetch('/api/jobs/'+encodeURIComponent(id));
  const j = await r.json();
  document.getElementById('status').textContent = j.status + ' - ' + (j.progress||'');
  document.getElementById('log').textContent = j.log || '';
  if(j.output){ document.getElementById('resultVideo').src = mediaUrl(j.output); loadOutputs(); }
  if(j.status==='running' || j.status==='queued'){
    setTimeout(()=>pollJob(id), 2000);
  }
}
document.getElementById('makeBtn').onclick = async ()=>{
  if(!selectedStill || !selectedSong){ alert('Pick a still and a song first.'); return; }
  const body = {image:selectedStill.path, audio:selectedSong.path, chunk:parseFloat(document.getElementById('chunk').value||'30'), name:document.getElementById('name').value||'synced_mv', crossfade:parseFloat(document.getElementById('crossfade').value||'0'), camera:document.getElementById('camera').value||''};
  document.getElementById('status').textContent='Starting...';
  document.getElementById('log').textContent='';
  const r = await fetch('/api/jobs', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const j = await r.json();
  if(j.error){ document.getElementById('status').textContent='Error: '+j.error; return; }
  currentJob=j.id; pollJob(currentJob);
};
document.getElementById('stillFilter').oninput = renderStills;
document.getElementById('stillSource').onchange = renderStills;
document.getElementById('songFilter').oninput = renderSongs;
document.getElementById('refreshOutBtn').onclick = loadOutputs;
loadAll();
</script>
</body>
</html>'''

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype='application/json'):
        b = body if isinstance(body,(bytes,bytearray)) else body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path == '/':
            return self._send(200, HTML, 'text/html; charset=utf-8')
        if u.path == '/api/stills':
            patterns = [
                os.path.join(STILL_DIR,'still_*.png'),
                os.path.join(STILL_DIR,'*.png'),
                os.path.join(STILL_DIR,'*.jpg'),
                os.path.join(r"D:\Comfy-Desktop\ComfyUI-Shared\output\musicvideo", '*.png'),
                os.path.join(r"D:\Comfy-Desktop\ComfyUI-Shared\output\musicvideo", '*.jpg'),
                os.path.join(PROJECT_DIR, '*', '*.png'),
                os.path.join(PROJECT_DIR, '*', '*.jpg'),
                os.path.join(PROJECT_DIR, '*', 'thumbnail.*'),
            ]
            return self._send(200, json.dumps(list_files(patterns, limit=120)))
        if u.path == '/api/songs':
            return self._send(200, json.dumps(list_files([os.path.join(SONG_DIR,'song_*.flac'), os.path.join(SONG_DIR,'*.flac'), os.path.join(SONG_DIR,'*.mp3'), os.path.join(SONG_DIR,'*.wav')])))
        if u.path == '/api/projects':
            return self._send(200, json.dumps(list_projects()))
        if u.path == '/api/outputs':
            return self._send(200, json.dumps(list_outputs()))
        if u.path.startswith('/api/jobs/'):
            job_id = u.path.rsplit('/',1)[-1]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job: return self._send(404, json.dumps({'error':'not found'}))
            return self._send(200, json.dumps(job))
        if u.path == '/media':
            path = (qs.get('path') or [''])[0]
            ap = allowed_path(path)
            if not ap or not os.path.exists(ap):
                return self._send(404, 'Not found', 'text/plain')
            ctype = 'application/octet-stream'
            ext = os.path.splitext(ap)[1].lower()
            if ext == '.png': ctype='image/png'
            elif ext in ('.jpg','.jpeg'): ctype='image/jpeg'
            elif ext == '.flac': ctype='audio/flac'
            elif ext == '.mp3': ctype='audio/mpeg'
            elif ext == '.wav': ctype='audio/wav'
            elif ext == '.mp4': ctype='video/mp4'
            data = open(ap,'rb').read()
            return self._send(200, data, ctype)
        return self._send(404, 'Not found', 'text/plain')

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/api/jobs':
            n = int(self.headers.get('Content-Length') or 0)
            body = self.rfile.read(n) if n else b'{}'
            try:
                req = json.loads(body.decode('utf-8'))
            except Exception:
                return self._send(400, json.dumps({'error':'bad json'}))
            image = allowed_path(req.get('image',''))
            audio = allowed_path(req.get('audio',''))
            if not image or not os.path.exists(image): return self._send(400, json.dumps({'error':'invalid image'}))
            if not audio or not os.path.exists(audio): return self._send(400, json.dumps({'error':'invalid audio'}))
            try:
                chunk = float(req.get('chunk') or 30)
            except Exception:
                chunk = 30.0
            chunk = max(5.0, min(60.0, chunk))
            try:
                crossfade = float(req.get('crossfade') or 0.0)
            except Exception:
                crossfade = 0.0
            crossfade = max(0.0, min(5.0, crossfade))
            camera = str(req.get('camera') or '').strip()[:200]
            name = ''.join(c for c in (req.get('name') or 'synced_mv') if c.isalnum() or c in ('_','-','.'))[:60] or 'synced_mv'
            job_id = uuid.uuid4().hex[:10]
            job = {'id':job_id,'status':'queued','progress':'Queued','image':image,'audio':audio,'chunk':chunk,'crossfade':crossfade,'camera':camera,'name':name,'log':'','output':None}
            with JOBS_LOCK:
                JOBS[job_id]=job
            t = threading.Thread(target=run_job, args=(job_id,image,audio,chunk,name,'full',crossfade,camera), daemon=True)
            t.start()
            return self._send(200, json.dumps({'id':job_id}))
        if u.path == '/api/archive':
            n = int(self.headers.get('Content-Length') or 0)
            body = self.rfile.read(n) if n else b'{}'
            try:
                req = json.loads(body.decode('utf-8'))
            except Exception:
                return self._send(400, json.dumps({'error':'bad json'}))
            path = allowed_path(req.get('path',''))
            if not path or not os.path.exists(path):
                return self._send(400, json.dumps({'error':'invalid path'}))
            base = os.path.abspath(OUT_DIR)
            if not path.lower().startswith(base.lower()+os.sep):
                return self._send(400, json.dumps({'error':'only output files can be archived'}))
            archive_dir = os.path.join(OUT_DIR, 'archive')
            os.makedirs(archive_dir, exist_ok=True)
            dst = os.path.join(archive_dir, os.path.basename(path))
            if os.path.abspath(path) != os.path.abspath(dst):
                try:
                    shutil.move(path, dst)
                except Exception as e:
                    return self._send(500, json.dumps({'error':str(e)}))
            return self._send(200, json.dumps({'ok':True, 'path':dst}))
        return self._send(404, 'Not found', 'text/plain')

    def log_message(self, fmt, *args):
        pass

if __name__ == '__main__':
    port = int(os.environ.get('MV_GUI_PORT','8765'))
    server = ThreadingHTTPServer(('127.0.0.1', port), H)
    print(f'MV GUI running at http://127.0.0.1:{port}/')
    print('Press Ctrl+C to stop.')
    server.serve_forever()
