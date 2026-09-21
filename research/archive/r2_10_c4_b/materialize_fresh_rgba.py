from __future__ import annotations
import argparse, hashlib, json, platform, sys
from pathlib import Path
import numpy as np
from PIL import Image, __version__ as PIL_VERSION

OBJECTS=[
"022_windex_bottle","030_fork","031_spoon","032_knife","033_spatula",
"038_padlock","040_large_marker","042_adjustable_wrench","043_phillips_screwdriver","044_flat_screwdriver"
]
VIEWS=[
{"view_id":"v00","camera":"NP1","angle":0},{"view_id":"v02","camera":"NP1","angle":180},
{"view_id":"v04","camera":"NP2","angle":0},{"view_id":"v06","camera":"NP2","angle":180},
{"view_id":"v08","camera":"NP3","angle":0},{"view_id":"v10","camera":"NP3","angle":180},
{"view_id":"v12","camera":"NP4","angle":0},{"view_id":"v14","camera":"NP4","angle":180},
{"view_id":"v16","camera":"NP5","angle":0},{"view_id":"v18","camera":"NP5","angle":180}
]
CANDIDATE="PO-DINO-XFEAT-CONJ-v1"

def sha256_file(p: Path):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def sha256_bytes(b: bytes):
    return hashlib.sha256(b).hexdigest()

def load_c3(repo: Path):
    p=repo/"evidence"/"r2_10_c3"/"R2_10_C3_SELECTIVE_ACQUISITION.json"
    d=json.loads(p.read_text(encoding="utf-8"))
    if d.get("verdict")!="SELECTIVE_ACQUISITION_PASS":
        raise RuntimeError("C3 evidence is not SELECTIVE_ACQUISITION_PASS")
    return d

def build_index(c3):
    idx={}
    for obj_ev in c3.get("object_evidence",[]):
        obj=obj_ev["object_id"]
        for q in obj_ev.get("files",[]):
            key=(obj,q["view_id"],q["kind"])
            if key in idx:
                raise RuntimeError(f"duplicate C3 evidence key {key}")
            idx[key]=q
    return idx

