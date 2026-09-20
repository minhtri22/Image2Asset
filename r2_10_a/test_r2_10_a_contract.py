from pathlib import Path
import json
REPO=Path(__file__).resolve().parent.parent

def main():
    c=json.loads((REPO/'contracts'/'po_dino_xfeat_conj_v1.json').read_text(encoding='utf-8'))
    a=json.loads((REPO/'contracts'/'r2_10_a_fresh_dev_identity_allocation.json').read_text(encoding='utf-8'))
    src=(REPO/'r2_10_a'/'build_label_free_reference.py').read_text(encoding='utf-8')
    assert c['candidate_id']=='PO-DINO-XFEAT-CONJ-v1'
    assert c['score']['joint_score']=='min(dino_rank, xfeat_rank)'
    assert c['score']['learned_weights'] is False
    assert c['evaluation_boundary']['current_120_review_labels']=='FORBIDDEN for this candidate'
    assert len(a['fresh_development_identities'])==10
    assert a['source_views']['generation_authorized'] is False
    assert a['labels']['generation_or_review_authorized'] is False
    assert 'review_label' not in src
    assert 'FROZEN_REVIEW_LABELS' not in src
    assert 'holdout.csv' not in src.lower()
    print('10/10 R2.10-A contract tests PASS')
if __name__=='__main__':main()
