from __future__ import annotations
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

STAGE="R2.10-D2-PREFLIGHT"
EXPECTED_AUDIT_SHA="a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b"
EXPECTED_AGG_SHA="613e24f284fa24a2a327674bfdb005088c5849f6d33d98fe297ee74867b31178"
EXPECTED_ARTIFACT_SET_SHA="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_XFEAT_COMMIT="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
EXPECTED_XFEAT_WEIGHT_BLOB="9da942e9c7406b8add3746bf98d4b1840233cd92"
EXPECTED_DINO_WEIGHT_SHA="a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e"
EXPECTED_DINO_REVISION="f010b0593df30cda23c40c5fb62811f21e53f5ec"
EXPECTED_DEVICE_NAME="Intel(R) Arc(TM) 140V GPU (16GB)"
EXPECTED_BLOBS={
 "r2_4_b/blender/render_neutral_multiview.py":"0fb056cd1982769720e7a8f085e19f424858d2f5",
 "r2_4_b/scripts/dino_source.py":"81dcaeb26e00168ee4b8eb483672b81b221fdb95",
 "r2_4_b/scripts/score_po_dino.py":"dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f",
 "r2_4_b/scripts/po_dino_lib.py":"f33e781faae20c51a1735ae1d7a116caac626b5c",
 "r2_6_xf0/run_xf0.py":"34165da75d6836764892b57bb537987995d8f242",
 "r2_6_xf0/xfeat_lib.py":"ac3ad368957b028e2a70e62ac2b34a840270f368",
 "r2_7_a/score_from_xf0.py":"303e5cb4f2f7528112923c2f8451c2cfe6d9c355",
}

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def run(cmd,timeout=60):
    q=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=timeout)
    if q.returncode!=0:
        raise RuntimeError(f"command failed rc={q.returncode}: {' '.join(map(str,cmd))}\n{q.stderr[-4000:]}")
    return q.stdout.strip()

