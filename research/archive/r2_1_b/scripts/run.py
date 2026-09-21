from __future__ import annotations
import argparse,subprocess,sys
from pathlib import Path
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--frozen-table",required=True)
    ap.add_argument("--ad-features",required=True)
    ap.add_argument("--dataset-root",required=True)
    ap.add_argument("--calibration-zip",required=True)
    ap.add_argument("--replay-zip",required=True)
    ap.add_argument("--out-dir",required=True)
    a=ap.parse_args()
    s=Path(__file__).parent;out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(s/"extract_part_features.py"),
                    "--frozen-table",a.frozen_table,"--ad-features",a.ad_features,
                    "--dataset-root",a.dataset_root,"--calibration-zip",a.calibration_zip,"--replay-zip",a.replay_zip,
                    "--out-dir",str(out)],check=True)
    subprocess.run([sys.executable,str(s/"analyze.py"),
                    "--frozen-table",a.frozen_table,"--features",str(out/"part_topology_features.csv"),
                    "--out-dir",str(out)],check=True)
    print(f"R2.1-B complete: {out}")
if __name__=="__main__":main()
