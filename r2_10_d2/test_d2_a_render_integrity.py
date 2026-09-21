from __future__ import annotations
import hashlib,importlib.util,tempfile
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d2_a_render_integrity.py"
spec=importlib.util.spec_from_file_location("a",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-A-INTEGRITY-AUDIT","stage")
ok(m.EXPECTED_REPORT_SHA=="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62","report")
ok(m.EXPECTED_RENDER_SET_SHA=="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e","render set")
ok(m.EXPECTED_CASES==100 and m.EXPECTED_VIEWS==26 and m.EXPECTED_PNGS==2600,"scope")
ok(len(m.VIEW_IDS)==26 and len(set(m.VIEW_IDS))==26,"view set")
rows=[{"case_id":"a","view_id":"d","png_sha256":"1"},{"case_id":"b","view_id":"e","png_sha256":"2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"d"+b"\x00"+b"1\n"+b"b"+b"\x00"+b"e"+b"\x00"+b"2\n").hexdigest()
ok(m.render_set_digest(rows)==expected,"digest")
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"x.png"; Image.new("RGBA",(224,224),(1,2,3,4)).save(p)
    with Image.open(p) as im:
        ok(im.format=="PNG" and im.mode=="RGBA" and im.size==(224,224),"PNG structural fixture")
src=TARGET.read_text(encoding="utf-8")
ok("subprocess" not in src and "bpy" not in src,"zero render")
ok("AutoModel" not in src and "XFeat(" not in src and "import torch" not in src,"zero model")
ok("rglob" in src and "non-PNG file found" in src,"no extra files")
ok('"d2_b_authorized":False' in src and '"d2_c_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-A integrity-audit contract tests PASS")
