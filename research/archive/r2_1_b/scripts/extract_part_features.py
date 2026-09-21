from __future__ import annotations
import argparse,csv,json,zipfile,time
from pathlib import Path
from r2_1_b_lib import *

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--frozen-table",required=True)
    ap.add_argument("--ad-features",required=True)
    ap.add_argument("--dataset-root",required=True)
    ap.add_argument("--calibration-zip",required=True)
    ap.add_argument("--replay-zip",required=True)
    ap.add_argument("--out-dir",required=True)
    a=ap.parse_args()
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    rows=list(csv.DictReader(open(a.frozen_table,encoding="utf-8-sig")))
    ad={r["review_id"]:r for r in csv.DictReader(open(a.ad_features,encoding="utf-8-sig"))}
    if any(r["split"]=="holdout" for r in rows):raise SystemExit("HOLDOUT CONTAMINATION")
    vals=[]
    with zipfile.ZipFile(a.calibration_zip) as cz,zipfile.ZipFile(a.replay_zip) as rz:
        ci,ri=zip_index(cz),zip_index(rz)
        for i,r in enumerate(rows,1):
            if r["review_id"] not in ad:raise SystemExit(f"missing frozen A.d view for {r['review_id']}")
            did=ad[r["review_id"]]["mv_best_direction"]
            t=time.time()
            source_mask,source_sha=load_source_alpha_mask(a.dataset_root,r["case_id"])
            glb,origin=load_case_glb(r["case_id"],cz,ci,rz,ri)
            mesh=scene_to_mesh(glb)
            proj=project_mesh_triangles(mesh,parse_direction(did),size=192)
            f=part_features(source_mask,proj)
            vals.append({"review_id":r["review_id"],"case_id":r["case_id"],
                         "artifact_origin":origin,"frozen_best_direction":did,
                         "source_rgba_sha256":source_sha,
                         "elapsed_s":round(time.time()-t,3),**f})
            print(f"[{i}/{len(rows)}] {r['review_id']} {r['case_id']} dir={did} endpointΔ={f['part_endpoint_delta']:.1f} holeΔ={f['part_hole_count_delta']:.1f}",flush=True)
    fields=list(vals[0])
    with open(out/"part_topology_features.csv","w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(vals)
    prov={
        "experiment":"R2.1-B visible part-topology adequacy",
        "frozen_table_sha256":sha256_file(Path(a.frozen_table)),
        "ad_features_sha256":sha256_file(Path(a.ad_features)),
        "dataset_root":str(Path(a.dataset_root).resolve()),
        "source_mask_contract":"staged500 RGBA alpha > 0 (official YCB clean segmentation)",
        "calibration_zip_sha256":sha256_file(Path(a.calibration_zip)),
        "replay_zip_sha256":sha256_file(Path(a.replay_zip)),
        "cases":len(rows),"holdout_accessed":False,
        "view_direction":"frozen R2.1-A.d mv_best_direction per case",
        "features":PART_FEATURES,
    }
    (out/"feature_provenance.json").write_text(json.dumps(prov,indent=2),encoding="utf-8")
    print("R2.1-B FEATURE EXTRACTION PASS")
if __name__=="__main__":main()
