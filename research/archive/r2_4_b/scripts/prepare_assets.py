from __future__ import annotations
import argparse,csv,json,zipfile,shutil
from pathlib import Path

def zip_index(z):return {n.replace('\\','/'):n for n in z.namelist()}
def member(z,idx,suffix):
    ms=[orig for norm,orig in idx.items() if norm.endswith(suffix.replace('\\','/'))]
    return z.read(sorted(ms,key=len)[0]) if ms else None

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--frozen-table',required=True);ap.add_argument('--out-dir',required=True)
    ap.add_argument('--artifact-root');ap.add_argument('--calibration-zip');ap.add_argument('--replay-zip')
    a=ap.parse_args();out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    rows=list(csv.DictReader(open(a.frozen_table,encoding='utf-8-sig')))
    if any(r.get('split')=='holdout' for r in rows):raise SystemExit('HOLDOUT CONTAMINATION')
    zips=[]
    try:
        for zp in (a.calibration_zip,a.replay_zip):
            if zp:
                z=zipfile.ZipFile(zp);zips.append((z,zip_index(z)))
        manifest=[];missing=[]
        for r in rows:
            dst=out/f"{r['case_id']}.glb"; found=False
            if a.artifact_root:
                root=Path(a.artifact_root)
                candidates=[
                    root/'staging'/r['case_id']/'blender'/'final.glb',
                    root/r['case_id']/'blender'/'final.glb',
                    root/f"{r['case_id']}.glb"
                ]
                for p in candidates:
                    if p.exists():shutil.copy2(p,dst);found=True;break
            if not found:
                suf=f"staging/{r['case_id']}/blender/final.glb"
                for z,idx in zips:
                    b=member(z,idx,suf)
                    if b is not None:dst.write_bytes(b);found=True;break
            if found:manifest.append({'review_id':r['review_id'],'case_id':r['case_id'],'glb':str(dst.resolve())})
            else:missing.append(r['case_id'])
        if missing:raise SystemExit('MISSING FINAL.GLB: '+','.join(missing[:20])+('...' if len(missing)>20 else ''))
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        with (out/'case_manifest.csv').open('w',newline='',encoding='utf-8-sig') as h:
            w=csv.DictWriter(h,fieldnames=['review_id','case_id','object_id','outer_fold']);w.writeheader()
            for r in rows:w.writerow({'review_id':r['review_id'],'case_id':r['case_id'],'object_id':r['object_id'],'outer_fold':r['object_id']})
        print(f'ASSET PREP PASS {len(manifest)}/{len(rows)}')
    finally:
        for z,_ in zips:z.close()
if __name__=='__main__':main()
