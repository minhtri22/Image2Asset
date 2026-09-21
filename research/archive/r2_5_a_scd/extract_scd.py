from __future__ import annotations
import argparse,csv,hashlib,json,math,sys
from collections import defaultdict
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
R2B_SCRIPTS=HERE.parent/'r2_4_b'/'scripts'
if str(R2B_SCRIPTS) not in sys.path:sys.path.insert(0,str(R2B_SCRIPTS))
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))

from po_dino_lib import crop_square_rgba,image_to_tensor,patch_mask
from dino_source import validate_local_snapshot,sha256_file
from spatial_lib import spatial_correspondence_diagnostic

EXPECTED_PER_VIEW_SHA256='31a5d72c6cb3022cda279cff1491b9853725e910271703275758a3d9b4852fcf'

def file_sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def read_parent_best_views(path):
    digest=file_sha256(path)
    if digest!=EXPECTED_PER_VIEW_SHA256:
        raise RuntimeError(f'frozen PER_VIEW_SCORES sha256 mismatch: got {digest}')
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=3120:raise RuntimeError(f'expected 3120 per-view rows, got {len(rows)}')
    by=defaultdict(list)
    for r in rows:by[r['review_id']].append(r)
    if len(by)!=120:raise RuntimeError(f'expected 120 review ids, got {len(by)}')
    out=[]
    for rid in sorted(by):
        rr=by[rid]
        if len(rr)!=26:raise RuntimeError(f'{rid}: expected 26 view rows, got {len(rr)}')
        case_ids={r['case_id'] for r in rr};objs={r['object_id'] for r in rr};views={r['view_id'] for r in rr}
        if len(case_ids)!=1 or len(objs)!=1 or len(views)!=26:raise RuntimeError(f'{rid}: inconsistent frozen view metadata')
        best=None
        for r in rr:
            sc=float(r['view_score'])
            if best is None or sc>best[1]:best=(r['view_id'],sc)
        out.append({
            'review_id':rid,'case_id':next(iter(case_ids)),'object_id':next(iter(objs)),
            'best_view':best[0],'parent_view_score':best[1],
        })
    return out,digest

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--dataset-root',required=True)
    ap.add_argument('--renders-root',required=True)
    ap.add_argument('--model-local-dir',required=True)
    ap.add_argument('--per-view-scores',required=True)
    ap.add_argument('--device',default='auto')
    ap.add_argument('--out',required=True)
    a=ap.parse_args()

    import torch
    from transformers import AutoModel

    cases,per_view_sha=read_parent_best_views(a.per_view_scores)
    info=validate_local_snapshot(a.model_local_dir)
    config_sha=sha256_file(Path(info['model_dir'])/'config.json')

    if a.device=='auto':
        if hasattr(torch,'xpu') and torch.xpu.is_available():device='xpu'
        elif torch.cuda.is_available():device='cuda'
        else:device='cpu'
    else:device=a.device

    model=AutoModel.from_pretrained(info['model_dir'],local_files_only=True)
    model.eval().to(device)

    def encode(img):
        x=torch.from_numpy(image_to_tensor(img))[None].to(device)
        with torch.no_grad():
            h=model(pixel_values=x).last_hidden_state[0,1:].float().cpu().numpy()
        grid=int(round(math.sqrt(h.shape[0])))
        if grid*grid!=h.shape[0]:raise RuntimeError(f'patch token count is not square: {h.shape}')
        return h,grid

    outrows=[]
    for i,r in enumerate(cases,1):
        srcp=Path(a.dataset_root)/'staged500'/'images'/f"{r['case_id']}.png"
        rp=Path(a.renders_root)/r['review_id']/f"{r['best_view']}.png"
        simg,smask=crop_square_rgba(Image.open(srcp));stok,grid=encode(simg);ssel=patch_mask(smask,grid=grid)
        rim,rmask=crop_square_rgba(Image.open(rp));rtok,rgrid=encode(rim)
        if rgrid!=grid:raise RuntimeError('source/render patch-grid mismatch')
        rsel=patch_mask(rmask,grid=grid)
        d=spatial_correspondence_diagnostic(stok,rtok,ssel,rsel,grid)
        diff=abs(d['cosine_score']-r['parent_view_score'])
        if diff>1e-6:
            raise RuntimeError(f"{r['review_id']}: parent cosine reproduction FAIL abs_diff={diff}")
        outrows.append({
            'review_id':r['review_id'],'case_id':r['case_id'],'object_id':r['object_id'],
            'best_view':r['best_view'],'parent_view_score':r['parent_view_score'],
            'recomputed_view_score':d['cosine_score'],
            'spatial_distortion':d['spatial_distortion'],'spatial_coherence':d['spatial_coherence'],
            'forward_distortion':d['forward_distortion'],'backward_distortion':d['backward_distortion'],
            'source_patch_count':d['source_patch_count'],'render_patch_count':d['render_patch_count'],
        })
        print(f"[{i}/{len(cases)}] {r['review_id']} view={r['best_view']} coherence={d['spatial_coherence']:.6f}",flush=True)

    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(outrows[0]));w.writeheader();w.writerows(outrows)
    prov={
        'stage':'R2.5-A-SCD','purpose':'diagnostic_only','parent_candidate':'PO-DINO-MVC-v1',
        'parent_fmd':'R2.4-B-FMD',
        'model_id':info['model_id'],'revision':info['revision'],
        'pytorch_model_sha256':info['pytorch_model_sha256'],'config_sha256':config_sha,
        'frozen_per_view_scores_sha256':per_view_sha,
        'device':device,'cases':len(outrows),'labels_accessed_during_extraction':False,'holdout_accessed':False,
    }
    Path(str(out)+'.provenance.json').write_text(json.dumps(prov,indent=2),encoding='utf-8')
    print(f'SCD EXTRACTION PASS {len(outrows)}/120: {out}',flush=True)

if __name__=='__main__':main()
