from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

import run_d3_b2_phase_s as base
import d3_b2_core as core
import d3_b2_fast_train as fast

STAGE = "R2.10-D3-B2-PERFORMANCE-V1-CANDIDATE"
SCIENTIFIC_EXECUTION_AUTHORIZED = False
AUTH_STAGE = "R2.10-D3-B2-PERF-V1-EQUIVALENCE-AUTHORIZATION"
AUTH_TOKEN = "R2.10-D3-B2-PERF-V1-EQUIV"
LEGACY_EXECUTOR_BLOB = "7987410db0c746e5dcdcb979907062a71d14b3a7"
LEGACY_LAUNCHER_BLOB = "76a7135500fb167abb55578a4bba07ec33e5ed5c"


def _legacy_cache_provenance() -> dict[str, object]:
    return {
        "pre_execution_lock_blob": base.PRELOCK_BLOB,
        "executor_blob": LEGACY_EXECUTOR_BLOB,
        "launcher_blob": LEGACY_LAUNCHER_BLOB,
        "dino_model_id": "facebook/dino-vitb16",
        "dino_revision": "f010b0593df30cda23c40c5fb62811f21e53f5ec",
        "dino_weight_sha256": "a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e",
        "xfeat_commit": "e92685f57f8318b18725c5c8c0bd28c7fe188d9a",
        "xfeat_weight_blob": "9da942e9c7406b8add3746bf98d4b1840233cd92",
        "python": base.EXPECTED_PYTHON,
        "numpy": base.EXPECTED_NUMPY,
        "torch_prefix": base.EXPECTED_TORCH_PREFIX,
        "device": base.EXPECTED_DEVICE,
    }


def validate_equivalence_authorization(
    auth: dict,
    *,
    repo: Path,
) -> tuple[str, str]:
    if auth.get("stage") != AUTH_STAGE:
        raise RuntimeError("performance-equivalence authorization stage mismatch")
    if auth.get("authorized") is not True:
        raise RuntimeError("performance-equivalence authorization inactive")
    if auth.get("authorization_token") != AUTH_TOKEN:
        raise RuntimeError("performance-equivalence authorization token mismatch")
    if auth.get("spent_labels_authorized") is not False:
        raise RuntimeError("spent labels unexpectedly authorized")
    if auth.get("private_mapping_authorized") is not False:
        raise RuntimeError("private mapping unexpectedly authorized")
    if auth.get("evaluation_authorized") is not False:
        raise RuntimeError("utility evaluation unexpectedly authorized")
    if auth.get("holdout100") != "SEALED":
        raise RuntimeError("holdout boundary drift")

    trainer_blob = base.git_blob(repo, Path(__file__).resolve())
    backend_blob = base.git_blob(
        repo,
        repo / "research/current/r2_10_d3_a3/src/d3_b2_fast_train.py",
    )
    if auth.get("trainer_blob") != trainer_blob:
        raise RuntimeError("fast trainer blob drift")
    if auth.get("backend_blob") != backend_blob:
        raise RuntimeError("fast backend blob drift")
    if auth.get("reference_executor_blob") != LEGACY_EXECUTOR_BLOB:
        raise RuntimeError("reference executor binding drift")
    return trainer_blob, backend_blob


def validate_legacy_cluster_cache(
    cluster_records,
    *,
    cache_root: Path,
) -> tuple[Path, dict]:
    cluster = cluster_records[0].cluster_id
    final = Path(cache_root) / cluster.replace("::", "__")
    complete = final / "cluster_complete.json"
    if not complete.is_file():
        raise RuntimeError(f"missing completed v1 feature cache: {cluster}")
    meta = base.read_json(complete)
    expected = base.cluster_cache_identity(
        cluster_records, _legacy_cache_provenance()
    )
    if meta.get("identity_sha256") != expected["identity_sha256"]:
        raise RuntimeError(f"v1 feature-cache identity drift: {cluster}")
    if meta.get("provenance") != _legacy_cache_provenance():
        raise RuntimeError(f"v1 feature-cache provenance drift: {cluster}")
    for item in meta.get("files", []):
        p = final / str(item["path"])
        if not p.is_file() or base.sha256_file(p) != item.get("sha256"):
            raise RuntimeError(f"v1 feature-cache artifact drift: {cluster}")
    return final, meta


