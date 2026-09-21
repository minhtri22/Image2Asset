from __future__ import annotations
import argparse,hashlib,json,os,shutil,tarfile,urllib.request
from pathlib import Path, PurePosixPath

OBJECTS=[
"051_large_clamp","052_extra_large_clamp","054_softball","055_baseball",
"056_tennis_ball","057_racquetball","058_golf_ball","059_chain",
"061_foam_brick","062_dice"
]
EXPECTED={
"051_large_clamp":632215639,
"052_extra_large_clamp":634199073,
"054_softball":656793009,
"055_baseball":654921973,
"056_tennis_ball":651430233,
"057_racquetball":652713029,
"058_golf_ball":652869828,
"059_chain":636365010,
"061_foam_brick":631243997,
"062_dice":651661648
}
BASE="http://ycb-benchmarks.s3-website-us-east-1.amazonaws.com/data/"
TEMPLATE=BASE+"berkeley/{object}/{object}_berkeley_rgbd.tgz"
VIEWS=[
{"view_id":"v00","camera":"NP1","angle":0},{"view_id":"v02","camera":"NP1","angle":180},
{"view_id":"v04","camera":"NP2","angle":0},{"view_id":"v06","camera":"NP2","angle":180},
{"view_id":"v08","camera":"NP3","angle":0},{"view_id":"v10","camera":"NP3","angle":180},
{"view_id":"v12","camera":"NP4","angle":0},{"view_id":"v14","camera":"NP4","angle":180},
{"view_id":"v16","camera":"NP5","angle":0},{"view_id":"v18","camera":"NP5","angle":180}
]
USER_AGENT="Image2Asset-R2.10-D3-A3-M0/1.0"

def sha256_file(path: Path, chunk=1024*1024):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b=f.read(chunk)
            if not b: break
            h.update(b)
    return h.hexdigest()

def download(obj: str, dst: Path):
    url=TEMPLATE.format(object=obj)
    req=urllib.request.Request(url,headers={"User-Agent":USER_AGENT},method="GET")
    h=hashlib.sha256(); n=0
    with urllib.request.urlopen(req,timeout=120) as r, dst.open("wb") as f:
        status=getattr(r,"status",200)
        if status<200 or status>=300:
            raise RuntimeError(f"{obj}: HTTP {status}")
        while True:
            b=r.read(1024*1024)
            if not b: break
            f.write(b); h.update(b); n+=len(b)
    exp=int(EXPECTED[obj])
    if n!=exp:
        raise RuntimeError(f"{obj}: downloaded bytes {n} != frozen {exp}")
    return {"url":url,"bytes":n,"sha256":h.hexdigest()}

def expected_names():
    out=[]
    for v in VIEWS:
        stem=f"{v['camera']}_{v['angle']}"
        out.append((v,stem+".jpg",False))
        out.append((v,stem+"_mask.pbm",True))
    return out

def resolve_members(tf: tarfile.TarFile,obj: str):
    members=[m for m in tf.getmembers() if m.isfile()]
    selected=[]
    for v,basename,is_mask in expected_names():
        hits=[]
        for m in members:
            p=PurePosixPath(m.name)
            if p.name!=basename: continue
            if obj not in p.parts: continue
            if is_mask and p.parent.name!="masks": continue
            hits.append(m)
        if len(hits)!=1:
            raise RuntimeError(f"{obj} {basename}: expected exactly 1 member, found {len(hits)}")
        selected.append((v,hits[0],is_mask))
    return selected

def safe_copy_member(tf,member,dst):
    src=tf.extractfile(member)
    if src is None:
        raise RuntimeError(f"cannot extract {member.name}")
    dst.parent.mkdir(parents=True,exist_ok=True)
    tmp=dst.with_suffix(dst.suffix+".partial")
    h=hashlib.sha256()
    try:
        with src, tmp.open("wb") as f:
            while True:
                b=src.read(1024*1024)
                if not b: break
                f.write(b); h.update(b)
        os.replace(tmp,dst)
    finally:
        if tmp.exists(): tmp.unlink()
    return h.hexdigest()

