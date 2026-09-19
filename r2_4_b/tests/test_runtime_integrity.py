from pathlib import Path
import importlib.util,json,tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

def load_runner():
    p=ROOT/'scripts'/'run_r2_4_b.py'
    spec=importlib.util.spec_from_file_location('run_r2_4_b',p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def main():
    renderer=(ROOT/'blender'/'render_neutral_multiview.py').read_text(encoding='utf-8')
    runner=(ROOT/'scripts'/'run_r2_4_b.py').read_text(encoding='utf-8')
    assert "sc.render.engine='BLENDER_EEVEE'" in renderer
    assert "'--python-exit-code','1'" in runner
    assert 'preflight_dino_model(a.model,a.revision,a.allow_download)' in runner
    assert runner.index('preflight_dino_model(a.model,a.revision,a.allow_download)') < runner.index("[a.blender,'--background'")
    mod=load_runner()
    assert len(mod.expected_render_names())==26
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
    print('6/6 runtime-integrity tests PASS')
if __name__=='__main__':main()
