from pathlib import Path
import json
REPO=Path(__file__).resolve().parent.parent

def main():
    c=json.loads((REPO/'contracts'/'r2_10_c2_remote_acquisition_preflight.json').read_text(encoding='utf-8'))
    src=(REPO/'r2_10_c2'/'remote_acquisition_preflight.py').read_text(encoding='utf-8')
    assert c['stage']=='R2.10-C2'
    assert len(c['acquisition_targets'])==10
    assert c['source_contract']['required_file_type']=='berkeley_rgbd'
    assert c['source_contract']['public_downloader_reference']['git_blob_sha']=='ff8adb2a2b0c8503a760cf6a5f1d577bc8bfffa7'
    assert c['preflight']['archive_download_performed'] is False
    assert c['governance']['no_archive_download'] is True
    assert c['governance']['no_extraction'] is True
    assert 'Range' in src and 'bytes=0-0' in src
    assert '_berkeley_rgbd.tgz' in src
    assert 'archive_download_performed":False' in src
    assert 'review_labels_accessed":False' in src
    assert 'holdout_accessed":False' in src
    print('12/12 R2.10-C2 contract tests PASS')
if __name__=='__main__':main()
