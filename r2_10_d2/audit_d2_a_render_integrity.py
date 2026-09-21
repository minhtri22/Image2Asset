from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from PIL import Image

STAGE="R2.10-D2-A-INTEGRITY-AUDIT"
EXPECTED_REPORT_SHA="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62"
EXPECTED_RENDER_SET_SHA="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e"
EXPECTED_PREFLIGHT_SHA="ff8609c04d3775d4b1f6f42f8625cf064e6fd528dd653e48b7e75e9aa805e0f4"
EXPECTED_D2_CONTRACT_SHA="e6e4bd1baf4c6a72007bbaaed989a284699e78b0893e4a697009e6e9de5e5bc4"
EXPECTED_D1_AUDIT_SHA="a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b"
EXPECTED_ARTIFACT_SET_SHA="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
EXPECTED_PNGS=2600
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1)
          if not (x==0 and y==0 and z==0)]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def render_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--result",default=str(root/"r2_10_d2_a_render_result.json"))
    ap.add_argument("--render-root",default=r"D:\I2A\r2_10_d2_neutral_renders")
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_a_render_authorization.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_a_integrity_audit.json"))
    a=ap.parse_args()

    resultp=Path(a.result).resolve(); renderroot=Path(a.render_root).resolve()
    authp=Path(a.authorization).resolve(); out=Path(a.out).resolve()

    checks=[]
    def ck(name,fn):
        try:
            detail=fn()
            checks.append({"check":name,"status":"PASS","detail":detail})
            return detail
        except Exception as e:
            checks.append({"check":name,"status":"FAIL","error":str(e)})
            return None

    def result_identity():
        require(resultp.exists(),"D2-A result missing")
        got=sha256_file(resultp)
        require(got==EXPECTED_REPORT_SHA,f"D2-A result SHA mismatch: {got}")
        r=read_json(resultp)
        require(r.get("stage")=="R2.10-D2-A","D2-A stage mismatch")
        require(r.get("status")=="COMPLETE","D2-A status not COMPLETE")
        require(r.get("verdict")=="D2_A_NEUTRAL_RENDER_MATERIALIZATION_PASS","D2-A verdict mismatch")
        require(r.get("case_count")==EXPECTED_CASES and r.get("views_per_case")==EXPECTED_VIEWS,"D2-A case/view counts mismatch")
        require(r.get("png_count")==EXPECTED_PNGS,"D2-A PNG count mismatch")
        require(r.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"reported render-set SHA mismatch")
        require(r.get("preflight_report_sha256")==EXPECTED_PREFLIGHT_SHA,"preflight SHA mismatch")
        require(r.get("d2_contract_sha256")==EXPECTED_D2_CONTRACT_SHA,"D2 contract SHA mismatch")
        require(r.get("d1_evidence_audit_sha256")==EXPECTED_D1_AUDIT_SHA,"D1 audit SHA mismatch")
        require(r.get("artifact_set_sha256")==EXPECTED_ARTIFACT_SET_SHA,"D1 artifact-set SHA mismatch")
        require(r.get("d2_b_authorized") is False and r.get("d2_c_authorized") is False,"unexpected downstream authorization")
        g=r.get("governance",{})
        for k in ["dino_model_loaded","dino_scoring","xfeat_model_loaded","xfeat_scoring",
                  "ecdf_applied","joint_score_computed","review_labels","gt_utility",
                  "threshold_selection","holdout_accessed"]:
            require(g.get(k) is False,f"governance violation: {k}")
        return r
    result=ck("d2_a_result_identity",result_identity)

    def authorization_consumed():
        require(authp.exists(),"D2-A authorization missing")
        a=read_json(authp)
        require(a.get("status")=="CONSUMED_PASS_PENDING_AUDIT","D2-A authorization not consumed")
        require(a.get("authorized") is False,"D2-A authorization still active")
        c=a.get("consumed",{})
        require(c.get("result_report_sha256")==EXPECTED_REPORT_SHA,"consumed report SHA mismatch")
        require(c.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"consumed render-set SHA mismatch")
        require(c.get("further_rendering_authorized") is False,"further rendering authorized")
        return a.get("status")
    ck("d2_a_authorization_consumed",authorization_consumed)

    def tree_identity():
        require(renderroot.is_dir(),f"render root missing: {renderroot}")
        dirs=sorted([p for p in renderroot.iterdir() if p.is_dir()])
        files=sorted([p for p in renderroot.rglob("*") if p.is_file()])
        require(len(dirs)==EXPECTED_CASES,f"directory count mismatch: {len(dirs)}")
        require(len(files)==EXPECTED_PNGS,f"file count mismatch: {len(files)}")
        require(all(p.suffix.lower()==".png" for p in files),"non-PNG file found under render root")
        report_rows=result.get("renders",[]) if result else []
        require(len(report_rows)==EXPECTED_PNGS,"report render row count mismatch")
        case_ids=[]
        seen=set()
        by={}
        for r in report_rows:
            cid=r.get("case_id"); vid=r.get("view_id")
            require(cid and vid,f"missing case/view row: {r}")
            key=(cid,vid)
            require(key not in seen,f"duplicate report row: {key}")
            seen.add(key); by[key]=r
            if cid not in case_ids: case_ids.append(cid)
        require(len(case_ids)==EXPECTED_CASES,"report case count mismatch")
        require(sorted(p.name for p in dirs)==sorted(case_ids),"directory case IDs mismatch")
        require(set(vid for _,vid in seen)==set(VIEW_IDS),"global view ID set mismatch")
        for cid in case_ids:
            vids={vid for c,vid in seen if c==cid}
            require(vids==set(VIEW_IDS),f"{cid}: exact 26-view set mismatch")
        return {"case_directories":len(dirs),"files":len(files),"report_rows":len(report_rows)}
    ck("render_tree_identity",tree_identity)

    verified=[]
    total_bytes=0
    if result:
        for i,r in enumerate(result.get("renders",[]),1):
            cid=r["case_id"]; vid=r["view_id"]; p=renderroot/cid/f"{vid}.png"
            try:
                require(p.exists(),f"missing PNG {cid}/{vid}")
                got_sha=sha256_file(p)
                require(got_sha==r.get("png_sha256"),f"SHA mismatch {cid}/{vid}")
                got_bytes=p.stat().st_size
                require(got_bytes==r.get("bytes"),f"byte count mismatch {cid}/{vid}")
                with Image.open(p) as im:
                    require(im.format=="PNG",f"format mismatch {cid}/{vid}: {im.format}")
                    require(im.size==(224,224),f"size mismatch {cid}/{vid}: {im.size}")
                    require(im.mode=="RGBA",f"mode mismatch {cid}/{vid}: {im.mode}")
                    im.load()
                total_bytes+=got_bytes
                verified.append({"case_id":cid,"view_id":vid,"png_sha256":got_sha,"bytes":got_bytes})
                checks.append({"check":f"png:{cid}:{vid}","status":"PASS"})
            except Exception as e:
                checks.append({"check":f"png:{cid}:{vid}","status":"FAIL","error":str(e)})

    def aggregate_integrity():
        require(result is not None,"result unavailable")
        require(len(verified)==EXPECTED_PNGS,f"verified PNG count mismatch: {len(verified)}")
        require(total_bytes==result.get("render_total_bytes"),f"total bytes mismatch: {total_bytes} != {result.get('render_total_bytes')}")
        digest=render_set_digest(verified)
        require(digest==EXPECTED_RENDER_SET_SHA,f"recomputed render-set SHA mismatch: {digest}")
        require(digest==result.get("render_set_sha256"),"recomputed/report render-set SHA mismatch")
        return {"verified_pngs":len(verified),"total_bytes":total_bytes,"render_set_sha256":digest}
    agg=ck("aggregate_render_integrity",aggregate_integrity)

    failed=[x for x in checks if x.get("status")!="PASS"]
    verdict="D2_A_INDEPENDENT_RENDER_INTEGRITY_AUDIT_PASS" if not failed else "D2_A_INDEPENDENT_RENDER_INTEGRITY_AUDIT_FAIL"
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "d2_a_result_sha256":EXPECTED_REPORT_SHA,
      "render_set_sha256":agg.get("render_set_sha256") if agg else None,
      "case_directories_expected":EXPECTED_CASES,
      "case_directories_verified":EXPECTED_CASES if not failed and agg else None,
      "views_per_case":EXPECTED_VIEWS,
      "png_count_expected":EXPECTED_PNGS,
      "png_count_verified":len(verified),
      "render_total_bytes_verified":total_bytes,
      "checks_passed":sum(x.get("status")=="PASS" for x in checks),
      "checks_failed":len(failed),
      "failed_checks":failed,
      "governance":{"blender_invoked":False,"rendering_performed":False,
                    "dino_model_loaded":False,"dino_scoring":False,
                    "xfeat_model_loaded":False,"xfeat_scoring":False,
                    "ecdf_applied":False,"joint_score_computed":False,
                    "review_labels":False,"gt_utility":False,
                    "threshold_selection":False,"holdout_accessed":False},
      "d2_a_close_eligible":verdict=="D2_A_INDEPENDENT_RENDER_INTEGRITY_AUDIT_PASS",
      "d2_b_authorized":False,
      "d2_c_authorized":False
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,
                      "png_count_verified":len(verified),
                      "render_set_sha256":report["render_set_sha256"],
                      "checks_failed":len(failed),
                      "report":str(out),"report_sha256":sha256_file(out),
                      "d2_a_close_eligible":report["d2_a_close_eligible"],
                      "d2_b_authorized":False,"d2_c_authorized":False},indent=2))
    return 0 if report["d2_a_close_eligible"] else 3

if __name__=="__main__":
    raise SystemExit(main())
