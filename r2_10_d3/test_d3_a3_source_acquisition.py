from pathlib import Path
import ast

P=Path(__file__).with_name("acquire_d3_a3_fresh_sources.py")
SRC=P.read_text(encoding="utf-8")
TREE=ast.parse(SRC)
NS={}
exec(compile(TREE,str(P),"exec"),NS)

EXPECTED_OBJECTS=[
"051_large_clamp","052_extra_large_clamp","054_softball","055_baseball",
"056_tennis_ball","057_racquetball","058_golf_ball","059_chain",
"061_foam_brick","062_dice"
]

def test_exact_objects_and_views():
    assert NS["OBJECTS"]==EXPECTED_OBJECTS
    assert len(NS["VIEWS"])==10
    assert [v["view_id"] for v in NS["VIEWS"]]==["v00","v02","v04","v06","v08","v10","v12","v14","v16","v18"]

def test_exact_archive_sizes():
    assert NS["EXPECTED"]=={
      "051_large_clamp":632215639,"052_extra_large_clamp":634199073,
      "054_softball":656793009,"055_baseball":654921973,
      "056_tennis_ball":651430233,"057_racquetball":652713029,
      "058_golf_ball":652869828,"059_chain":636365010,
      "061_foam_brick":631243997,"062_dice":651661648
    }

def test_spent_d3_a2_and_holdout_not_present():
    spent={"022_windex_bottle","030_fork","031_spoon","032_knife","033_spatula",
           "038_padlock","040_large_marker","042_adjustable_wrench","043_phillips_screwdriver","044_flat_screwdriver"}
    assert spent.isdisjoint(NS["OBJECTS"])
    assert "holdout" not in " ".join(NS["OBJECTS"]).lower()

def test_source_only_boundary_markers():
    for marker in [
      '"rgba_generation_performed":False',
      '"reconstruction_performed":False',
      '"neutral_rendering_performed":False',
      '"scoring_performed":False',
      '"review_labels_accessed":False',
      '"private_mapping_accessed":False',
      '"gt_utility_metrics_accessed":False',
      '"holdout_accessed":False'
    ]:
        assert marker in SRC
