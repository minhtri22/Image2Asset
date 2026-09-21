from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image

EXPECTED_RESULT_SHA = "03a451c607e1e3465576cb452351a8aeca7bfe337b213a688ebf506712ec1399"
EXPECTED_MANIFEST_SHA = "78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a"
EXPECTED_MARKER_SHA = "cee81cb2d529d613942f85f07183701e81366d2d85c6c4640f67fa0485d8e689"
EXPECTED_SOURCE_MANIFEST_SHA = "b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a"

def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical_source_digest(manifest: dict) -> str:
    core={k:v for k,v in manifest.items() if k not in {'canonical_manifest_sha256','canonicalization','status','holdout100'}}
    return hashlib.sha256(json.dumps(core,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")).hexdigest()

def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--source-manifest", default="evidence/r2_10/d3/a3/m0_source_hash_manifest.json")
    ap.add_argument("--dataset-root", default=r"D:\I2A\r2-ycb")
    ap.add_argument("--run-root", default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--out", default=r"D:\I2A\r2_10_d3_a3_m1\m1_integrity_audit.json")
    ap.add_argument("--inventory-out", default=r"D:\I2A\r2_10_d3_a3_m1\m1_output_hash_inventory.json")
    a=ap.parse_args()

    source_path=Path(a.source_manifest).resolve()
    dataset_root=Path(a.dataset_root).resolve()
    run_root=Path(a.run_root).resolve()
    result_path=run_root/"materialization_result.json"
    manifest_path=run_root/"manifest.json"
    marker_path=run_root/"attempt_started.json"
    images_dir=run_root/"images"

    checks=[]
    def check(name, ok, detail): checks.append({'name':name,'pass':bool(ok),'detail':detail})

    result_sha=sha256_file(result_path)
    manifest_sha=sha256_file(manifest_path)
    marker_sha=sha256_file(marker_path)
    check('result_sha256_exact', result_sha==EXPECTED_RESULT_SHA, {'expected':EXPECTED_RESULT_SHA,'actual':result_sha})
    check('manifest_sha256_exact', manifest_sha==EXPECTED_MANIFEST_SHA, {'expected':EXPECTED_MANIFEST_SHA,'actual':manifest_sha})
    check('marker_sha256_exact', marker_sha==EXPECTED_MARKER_SHA, {'expected':EXPECTED_MARKER_SHA,'actual':marker_sha})

    result=json.loads(result_path.read_text(encoding="utf-8"))
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    source=json.loads(source_path.read_text(encoding="utf-8"))

    source_canonical=canonical_source_digest(source)
    check('source_manifest_canonical_exact', source.get('canonical_manifest_sha256')==EXPECTED_SOURCE_MANIFEST_SHA and source_canonical==EXPECTED_SOURCE_MANIFEST_SHA, {'field':source.get('canonical_manifest_sha256'),'actual':source_canonical})

    result_ok=(result.get('stage')=='R2.10-D3-A3-M1' and result.get('status')=='COMPLETE' and result.get('verdict')=='D3_A3_M1_RGBA_MATERIALIZATION_PASS' and result.get('case_count')==100 and result.get('png_count')==100 and result.get('manifest_sha256')==EXPECTED_MANIFEST_SHA and result.get('source_manifest_sha256')==EXPECTED_SOURCE_MANIFEST_SHA and result.get('source_hash_mismatches')==0 and result.get('degenerate_masks')==[] and result.get('reopen_mismatch_pixels')==0)
    check('materialization_result_exact', result_ok, {'verdict':result.get('verdict'),'case_count':result.get('case_count'),'png_count':result.get('png_count'),'manifest_sha256':result.get('manifest_sha256')})

    governance=result
    boundary_fields=['reconstruction_performed','neutral_rendering_performed','scoring_performed','review_labels_accessed','gt_utility_metrics_accessed','holdout_accessed']
    check('result_downstream_boundary_closed', all(governance.get(k) is False for k in boundary_fields), {k:governance.get(k) for k in boundary_fields})

    manifest_ok=(manifest.get('stage')=='R2.10-D3-A3-M1' and manifest.get('status')=='COMPLETE' and manifest.get('verdict')=='D3_A3_M1_RGBA_MATERIALIZATION_PASS' and manifest.get('dataset')=='YCB-D3-A3-fresh100' and manifest.get('case_count')==100 and manifest.get('source_manifest_sha256')==EXPECTED_SOURCE_MANIFEST_SHA)
    check('output_manifest_header_exact', manifest_ok, {'stage':manifest.get('stage'),'verdict':manifest.get('verdict'),'case_count':manifest.get('case_count'),'source_manifest_sha256':manifest.get('source_manifest_sha256')})

    contract=manifest.get('input_contract',{})
    contract_ok=(contract.get('pbm_background_value')==255 and contract.get('foreground_rule')=='pixel != 255' and contract.get('alpha_rule')=='foreground=255, background=0' and contract.get('background_rgb_policy')=='preserve_source_rgb')
    check('output_manifest_transform_contract_exact', contract_ok, contract)

    integ=manifest.get('integrity',{})
    integ_ok=(integ.get('source_hash_mismatches')==0 and integ.get('degenerate_masks')==[] and integ.get('reopen_mismatch_pixels')==0 and integ.get('png_count')==100 and integ.get('case_ids_unique') is True)
    check('output_manifest_integrity_summary_exact', integ_ok, integ)

    gov=manifest.get('governance',{})
    check('output_manifest_downstream_boundary_closed', all(gov.get(k) is False for k in boundary_fields), {k:gov.get(k) for k in boundary_fields})

    source_index={(x["object_id"],x["view_id"],x["kind"]):x for x in source["files"]}
    expected_case_ids=[f"{obj}__{view['view_id']}" for obj in source["objects"] for view in source["views"]]
    cases=manifest.get('cases',[])
    by_id={x.get("id"):x for x in cases}
    check('exact100_case_identity_set', len(cases)==100 and len(by_id)==100 and set(by_id)==set(expected_case_ids), {'manifest_cases':len(cases),'unique_ids':len(by_id),'expected_cases':len(expected_case_ids),'missing':sorted(set(expected_case_ids)-set(by_id))[:20],'extra':sorted(set(by_id)-set(expected_case_ids))[:20]})

    failures=[]
    inventory=[]
    for obj in source['objects']:
        for view in source['views']:
            vid=view['view_id']
            cid=f"{obj}__{vid}"
            c=by_id.get(cid)
            if c is None:
                failures.append({'id':cid,'reason':'missing_case'})
                continue
            rgb_ev=source_index[(obj,vid,'rgb')]
            mask_ev=source_index[(obj,vid,'mask')]
            rgb_path=dataset_root/Path(rgb_ev['relative_path'])
            mask_path=dataset_root/Path(mask_ev['relative_path'])
            png_path=run_root/Path(c['input_png'])

            if not rgb_path.is_file() or not mask_path.is_file() or not png_path.is_file():
                failures.append({'id':cid,'reason':'missing_file'})
                continue
            if sha256_file(rgb_path)!=rgb_ev['sha256'] or sha256_file(mask_path)!=mask_ev['sha256']:
                failures.append({'id':cid,'reason':'source_sha_mismatch'})
                continue
            if c.get('source_rgb_sha256')!=rgb_ev['sha256'] or c.get('source_mask_sha256')!=mask_ev['sha256']:
                failures.append({'id':cid,'reason':'manifest_source_binding_mismatch'})
                continue

            rgb=np.asarray(Image.open(rgb_path).convert("RGB"),dtype=np.uint8)
            mask=np.asarray(Image.open(mask_path).convert("L"),dtype=np.uint8)
            if rgb.shape[:2]!=mask.shape:
                failures.append({'id':cid,'reason':'source_dimension_mismatch'})
                continue
            fg=mask!=255
            fg_n=int(np.count_nonzero(fg)); total=int(fg.size)
            if fg_n==0 or fg_n==total:
                failures.append({'id':cid,'reason':'degenerate_mask'})
                continue
            alpha=np.where(fg,255,0).astype(np.uint8)
            expected=np.dstack([rgb,alpha])
            raw_sha=sha256_bytes(expected.tobytes(order='C'))
            png_sha=sha256_file(png_path)
            actual=np.asarray(Image.open(png_path).convert("RGBA"),dtype=np.uint8)
            bad_pixels=int(np.count_nonzero(np.any(actual!=expected,axis=2))) if actual.shape==expected.shape else -1

            reasons=[]
            if c.get('raw_rgba_sha256')!=raw_sha: reasons.append('raw_rgba_sha_mismatch')
            if c.get('png_sha256')!=png_sha: reasons.append('png_sha_mismatch')
            if c.get('width')!=int(expected.shape[1]) or c.get('height')!=int(expected.shape[0]): reasons.append('dimension_metadata_mismatch')
            if bad_pixels!=0: reasons.append('pixel_mismatch')
            if abs(float(c.get('foreground_fraction'))-(fg_n/total))>1e-15: reasons.append('foreground_fraction_mismatch')
            if reasons:
                failures.append({'id':cid,'reason':','.join(reasons),'bad_pixels':bad_pixels})
                continue

            inventory.append({'id':cid,'object_id':obj,'view_id':vid,'png_relative_path':c['input_png'].replace('\\','/'),'png_sha256':png_sha,'raw_rgba_sha256':raw_sha,'width':int(expected.shape[1]),'height':int(expected.shape[0]),'foreground_fraction':fg_n/total})

    disk_pngs=sorted(p.name for p in images_dir.glob('*.png'))
    expected_pngs=sorted(f'{cid}.png' for cid in expected_case_ids)
    exact_files=(disk_pngs==expected_pngs)
    check('exact100_png_file_set', exact_files, {'disk_count':len(disk_pngs),'expected_count':len(expected_pngs),'missing':sorted(set(expected_pngs)-set(disk_pngs))[:20],'extra':sorted(set(disk_pngs)-set(expected_pngs))[:20]})
    check('independent_pixel_reconstruction_exact100', len(failures)==0 and len(inventory)==100, {'verified_cases':len(inventory),'failure_count':len(failures),'failures':failures[:20]})

    inventory_doc={'stage':'R2.10-D3-A3-M1-OUTPUT-INVENTORY','status':'FROZEN_BY_PREAUDIT_MANIFEST_HASH_AND_INDEPENDENTLY_REVERIFIED','materialization_manifest_sha256':EXPECTED_MANIFEST_SHA,'source_manifest_sha256':EXPECTED_SOURCE_MANIFEST_SHA,'case_count':len(inventory),'cases':inventory,'holdout100':'SEALED'}
    inv_path=Path(a.inventory_out); inv_path.parent.mkdir(parents=True,exist_ok=True); inv_path.write_text(json.dumps(inventory_doc,indent=2)+'\n',encoding='utf-8')
    inventory_sha=sha256_file(inv_path)

    failed=[x for x in checks if not x['pass']]
    verdict='D3_A3_M1_OUTPUT_INTEGRITY_AUDIT_PASS' if not failed else 'D3_A3_M1_OUTPUT_INTEGRITY_AUDIT_FAIL'
    out={'stage':'R2.10-D3-A3-M1-INTEGRITY','status':'COMPLETE','verdict':verdict,'checks_passed':len(checks)-len(failed),'checks_failed':len(failed),'check_count':len(checks),'checks':checks,'verified_cases':len(inventory),'materialization_result_sha256':result_sha,'materialization_manifest_sha256':manifest_sha,'attempt_marker_sha256':marker_sha,'output_hash_inventory':str(inv_path),'output_hash_inventory_sha256':inventory_sha,'source_manifest_sha256':EXPECTED_SOURCE_MANIFEST_SHA,'image_decode_performed':True,'visual_review_performed':False,'network_access_performed':False,'reconstruction_performed':False,'neutral_rendering_performed':False,'scoring_performed':False,'review_performed':False,'holdout_accessed':False,'holdout100':'SEALED'}
    op=Path(a.out); op.parent.mkdir(parents=True,exist_ok=True); op.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(out,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
