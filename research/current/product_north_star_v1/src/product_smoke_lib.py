from __future__ import annotations
import hashlib,json,mimetypes,os,shutil,struct,subprocess,time,urllib.error,urllib.request,uuid
from pathlib import Path
TRIPO_BASE="https://openapi.tripo3d.ai/v3"
TERMINAL={"failed","cancelled","banned"}

class TripoHTTPError(RuntimeError):
    def __init__(self,status,url,body):
        self.status=int(status);self.url=str(url);self.body=str(body)
        super().__init__(f"HTTP {self.status} {self.url}: {self.body[:1200]}")

def sha256_file(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()

def read_json(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def write_json(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n",encoding="utf-8");os.replace(tmp,p)

def req(c,m):
    if not c: raise RuntimeError(m)

def validate_glb(p):
    p=Path(p);req(p.is_file(),f"GLB missing: {p}");n=p.stat().st_size;req(n>=20,f"GLB too small: {p}")
    magic,ver,decl=struct.unpack("<4sII",p.read_bytes()[:12])
    req(magic==b"glTF",f"GLB magic mismatch: {p}");req(ver==2,f"GLB version {ver} != 2");req(decl==n,f"GLB length {decl}!={n}")
    return {"path":str(p.resolve()),"bytes":n,"sha256":sha256_file(p),"glb_version":ver}

def link_or_copy(src,dst):
    src,dst=Path(src),Path(dst);req(src.is_file(),f"source missing: {src}");dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():
        req(sha256_file(src)==sha256_file(dst),f"destination differs: {dst}");return "REUSED_EXISTING"
    try: os.link(src,dst);return "HARDLINK"
    except OSError: shutil.copy2(src,dst);return "COPY"

def resolve_baseline(case,lane,views):
    src=Path(case["source_path"]);req(src.is_file(),f"source missing: {src}");req(sha256_file(src)==case["source_sha256"],"source SHA mismatch")
    evp=Path(case["baseline_evidence_path"]);req(evp.is_file(),f"baseline evidence missing: {evp}");ev=read_json(evp)
    req(ev.get("status")=="SUCCESS","baseline evidence not SUCCESS");req(ev.get("input_sha256")==case["source_sha256"],"baseline input SHA mismatch")
    art=Path(ev.get("artifact_path",""));req(art.is_file(),f"baseline GLB missing: {art}");req(sha256_file(art)==ev.get("artifact_sha256"),"baseline GLB SHA mismatch")
    validate_glb(art);lane=Path(lane);lane.mkdir(parents=True,exist_ok=True);out=lane/"asset.glb";mode=link_or_copy(art,out);v=validate_glb(out)
    render=None
    for rr in case.get("baseline_render_roots",[]):
        c=Path(rr)/case["case_id"]
        if c.is_dir() and all((c/f"{x}.png").is_file() for x in views): render=c;break
    previews=[]
    if render:
        for x in views:
            d=lane/"previews"/f"{x}.png";link_or_copy(render/f"{x}.png",d);previews.append(str(d.resolve()))
    m={"case_id":case["case_id"],"cohort":case["cohort"],"lane":"historical_triposr","status":"SUCCESS","reuse":True,
       "source_path":str(src.resolve()),"source_sha256":case["source_sha256"],"baseline_evidence_path":str(evp.resolve()),
       "source_artifact_path":str(art.resolve()),"asset_path":v["path"],"asset_sha256":v["sha256"],"asset_bytes":v["bytes"],
       "materialization":mode,"preview_paths":previews,"standardized_render_reused":bool(previews)}
    write_json(lane/"manifest.json",m);return m

class Tripo:
    def __init__(self,key,base=TRIPO_BASE,timeout=120):
        req(bool(key.strip()),"TRIPO_API_KEY is empty");self.key=key.strip();self.base=base.rstrip("/");self.timeout=timeout
    def raw(self,method,path,body=None,ctype=None,auth=True):
        url=path if path.startswith("http") else self.base+path;h={"User-Agent":"Image2Asset-ProductNS/1.0"}
        if auth:h["Authorization"]="Bearer "+self.key
        if ctype:h["Content-Type"]=ctype
        q=urllib.request.Request(url,data=body,method=method,headers=h)
        try:
            with urllib.request.urlopen(q,timeout=self.timeout) as r:return r.read()
        except urllib.error.HTTPError as e:
            body=e.read().decode("utf-8","replace")
            raise TripoHTTPError(e.code,url,body) from e
    def js(self,method,path,payload=None):
        b=None;ct=None
        if payload is not None:b=json.dumps(payload,separators=(",",":")).encode();ct="application/json"
        o=json.loads(self.raw(method,path,b,ct).decode());req(o.get("code")==0,f"Tripo API error: {o}");d=o.get("data");req(isinstance(d,dict),f"Tripo data missing: {o}");return d
    def balance(self): return self.js("GET","/account/balance")
    def upload(self,p):
        p=Path(p);req(p.is_file(),f"upload missing: {p}");req(p.stat().st_size<=20*1024*1024,"image exceeds 20 MB")
        bd="----I2A"+uuid.uuid4().hex;ct=mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        pre=(f"--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{p.name}\"\r\nContent-Type: {ct}\r\n\r\n").encode()
        body=pre+p.read_bytes()+f"\r\n--{bd}--\r\n".encode();o=json.loads(self.raw("POST","/files",body,f"multipart/form-data; boundary={bd}").decode())
        req(o.get("code")==0,f"Tripo upload error: {o}");t=o.get("data",{}).get("file_token");req(isinstance(t,str) and t.startswith("file_"),"file_token missing");return t
    def create(self,token,model,with_texture=False):
        payload={"input":token,"model":model,"texture":bool(with_texture),"pbr":bool(with_texture)}
        d=self.js("POST","/generation/image-to-model",payload);t=d.get("task_id");req(isinstance(t,str) and t.startswith("task_"),"task_id missing");return t
    def task(self,t): return self.js("GET","/tasks/"+t)
    def download(self,url,out):
        out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(self.raw("GET",url,auth=False))

def existing_tripo(lane,model,sha):
    lane=Path(lane);mp=lane/"manifest.json";asset=lane/"asset.glb"
    if not(mp.is_file() and asset.is_file()):return None
    try:
        m=read_json(mp)
        if m.get("status")!="SUCCESS" or m.get("provider")!="tripo" or m.get("model")!=model or m.get("source_sha256")!=sha:return None
        return m if validate_glb(asset)["sha256"]==m.get("asset_sha256") else None
    except Exception:return None

def generate_tripo(case,lane,key,model,poll=5,timeout=1800,base=TRIPO_BASE,with_texture=False):
    src=Path(case["source_path"]);req(src.is_file(),f"source missing: {src}");sha=sha256_file(src);req(sha==case["source_sha256"],"source SHA mismatch")
    lane=Path(lane);lane.mkdir(parents=True,exist_ok=True);old=existing_tripo(lane,model,sha)
    if old:return old
    cli=Tripo(key,base);sp=lane/"provider_state.json";s=read_json(sp) if sp.is_file() else {};status=str(s.get("status","")).lower()
    if status in TERMINAL:raise RuntimeError(f"prior provider task terminal {status}; automatic regeneration forbidden")
    task=s.get("task_id");started=float(s.get("started_unix",time.time()))
    if not task and status=="create_pending":
        legacy_alias=(s.get("model")=="tripo-v3.1" and model=="v3.1-20260211" and bool(s.get("file_token")))
        if legacy_alias:
            s["status"]="CREATE_REJECTED";s["recovery_reason"]="known invalid legacy model alias tripo-v3.1 returned HTTP 400 before task creation";s["model"]=model;write_json(sp,s);status="create_rejected"
        else:
            raise RuntimeError("uncertain task creation; refusing duplicate generation")
    if not task:
        tok=s.get("file_token")
        if not tok:
            tok=cli.upload(src);s={"status":"UPLOADED","case_id":case["case_id"],"source_sha256":sha,"model":model,"file_token":tok,"started_unix":started};write_json(sp,s)
        s["status"]="CREATE_PENDING";s["model"]=model;write_json(sp,s)
        try:
            task=cli.create(tok,model,with_texture=with_texture)
        except TripoHTTPError as e:
            if 400<=e.status<500:
                s["status"]="CREATE_REJECTED";s["create_http_status"]=e.status;s["create_error"]=e.body[:2000];write_json(sp,s)
            raise
        s["task_id"]=task;s["status"]="TASK_CREATED";write_json(sp,s)
    deadline=time.time()+timeout
    while time.time()<deadline:
        t=cli.task(task);status=str(t.get("status","")).lower();s.update(status=status,task_id=task,progress=t.get("progress"),last_poll_unix=time.time());write_json(sp,s)
        print(f"[tripo] {case['case_id']} status={status} progress={t.get('progress',0)}",flush=True)
        if status=="success":break
        if status in TERMINAL:raise RuntimeError(f"Tripo task {task} ended {status}: {t.get('error_message')}")
        time.sleep(poll)
    else:raise RuntimeError(f"Tripo task timeout; rerun resumes same task_id={task}")
    out=t.get("output") or {};url=out.get("model_url");req(isinstance(url,str) and url.startswith("http"),"success missing model_url")
    asset=lane/"asset.glb";cli.download(url,asset);v=validate_glb(asset);preview=None;pu=out.get("rendered_image_url")
    if isinstance(pu,str) and pu.startswith("http"):
        try:preview=lane/"provider_preview.png";cli.download(pu,preview)
        except Exception:preview=None
    m={"case_id":case["case_id"],"cohort":case["cohort"],"lane":"tripo_v3","provider":"tripo","model":model,"with_texture":bool(with_texture),"status":"SUCCESS",
       "source_path":str(src.resolve()),"source_sha256":sha,"task_id":task,"credits_consumed":t.get("credits_consumed"),
       "provider_created_at":t.get("created_at"),"provider_completed_at":t.get("completed_at"),"latency_seconds_local":time.time()-started,
       "asset_path":v["path"],"asset_sha256":v["sha256"],"asset_bytes":v["bytes"],"provider_preview_path":str(preview.resolve()) if preview else None,
       "one_canonical_output_only":True}
    write_json(lane/"provider_task_final.json",t);write_json(lane/"manifest.json",m);s["status"]="SUCCESS";s["asset_sha256"]=v["sha256"];write_json(sp,s);return m

def render_standard(asset,cid,out,blender,renderer):
    validate_glb(asset);out=Path(out);case=out/cid
    exp=[case/f"d{x:+d}{y:+d}{z:+d}.png" for x in(-1,0,1) for y in(-1,0,1) for z in(-1,0,1) if(x,y,z)!=(0,0,0)]
    if all(p.is_file() for p in exp):return [str(p.resolve()) for p in exp]
    req(Path(blender).is_file(),f"Blender missing: {blender}");req(Path(renderer).is_file(),f"renderer missing: {renderer}")
    if case.exists():shutil.rmtree(case)
    mf=out.parent/f"{cid}_render_manifest.json";write_json(mf,[{"review_id":cid,"case_id":cid,"glb":str(Path(asset).resolve())}])
    q=subprocess.run([str(Path(blender).resolve()),"--background","--python",str(Path(renderer).resolve()),"--","--manifest",str(mf.resolve()),"--out-dir",str(out.resolve())],capture_output=True,text=True,timeout=1800)
    if q.returncode:raise RuntimeError(f"Blender render failed rc={q.returncode}\n{q.stdout[-2000:]}\n{q.stderr[-2000:]}")
    req(all(p.is_file() for p in exp),f"render incomplete: {cid}");return [str(p.resolve()) for p in exp]

def pick_previews(paths,views):
    d={Path(p).stem:p for p in paths};return[d[v] for v in views if v in d]