def require(x,msg):
    if not x: raise RuntimeError(msg)

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--audit",default=str(root/"r2_10_d1_complete_evidence_audit.json"))
    ap.add_argument("--aggregate",default=str(root/"r2_10_d1_resume95_result.json"))
    ap.add_argument("--d2-contract",default=str(root/"contracts/r2_10_d2_label_free_scoring_freeze.json"))
    ap.add_argument("--manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--dino-model-dir",default=r"D:\I2A\models\dino-vitb16-f010b059")
    ap.add_argument("--xfeat-repo",required=True)
    ap.add_argument("--blender",default=r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
    ap.add_argument("--python",dest="python_exe",default=r"D:\I2A\r1-xpu\venv\Scripts\python.exe")
    ap.add_argument("--out",default=str(root/"r2_10_d2_preflight_result.json"))
    a=ap.parse_args()

    audit=Path(a.audit).resolve(); agg=Path(a.aggregate).resolve()
    contractp=Path(a.d2_contract).resolve(); manifestp=Path(a.manifest).resolve()
    dino=Path(a.dino_model_dir).resolve(); xrepo=Path(a.xfeat_repo).resolve()
    blender=Path(a.blender).resolve(); py=Path(a.python_exe).resolve(); out=Path(a.out).resolve()

    checks=[]
    def ck(name,fn):
        try:
            detail=fn()
            checks.append({"check":name,"status":"PASS","detail":detail})
            return detail
        except Exception as e:
            checks.append({"check":name,"status":"FAIL","error":str(e)})
            return None

    def evidence_identity():
        require(audit.exists(),"D1 audit missing")
        require(agg.exists(),"D1 aggregate missing")
        require(sha256_file(audit)==EXPECTED_AUDIT_SHA,"D1 audit SHA mismatch")
        require(sha256_file(agg)==EXPECTED_AGG_SHA,"D1 aggregate SHA mismatch")
        aj=read_json(audit)
        require(aj.get("verdict")=="D1_RECONSTRUCTION_EVIDENCE_AUDIT_PASS","D1 audit verdict mismatch")
        require(aj.get("artifact_count_verified")==100 and aj.get("artifact_hash_unique_count")==100,"D1 artifact counts mismatch")
        require(aj.get("checks_failed")==0 and aj.get("d1_close_eligible") is True,"D1 close gate mismatch")
        require(aj.get("artifact_set_sha256")==EXPECTED_ARTIFACT_SET_SHA,"artifact-set identity mismatch")
        require(aj.get("downstream_scoring_authorized") is False,"unexpected prior downstream authorization")
        return {"audit_sha256":EXPECTED_AUDIT_SHA,"artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA}
    ck("d1_evidence_identity",evidence_identity)

    def contract_identity():
        require(contractp.exists(),"D2 contract missing")
        c=read_json(contractp)
        require(c.get("stage")=="R2.10-D2" and c.get("status")=="FROZEN_PREFLIGHT_REQUIRED","D2 contract state mismatch")
        require(c.get("candidate_id")=="PO-DINO-XFEAT-CONJ-v1","candidate mismatch")
        require(c["d1_input_identity"]["artifact_set_sha256"]==EXPECTED_ARTIFACT_SET_SHA,"D2 corpus binding mismatch")
        require(c["renderer"]["output_expected_pngs"]==2600,"render count mismatch")
        require(c["dino"]["revision"]==EXPECTED_DINO_REVISION,"DINO revision mismatch")
        require(c["xfeat"]["source_commit"]==EXPECTED_XFEAT_COMMIT,"XFeat commit mismatch")
        require(c["composition"]["d2_scope"]=="RAW_SPECIALIST_SCORES_ONLY","D2 scope mismatch")
        g=c["governance"]
        require(g["labels_accessed"] is False and g["gt_utility_metrics_accessed"] is False and g["threshold_selection"] is False,"D2 governance mismatch")
        require(g["joint_score_computation"] is False and g["holdout100"]=="SEALED","D2 composition/holdout mismatch")
        return {"contract_sha256":sha256_file(contractp)}
    contract_detail=ck("d2_contract_identity",contract_identity)

    def manifest_identity():
        require(manifestp.exists(),"fresh manifest missing")
        require(sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest SHA mismatch")
        m=read_json(manifestp)
        require(len(m.get("cases",[]))==100,"fresh manifest case count mismatch")
        return {"manifest_sha256":EXPECTED_MANIFEST_SHA,"case_count":100}
    ck("fresh_manifest_identity",manifest_identity)

    def repo_blob_identity():
        got={}
        for rel,expected in EXPECTED_BLOBS.items():
            p=root/rel
            require(p.exists(),f"repo source missing: {rel}")
            blob=run(["git","-C",str(root),"hash-object",str(p)])
            require(blob==expected,f"git blob mismatch {rel}: {blob} != {expected}")
            got[rel]=blob
        return got
    ck("exact_reuse_source_blobs",repo_blob_identity)

    def blender_identity():
        require(blender.exists(),f"Blender missing: {blender}")
        s=run([blender,"--version"],timeout=30)
        first=s.splitlines()[0] if s else ""
        require(first.startswith("Blender 5.2"),f"Blender family mismatch: {first}")
        return {"path":str(blender),"version":first}
    ck("blender_identity",blender_identity)

    def dino_identity():
        require(dino.is_dir(),f"DINO model dir missing: {dino}")
        sys.path.insert(0,str(root/"r2_4_b/scripts"))
        from dino_source import validate_local_snapshot
        info=validate_local_snapshot(dino)
        require(info["revision"]==EXPECTED_DINO_REVISION,"DINO revision mismatch")
        require(info["pytorch_model_sha256"]==EXPECTED_DINO_WEIGHT_SHA,"DINO weight mismatch")
        return info
    ck("dino_local_snapshot",dino_identity)

    def xfeat_identity():
        require(xrepo.is_dir(),f"XFeat repo missing: {xrepo}")
        head=run(["git","-C",xrepo,"rev-parse","HEAD"])
        blob=run(["git","-C",xrepo,"hash-object","weights/xfeat.pt"])
        require(head==EXPECTED_XFEAT_COMMIT,f"XFeat HEAD mismatch: {head}")
        require(blob==EXPECTED_XFEAT_WEIGHT_BLOB,f"XFeat weight blob mismatch: {blob}")
        return {"repo":str(xrepo),"head":head,"weight_blob":blob}
    ck("xfeat_identity",xfeat_identity)

    def runtime_identity():
        require(py.exists(),f"Python missing: {py}")
        code=("import json,platform,torch,transformers,numpy,PIL;"
              "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
              "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
              "'transformers':transformers.__version__,'numpy':numpy.__version__,"
              "'pillow':PIL.__version__,'xpu_available':x,"
              "'xpu_count':torch.xpu.device_count() if x else 0,"
              "'xpu_name':torch.xpu.get_device_name(0) if x else None}))")
        d=json.loads(run([py,"-c",code],timeout=60))
        require(d.get("python")=="3.12.10","Python drift")
        require(str(d.get("torch","")).startswith("2.13.0"),"Torch drift")
        require(d.get("xpu_available") is True and d.get("xpu_count",0)>=1,"XPU unavailable")
        require(d.get("xpu_name")==EXPECTED_DEVICE_NAME,f"XPU identity drift: {d.get('xpu_name')}")
        return d
    ck("python_specialist_runtime",runtime_identity)

    failed=[x for x in checks if x["status"]!="PASS"]
    verdict="D2_PREFLIGHT_PASS" if not failed else "D2_PREFLIGHT_FAIL"
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "candidate_id":"PO-DINO-XFEAT-CONJ-v1",
      "d2_contract_sha256":contract_detail.get("contract_sha256") if contract_detail else None,
      "d1_audit_sha256":EXPECTED_AUDIT_SHA,
      "artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,
      "checks_passed":sum(x["status"]=="PASS" for x in checks),
      "checks_failed":len(failed),"checks":checks,
      "governance":{"model_loaded":False,"rendering_performed":False,"dino_scoring_performed":False,
                    "xfeat_scoring_performed":False,"labels_accessed":False,"gt_utility_accessed":False,
                    "threshold_selection":False,"ecdf_refit":False,"joint_score_computed":False,
                    "holdout_accessed":False},
      "d2_a_authorized":False,
      "next":"INDEPENDENT_PREFLIGHT_ADJUDICATION"
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,"checks_passed":report["checks_passed"],
                      "checks_failed":report["checks_failed"],"report":str(out),
                      "report_sha256":sha256_file(out),"artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,
                      "d2_a_authorized":False},indent=2))
    return 0 if verdict=="D2_PREFLIGHT_PASS" else 3

if __name__=="__main__":
    raise SystemExit(main())
