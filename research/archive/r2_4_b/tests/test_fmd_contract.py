from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
DIAG=ROOT/'diagnostics'

def load_analyzer():
    p=DIAG/'analyze_fmd.py'
    spec=importlib.util.spec_from_file_location('analyze_fmd',p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def main():
    extractor=(DIAG/'extract_per_view_scores.py').read_text(encoding='utf-8')
    analyzer_src=(DIAG/'analyze_fmd.py').read_text(encoding='utf-8')
    protocol=(ROOT.parent/'docs'/'R2_4_B_FMD_PROTOCOL.md').read_text(encoding='utf-8')
    wrapper=(ROOT.parent/'RUN_R2_4_B_FMD_WINDOWS.ps1').read_text(encoding='utf-8')

    assert 'review_label' not in extractor
    assert 'FROZEN_REVIEW_LABELS' not in extractor
    assert 'attach_labels' not in extractor
    assert "'labels_accessed_during_extraction':False" in extractor
    assert 'PREREGISTERED_DIAGNOSTIC_NOT_RUN' in protocol
    assert 'candidate_promotion_allowed' in analyzer_src
    assert 'function Resolve-RepoPath' in wrapper
    assert '$caseManifestAbs=Resolve-RepoPath $CaseManifest' in wrapper
    assert '$archivedOofAbs=Resolve-RepoPath $ArchivedOof' in wrapper
    assert '[System.IO.Path]::GetFullPath($CaseManifest)' not in wrapper

    mod=load_analyzer()
    assert len(mod.expected_view_ids())==26

    s=mod.summarize_scores(list(range(26)))
    assert s['max']==25.0 and s['min']==0.0
    assert s['mean']==12.5 and s['median']==12.5
    assert s['q25']==6.25 and s['q10']==2.5
    assert s['top1_minus_top2']==1.0 and s['top1_minus_median']==12.5

    summaries=[{'review_id':'R001','max':0.5}]
    oof=[{'review_id':'R001','score':0.5}]
    assert mod.consistency_gate(oof,summaries)==0.0

    bad=[{'review_id':'R001','max':0.6}]
    try:mod.consistency_gate(oof,bad)
    except RuntimeError as e:assert 'max reproduction FAIL' in str(e)
    else:raise AssertionError('max mismatch was not rejected')

    print('14/14 FMD contract tests PASS')

if __name__=='__main__':main()
