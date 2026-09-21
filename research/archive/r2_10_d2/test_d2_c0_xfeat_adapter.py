from __future__ import annotations
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
ADAPTER=HERE/"xfeat_fresh_adapter.py"
QUAL=HERE/"qualify_d2_c0_xfeat_adapter.py"

spec=importlib.util.spec_from_file_location("x",ADAPTER)
x=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(x)
n=0
def ok(v,msg):
    global n
    if not v: raise AssertionError(msg)
    n+=1
ok(x.PINNED_COMMIT=="e92685f57f8318b18725c5c8c0bd28c7fe188d9a","commit")
ok(x.PINNED_WEIGHT_BLOB=="9da942e9c7406b8add3746bf98d4b1840233cd92","weight")
ok(x.TOP_K==1024 and x.DETECTION_THRESHOLD==0.05,"extractor settings")
ok(len(x.DIRECTIONS)==26 and x.expected_view_ids()=={d for d,_ in x.DIRECTIONS},"views")
ok(x.coverage_sym is x._hist_score.coverage_sym,"coverage exact reuse")
ok(x.candidate_view_score is x._hist_score.candidate_view_score,"view score exact reuse")
ok(x.mutual_nn_no_cutoff is x._hist_xf0.mutual_nn_no_cutoff,"matcher exact reuse")
ok(x.crop_square_rgba is x._hist_xf0.crop_square_rgba,"crop exact reuse")
pairs=[]
for vid,_ in x.DIRECTIONS:
    pairs.append({"review_id":"c","case_id":"c","object_id":"o","view_id":vid,
                  "source_keypoints":"10","render_keypoints":"10","mutual_matches":"0","median_match_cosine":""})
scores,diag=x.score_pair_rows(pairs,[{"review_id":"c","case_id":"c","object_id":"o"}])
ok(len(scores)==1 and len(diag)==26 and scores[0]["score"]==0.0,"zero-match retained/scored")
src=ADAPTER.read_text(encoding="utf-8")
ok("mechanically_matchable" not in src and ">=8" not in src,"no feasibility censor")
ok("ECDF_REFERENCE" not in src and "joint_score" not in src,"no composition")
ok("review_labels" not in src and "holdout" not in src,"no forbidden data")
q=QUAL.read_text(encoding="utf-8")
ok("EXPECTED_ROWS=3120" in q and "EXPECTED_CASES=120" in q,"historical qualification scope")
ok('"fresh100_accessed":False' in q and '"fresh_d2_c_authorized":False' in q,"zero-fresh qualification")
print(f"{n}/{n} R2.10-D2-C0 compatibility contract tests PASS")
