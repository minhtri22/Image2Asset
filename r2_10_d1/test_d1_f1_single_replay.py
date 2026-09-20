from __future__ import annotations
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d1_f1_single_replay.py"
spec=importlib.util.spec_from_file_location("r",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D1-F1-REPLAY","stage")
ok(m.CASE_ID=="022_windex_bottle__v08","case")
ok(m.EXPECTED_AUTH_TOKEN=="R2.10-D1-F1-REPLAY-v08-ATTEMPT2","token")
ok(m.EXPECTED_F1_REPORT_SHA=="38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df","f1")
ok(m.EXPECTED_INPUT_SHA=="19b9256238ecb9355cb974b0e1ce0d4f7cfa382346d53c59195c26db602520a6","input")
src=TARGET.read_text(encoding="utf-8")
ok("allowed_attempt_number" in src and "==2" in src,"attempt2 only")
ok("max_replay_runs" in src and "==1" in src,"one replay")
ok("one-replay budget consumed" in src,"replay reuse forbidden")
ok("ProcessReconstructionAdapter([" in src,"historical adapter")
ok('"I2A_TRIPOSR_DEVICE"]="xpu"' in src,"xpu frozen")
ok('"other_cases_executed":False' in src,"single case")
ok('"full_resume_authorized":False' in src,"resume locked")
ok("BlenderAdapter(" not in src and "score_observable(" not in src,"no downstream")
print(f"{n}/{n} R2.10-D1-F1 replay contract tests PASS")
