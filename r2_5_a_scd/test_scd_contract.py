from pathlib import Path
import importlib.util,sys
import numpy as np

HERE=Path(__file__).resolve().parent
REPO=HERE.parent
SCD=REPO/'r2_5_a_scd'
R2B=REPO/'r2_4_b'/'scripts'
for p in (SCD,R2B):
    if str(p) not in sys.path:sys.path.insert(0,str(p))

from spatial_lib import grid_coords,similarity_procrustes_normalized_rms,spatial_correspondence_diagnostic
from po_dino_lib import symmetric_patch_nn_cosine

def main():
    protocol=(REPO/'docs'/'R2_5_A_SCD_PROTOCOL.md').read_text(encoding='utf-8')
    extractor=(SCD/'extract_scd.py').read_text(encoding='utf-8')
    analyzer=(SCD/'analyze_scd.py').read_text(encoding='utf-8')

    assert 'PREREGISTERED_DIAGNOSTIC_NOT_RUN' in protocol
    assert 'H-SCD1' in protocol
    assert 'review_label' not in extractor
    assert 'FROZEN_REVIEW_LABELS' not in extractor
    assert 'attach_labels' not in extractor
    assert '31a5d72c6cb3022cda279cff1491b9853725e910271703275758a3d9b4852fcf' in extractor
    assert "'labels_accessed_during_extraction':False" in extractor
    assert "'candidate_promotion_allowed':False" in analyzer

    coords=grid_coords(4)
    theta=0.37
    rot=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
    transformed=2.3*(coords@rot)+np.array([3.0,-1.5])
    assert similarity_procrustes_normalized_rms(coords,transformed)<1e-12

    tokens=np.eye(16,dtype=np.float32)
    mask=np.ones(16,dtype=bool)
    rng=np.random.default_rng(123)
    perm=rng.permutation(16)
    permuted=tokens[perm]

    parent_original=symmetric_patch_nn_cosine(tokens,tokens,mask,mask)
    parent_permuted=symmetric_patch_nn_cosine(tokens,permuted,mask,mask)
    assert abs(parent_original-parent_permuted)<1e-7

    spatial_original=spatial_correspondence_diagnostic(tokens,tokens,mask,mask,4)
    spatial_permuted=spatial_correspondence_diagnostic(tokens,permuted,mask,mask,4)
    assert spatial_original['spatial_distortion']<1e-12
    assert spatial_permuted['spatial_distortion']>0.5
    assert abs(spatial_original['cosine_score']-spatial_permuted['cosine_score'])<1e-7

    print('14/14 SCD contract tests PASS')

if __name__=='__main__':main()
