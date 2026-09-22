from __future__ import annotations
import argparse, csv, hashlib, html, json, os, secrets, shutil, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

STAGE="R2.10-D3-A3-M4-REVIEW-PACKAGE"
PASS_VERDICT="D3_A3_REVIEW_PACKAGE_MATERIALIZATION_PASS"
AUTH_TOKEN="R2.10-D3-A3-M4-REVIEW-PACKAGE-v1"
EXPECTED_M3_RESULT_SHA="2db3da5c6138e30567a60e0fda4e325476f5c8cdc28c932c6282d688ab226bee"
EXPECTED_M3_INVENTORY_SHA="8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f"
EXPECTED_RENDER_SET_SHA="e55dc72dd3ced67580bc363df18cd13bdc772b4008a6fd2a39f70dd1ff14aa4d"
EXPECTED_M1_MANIFEST_SHA="78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]
BLIND_DOMAIN=b"R2.10-D3-A3-REVIEW-BLIND-v1\0"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def require(v:bool,msg:str):
    if not v: raise RuntimeError(msg)

def blind_key(seed:bytes,case_id:str)->str:
    return hashlib.sha256(BLIND_DOMAIN+seed+b"\0"+case_id.encode("utf-8")).hexdigest()

def safe_replace_dir(staging:Path,final:Path):
    require(not final.exists(),f"final output already exists: {final}")
    os.rename(staging,final)

def copy_exact(src:Path,dst:Path,expected_sha:str):
    require(src.is_file(),f"missing source: {src}")
    require(sha256_file(src)==expected_sha,f"source SHA mismatch: {src}")
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)
    require(sha256_file(dst)==expected_sha,f"copied SHA mismatch: {dst}")

def rgba_on_gray(img:Image.Image)->Image.Image:
    rgba=img.convert("RGBA")
    bg=Image.new("RGBA",rgba.size,(128,128,128,255))
    return Image.alpha_composite(bg,rgba).convert("RGB")

def fit_nearest(img:Image.Image,w:int,h:int)->Image.Image:
    s=min(w/img.width,h/img.height)
    nw=max(1,int(round(img.width*s))); nh=max(1,int(round(img.height*s)))
    return img.resize((nw,nh),Image.Resampling.NEAREST)

def source_zoom_rgba(src:Image.Image)->Image.Image:
    rgba=src.convert("RGBA")
    bbox=rgba.getchannel("A").getbbox()
    if bbox is None: return rgba.copy()
    l,t,r,b=bbox
    bw=max(1,r-l); bh=max(1,b-t)
    mx=max(1,int(round(bw*0.10))); my=max(1,int(round(bh*0.10)))
    return rgba.crop((max(0,l-mx),max(0,t-my),min(rgba.width,r+mx),min(rgba.height,b+my)))

def make_case_sheet(review_id:str,source_path:Path,view_paths:list[Path],out:Path):
    require(len(view_paths)==26,"case sheet requires 26 views")
    W=1600; TOP=610; cell_w=250; cell_h=250; cols=6; rows=5; margin=35
    H=TOP+rows*cell_h+50
    sheet=Image.new("RGB",(W,H),(128,128,128))
    draw=ImageDraw.Draw(sheet); font=ImageFont.load_default()
    draw.text((margin,15),review_id,fill=(255,255,255),font=font)
    draw.text((margin,35),"Source original frame",fill=(255,255,255),font=font)
    src=Image.open(source_path).convert("RGBA")
    src_disp=fit_nearest(rgba_on_gray(src),700,520)
    sheet.paste(src_disp,(margin,60))
    draw.text((820,35),"Source deterministic 10% alpha-bbox zoom",fill=(255,255,255),font=font)
    zoom=fit_nearest(rgba_on_gray(source_zoom_rgba(src)),700,520)
    sheet.paste(zoom,(820,60))
    for i,p in enumerate(view_paths,1):
        rr=(i-1)//cols; cc=(i-1)%cols
        x=margin+cc*cell_w; y=TOP+rr*cell_h
        draw.text((x,y),f"View {i:02d}",fill=(255,255,255),font=font)
        disp=fit_nearest(rgba_on_gray(Image.open(p).convert("RGBA")),224,224)
        sheet.paste(disp,(x,y+18))
    out.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(out,format="PNG",optimize=False)

