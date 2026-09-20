from pathlib import Path
import importlib.util,json,tempfile,csv

HERE=Path(__file__).resolve().parent
REPO=HERE.parent

def load(name,file):
    p=HERE/file;spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    contract=json.loads((REPO/'contracts'/'r2_8_a_complementarity.json').read_text(encoding='utf-8'))
    assert contract['diagnostic_only'] is True
    assert contract['fusion_candidate_allowed'] is False
    assert contract['weighted_score_fitting'] is False
    assert contract['bootstrap']['seed']==20260922
    b=load('builder','build_unlabeled_matrix.py')
    assert abs(b.pearson([1,2,3],[1,2,3])-1.0)<1e-12
    assert abs(b.spearman([3,1,2],[30,10,20])-1.0)<1e-12
    a=load('analyzer','analyze_complementarity.py')
    same=[[(1.0,1.0),(0.0,0.0),(1.0,1.0)]]
    s=a.summarize(same)
    assert s['oracle_gain']==0.0
    comp=[[(1.0,0.0),(0.0,1.0)]]
    s=a.summarize(comp)
    assert s['dino']==0.5 and s['xfeat']==0.5 and s['oracle']==1.0 and s['oracle_gain']==0.5
    assert s['dino_better']==0.5 and s['xfeat_better']==0.5
    print('10/10 R2.8-A contract tests PASS')

if __name__=='__main__':main()
