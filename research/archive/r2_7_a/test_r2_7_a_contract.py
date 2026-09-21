from pathlib import Path
import importlib.util,json

HERE=Path(__file__).resolve().parent
REPO=HERE.parent

def load_scorer():
    p=HERE/'score_from_xf0.py';spec=importlib.util.spec_from_file_location('score_from_xf0',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def main():
    scorer=(HERE/'score_from_xf0.py').read_text(encoding='utf-8');wrapper=(REPO/'RUN_R2_7_A_WINDOWS.ps1').read_text(encoding='utf-8');contract=json.loads((REPO/'contracts'/'po_xfeat_mvc_v1.json').read_text(encoding='utf-8'))
    assert contract['candidate_id']=='PO-XFEAT-MVC-v1'
    assert contract['score']['formula_selected_from_utility_labels'] is False
    assert 'DINO features or DINO scores' in contract['forbidden_inputs']
    assert contract['decision']['fusion_before_complementarity']=='FORBIDDEN'
    assert "['review_label']" not in scorer
    assert '["review_label"]' not in scorer
    assert 'attach_labels' not in scorer
    assert 'FROZEN_REVIEW_LABELS' not in scorer
    assert 'chamfer' not in scorer.lower()
    assert 'po_dino' not in scorer.lower()
    assert wrapper.index('score_from_xf0.py') < wrapper.index('attach_labels.py') < wrapper.index('evaluate_selective_gate.py') < wrapper.index('adjudicate_po_xfeat.py')
    s=load_scorer()
    assert len(s.expected_view_ids())==26
    assert abs(s.coverage_sym(10,100,25)-0.2)<1e-12
    assert s.coverage_sym(0,100,25)==0.0
    assert abs(s.candidate_view_score(10,100,25,0.8)-0.16)<1e-12
    assert s.candidate_view_score(0,100,25,0.8)==0.0
    base=[]
    for v in sorted(s.expected_view_ids()):
        base.append({'review_id':'R001','case_id':'c','object_id':'o','view_id':v,'source_keypoints':'100','render_keypoints':'100','mutual_matches':'10','median_match_cosine':'0.5'})
    allrows=[]
    for i in range(120):
        rid=f'R{i+1:03d}'
        for r in base:
            q=dict(r);q['review_id']=rid;q['case_id']=f'c{i:03d}';q['object_id']=f'o{i%20:02d}';allrows.append(q)
    scores,diag=s.score_rows(allrows)
    assert len(scores)==120 and len(diag)==3120
    assert all(abs(float(x['score'])-0.05)<1e-12 for x in scores)
    print('20/20 R2.7-A contract tests PASS')

if __name__=='__main__':main()
