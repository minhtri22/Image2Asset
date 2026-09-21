from __future__ import annotations
import importlib.util, tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"collect_historical_pipeline_provenance.py"
spec=importlib.util.spec_from_file_location("d0", TARGET)
d0=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(d0)

passed=0
def ok(cond,msg):
    global passed
    if not cond:
        raise AssertionError(msg)
    passed+=1

ok(d0.STAGE=="R2.10-D0","stage")
ok(d0.EXPECTED_MANIFEST_SHA256=="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7","manifest sha")
ok(".ckpt" in d0.MODEL_SUFFIXES and ".safetensors" in d0.MODEL_SUFFIXES,"model suffixes")
ok("evidence" in d0.NO_CONTENT_SCAN_DIRS and "inputs" in d0.NO_CONTENT_SCAN_DIRS,"content exclusion")
ok("holdout100" in d0.SKIP_DIR_NAMES and "labels" in d0.SKIP_DIR_NAMES,"governance skip dirs")

with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    work=root/"image2asset_implementation_v2"
    work.mkdir()
    src=work/"run_reconstruction.py"
    src.write_text("MODEL='TripoSR'\ndevice='xpu'\ncheckpoint='model.ckpt'\n",encoding="utf-8")
    model=work/"model.ckpt"
    model.write_bytes(b"checkpoint")
    archive=root/"image2asset_r2_calibration.zip"
    archive.write_bytes(b"archive")
    (root/"evidence").mkdir()
    hidden=root/"evidence"/"reconstruction_notes.py"
    hidden.write_text("TripoSR secret label path",encoding="utf-8")
    inv=d0.inventory_root(root,max_files=100,text_max_bytes=10000,hash_model_max_bytes=10000,hash_archive_max_bytes=10000)
    ok(len(inv["source_candidates"])>=1,"source candidate")
    ok(len(inv["model_candidates"])==1 and inv["model_candidates"][0].get("sha256"),"model hash")
    ok(len(inv["archive_candidates"])==1 and inv["archive_candidates"][0].get("sha256"),"archive hash")
    ok(any(x["path"].endswith("run_reconstruction.py") for x in inv["text_hits"]),"text hit")
    ok(not any("evidence" in x["path"].lower() for x in inv["text_hits"]),"no evidence content scan")

source=TARGET.read_text(encoding="utf-8")
ok("import torch" not in source and "from tsr" not in source and "import tsr" not in source,"no model import")
ok('"reconstruction_performed": False' in source,"reconstruction false")
ok('"review_labels_accessed": False' in source and '"holdout_accessed": False' in source,"label holdout false")

print(f"{passed}/{passed} R2.10-D0 contract tests PASS")