def verify_object_evidence(ev_path: Path):
    if not ev_path.exists(): return None
    try:
        ev=json.loads(ev_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if ev.get("stage")!="R2.10-D3-A3-M0" or ev.get("status")!="COMPLETE" or len(ev.get("files",[]))!=20:
        return None
    for q in ev["files"]:
        p=Path(q["destination"])
        if not p.exists() or sha256_file(p)!=q["sha256"]:
            return None
    return ev

def acquire_object(root,tmpdir,evidence_dir,obj):
    ev_path=evidence_dir/f"{obj}.json"
    prior=verify_object_evidence(ev_path)
    if prior is not None:
        prior["resume_verified"]=True
        return prior
    archive=tmpdir/f"{obj}_berkeley_rgbd.tgz"
    if archive.exists(): archive.unlink()
    objroot=root/"raw"/obj/obj
    written=[]
    try:
        arch=download(obj,archive)
        files=[]
        with tarfile.open(archive,"r:gz") as tf:
            for v,m,is_mask in resolve_members(tf,obj):
                stem=f"{v['camera']}_{v['angle']}"
                dst=(objroot/"masks"/(stem+"_mask.pbm")) if is_mask else (objroot/(stem+".jpg"))
                digest=safe_copy_member(tf,m,dst)
                written.append(dst)
                files.append({
                    "view_id":v["view_id"],"camera":v["camera"],"angle":v["angle"],
                    "kind":"mask" if is_mask else "rgb",
                    "archive_member":m.name,"archive_member_size":m.size,
                    "destination":str(dst.resolve()),"sha256":digest
                })
        ev={
            "stage":"R2.10-D3-A3-M0","object_id":obj,"status":"COMPLETE",
            "archive":arch,"files":files,"resume_verified":False
        }
        ev_path.write_text(json.dumps(ev,indent=2)+"\n",encoding="utf-8")
        return ev
    except Exception:
        for p in written:
            try: p.unlink()
            except FileNotFoundError: pass
        if ev_path.exists(): ev_path.unlink()
        raise
    finally:
        if archive.exists(): archive.unlink()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dataset-root",required=True)
    ap.add_argument("--out",default="r2_10_d3_a3_source_acquisition_result.json")
    ap.add_argument("--evidence-dir",default="r2_10_d3_a3_source_object_evidence")
    a=ap.parse_args()
    root=Path(a.dataset_root).resolve(); root.mkdir(parents=True,exist_ok=True)
    tmpdir=root/"acquisition_tmp"/"r2_10_d3_a3_m0"; tmpdir.mkdir(parents=True,exist_ok=True)
    evidence_dir=Path(a.evidence_dir).resolve(); evidence_dir.mkdir(parents=True,exist_ok=True)
    results=[]; error=None
    try:
        for obj in OBJECTS:
            free=shutil.disk_usage(root).free
            if free<=int(EXPECTED[obj]):
                raise RuntimeError(f"{obj}: insufficient free space {free} for archive {EXPECTED[obj]}")
            print(f"=== {obj} ===",flush=True)
            ev=acquire_object(root,tmpdir,evidence_dir,obj); results.append(ev)
            print(f"{obj}: COMPLETE resume={ev.get('resume_verified',False)}",flush=True)
        all_files=[f for ev in results for f in ev["files"]]
        rgb=[f for f in all_files if f["kind"]=="rgb"]
        masks=[f for f in all_files if f["kind"]=="mask"]
        if len(results)!=10 or len(rgb)!=100 or len(masks)!=100:
            raise RuntimeError(f"final count mismatch objects={len(results)} rgb={len(rgb)} masks={len(masks)}")
        for q in all_files:
            p=Path(q["destination"])
            if not p.exists() or sha256_file(p)!=q["sha256"]:
                raise RuntimeError(f"final hash verification failed: {p}")
        leftovers=list(tmpdir.glob("*.tgz"))
        if leftovers:
            raise RuntimeError(f"temporary archives remain: {leftovers}")
        verdict="D3_A3_SELECTIVE_SOURCE_ACQUISITION_PASS"; rc=0
    except Exception as e:
        verdict="D3_A3_SELECTIVE_SOURCE_ACQUISITION_FAIL"; rc=2
        error=f"{type(e).__name__}: {e}"
        print(error,flush=True)
    out={
        "stage":"R2.10-D3-A3-M0","status":"COMPLETE","verdict":verdict,
        "objects":OBJECTS,"frozen_views":VIEWS,"expected_archive_bytes":EXPECTED,
        "completed_objects":[ev["object_id"] for ev in results],
        "object_evidence":results,
        "rgb_count":sum(1 for ev in results for f in ev["files"] if f["kind"]=="rgb"),
        "mask_count":sum(1 for ev in results for f in ev["files"] if f["kind"]=="mask"),
        "temporary_archives_remaining":[str(p) for p in tmpdir.glob("*.tgz")],
        "rgba_generation_performed":False,
        "reconstruction_performed":False,
        "neutral_rendering_performed":False,
        "scoring_performed":False,
        "review_labels_accessed":False,
        "private_mapping_accessed":False,
        "gt_utility_metrics_accessed":False,
        "holdout_accessed":False
    }
    if error is not None: out["error"]=error
    Path(a.out).write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in out.items() if k!="object_evidence"},indent=2))
    raise SystemExit(rc)

if __name__=="__main__":
    main()
