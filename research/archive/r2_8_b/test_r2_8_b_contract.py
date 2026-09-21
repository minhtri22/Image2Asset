from pathlib import Path
import importlib.util,json

HERE=Path(__file__).resolve().parent
REPO=HERE.parent

def load(name,file):
    p=HERE/file;spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    c=json.loads((REPO/'contracts'/'r2_8_b_margin_gate.json').read_text(encoding='utf-8'))
    assert c['diagnostic_only'] is True and c['production_candidate'] is False
    assert c['current_labels_used_to_define_rule'] is False
    assert c['evaluation']['bootstrap']['seed']==20260923
    f=load('freeze','freeze_margin_gate.py')
    assert abs(f.percentile([0,1,2,3],.25)-0.75)<1e-12
    e=load('eval','evaluate_margin_gate.py')
    assert e.gate_diff(2.0,-1.0,1.0,1.0)==2.0
    assert e.gate_diff(.5,-2.0,1.0,1.0)==-2.0
    assert e.gate_diff(1.0,-1.0,1.0,1.0)==0.0
    cells=[[(1.0,0.0,1.0),(0.0,1.0,1.0)]]
    s=e.summarize(cells)
    assert s['gate']==1.0 and s['dino']==0.5 and s['xfeat']==0.5
    print('9/9 R2.8-B contract tests PASS')

if __name__=='__main__':main()
