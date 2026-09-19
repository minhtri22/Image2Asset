from __future__ import annotations
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
from dino_source import validate_local_snapshot

OFFLINE_ENV_KEYS=('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE')

def expected_render_names():
    return {
        f"d{x:+d}{y:+d}{z:+d}.png"
        for x in (-1,0,1)
        for y in (-1,0,1)
        for z in (-1,0,1)
        if not (x==0 and y==0 and z==0)
    }

def absolute_path(path):
    return Path(path).expanduser().resolve()

def model_env(allow_download):
    env=os.environ.copy()
    if allow_download:
        removed=[k for k in OFFLINE_ENV_KEYS if k in env]
        for k in OFFLINE_ENV_KEYS:env.pop(k,None)
        print(
            'DINO DOWNLOAD POLICY remote enabled; cleared inherited offline flags: '
            + (','.join(removed) if removed else 'none'),
            flush=True,
        )
    return env

def reset_scoring_outputs(raw,pred,ev):
    if ev.exists():shutil.rmtree(ev)
    for p in (raw,Path(str(raw)+'.provenance.json'),pred):
        if p.exists():p.unlink()

def reset_generated_renders(renders):
    if renders.exists():shutil.rmtree(renders)

def preflight_dino_model(model,revision,allow_download,model_local_dir=None):
    if model_local_dir:
        info=validate_local_snapshot(model_local_dir)
        print(
            'DINO LOCAL SNAPSHOT VERIFY PASS '
            f"{info['model_id']}@{info['revision']} sha256={info['pytorch_model_sha256']}",
            flush=True,
        )
        code=(
            "import sys;"
            "from transformers import AutoModel;"
            "m=AutoModel.from_pretrained(sys.argv[1],local_files_only=True);"
            "print('DINO MODEL PREFLIGHT PASS local_verified_snapshot',flush=True)"
        )
        subprocess.run([sys.executable,'-c',code,info['model_dir']],check=True,env=model_env(False))
        return
    code=(
        "import sys;"
        "from transformers import AutoModel;"
        "m=AutoModel.from_pretrained(sys.argv[1],revision=sys.argv[2],"
        "local_files_only=(sys.argv[3]=='0'));"
        "print('DINO MODEL PREFLIGHT PASS',getattr(m.config,'_commit_hash',None),flush=True)"
    )
    subprocess.run(
        [sys.executable,'-c',code,model,revision,'1' if allow_download else '0'],
        check=True,
        env=model_env(allow_download),
    )

def verify_neutral_renders(manifest_path,renders_root):
    manifest_path=absolute_path(manifest_path);renders_root=absolute_path(renders_root)
    items=json.loads(manifest_path.read_text(encoding='utf-8'))
    if len(items)!=120:raise RuntimeError(f'expected 120 R2.4-B cases, got {len(items)}')
    expected=expected_render_names()
    bad=[]
    total_png=0
    for it in items:
        od=renders_root/it['review_id']
        got={p.name for p in od.glob('*.png')} if od.is_dir() else set()
        total_png += len(got)
        missing=sorted(expected-got);extra=sorted(got-expected)
        if missing or extra:
            bad.append((it['review_id'],missing,extra))
    if bad:
        rid,missing,extra=bad[0]
        raise RuntimeError(
            f'render completeness FAIL: root={renders_root} {len(bad)} case(s) invalid; '
            f'first={rid} missing={missing[:3]} extra={extra[:3]}'
        )
    if total_png!=3120:raise RuntimeError(f'render total mismatch: expected 3120 PNG, got {total_png}')
    print(f'RENDER VERIFY PASS root={renders_root} 120/120 x 26 = 3120',flush=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--repo-root',required=True);ap.add_argument('--dataset-root',required=True);ap.add_argument('--blender',required=True)
    ap.add_argument('--artifact-root');ap.add_argument('--calibration-zip');ap.add_argument('--replay-zip')
    ap.add_argument('--model',default='facebook/dino-vitb16')
    ap.add_argument('--revision',default='f010b0593df30cda23c40c5fb62811f21e53f5ec')
    ap.add_argument('--model-local-dir');ap.add_argument('--existing-renders-dir')
    ap.add_argument('--device',default='auto');ap.add_argument('--allow-download',action='store_true')
    ap.add_argument('--out-dir',required=True);a=ap.parse_args()
    if not (a.artifact_root or a.calibration_zip or a.replay_zip):raise SystemExit('provide --artifact-root and/or evidence ZIP(s)')
    if a.model_local_dir and a.allow_download:raise SystemExit('--model-local-dir and --allow-download are mutually exclusive')
    repo=absolute_path(a.repo_root);out=absolute_path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    assets=out/'assets';generated_renders=out/'renders';raw=out/'po_dino_scores_unlabeled.csv';pred=out/'po_dino_oof.csv';ev=out/'evaluation'
    renders=absolute_path(a.existing_renders_dir) if a.existing_renders_dir else generated_renders
    frozen=repo/'inputs'/'FROZEN_REVIEW_LABELS_METRICS.csv'
    print(f'R2.4-B PATHS out={out} renders={renders}',flush=True)
    cmd=[sys.executable,str(repo/'r2_4_b/scripts/prepare_assets.py'),'--frozen-table',str(frozen),'--out-dir',str(assets)]
    for k,v in [('--artifact-root',a.artifact_root),('--calibration-zip',a.calibration_zip),('--replay-zip',a.replay_zip)]:
        if v:cmd += [k,v]
    subprocess.run(cmd,check=True)
    reset_scoring_outputs(raw,pred,ev)
    if not a.existing_renders_dir:reset_generated_renders(generated_renders)
    preflight_dino_model(a.model,a.revision,a.allow_download,a.model_local_dir)
    if a.existing_renders_dir:
        print(f'REUSING EXISTING RENDERS {renders}; Blender skipped',flush=True)
    else:
        subprocess.run(
            [a.blender,'--background','--python-exit-code','1','--python',str(repo/'r2_4_b/blender/render_neutral_multiview.py'),
             '--','--manifest',str(assets/'manifest.json'),'--out-dir',str(renders)],
            check=True,
        )
    verify_neutral_renders(assets/'manifest.json',renders)
    cmd=[sys.executable,str(repo/'r2_4_b/scripts/score_po_dino.py'),'--case-manifest',str(assets/'case_manifest.csv'),'--dataset-root',a.dataset_root,'--renders-root',str(renders),'--model',a.model,'--revision',a.revision,'--device',a.device,'--out',str(raw)]
    if a.model_local_dir:cmd += ['--model-local-dir',a.model_local_dir]
    if a.allow_download:cmd.append('--allow-download')
    subprocess.run(cmd,check=True,env=model_env(a.allow_download))
    subprocess.run([sys.executable,str(repo/'r2_4_b/scripts/attach_labels.py'),'--scores',str(raw),'--frozen-table',str(frozen),'--out',str(pred)],check=True)
    subprocess.run([sys.executable,str(repo/'analysis/quality_gate_eval/evaluate_selective_gate.py'),'--predictions',str(pred),'--contract',str(repo/'contracts/quality_gate_target_evaluation_v1.json'),'--out-dir',str(ev)],check=True)
    print(f'R2.4-B complete: {out}')
if __name__=='__main__':main()