def _cluster_raw_images(cluster_records, cluster_dir: Path):
    raws = []
    for rec in cluster_records:
        raws.append(base._load_raw_rep(
            cluster_dir / rec.case_id / "source.npz", core
        ))
        for vid, _, _ in rec.renders:
            raws.append(base._load_raw_rep(
                cluster_dir / rec.case_id / f"{vid}.npz", core
            ))
    return raws


def _ordered_clusters(records):
    out=[]
    for r in records:
        if r.cluster_id not in out:
            out.append(r.cluster_id)
    return out


def execute(args) -> int:
    repo = Path(args.repo_root).resolve()
    auth = base.read_json(Path(args.authorization))
    trainer_blob, backend_blob = validate_equivalence_authorization(
        auth, repo=repo
    )

    # Resolve only frozen manifests/inventories. No source image bytes or
    # models are opened by this post-extraction trainer.
    d3a2 = base.resolve_cohort(
        profile=base.D3A2_PROFILE,
        source_manifest=Path(args.d3a2_manifest),
        source_root=Path(args.d3a2_source_root),
        render_inventory=Path(args.d3a2_render_result),
        render_root=Path(args.d3a2_render_root),
        verify_bytes=False,
    )
    d3a3 = base.resolve_cohort(
        profile=base.D3A3_PROFILE,
        source_manifest=Path(args.d3a3_manifest),
        source_root=Path(args.d3a3_source_root),
        render_inventory=Path(args.d3a3_render_inventory),
        render_root=Path(args.d3a3_render_root),
        verify_bytes=False,
    )
    records = base.combined_records(d3a2, d3a3)
    folds = base.make_loocv(records)
    cache_root = Path(args.feature_cache_root)

    by_cluster = {
        cid: [r for r in records if r.cluster_id == cid]
        for cid in _ordered_clusters(records)
    }

    stats_root = Path(args.out_root) / "training_stats_v1"
    stats_root.mkdir(parents=True, exist_ok=True)
    stat_paths: dict[str, Path] = {}
    stat_provenance: dict[str, dict] = {}

    print("[perf-v1] validating v1 feature cache and building cluster stats", flush=True)
    for i, (cid, cluster_records) in enumerate(by_cluster.items(), start=1):
        cluster_dir, meta = validate_legacy_cluster_cache(
            cluster_records, cache_root=cache_root
        )
        prov = {
            "source_cache_identity_sha256": meta["identity_sha256"],
            "reference_executor_blob": LEGACY_EXECUTOR_BLOB,
            "fast_trainer_blob": trainer_blob,
            "fast_backend_blob": backend_blob,
            "method": fast.METHOD,
        }
        path = stats_root / f"{cid.replace('::','__')}.npz"
        if path.is_file():
            fast.load_pca_summary(path, expected_provenance=prov)
        else:
            raws = _cluster_raw_images(cluster_records, cluster_dir)
            st = fast.build_cluster_training_stats(cid, raws)
            fast.save_cluster_training_stats(path, st, provenance=prov)
            del raws, st
        stat_paths[cid] = path
        stat_provenance[cid] = prov
        print(f"[perf-v1] stats {i:02d}/20 {cid}", flush=True)

    planes = {"A": [], "B": [], "C": []}
    fold_digests = {}

    for fi, (held, train_rows, held_rows) in enumerate(folds, start=1):
        train_clusters = _ordered_clusters(train_rows)
        paths = [stat_paths[c] for c in train_clusters]
        # Every fold uses the same backend identity, while each cluster stats
        # file is bound to its own source-cache identity. Load PCA summaries
        # explicitly here to preserve per-file provenance checks.
        lightweight=[]
        for c in train_clusters:
            cid, n, s, g = fast.load_pca_summary(
                stat_paths[c], expected_provenance=stat_provenance[c]
            )
            lightweight.append(fast.ClusterTrainingStats(
                cluster_id=cid, pca_count=n, pca_sum=s, pca_gram=g,
                ridge_dino_tokens=np.zeros((0, core.DINO_WIDTH)),
                ridge_xfeat_cells=np.zeros((0, core.XFEAT_WIDTH)),
            ))
        pca = fast.fit_pca64_from_stats(lightweight)

        # Ridge normal equations are accumulated one cluster at a time.
        ridge = fast.fit_ridge64_from_stat_items(
            [(stat_paths[c], stat_provenance[c]) for c in train_clusters],
            pca,
        )
        del lightweight

        fold_digests[held] = {
            "pca_sha256": pca.digest(),
            "ridge_sha256": ridge.digest(),
        }
        print(f"[perf-v1] fold {fi:02d}/20 fitted {held}", flush=True)

        cluster_dir, _ = validate_legacy_cluster_cache(
            held_rows, cache_root=cache_root
        )
        for rec in held_rows:
            src = core.canonicalize_image(
                base._load_raw_rep(
                    cluster_dir / rec.case_id / "source.npz", core
                ),
                pca,
            )
            renders = {
                vid: core.canonicalize_image(
                    base._load_raw_rep(
                        cluster_dir / rec.case_id / f"{vid}.npz", core
                    ),
                    pca,
                )
                for vid, _, _ in rec.renders
            }
            for arm in ("A", "B", "C"):
                score, best, _ = core.score_case_views(
                    src, renders, arm, ridge if arm == "C" else None
                )
                planes[arm].append({
                    "case_id": rec.case_id,
                    "cohort": rec.cohort,
                    "object_id": rec.object_id,
                    "score": score,
                    "best_view": best,
                })
        print(f"[perf-v1] fold {fi:02d}/20 scored {held}", flush=True)

    a2ctrl = base.recover_control_rows(
        path=Path(args.d3a2_control), cohort="D3-A2",
        expected_sha256="4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66",
        required_records=d3a2,
        source_name="D2-E formally closed immutable joint plane",
    )
    a3ctrl = base.recover_control_rows(
        path=Path(args.d3a3_control), cohort="D3-A3",
        expected_sha256="0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265",
        required_records=d3a3,
        source_name="D3-B frozen historical joint plane",
    )
    planes["CONTROL"] = a2ctrl + a3ctrl

    freeze = base.freeze_phase_s_outputs(
        out_root=Path(args.out_root),
        records=records,
        planes=planes,
        fold_digests=fold_digests,
        provenance={
            "mode":"PERFORMANCE_V1_EQUIVALENCE_CANDIDATE",
            "reference_executor_blob":LEGACY_EXECUTOR_BLOB,
            "fast_trainer_blob":trainer_blob,
            "fast_backend_blob":backend_blob,
            "feature_cache_reused":True,
            "model_loaded":False,
            "source_image_opened":False,
            "spent_labels_read":False,
            "private_mapping_read":False,
            "evaluation_performed":False,
        },
    )
    print(json.dumps({
        "verdict":"D3_B2_PERFORMANCE_V1_CANDIDATE_SCORE_FREEZE_COMPLETE",
        **freeze,
    }, indent=2))
    return 0


