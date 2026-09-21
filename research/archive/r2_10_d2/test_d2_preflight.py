from __future__ import annotations
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"preflight_d2.py"
spec=importlib.util.spec_from_file_location("p",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-PREFLIGHT","stage")
ok(m.EXPECTED_AUDIT_SHA=="a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b","audit")
ok(m.EXPECTED_ARTIFACT_SET_SHA=="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0","artifact set")
ok(m.EXPECTED_MANIFEST_SHA=="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7","manifest")
ok(m.EXPECTED_XFEAT_COMMIT=="e92685f57f8318b18725c5c8c0bd28c7fe188d9a","XFeat commit")
ok(m.EXPECTED_XFEAT_WEIGHT_BLOB=="9da942e9c7406b8add3746bf98d4b1840233cd92","XFeat weights")
ok(m.EXPECTED_DINO_WEIGHT_SHA=="a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e","DINO weights")
ok(len(m.EXPECTED_BLOBS)==7,"exact source blob set")
src=TARGET.read_text(encoding="utf-8")
ok("AutoModel.from_pretrained" not in src,"no DINO model load")
ok("XFeat(" not in src,"no XFeat instantiate")
ok("bpy.ops.render" not in src,"no render")
ok('"joint_score_computed":False' in src,"joint score locked")
ok('"holdout_accessed":False' in src,"holdout locked")
ok('"d2_a_authorized":False' in src,"execution not self-authorized")
print(f"{n}/{n} R2.10-D2 preflight contract tests PASS")
