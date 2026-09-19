from pathlib import Path
import csv,tempfile,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;S=ROOT/'scripts'

def main():
    score=(S/'score_po_dino.py').read_text()
    assert 'review_label' not in score
    assert 'icp_aligned_chamfer' not in score and 'fscore' not in score.lower() and 'surface_p95' not in score
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);f=td/'frozen.csv';out=td/'a'
        rows=[{'review_id':'R1','case_id':'c1','split':'calibration','object_id':'o1','review_label':'accept'}]
        with f.open('w',newline='',encoding='utf-8-sig') as h:
            w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        art=td/'art'/'staging'/'c1'/'blender';art.mkdir(parents=True);(art/'final.glb').write_bytes(b'glb')
        subprocess.run([sys.executable,str(S/'prepare_assets.py'),'--frozen-table',str(f),'--out-dir',str(out),'--artifact-root',str(td/'art')],check=True,capture_output=True)
        cm=list(csv.DictReader(open(out/'case_manifest.csv',encoding='utf-8-sig')))
        assert list(cm[0])==['review_id','case_id','object_id','outer_fold']
        assert 'review_label' not in cm[0]
    print('4/4 governance tests PASS')
if __name__=='__main__':main()
