from __future__ import annotations
import argparse,csv,json,math,sys
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
SCRIPTS=HERE.parent/'scripts'
if str(SCRIPTS) not in sys.path:sys.path.insert(0,str(SCRIPTS))

from po_dino_lib import crop_square_rgba,image_to_tensor,patch_mask,symmetric_patch_nn_cosine,DIRECTIONS
from dino_source import validate_local_snapshot,sha256_file

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--case-manifest',required=True)
    ap.add_argument('--dataset-root',required=True)
    ap.add_argument('--renders-root',required=True)
    ap.add_argument('--model-local-dir',required=True)
    ap.add_argument('--device',default='auto')
    ap.add_argument('--out',required=True)
    a=ap.parse_args()

    import torch
    from transformers import AutoModel

    info=validate_local_snapshot(a.model_local_dir)
    config_sha256=sha256_file(Path(info['model_dir'])/'config.json')

    if a.device=='auto':
        if hasattr(torch,'xpu') and torch.xpu.is_available():device='xpu'
        elif torch.cuda.is_available():device='cuda'
        else:device='cpu'
    else:device=a.device

    model=AutoModel.from_pretrained(info['model_dir'],local_files_only=True)
    model.eval().to(device)

    rows=list(csv.DictReader(open(a.case_manifest,encoding='utf-8-sig')))
    if len(rows)!=120:raise RuntimeError(f'expected 120 cases, got {len(rows)}')

    def encode(img):
        x=torch.from_numpy(image_to_tensor(img))[None].to(device)
        with torch.no_grad():
            h=model(pixel_values=x).last_hidden_state[0,1:].float().cpu().numpy()
        grid=int(round(math.sqrt(h.shape[0])))
        if grid*grid!=h.shape[0]:raise RuntimeError(f'patch token count is not square: {h.shape}')
        return h,grid

    outrows=[]
    for i,r in enumerate(rows,1):
        srcp=Path(a.dataset_root)/'staged500'/'images'/f"{r['case_id']}.png"
        simg,smask=crop_square_rgba(Image.open(srcp));stok,grid=encode(simg);ssel=patch_mask(smask,grid=grid)
        for view_id,_ in DIRECTIONS:
            rp=Path(a.renders_root)/r['review_id']/f'{view_id}.png'
            rim,rmask=crop_square_rgba(Image.open(rp));rtok,rgrid=encode(rim)
            if rgrid!=grid:raise RuntimeError('source/render patch-grid mismatch')
            rsel=patch_mask(rmask,grid=grid)
            sc=symmetric_patch_nn_cosine(stok,rtok,ssel,rsel)
            outrows.append({
                'review_id':r['review_id'],
                'case_id':r['case_id'],
                'object_id':r['object_id'],
                'view_id':view_id,
                'view_score':sc,
            })
        print(f'[{i}/{len(rows)}] {r["review_id"]} extracted 26 view scores',flush=True)

    if len(outrows)!=3120:raise RuntimeError(f'expected 3120 rows, got {len(outrows)}')
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=['review_id','case_id','object_id','view_id','view_score'])
        w.writeheader();w.writerows(outrows)

    prov={
        'stage':'R2.4-B-FMD',
        'parent_candidate':'PO-DINO-MVC-v1',
        'purpose':'diagnostic_only',
        'model_id':info['model_id'],
        'revision':info['revision'],
        'pytorch_model_sha256':info['pytorch_model_sha256'],
        'config_sha256':config_sha256,
        'model_load_mode':'local_verified_snapshot',
        'device':device,
        'cases':120,
        'directions':26,
        'rows':3120,
        'labels_accessed_during_extraction':False,
        'holdout_accessed':False,
    }
    Path(str(out)+'.provenance.json').write_text(json.dumps(prov,indent=2),encoding='utf-8')
    print(f'FMD EXTRACTION PASS 120 x 26 = 3120: {out}',flush=True)

if __name__=='__main__':main()
