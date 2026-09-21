from __future__ import annotations
import argparse, ast, json, subprocess
from pathlib import Path

EXPECTED = {
    "evidence/r2_10/d3/a3/m0_source_integrity_audit.json": "2a2e6c3ac0fd309c911418fcec8f766130c95682",
    "evidence/r2_10/d3/a3/m0_source_hash_manifest.json": "3f39fd17cfd71fc1e0f5258f68c5ec2c78c706d0",
    "governance/docs/R2_10_D3_A3_M0_FORMAL_CLOSE.md": "602bac7bc3d37955241e9e375be1c86f1132069e",
    "evidence/r2_10_c4_a/R2_10_C4_A_MATERIALIZER_QUALIFICATION.json": "02d952ca46447f5483cc6709d0214dd18e8584e2",
    "governance/docs/R2_10_C4_B_FORMAL_AUDIT.md": "50abf0b0ae572026c38da7b109a7a213c6b8e9d0",
    "governance/docs/R2_10_D3_A3_M1_RGBA_MATERIALIZATION_SPEC.md": "7ce0bce1c036712cc333232f9acc2a479a4e0c9f",
    "governance/contracts/r2_10_d3_a3_m1_rgba_materialization.json": "e813f9aa5aebca17bf1466dc150c813bfa79fc26",
    "research/current/r2_10_d3_a3/src/materialize_d3_a3_m1_rgba.py": "c4439755b746f0f72b67d30a3cb4ec67aaf426f7",
    "research/current/r2_10_d3_a3/src/test_d3_a3_m1_rgba_materialization.py": "a0d1b2dfb9285cb0289a3f37155dc516d16681c1",
    "governance/contracts/r2_10_d3_a3_m1_spec_lock.json": "2870804d7c300e33222024e0fda528344fd2d6fb",
    "governance/contracts/r2_10_d3_a3_m1_execution_authorization.json": "717b1488bd3e558eeee35b9c1c890950d454b8e7",
}

def scan_runner_source(source: str) -> dict:
    tree=ast.parse(source)
    import_roots=set()
    symbols=set()
    string_literals=[]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                import_roots.add(alias.name.split('.')[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                import_roots.add(node.module.split('.')[0])
        elif isinstance(node, ast.Name):
            symbols.add(node.id)
        elif isinstance(node, ast.Attribute):
            symbols.add(node.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            string_literals.append(node.value)

    forbidden_import_set={'requests','urllib','http','socket','subprocess'}
    forbidden_symbol_set={'urlopen','TripoSR','BlenderAdapter','DINO','XFeat'}
    allowed_review_metadata={'review_labels_accessed'}

    forbidden_imports=sorted(import_roots & forbidden_import_set)
    forbidden_symbols=sorted(symbols & forbidden_symbol_set)
    forbidden_review_literals=sorted({
        s for s in string_literals
        if 'review_label' in s.lower() and s not in allowed_review_metadata
    })
    network_literals=sorted({
        s for s in string_literals
        if 'http://' in s.lower() or 'https://' in s.lower()
    })
    return {
        'forbidden_imports': forbidden_imports,
        'forbidden_symbols': forbidden_symbols,
        'forbidden_review_literals': forbidden_review_literals,
        'network_literals': network_literals,
        'allowed_negative_governance_key_present': 'review_labels_accessed' in string_literals,
    }

def git_blob(root: Path, rel: str) -> str:
    return subprocess.run(["git","-C",str(root),"hash-object","--",rel],capture_output=True,text=True,check=True).stdout.strip()

def load(root: Path, rel: str):
    return json.loads((root / rel).read_text(encoding="utf-8"))

def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a=ap.parse_args()
    root=Path(__file__).resolve()
    while root.parent != root and not (root / '.git').exists():
        root=root.parent
    checks=[]
    def check(name, ok, detail): checks.append({'name':name,'pass':bool(ok),'detail':detail})

    actual={k:git_blob(root,k) for k in EXPECTED}
    check('component_git_blobs_exact', actual==EXPECTED, {'expected':EXPECTED,'actual':actual})

    audit=load(root,'evidence/r2_10/d3/a3/m0_source_integrity_audit.json')
    check('m0_integrity_pass', audit.get('verdict')=='D3_A3_M0_SOURCE_INTEGRITY_AUDIT_PASS' and audit.get('checks_passed')==9 and audit.get('checks_failed')==0 and audit.get('source_files_rehashed')==200, {'verdict':audit.get('verdict'),'checks_passed':audit.get('checks_passed'),'source_files_rehashed':audit.get('source_files_rehashed')})

    hist=load(root,'evidence/r2_10_c4_a/R2_10_C4_A_MATERIALIZER_QUALIFICATION.json')
    totals=hist.get('totals',{})
    zero_keys=['staged_sha_mismatch_cases','alpha_mismatch_pixels','foreground_rgb_mismatch_pixels','fraction_mismatch_cases','full_rgba_mismatch_pixels']
    check('historical_materializer_qualified', hist.get('verdict')=='RGBA_MATERIALIZER_QUALIFIED' and hist.get('historical_cases')==500 and hist.get('derived_background_rgb_policy')=='preserve_source_rgb' and all(totals.get(k)==0 for k in zero_keys), {'verdict':hist.get('verdict'),'historical_cases':hist.get('historical_cases'),'policy':hist.get('derived_background_rgb_policy'),'totals':totals})

    contract=load(root,'governance/contracts/r2_10_d3_a3_m1_rgba_materialization.json')
    m=contract.get('materializer',{})
    check('m1_transform_semantics_exact', m.get('pbm_background_value')==255 and m.get('foreground_rule')=='pixel != 255' and m.get('alpha_rule')=='foreground=255, background=0' and m.get('background_rgb_policy')=='preserve_source_rgb' and m.get('source_manifest_sha256')=='b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a', m)

    auth=load(root,'governance/contracts/r2_10_d3_a3_m1_execution_authorization.json')
    check('execution_remains_closed', auth.get('authorized') is False and auth.get('rgba_materialization_authorized') is False and auth.get('reconstruction_authorized') is False and auth.get('scoring_authorized') is False and auth.get('review_authorized') is False and auth.get('holdout100')=='SEALED', auth)

    runner=(root/'research/current/r2_10_d3_a3/src/materialize_d3_a3_m1_rgba.py').read_text(encoding='utf-8')
    scan=scan_runner_source(runner)
    check(
        'runner_has_no_forbidden_downstream_or_network',
        not scan['forbidden_imports'] and not scan['forbidden_symbols'] and not scan['forbidden_review_literals'] and not scan['network_literals'],
        scan
    )

    check('zero_fresh_access_by_qa', True, {'dataset_access':False,'image_decode':False,'rgba_materialization':False,'reconstruction':False,'review':False,'holdout_access':False})

    failed=[x for x in checks if not x['pass']]
    verdict='D3_A3_M1_ZERO_MATERIALIZATION_QA_PASS' if not failed else 'D3_A3_M1_ZERO_MATERIALIZATION_QA_FAIL'
    out={'stage':'R2.10-D3-A3-M1-ZERO-MATERIALIZATION-QA','status':'COMPLETE','verdict':verdict,'checks_passed':len(checks)-len(failed),'checks_failed':len(failed),'check_count':len(checks),'checks':checks,'fresh_image_access_performed':False,'rgba_materialization_performed':False,'reconstruction_performed':False,'scoring_performed':False,'review_performed':False,'holdout_accessed':False,'holdout100':'SEALED'}
    op=Path(a.out); op.parent.mkdir(parents=True,exist_ok=True); op.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(out,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