def reviewer_page(review_id:str)->str:
    thumbs="\n".join(f'<figure><img src="view_{i:02d}.png"><figcaption>View {i:02d}</figcaption></figure>' for i in range(1,27))
    return f"""<!doctype html><meta charset="utf-8"><title>{html.escape(review_id)}</title>
<style>body{{font-family:Arial,sans-serif;background:#808080;color:#fff;max-width:1600px;margin:auto}}
img{{max-width:100%;height:auto}} .source{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.grid{{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}} figure{{margin:0}}</style>
<h1>{html.escape(review_id)}</h1>
<div class="source"><section><h2>Source — original frame</h2><img src="source.png"></section>
<section><h2>Source — deterministic 10% bbox zoom</h2><img src="source_zoom.png"></section></div>
<h2>Frozen neutral renders</h2><section class="grid">{thumbs}</section>
"""

def bundle_digest(root:Path)->str:
    rows=[]
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        rel=str(p.relative_to(root)).replace("\\","/")
        rows.append(f"{rel}\0{sha256_file(p)}\0{p.stat().st_size}\n")
    return hashlib.sha256("".join(rows).encode("utf-8")).hexdigest()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--m3-result",default=r"D:\I2A\r2_10_d3_a3_m3_final\m3_lean_finalize_result.json")
    ap.add_argument("--m3-inventory",default=r"D:\I2A\r2_10_d3_a3_m3_final\m3_canonical_render_inventory.json")
    ap.add_argument("--m1-manifest",default=r"D:\I2A\r2_10_d3_a3_m1\manifest.json")
    ap.add_argument("--m1-root",default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--render-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--out-root",default=r"D:\I2A\r2_10_d3_a3_review_package")
    ap.add_argument("--rubric",default=r"governance\docs\R2_10_D3_A1_OPERATIONAL_REVIEWER_RUBRIC.md")
    a=ap.parse_args()

    auth=read_json(Path(a.authorization))
    require(auth.get("status")=="AUTHORIZED_LEAN_REVIEW_PACKAGE_MATERIALIZATION","M4 authorization inactive")
    require(auth.get("authorized") is True and auth.get("authorization_token")==AUTH_TOKEN,"M4 token mismatch")
    require(auth.get("review_authorized") is False,"primary review must remain closed during package materialization")
    require(auth.get("holdout100")=="SEALED","holdout state mismatch")

    m3r=Path(a.m3_result); m3i=Path(a.m3_inventory); m1m=Path(a.m1_manifest)
    m1root=Path(a.m1_root); render_root=Path(a.render_root); out_root=Path(a.out_root)
    rubric=Path(a.rubric).resolve()
    reviewer=out_root/"reviewer"; private=out_root/"private"
    reviewer_stage=out_root/"_reviewer_building"; private_stage=out_root/"_private_building"
    zip_path=out_root/"reviewer_bundle.zip"

    completed=private/"materialization_result.json"
    if completed.is_file():
        r=read_json(completed)
        if r.get("verdict")==PASS_VERDICT and r.get("m3_result_sha256")==EXPECTED_M3_RESULT_SHA and r.get("holdout100")=="SEALED":
            print(json.dumps(r,indent=2)); return 0
        raise RuntimeError("existing review package result is not an admissible completed M4 result")

    require(m3r.is_file() and sha256_file(m3r)==EXPECTED_M3_RESULT_SHA,"M3 result SHA mismatch")
    m3result=read_json(m3r)
    require(m3result.get("verdict")=="D3_A3_M3_LEAN_RECOVERY_FINALIZE_PASS","M3 not ready")
    require(m3result.get("canonical_png_count_final")==2600 and m3result.get("overlap_equivalent") is True,"M3 final invariant mismatch")
    require(m3result.get("canonical_inventory_sha256")==EXPECTED_M3_INVENTORY_SHA,"M3 inventory binding mismatch")
    require(m3result.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"M3 render-set binding mismatch")
    require(m3result.get("holdout100")=="SEALED","M3 holdout state mismatch")

    require(m3i.is_file() and sha256_file(m3i)==EXPECTED_M3_INVENTORY_SHA,"M3 inventory SHA mismatch")
    rinv=read_json(m3i)
    require(rinv.get("case_count")==100 and rinv.get("views_per_case")==26 and rinv.get("png_count")==2600,"M3 inventory counts mismatch")
    require(rinv.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"M3 inventory render-set mismatch")
    render_rows=rinv.get("renders",[])
    require(len(render_rows)==2600,"M3 inventory rows !=2600")
    render_by={(x["case_id"],x["view_id"]):x for x in render_rows}
    require(len(render_by)==2600,"duplicate render identity")

    require(m1m.is_file() and sha256_file(m1m)==EXPECTED_M1_MANIFEST_SHA,"M1 manifest SHA mismatch")
    m1=read_json(m1m); cases=m1.get("cases",[])
    require(m1.get("case_count")==100 and len(cases)==100 and len({x["id"] for x in cases})==100,"M1 exact100 mismatch")
    case_ids=[x["id"] for x in cases]
    require(set(case_ids)=={x["case_id"] for x in render_rows},"M1/M3 case set mismatch")
    require(rubric.is_file(),"rubric missing")

    out_root.mkdir(parents=True,exist_ok=True)
    seed_path=out_root/"BLINDING_SEED_PRIVATE.hex"
    if seed_path.exists():
        seed=bytes.fromhex(seed_path.read_text(encoding="ascii").strip())
        require(len(seed)==32,"invalid existing blinding seed")
    else:
        seed=secrets.token_bytes(32); seed_path.write_text(seed.hex()+"\n",encoding="ascii")

    for p in (reviewer_stage,private_stage):
        if p.exists(): shutil.rmtree(p)
        p.mkdir(parents=True)
    if zip_path.exists(): zip_path.unlink()

    ordered=sorted(cases,key=lambda c:blind_key(seed,c["id"]))
    mapping=[]; public_cases=[]
    shutil.copyfile(rubric,reviewer_stage/"RUBRIC.md")
    (reviewer_stage/"README_REVIEW.md").write_text(
      "# D3-A3 blinded primary review package\n\n"
      "Reviewer sees only opaque IDs, exact source RGBA evidence and the frozen 26 neutral views.\n"
      "Use exactly one label per case: accept, borderline, or reject, following RUBRIC.md.\n"
      "Do not use scores, private mapping, GT, threshold/risk results, or holdout information.\n"
      "Each case includes exact evidence files plus a deterministic case_sheet.png presentation aid.\n",
      encoding="utf-8",newline="\n")

    with (reviewer_stage/"LABELS_TEMPLATE.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n"); w.writerow(["review_id","review_label"])
        for i in range(1,101): w.writerow([f"R{i:03d}",""])

    for n,c in enumerate(ordered,1):
        rid=f"R{n:03d}"; cid=c["id"]; d=reviewer_stage/rid; d.mkdir()
        src=(m1root/Path(c["input_png"])).resolve()
        copy_exact(src,d/"source.png",c["png_sha256"])
        source_zoom_rgba(Image.open(src).convert("RGBA")).save(d/"source_zoom.png",format="PNG",optimize=False)
        views=[]; private_views=[]
        for i,vid in enumerate(VIEW_IDS,1):
            row=render_by[(cid,vid)]; rp=render_root/cid/f"{vid}.png"
            copy_exact(rp,d/f"view_{i:02d}.png",row["png_sha256"])
            views.append(f"view_{i:02d}.png")
            private_views.append({"view_ordinal":i,"view_id":vid,"png_sha256":row["png_sha256"],"bytes":row["bytes"]})
        (d/"index.html").write_text(reviewer_page(rid),encoding="utf-8",newline="\n")
        make_case_sheet(rid,d/"source.png",[d/x for x in views],d/"case_sheet.png")
        public_cases.append({"review_id":rid,"source":"source.png","source_zoom":"source_zoom.png","views":views,"case_sheet":"case_sheet.png","index":"index.html"})
        mapping.append({"review_id":rid,"case_id":cid,"blind_key_sha256":blind_key(seed,cid),
                        "source_png_sha256":c["png_sha256"],"source_raw_rgba_sha256":c["raw_rgba_sha256"],"views":private_views})

    public_manifest={"stage":STAGE,"status":"READY_FOR_PRIMARY_REVIEW","case_count":100,
                     "review_id_format":"R001..R100","views_per_case":26,"cases":public_cases,"holdout100":"SEALED"}
    (reviewer_stage/"REVIEWER_MANIFEST.json").write_text(json.dumps(public_manifest,indent=2)+"\n",encoding="utf-8")

    forbidden=set(case_ids)|{c["object_id"] for c in cases}
    leaks=[]
    for p in reviewer_stage.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".html",".md",".json",".csv",".txt"}:
            txt=p.read_text(encoding="utf-8",errors="ignore")
            for s in forbidden:
                if s and s in txt: leaks.append({"file":str(p.relative_to(reviewer_stage)),"token":s})
    require(not leaks,f"reviewer-facing identity leakage: {leaks[:5]}")

    private_payload={"stage":STAGE,"authorization_token":AUTH_TOKEN,"seed_sha256":hashlib.sha256(seed).hexdigest(),
                     "mapping":mapping,"m3_result_sha256":EXPECTED_M3_RESULT_SHA,
                     "m3_inventory_sha256":EXPECTED_M3_INVENTORY_SHA,"render_set_sha256":EXPECTED_RENDER_SET_SHA,
                     "m1_manifest_sha256":EXPECTED_M1_MANIFEST_SHA,"holdout100":"SEALED"}
    (private_stage/"private_mapping.json").write_text(json.dumps(private_payload,indent=2)+"\n",encoding="utf-8")

    copy_fail=[]
    for m in mapping:
        rid=m["review_id"]; d=reviewer_stage/rid
        if sha256_file(d/"source.png")!=m["source_png_sha256"]: copy_fail.append(f"{rid}/source")
        for v in m["views"]:
            if sha256_file(d/f"view_{v['view_ordinal']:02d}.png")!=v["png_sha256"]: copy_fail.append(f"{rid}/view_{v['view_ordinal']:02d}")
    require(not copy_fail,f"bundle exact-copy failures: {copy_fail[:10]}")

    reviewer_digest=bundle_digest(reviewer_stage)
    mapping_digest=sha256_file(private_stage/"private_mapping.json")
    result={"stage":STAGE,"status":"COMPLETE","verdict":PASS_VERDICT,"case_count":100,"views_per_case":26,
            "exact_source_png_count":100,"exact_render_png_count":2600,"case_sheet_count":100,
            "review_id_format":"R001..R100","m3_result_sha256":EXPECTED_M3_RESULT_SHA,
            "m3_inventory_sha256":EXPECTED_M3_INVENTORY_SHA,"render_set_sha256":EXPECTED_RENDER_SET_SHA,
            "m1_manifest_sha256":EXPECTED_M1_MANIFEST_SHA,"reviewer_bundle_digest":reviewer_digest,
            "private_mapping_sha256":mapping_digest,"blinding_seed_sha256":hashlib.sha256(seed).hexdigest(),
            "reviewer_identity_leaks":[],"review_performed":False,"labels_materialized":False,
            "scoring_performed":False,"holdout_accessed":False,"holdout100":"SEALED"}
    (private_stage/"materialization_result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")

    safe_replace_dir(reviewer_stage,reviewer); safe_replace_dir(private_stage,private)
    with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(x for x in reviewer.rglob("*") if x.is_file()):
            z.write(p,arcname=str(p.relative_to(reviewer)).replace("\\","/"))
    result=read_json(private/"materialization_result.json")
    result["reviewer_zip"]=str(zip_path); result["reviewer_zip_sha256"]=sha256_file(zip_path)
    result["reviewer_root"]=str(reviewer); result["private_root"]=str(private)
    (private/"materialization_result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