def expected_case_keys():
    return [(o,v["view_id"]) for o in OBJECTS for v in VIEWS]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dataset-root",required=True)
    ap.add_argument("--repo-root",default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--out-root",default=None)
    a=ap.parse_args()
    root=Path(a.dataset_root).resolve()
    repo=Path(a.repo_root).resolve()
    outroot=Path(a.out_root).resolve() if a.out_root else root/"fresh_dev100_r2_10"
    images=outroot/"images"
    images.mkdir(parents=True,exist_ok=True)

    c3=load_c3(repo)
    idx=build_index(c3)
    expected=expected_case_keys()
    expected_set=set(expected)

    actual_pair_set=set()
    for o in OBJECTS:
        for v in VIEWS:
            for kind in ("rgb","mask"):
                if (o,v["view_id"],kind) not in idx:
                    raise RuntimeError(f"missing C3 evidence {(o,v['view_id'],kind)}")
            actual_pair_set.add((o,v["view_id"]))
    if actual_pair_set!=expected_set:
        raise RuntimeError("C3 cohort mismatch against frozen C4-B cohort")

    case_rows=[]
    source_mismatches=0
    degenerate_masks=[]
    reopen_mismatch_pixels=0

    for obj in OBJECTS:
        for v in VIEWS:
            vid=v["view_id"]
            rgb_ev=idx[(obj,vid,"rgb")]
            mask_ev=idx[(obj,vid,"mask")]
            rgbp=Path(rgb_ev["destination"])
            maskp=Path(mask_ev["destination"])
            if not rgbp.exists() or not maskp.exists():
                raise RuntimeError(f"{obj} {vid}: source file missing")
            rgb_sha=sha256_file(rgbp)
            mask_sha=sha256_file(maskp)
            if rgb_sha!=rgb_ev["sha256"] or mask_sha!=mask_ev["sha256"]:
                source_mismatches+=1
                raise RuntimeError(f"{obj} {vid}: source SHA mismatch from frozen C3 evidence")

            rgb=np.asarray(Image.open(rgbp).convert("RGB"),dtype=np.uint8)
            mask=np.asarray(Image.open(maskp).convert("L"),dtype=np.uint8)
            if rgb.shape[:2]!=mask.shape:
                raise RuntimeError(f"{obj} {vid}: RGB/mask dimension mismatch")

            fg=(mask!=255)
            fg_n=int(np.count_nonzero(fg))
            total=int(fg.size)
            bg_n=total-fg_n
            if fg_n==0 or bg_n==0:
                degenerate_masks.append(f"{obj}__{vid}")
                raise RuntimeError(f"{obj} {vid}: degenerate PBM mask fg={fg_n} bg={bg_n}")

            alpha=np.where(fg,255,0).astype(np.uint8)
            rgba=np.dstack([rgb,alpha])
            case_id=f"{obj}__{vid}"
            outp=images/f"{case_id}.png"
            Image.fromarray(rgba,mode="RGBA").save(outp,format="PNG")
            reopened=np.asarray(Image.open(outp).convert("RGBA"),dtype=np.uint8)
            bad=int(np.count_nonzero(np.any(reopened!=rgba,axis=2)))
            reopen_mismatch_pixels+=bad
            if bad:
                raise RuntimeError(f"{case_id}: output reopen mismatch {bad} pixels")

            case_rows.append({
                "id":case_id,
                "object_id":obj,
                "view_id":vid,
                "camera":v["camera"],
                "angle":v["angle"],
                "source_rgb":str(rgbp.resolve()),
                "source_mask":str(maskp.resolve()),
                "source_rgb_sha256":rgb_sha,
                "source_mask_sha256":mask_sha,
                "foreground_fraction":fg_n/total,
                "raw_rgba_sha256":sha256_bytes(rgba.tobytes(order="C")),
                "input_png":f"images/{case_id}.png",
                "png_sha256":sha256_file(outp),
                "width":int(rgba.shape[1]),
                "height":int(rgba.shape[0])
            })

    ids=[c["id"] for c in case_rows]
    if len(case_rows)!=100 or len(ids)!=len(set(ids)):
        raise RuntimeError(f"case count/uniqueness failure count={len(case_rows)} unique={len(set(ids))}")
    disk_pngs=sorted(images.glob("*.png"))
    if len(disk_pngs)!=100:
        raise RuntimeError(f"output directory contains {len(disk_pngs)} PNGs, expected 100")

    manifest={
        "stage":"R2.10-C4-B",
        "status":"COMPLETE",
        "verdict":"FRESH_RGBA_MATERIALIZATION_PASS",
        "candidate_id":CANDIDATE,
        "dataset":"YCB-fresh-dev100-r2.10",
        "license":"CC BY 4.0",
        "case_count":100,
        "identities":OBJECTS,
        "views":VIEWS,
        "input_contract":{
            "source":"R2.10-C3 verified real RGB + official YCB PBM",
            "pbm_background_value":255,
            "foreground_rule":"pixel != 255",
            "alpha_rule":"foreground=255, background=0",
            "background_rgb_policy":"preserve_source_rgb"
        },
        "integrity":{
            "source_hash_mismatches":source_mismatches,
            "degenerate_masks":degenerate_masks,
            "reopen_mismatch_pixels":reopen_mismatch_pixels,
            "png_count":100,
            "case_ids_unique":True
        },
        "environment":{
            "python":sys.version,
            "python_implementation":platform.python_implementation(),
            "pillow":PIL_VERSION,
            "numpy":np.__version__
        },
        "cases":case_rows,
        "governance":{
            "reconstruction_performed":False,
            "scoring_performed":False,
            "review_labels_accessed":False,
            "gt_utility_metrics_accessed":False,
            "holdout_accessed":False,
            "threshold_selection_performed":False
        }
    }
    outroot.mkdir(parents=True,exist_ok=True)
    mp=outroot/"manifest.json"
    mp.write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    report={
        "stage":"R2.10-C4-B",
        "status":"COMPLETE",
        "verdict":"FRESH_RGBA_MATERIALIZATION_PASS",
        "case_count":100,
        "png_count":100,
        "manifest":str(mp.resolve()),
        "manifest_sha256":sha256_file(mp),
        "source_hash_mismatches":0,
        "degenerate_masks":[],
        "reopen_mismatch_pixels":0,
        "reconstruction_performed":False,
        "scoring_performed":False,
        "review_labels_accessed":False,
        "gt_utility_metrics_accessed":False,
        "holdout_accessed":False
    }
    report_path=repo/"r2_10_c4_b_materialization_result.json"
    report_path.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
