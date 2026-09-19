from __future__ import annotations
import argparse,csv,json,math
from pathlib import Path
from PIL import Image
from po_dino_lib import crop_square_rgba,image_to_tensor,patch_mask,best_view_score,DIRECTIONS

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--case-manifest',required=True)
    ap.add_argument('--dataset-root',required=True)
    ap.add_argument('--renders-root',required=True)
    ap.add_argument('--model',default='facebook/dino-vitb16')
    ap.add_argument('--revision',default='f010b0593df30cda23c40c5fb62811f21e53f5ec')
    ap.add_argument('--device',default='auto')
    ap.add_argument('--allow-download',action='store_true')
    ap.add_argument('--out',required=True)
    a=ap.parse_args()
    import torch
    from transformers import AutoModel
    if a.device=='auto':
        if hasattr(torch,'xpu') and torch.xpu.is_available():device='xpu'
        elif torch.cuda.is_available():device='cuda'
        else:device='cpu'
    else:device=a.device
    model=AutoModel.from_pretrained(a.model,revision=a.revision,local_files_only=not a.allow_download)
    model.eval().to(device)
    resolved=getattr(model.config,'_commit_hash',None)
    rows=list(csv.DictReader(open(a.case_manifest,encoding='utf-8-sig')))
    outrows=[]
    def encode(img):
        x=torch.from_numpy(image_to_tensor(img))[None].to(device)
        with torch.no_grad():
            h=model(pixel_values=x).last_hidden_state[0,1:].float().cpu().numpy()
        grid=int(round(math.sqrt(h.shape[0])))
        if grid*grid!=h.shape[0]:raise RuntimeError(f'patch token count is not square: {h.shape}')
        return h,grid
    for i,r in enumerate(rows,1):
        srcp=Path(a.dataset_root)/'staged500'/'images'/f"{r['case_id']}.png"
        simg,smask=crop_square_rgba(Image.open(srcp)); stok,grid=encode(simg); ssel=patch_mask(smask,grid=grid)
        views=[]
        for did,_ in DIRECTIONS:
            rp=Path(a.renders_root)/r['review_id']/f'{did}.png'
            rim,rmask=crop_square_rgba(Image.open(rp)); rtok,rgrid=encode(rim)
            if rgrid!=grid:raise RuntimeError('source/render patch-grid mismatch')
            rsel=patch_mask(rmask,grid=grid)
            views.append((did,rtok,rsel))
        best_id,score=best_view_score(stok,ssel,views)
        outrows.append({'review_id':r['review_id'],'case_id':r['case_id'],'object_id':r['object_id'],'score':score,'outer_fold':r['object_id'],'best_view':best_id})
        print(f"[{i}/{len(rows)}] {r['review_id']} score={score:.6f} view={best_id}",flush=True)
    fields=list(outrows[0])
    with open(a.out,'w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(outrows)
    prov={
        'candidate':'PO-DINO-MVC-v1',
        'model':a.model,
        'requested_revision':a.revision,
        'resolved_commit_hash':resolved,
        'device':device,
        'cases':len(rows),
        'labels_accessed_during_scoring':False,
        'holdout_accessed':False
    }
    Path(str(a.out)+'.provenance.json').write_text(json.dumps(prov,indent=2),encoding='utf-8')
if __name__=='__main__':main()
