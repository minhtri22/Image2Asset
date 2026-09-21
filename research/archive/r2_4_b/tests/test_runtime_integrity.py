from pathlib import Path
import importlib.util,json,os,sys,tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SCRIPTS=ROOT/'scripts'
if str(SCRIPTS) not in sys.path:sys.path.insert(0,str(SCRIPTS))

def load_runner():
    p=SCRIPTS/'run_r2_4_b.py'
    spec=importlib.util.spec_from_file_location('run_r2_4_b',p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def good_config():
    return {
        'architectures':['ViTModel'],
        'model_type':'vit',
        'hidden_size':768,
        'image_size':224,
        'intermediate_size':3072,
        'num_attention_heads':12,
        'num_channels':3,
        'num_hidden_layers':12,
        'patch_size':16,
    }

def main():
    renderer=(ROOT/'blender'/'render_neutral_multiview.py').read_text(encoding='utf-8')
    runner=(SCRIPTS/'run_r2_4_b.py').read_text(encoding='utf-8')
    scorer=(SCRIPTS/'score_po_dino.py').read_text(encoding='utf-8')
    assert "sc.render.engine='BLENDER_EEVEE'" in renderer
    assert "'--python-exit-code','1'" in runner
    assert 'preflight_dino_model(a.model,a.revision,a.allow_download,a.model_local_dir)' in runner
    assert runner.index('preflight_dino_model(a.model,a.revision,a.allow_download,a.model_local_dir)') < runner.index("[a.blender,'--background'")
    assert "'--model-local-dir',a.model_local_dir" in runner
    assert "load_mode='local_verified_snapshot'" in scorer
    assert "--existing-renders-dir" in runner
    assert "REUSING EXISTING RENDERS" in runner
    mod=load_runner()
    from dino_source import validate_config,validate_local_snapshot,sha256_file,PYTORCH_MODEL_SHA256
    old={k:os.environ.get(k) for k in mod.OFFLINE_ENV_KEYS}
    try:
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        remote=mod.model_env(True)
        assert all(k not in remote for k in mod.OFFLINE_ENV_KEYS)
        local=mod.model_env(False)
        assert local['HF_HUB_OFFLINE']=='1' and local['TRANSFORMERS_OFFLINE']=='1'
    finally:
        for k,v in old.items():
            if v is None:os.environ.pop(k,None)
            else:os.environ[k]=v
    assert len(mod.expected_render_names())==26
    assert mod.absolute_path('.').is_absolute()
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);renders=td/'renders';renders.mkdir();sentinel=renders/'keep.png';sentinel.write_bytes(b'keep')
        raw=td/'raw.csv';raw.write_text('x',encoding='utf-8')
        pred=td/'pred.csv';pred.write_text('x',encoding='utf-8')
        prov=Path(str(raw)+'.provenance.json');prov.write_text('{}',encoding='utf-8')
        ev=td/'evaluation';ev.mkdir();(ev/'x').write_text('x',encoding='utf-8')
        mod.reset_scoring_outputs(raw,pred,ev)
        assert sentinel.exists() and not raw.exists() and not pred.exists() and not prov.exists() and not ev.exists()
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        cfg=td/'config.json';cfg.write_text(json.dumps(good_config()),encoding='utf-8')
        validate_config(cfg)
        bad=good_config();bad['patch_size']=14
        cfg.write_text(json.dumps(bad),encoding='utf-8')
        try:validate_config(cfg)
        except RuntimeError as e:assert 'config mismatch' in str(e)
        else:raise AssertionError('bad DINO config was not rejected')
        cfg.write_text(json.dumps(good_config()),encoding='utf-8')
        weights=td/'pytorch_model.bin';weights.write_bytes(b'not-the-real-model')
        assert sha256_file(weights)!=PYTORCH_MODEL_SHA256
        try:validate_local_snapshot(td)
        except RuntimeError as e:assert 'weights SHA256 mismatch' in str(e)
        else:raise AssertionError('bad DINO weights were not rejected')
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        items=[{'review_id':f'R{i:03d}','glb':'unused'} for i in range(120)]
        manifest=td/'manifest.json';manifest.write_text(json.dumps(items),encoding='utf-8')
        renders=td/'renders'
        for it in items:
            od=renders/it['review_id'];od.mkdir(parents=True)
            for name in mod.expected_render_names():(od/name).write_bytes(b'png')
        mod.verify_neutral_renders(manifest,renders)
        (renders/'R000'/next(iter(mod.expected_render_names()))).unlink()
        try:mod.verify_neutral_renders(manifest,renders)
        except RuntimeError as e:assert 'render completeness FAIL' in str(e)
        else:raise AssertionError('missing render was not rejected')
    print('17/17 runtime-integrity tests PASS')
if __name__=='__main__':main()
