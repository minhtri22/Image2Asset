from pathlib import Path
import json
REPO=Path(__file__).resolve().parent.parent

def main():
    c=json.loads((REPO/'contracts'/'r2_10_b_source_view_reconstruction.json').read_text(encoding='utf-8'))
    ps=(REPO/'RUN_R2_10_B_SOURCE_VIEW_RECONSTRUCTION_WINDOWS.ps1').read_text(encoding='utf-8')
    assert c['stage']=='R2.10-B'
    assert c['governance']['fresh_case_generation_authorized'] is False
    assert c['governance']['human_review_authorized'] is False
    assert c['governance']['no_view_rule_invention'] is True
    assert '$stagedRoot=Join-Path $dataset "staged500"' in ps
    assert '$manifestPath=Join-Path $stagedRoot "manifest.json"' in ps
    assert '$imagesPath=Join-Path $stagedRoot "images"' in ps
    assert 'DOWNLOAD_PROVENANCE.json' in ps
    assert 'generation_performed=$false' in ps
    assert 'review_labels_accessed=$false' in ps
    assert 'holdout_accessed=$false' in ps
    assert 'Get-FileHash -Algorithm SHA256' in ps
    assert '[System.IO.Path]::GetRelativePath' not in ps
    assert 'MakeRelativeUri' in ps
    assert 'UnescapeDataString' in ps
    print('15/15 R2.10-B contract tests PASS')

if __name__=='__main__':main()