def build_parser():
    ap=argparse.ArgumentParser(
        description="D3-B2 performance-v1 post-extraction trainer"
    )
    ap.add_argument("--repo-root",default=".")
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--feature-cache-root",default=r"D:\I2A\r2_10_d3_b2_spent\feature_cache")
    ap.add_argument("--out-root",default=r"D:\I2A\r2_10_d3_b2_perf_v1_compare")
    ap.add_argument("--d3a2-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--d3a2-source-root",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10")
    ap.add_argument("--d3a2-render-result",required=True)
    ap.add_argument("--d3a2-render-root",default=r"D:\I2A\r2_10_d2_neutral_renders")
    ap.add_argument("--d3a3-manifest",default=r"D:\I2A\r2_10_d3_a3_m1\manifest.json")
    ap.add_argument("--d3a3-source-root",default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--d3a3-render-inventory",default=r"D:\I2A\r2_10_d3_a3_m3_final\m3_canonical_render_inventory.json")
    ap.add_argument("--d3a3-render-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--d3a2-control",required=True)
    ap.add_argument("--d3a3-control",default=r"D:\I2A\r2_10_d3_a3_d3b\d3_a3_candidate_joint_scores.csv")
    return ap

if __name__=="__main__":
    raise SystemExit(execute(build_parser().parse_args()))
