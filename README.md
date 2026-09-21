# Image2Asset

**Image2Asset** là dự án nghiên cứu + kỹ thuật nhằm biến **một ảnh 2D thành tài sản 3D có thể kiểm chứng, tái lập và tiến tới sử dụng trong production**.

Mục tiêu của dự án không chỉ là tạo ra một file `GLB` “trông có vẻ đúng”, mà là xây dựng một pipeline có thể trả lời được hai câu hỏi:

1. **Có tạo được asset 3D ổn định trên phần cứng phổ thông không?**
2. **Kết quả nào đủ tốt để giao cho người dùng, và kết quả nào phải reject / retry?**

> North Star: *Biến một ảnh 2D thành tài sản 3D có thể kiểm chứng, tái lập và hướng tới triển khai production trên phần cứng phổ thông — không đánh đổi độ tin cậy lấy một demo “trông có vẻ chạy”.*

Toàn bộ chuỗi nghiên cứu, các giả thuyết đã thử, các failure, replay, quyết định PASS/FAIL và lý do chuyển bước được ghi append-only tại:

**[→ Xem Research Lineage đầy đủ](./lineage.md)**

---

## Dự án đang giải quyết bài toán gì?

Pipeline mục tiêu của Image2Asset:

```text
2D image
   ↓
image-to-3D reconstruction
   ↓
Blender headless post-processing
   ↓
structural validation
   ↓
quality evaluation
   ↓
PASS → publish asset
FAIL → reject / retry / fallback
```

Một pipeline 3D chạy thành công về mặt kỹ thuật chưa đủ để trở thành sản phẩm.

Ví dụ:

```text
GLB được tạo thành công
≠
GLB đủ tốt để giao cho người dùng
```

Vì vậy Image2Asset đang tách riêng ba lớp bằng chứng:

- **Architecture / reliability** — pipeline có chạy đúng và tái lập được không?
- **Performance** — có chạy thực tế trên workstation phổ thông không?
- **Quality** — asset tạo ra có đủ tốt theo utility thực tế không?

---

## Kiến trúc hiện tại

Image2Asset hiện dùng:

- **TripoSR** cho image-to-3D reconstruction;
- **Blender headless** cho post-processing / canonicalization / asset preparation;
- validation cấu trúc và artifact provenance;
- các metric 3D như ICP-aligned Chamfer, surface p95, F-score;
- visual/geometry quality research để xây dựng production quality gate;
- Windows + Intel Arc XPU làm một trong các workstation target thực nghiệm.

### Nguyên tắc kiến trúc từ R2.7

Image2Asset ưu tiên **nhiều specialist model rẻ/miễn phí**, mỗi model tạo một evidence channel có contract rõ ràng; evidence được composition và chạy theo **conditional compute**. Dự án không phụ thuộc vào một monolithic model làm tất cả và không mặc định dùng weighted ensemble hậu nghiệm.

Single-image reconstruction không thể đảm bảo hình học mặt khuất hoặc độ chính xác CAD. Vì vậy mục tiêu thực tế của dự án là **preview / generative 3D asset có kiểm soát chất lượng**, không tuyên bố reconstruct CAD chính xác từ một ảnh.

---

## Trạng thái thực tế

| Giai đoạn | Trạng thái | Kết quả chính |
|---|---|---|
| R1 — Real model integration | **PASS** | TripoSR chạy thật end-to-end |
| R1 — controlled24 | **PASS** | 24/24 cases hoàn thành |
| R1 — preprocessing A/B | **DONE** | Không có systematic preprocessing uplift |
| R1 — Intel Arc XPU | **PASS** | ~3.19× median model speedup, practical geometry parity |
| R2 — Real500 staging | **PASS** | 500 YCB cases, split theo object identity |
| R2 — calibration400 | **PASS với reliability lịch sử 396/400** | 4 transient failures được replay riêng |
| R2 — replay4 | **PASS 4/4** | bổ sung đủ quality matrix, không rewrite reliability lịch sử |
| R2 — reviewed utility labels | **FROZEN** | 120 cases: 31 accept / 17 borderline / 72 reject |
| R2.1-A — global silhouette | **FAIL / CLOSED** | Không tạo incremental value so với baseline |
| R2.1-B — visible part-topology | **INCONCLUSIVE** | Không đạt preregistered PASS/FAIL gate; không promote |
| R2.6-XF0 — XFeat feasibility | **PASS / FEASIBLE** | 120/120 cases mechanically matchable; 3120 pairs; label-free |
| holdout100 | **SEALED** | Chưa được phép mở |

Chi tiết số liệu và chronology: **[lineage.md](./lineage.md)**.

---

## Một phát hiện quan trọng của R2

Bốn metric global hiện tại:

- ICP-aligned Chamfer;
- surface p95;
- F@0.05;
- F@0.10;

có khả năng phân biệt nhất định, nhưng không phản ánh hoàn toàn utility mà người review nhìn thấy.

Các lỗi thực tế như:

- mất tay cầm;
- mất vòi / phần nhô;
- mất đầu hoặc thin part;
- collapse local geometry;

có thể không bị phạt đủ mạnh bởi global surface metrics.

R2.1-A đã thử giải quyết bằng global silhouette nhưng **không cải thiện baseline** và đã được đóng lại.

R2.1-B đã kiểm tra giả thuyết hẹp hơn:

> **Local visible part / topology preservation** có bắt được các reject-worthy failure mà global surface metrics bỏ lọt hay không?

Kết quả workstation là **INCONCLUSIVE**: topology-only generalize yếu; model kết hợp tăng reject recall nhưng làm giảm balanced accuracy và object-level LOOO. Vì vậy feature family này **không được promote**.

---

## R2.1-B — kết quả workstation

R2.1-B giữ nguyên:

- 120 reviewed labels;
- 4 baseline 3D metrics;
- calibration / validation split;
- existing `final.glb`;
- best-view direction đã frozen từ R2.1-A.d;
- `holdout100` tiếp tục sealed.

Chỉ thay đổi **measurement feature family**.

### Feature family

R2.1-B đo:

- hole-count delta;
- hole-area delta;
- skeleton endpoint delta;
- skeleton branch delta;
- normalized skeleton-length delta;
- multi-scale erosion survival;
- erosion component delta;
- concavity delta.

### Model comparison

```text
M0  = 4 global 3D metrics
M1b = visible part-topology only
M2b = M0 + part-topology
```

Verdict đã preregister:

```text
PASS_PROMOTE
FAIL_PART_TOPOLOGY
INCONCLUSIVE
```

Kết quả thực tế:

```text
M0 validation AUC            0.8846
M1b topology validation AUC  0.5769
M2b combined validation AUC  0.9000

M2b-M0 validation AUC       +0.0154
M2b-M0 calibration LOOO     -0.1122
M2b-M0 balanced accuracy    -0.1173
M2b-M0 reject recall        +0.1500
```

Verdict:

```text
R2.1-B = INCONCLUSIVE
DO NOT PROMOTE
STOP FOR EXPLICIT QUALITY-GATE STRATEGY REVIEW
```

Chi tiết evidence: [evidence/r2_1_b/](./evidence/r2_1_b/) và [lineage.md](./lineage.md).

### Kết luận strategy review sau R2.1-B

Review tiếp theo đã tái dựng M0 và giải thích khoảng cách giữa validation AUC 0.8846 và object-level LOOO 0.6891:

```text
validation cross-object AUC      0.8987
validation cross-pair fraction   87.3%

LOOO cross-object AUC            0.6852
mixed-object-fold macro AUC      0.6270
```

Nghĩa là fixed validation split đang hưởng lợi đáng kể từ **between-object composition**. M0 không nhận `object_id` trực tiếp, nhưng các GT metrics mang dấu vết morphology / reconstruction difficulty đủ mạnh để tạo object-conditioned proxy.

Quan trọng hơn, M0 dùng Chamfer/p95/F-score so với **GT mesh**. Production không có GT mesh, nên M0 chỉ còn vai trò **offline research oracle / diagnostic**, không phải production gate.

Xem đầy đủ:

- [R2.1 Quality-Gate Strategy Review](./docs/R2_1_QUALITY_GATE_STRATEGY_REVIEW.md)
- [Review QA](./docs/R2_1_QUALITY_GATE_STRATEGY_REVIEW_QA.md)
- [M0 Generalization Audit](./evidence/r2_1_quality_gate_review/M0_GENERALIZATION_AUDIT.json)


---

## R2.3 / R2.4 — trạng thái hiện tại

R2.3 đã xác nhận evaluator mới có thể nhận ra signal thật bằng M0 oracle, nhưng M0 vẫn **không deployable** vì cần GT mesh.

R2.4-A thử candidate production-observable đầu tiên từ metadata/runtime/legacy diagnostics:

```text
PO-META-v0
accept OB-AUC lower CI   0.5134
reject OB-AUC lower CI   0.4926   ← FAIL
ordinal lower CI         0.5076
```

Verdict:

```text
FAIL_GROUP_DISCRIMINATION_GATE
DO NOT PROMOTE
DO NOT POST-HOC TUNE
```

R2.4-B đã chạy hoàn tất với frozen candidate `PO-DINO-MVC-v1` và **FAIL_GROUP_DISCRIMINATION_GATE**.

Kết quả canonical:

```text
ACCEPT OB-AUC   0.6441   CI95 [0.5306, 0.7555]   PASS
REJECT OB-AUC   0.5274   CI95 [0.3906, 0.6412]   FAIL
ordinal         0.5313   CI95 [0.4018, 0.6301]   FAIL
```

Candidate đã **CLOSED** và không được post-hoc tune trên 120 labels hiện tại. `holdout100` vẫn SEALED.

R2.4-B-FMD đã chạy hoàn tất 120 × 26 = 3120 per-view scores và adjudicate theo protocol freeze:

```text
H-FM1 representation / tested-summary insufficiency  SUPPORTED
H-FM2 max-view opportunism                           NOT SUPPORTED
H-FM3 object/morphology confound                     NOT SUPPORTED
```

Median không cải thiện đáng tin cậy so với max; q25 còn giảm reject/ordinal có ý nghĩa. Vì vậy không có cơ sở đổi aggregator để “cứu” candidate. `PO-DINO-MVC-v1` tiếp tục CLOSED.

R2.5-A-SCD đã chạy hoàn tất và **H-SCD1 NOT SUPPORTED**. Spatial coherence tại frozen parent best-view có REJECT OB-AUC 0.5039 và ordinal 0.5127; cả hai lower 95% CI đều dưới 0.5. Vì vậy hướng cứu DINO patch-correspondence bằng spatial penalty được đóng.

R2.6-XF0 đã chạy hoàn tất:

```text
verdict: FEASIBLE_FOR_CANDIDATE_DESIGN
mechanically matchable: 120 / 120 cases
source/render pairs: 3120
review labels accessed: NO
GT mesh metrics accessed: NO
holdout accessed: NO
candidate promoted: NO
```

Từ **R2.7**, Image2Asset áp dụng nguyên tắc kiến trúc:

```text
specialist models
evidence composition
conditional compute
no monolithic-model dependency
```

Thứ tự nghiên cứu đã khóa:

```text
1. hoàn thành XFeat-alone candidate
2. nghiên cứu DINO–XFeat complementarity matrix
3. chỉ khi có complementarity mới thiết kế explainable fusion / gating
```

Chi tiết:

- [R2.3 Evaluation Qualification](./docs/R2_3_EVALUATION_QUALIFICATION.md)
- [R2.3 Risk-Budget Power](./docs/R2_3_RISK_BUDGET_POWER.md)
- [R2.4-A PO-META-v0](./docs/R2_4_A_PO_META_V0_RESULT.md)
- [R2.4-B PO-DINO-MVC-v1 Plan](./docs/R2_4_B_PO_DINO_MVC_V1_PLAN.md)
- [R2.4-B QA](./docs/R2_4_B_PO_DINO_MVC_V1_QA.md)
- [R2.4-B Failure-Mode Decomposition](./docs/R2_4_B_FAILURE_MODE_DECOMPOSITION.md)
- [R2.4-B-FMD Protocol](./docs/R2_4_B_FMD_PROTOCOL.md)
- [R2.4-B-FMD Result](./docs/R2_4_B_FMD_RESULT.md)
- [R2.5-A-SCD Protocol](./docs/R2_5_A_SCD_PROTOCOL.md)
- [R2.5-A-SCD Result](./docs/R2_5_A_SCD_RESULT.md)
- [R2.6 Representation-Family Selection](./docs/R2_6_REPRESENTATION_FAMILY_SELECTION.md)
- [R2.6-XF0 Protocol](./docs/R2_6_XF0_PROTOCOL.md)

---



## Chạy R2.4-B — PO-DINO-MVC-v1

Cập nhật source:

```powershell
git pull origin main
```

R2.4-B cần:

- `D:\I2A\r2-ycb\staged500\images`;
- Blender 5.2;
- Python env có `torch`, `transformers`, `numpy`, `Pillow`;
- nguồn `final.glb` hiện có, theo một trong hai cách:
  - `-ArtifactRoot` trỏ vào cây artifact đã extract; hoặc
  - `-CalibrationZip` / `-ReplayZip` nếu evidence ZIP còn tồn tại.

Ví dụ với artifact root:

```powershell
.\RUN_R2_4_B_WINDOWS.ps1 `
  -DatasetRoot "D:\I2A\r2-ycb" `
  -ArtifactRoot "D:\PATH\TO\EXISTING\ARTIFACTS"
```

Hoặc với evidence ZIP:

```powershell
.\RUN_R2_4_B_WINDOWS.ps1 `
  -DatasetRoot "D:\I2A\r2-ycb" `
  -CalibrationZip "D:\PATH\TO\calibration400.zip" `
  -ReplayZip "D:\PATH\TO\replay4.zip"
```

Candidate dùng revision DINO đã freeze. Sau workstation attempt 1, runtime đã được fail-closed thêm bằng `--python-exit-code 1` và verifier bắt buộc đủ `120 × 26 = 3120` render trước scoring. Nếu model chưa có trong local Hugging Face cache, thêm:

```powershell
-AllowDownload
```

Nếu cần tìm lại path artifact đã từng dùng mà không quét cả ổ:

```powershell
Get-Content (Get-PSReadLineOption).HistorySavePath |
  Select-String -Pattern "CalibrationZip|ReplayZip|ArtifactRoot|033113|130914" |
  Select-Object -Last 40
```

Output quan trọng:

```text
r2_4_b_results/
  po_dino_scores_unlabeled.csv
  po_dino_scores_unlabeled.csv.provenance.json
  po_dino_oof.csv
  evaluation/
    QUALITY_GATE_EVAL.json
    RISK_COVERAGE_FRONTIER.csv
```

Gửi lại các file kết quả nhỏ này; không cần gửi render hoặc GLB.

---

## Scientific / engineering guardrails

Dự án áp dụng một số nguyên tắc cố định:

- **Evidence before scale**
- **Architecture ≠ Quality ≠ Performance**
- **One variable at a time**
- **Fail closed**
- **Reproducibility over convenience**
- **No arbitrary quality threshold**
- **Scale only after controlled proof**
- lineage là **append-only**
- failure cũ không được rewrite thành PASS
- holdout không được dùng để fit hoặc điều chỉnh threshold

Xem đầy đủ tại **[Research Lineage](./lineage.md)**.

---

## Repository này chứa gì?

Repository Git hiện được bootstrap từ **R2.1-B v2.2.0**.

Canonical trong Git từ thời điểm này:

```text
README.md
lineage.md
MANIFEST.json
RUN_R2_1_B_WINDOWS.ps1

docs/
  R2_1_A_D_ACTUAL_RESULT.md
  R2_1_B_PLAN.md
  R2_1_B_QA_REPORT.md
  REPOSITORY_SYNC_STATUS.md

inputs/
  FROZEN_REVIEW_LABELS_METRICS.csv
  R2_1_A_D_MULTIVIEW_FEATURES_FROZEN.csv
  R2_1_A_D_VERDICT_FROZEN.json

r2_1_b/
  scripts/
  tests/
```

Các dataset, model cache, GLB, full historical run ZIP và artifact lớn **không commit vào Git**.

Lịch sử run đầy đủ trước thời điểm bootstrap vẫn được giữ ở workstation làm evidence backup.

Chi tiết boundary này: **[docs/REPOSITORY_SYNC_STATUS.md](./docs/REPOSITORY_SYNC_STATUS.md)**.

---

## Clone / cập nhật

Clone lần đầu:

```powershell
git clone https://github.com/minhtri22/Image2Asset.git
cd Image2Asset
```

Các vòng tiếp theo:

```powershell
git pull origin main
```

Từ R2.1-B trở đi, GitHub là canonical source handoff giữa các vòng nghiên cứu.

---

## Chạy R2.1-B

Yêu cầu local:

- dataset YCB R2 đã staged;
- calibration400 evidence ZIP;
- replay4 evidence ZIP;
- Python environment có `numpy`, `Pillow`, `trimesh`.

Ví dụ:

```powershell
.\RUN_R2_1_B_WINDOWS.ps1 `
  -DatasetRoot "D:\I2A\r2-ycb" `
  -CalibrationZip "D:\WORK\RESEARCH\7.Image2Asset\runs\image2asset_implementation_v2.0.3-r2\r2-results-20260918-033113-xpu-calibration400.zip" `
  -ReplayZip "D:\WORK\RESEARCH\7.Image2Asset\runs\image2asset_implementation_v2.0.4-r2\r2-results-20260918-130914-xpu-replay4.zip"
```

Run này:

- **không chạy lại TripoSR**;
- đọc `final.glb` đã tồn tại;
- dùng official staged RGBA alpha mask;
- dùng exact orthographic triangle-union projection;
- không truy cập `holdout100`.

---

## QA hiện tại của R2.1-B

Trước workstation run:

```text
Self-test                    7/7 PASS
Synthetic integration       24/24 PASS
Real replay4 GLB smoke       2/2 PASS
Final QA                    32/32 PASS
holdout100 accessed             NO
```

QA đã bắt và loại hai implementation confound trước khi freeze package:

1. stochastic surface-point rasterization có thể tạo false topology holes;
2. RGB-derived source mask có thể tạo false internal holes.

Final contract dùng:

```text
source mask = staged500 RGBA alpha
mesh mask   = exact triangle-union silhouette
```

Xem chi tiết: **[docs/R2_1_B_QA_REPORT.md](./docs/R2_1_B_QA_REPORT.md)**.

---

## Production readiness

Image2Asset **chưa được tuyên bố production-ready về quality gate**.

Những gì đã có bằng chứng:

- reconstruction pipeline chạy thật;
- Blender processing chạy thật;
- controlled reliability đã được kiểm tra;
- Intel Arc XPU path đã chứng minh practical speedup;
- real-image staging và calibration workflow đã chạy;
- reviewed utility labels đã frozen;
- một số metric family đã được falsify thay vì giữ lại vì “trông hợp lý”.

Những gì **chưa được phép tuyên bố**:

- production quality threshold cuối cùng;
- generalization trên sealed `holdout100`;
- hidden-surface accuracy;
- CAD-grade reconstruction;
- production HA/load/soak/security/legal readiness toàn hệ thống.

R2.9-B đã xác định **PUBLISH_SIDE_STRUCTURAL_BLOCKER** cho `PO-XFEAT-MVC-v1`: trong 7,140 threshold pairs, không có điểm nào đạt publish error ≤5%; publish error tốt nhất vẫn 60%, trong khi reject-side có 585 điểm đạt ≤10%. Vì vậy candidate giữ kết quả discrimination PASS nhưng **đóng ở product-risk qualification** và không được fresh-confirm. Current 120 labels không được dùng để gate-shopping tiếp; `holdout100` vẫn SEALED. Stage hiện tại là **R2.10-A — `PO-DINO-XFEAT-CONJ-v1` prospective**: score AND-like `min(DINO_ECDF, XFeat_ECDF)`, reference ECDF chỉ dùng unlabeled scores; candidate này bị cấm evaluate trên 120 labels cũ. 10 fresh-development identities đã freeze, nhưng source-view contract chưa freeze cho tới khi audit provenance `staged500`. QA label-free đã PASS; exact ECDF reference đã archive. Inventory audit xác nhận 500 PNG = 25 object × 20 views `v00..v19`, nhưng ý nghĩa/mapping của `vNN` chưa được chứng minh. R2.10-B đã **SOURCE_VIEW_CONTRACT_RECONSTRUCTED**: 500/500 staged cases khớp manifest/SHA; `v00..v19` = 5 camera × 4 góc `[0,90,180,267]` (riêng `025_mug` dùng prefix `N` thay `NP`, explicit trong manifest). Đồng thời phát hiện 5 identity trong allocation R2.10-A (`010,014,015,017,021`) đã có historical pilot inference/quality exposure; allocation cũ bị **INVALIDATED_BEFORE_USE** và chưa có fresh case/label nào được tạo. R2.10-C workstation preflight = **SOURCE_COHORT_PREFLIGHT_FAIL / NO CANDIDATE VERDICT**: cả 100 RGB + 100 PBM frozen paths đều thiếu; không có generation/substitution/label access. Frozen 10-view rule giữ nguyên. Stage tiếp theo là **R2.10-C1 — Eligible Raw Availability Audit** để xác định identity nào thực sự có đủ local raw data trước khi reallocation. R2.10-C1 = **AVAILABILITY_INSUFFICIENT_DATA_ACQUISITION_REQUIRED**: 0/23 eligible identities có raw data local; không download/generate/reallocate/label access. Vì availability đồng loạt bằng 0, giữ deterministic first-10 canonical targets (`022,028,030,031,032,033,038,040,042,043`) và chuyển sang **R2.10-C2 — remote Berkeley RGB-D acquisition preflight**. C2 chỉ probe URL/kích thước, chưa tải archive. Workstation C2 = **REMOTE_ACQUISITION_PREFLIGHT_FAIL**: 9/10 archives reachable; only `028_skillet_lid` returned 404, and no archive was downloaded. Official YCB index confirms `028_skillet_lid` has no RGBD archive, so R2.10-C2.1 repairs source eligibility prospectively: replace `028` with next canonical eligible RGBD identity `044_flat_screwdriver`; view/candidate rules unchanged. Workstation C2.1 produced **REPAIRED_REMOTE_PREFLIGHT_PASS**: 10/10 repaired RGBD archives reachable, total compressed size 6.460 GB, and no archive was downloaded. The trailing `rc=2` was an implementation false-negative caused by comparing against the obsolete C2 PASS string after writing the correct PASS JSON; fixed without changing protocol. Stage hiện tại là **R2.10-C3 — selective acquisition**, preregistered before download. GitHub QA không khởi động được do runner allocation failure (`steps=[]`), nên chưa có QA verdict; local QA wrapper bắt buộc chạy trước acquisition. Workstation local QA 11/11 PASS và C3 acquisition đã **SELECTIVE_ACQUISITION_PASS**: 10/10 objects, 100 RGB + 100 PBM, zero temporary archives. R2.10-C4-A đã **RGBA_MATERIALIZER_QUALIFIED** trên 500/500 historical cases: global policy duy nhất là `preserve_source_rgb`, toàn bộ SHA/alpha/foreground-RGB/fraction/full-RGBA mismatch đều 0. Stage hiện tại là **R2.10-C4-B — Fresh 100 RGBA Materialization**; 100 source pairs phải khớp C3 SHA và không được substitution/post-view filtering; reconstruction/scoring/labels vẫn chưa được phép. GitHub QA không được cấp runner (`steps=[]`), nên chưa có QA verdict; workstation runner sẽ tự chạy compile + contract tests trước materialization.

---

## Research history

README chỉ mô tả trạng thái hiện tại.

Để xem đầy đủ:

- hypothesis nào đã được thử;
- experiment nào PASS / FAIL / INCONCLUSIVE;
- tại sao một hướng bị đóng;
- các lỗi protocol đã phát hiện và sửa;
- các số liệu R1/R2;
- lý do holdout vẫn sealed;
- bước hiện tại xuất phát từ evidence nào;

hãy đọc:

# **[→ lineage.md — Full Research Lineage](./lineage.md)**

---

---

## R2.10-C4-B — FORMAL CLOSED / R2.10-D OPEN

R2.10-C4-B is **FORMAL CLOSED PASS**. The uploaded fresh manifest SHA-256 exactly matches the workstation result; the exact repaired 10 identities × 10 frozen views cohort is present; all 100 case IDs are unique; and all 200 RGB/PBM source hashes reconcile exactly with canonical R2.10-C3 evidence.

This is a materialization verdict only, not a quality verdict for `PO-DINO-XFEAT-CONJ-v1`.

R2.10-D is now open as **reconstruction execution-freeze only**. Historical R1/R2 TripoSR implementation/checkpoint/backend provenance must be recovered from workstation artifacts before any of the 100 fresh cases may be reconstructed. `holdout100` remains SEALED.


---

## R2.10-D0.1 — exact historical pipeline fingerprint

R2.10-D0 completed, but independent adjudication found one repairable provenance gap: the broad inventory scanned `D:\I2A\models` instead of the historical shared TripoSR model root `D:\I2A\r1\models`. The historical source/checkpoint identities and reconstruction parameters were recovered, but the actual checkpoint bytes still require direct fingerprinting.

D0.1 is now frozen as a zero-reconstruction verifier. Only `HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE` may open D1 execution freeze. Reconstruction remains unauthorized and `holdout100` remains SEALED.


### D0.1 verifier correction

The first D0.1 workstation report was invalidated because a UTF-8 BOM in `TRIPOSR_COMMIT.txt` caused a false `CONTENT_MISMATCH`. The underlying commit text, Git/source fingerprints, checkpoint/runtime checks and XPU probe were otherwise exact. The verifier now normalizes only a leading BOM and requires a clean rerun before D1 may open.


---

## R2.10-D1 — reconstruction execution freeze

D0.1 is formally closed with `HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE` (canonical report SHA-256 `8ca5d0cb9762faccd341d8a1ce3c3f6a8e598b64ec794351d1f047ac0a468fcf`). D1 now freezes the exact 100 C4-B inputs and the exact historical R2.0.4 TripoSR execution identity.

The current D1 action is a **zero-reconstruction workstation preflight**. Even a preflight PASS does not self-authorize model execution: independent review must occur first. Reconstruction, Blender processing, DINO/XFeat scoring, labels, GT utility, threshold selection and `holdout100` remain locked.


### D1 reconstruction authorization

The zero-reconstruction D1 preflight passed and was independently adjudicated. A separate authorization artifact now permits only the frozen 100-case historical TripoSR reconstruction path. Execution is sequential, fail-fast and resumable with no automatic retry. Blender processing, DINO/XFeat scoring, labels, GT utility, threshold selection and `holdout100` remain locked.


### D1 first-failure forensics

The first authorized D1 reconstruction run stopped fail-fast after 4 successful cases when `022_windex_bottle__v08` returned Windows status `0xC000070A` from the TripoSR subprocess. Execution is suspended before retry. The next action is the zero-reconstruction `RUN_R2_10_D1_F1_FORENSICS_WINDOWS.ps1` collector. Blender/scoring/labels/GT/thresholds remain locked and `holdout100` remains SEALED.


### D1-F1 single replay

The first-failure forensics are now adjudicated as a process/runtime crash before inference, with a transient-runtime hypothesis. Exactly one replay of `022_windex_bottle__v08` is authorized under the unchanged frozen TripoSR/XPU configuration and a separate replay output root. Full D1 resume remains suspended until the replay result is independently reviewed.


### D1 resume95

The isolated replay of `022_windex_bottle__v08` succeeded under the unchanged frozen TripoSR/XPU identity, resolving the first failure as a replay-resolved transient runtime event. The one-replay token is consumed. A new bounded authorization now permits only the 95 never-executed fresh-development cases; the five resolved cases are immutable. Execution remains sequential, fail-fast and no-auto-retry. Downstream scoring/labels/GT/holdout remain locked.


### D1 100/100 pending evidence audit

The reconstruction aggregate now reports 100/100 successful fresh-development cases. Execution authorization is consumed. D1 is not yet formally closed: a zero-inference independent evidence audit must re-hash all 100 inputs/artifacts and per-case provenance and emit an ordered artifact-set digest. No downstream scoring or label/GT/holdout access is authorized before that audit passes.


### R2.10-D1 closed / D2 preflight

D1 reconstruction is formally closed after an independent 209-check audit verified all 100 unique GLBs. The canonical corpus identity is `3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0`. R2.10-D2 is now frozen but remains preflight-only: it will exact-reuse the neutral 26-view renderer plus pinned DINO and XFeat specialist implementations. Rendering, raw scoring, score composition, labels, GT metrics and holdout access remain unauthorized until their respective gates pass.


### R2.10-D2-A neutral rendering

D2 exact-reuse preflight passed all 8 checks. One bounded D2-A attempt is authorized to materialize 2,600 neutral renders from the locked 100-GLB corpus using the historical 26-view Blender renderer. The attempt is one-shot and fail-closed. DINO/XFeat scoring, ECDF/joint composition, labels, GT metrics, thresholds and holdout access remain unauthorized.


### R2.10-D2-A PASS pending integrity audit

D2-A produced a complete 2,600-PNG neutral-render set and a frozen render-set digest `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`. A post-result wrapper return-code anomaly is recorded separately and D2-A will not be rerun. The one-shot authorization is consumed. A zero-render independent integrity audit must now re-hash/decode the full render tree before D2-A can close; all specialist scoring and downstream evaluation remain locked.


### R2.10-D2-B raw DINO

D2-A is formally closed after an independent 2,604-check audit verified the exact 2,600-render corpus. D2-B now authorizes one raw DINO scoring attempt using the exact frozen fresh100 source PNGs, audited neutral renders and historical pinned DINO implementation/model. A compatibility staging tree is byte-verified and changes no scientific semantics. XFeat, ECDF/rank composition, labels, GT metrics, thresholds and holdout remain unauthorized.


### R2.10-D2-B PASS pending score-plane audit

D2-B produced 100 raw DINO scores using the pinned historical DINO path. The raw score plane is frozen as `e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88`. Its one-shot authorization is consumed. A zero-model audit must verify CSV/provenance/order/metadata/score digest before D2-B can close. XFeat and all score composition/evaluation remain locked.


### R2.10-D2-C0 XFeat compatibility

D2-B is formally closed after the independent raw-DINO score-plane audit. Fresh XFeat is not yet authorized: the historical XF0/R2.7 scripts encode 120-case study-control assumptions, including a mechanical-feasibility gate that must not censor weak fresh cases. D2-C0 therefore qualifies a zero-fresh compatibility adapter against archived unlabeled historical XFeat evidence; only exact historical parity can open fresh D2-C.


### R2.10-D2-C raw XFeat

D2-C0 reproduced archived historical XFeat coverage/view/case-score semantics exactly with zero fresh-data/model access. The qualified adapter is frozen at `7b7468f2ca03aa1cd333907d73887c76533cfc5e`. One fresh100 raw-XFeat attempt is now authorized over the exact audited 2,600-render set, retaining all low/zero-match cases. Score normalization/fusion, labels, GT metrics, thresholds and holdout remain locked.


### R2.10-D2-C PASS pending pair-score audit

D2-C produced a complete 100-case / 2,600-pair raw XFeat evidence plane, retaining all 12 low-match cases. The raw pair set is frozen as `29027c8699a757b5f396a60413d143f62b5a63bdbe82cd76cbb322a6f4e80dbe` and the raw XFeat case-score plane as `6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82`. The one-shot XFeat authorization is consumed. A zero-model independent formula/tie-break audit is required before D2-C can close; normalization/fusion/evaluation remain locked.


### R2.10-D2-D frozen ECDF normalization

D2-C is formally closed after an independent zero-model pair/score audit. D2-D now authorizes one deterministic application of the preregistered 120-row empirical midrank CDF to the closed DINO and XFeat raw score planes. Two separate rank artifacts are required; conjunctive `min(DINO_rank, XFeat_rank)`, labels, GT metrics, thresholds and holdout remain locked pending independent normalization audit.


### R2.10-D2-D PASS pending normalization audit

D2-D produced two separate frozen-ECDF rank planes: DINO `2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212` and XFeat `a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`. Its one-shot authorization is consumed. A zero-model independent audit must reproduce all 200 ranks from the closed raw planes and frozen reference before normalization can close. Conjunctive composition/evaluation remain locked.


### R2.10-D2-E conjunctive composition

D2-D is formally closed after independent recomputation of all 200 frozen-ECDF ranks with zero discrepancy. D2-E now authorizes one label-free deterministic materialization of the preregistered candidate score `joint_score=min(DINO_rank,XFeat_rank)` from the two closed rank planes. Labels, GT, threshold/risk evaluation and holdout remain locked until the resulting joint plane passes its own independent audit.


### R2.10-D2-E PASS pending joint-plane audit

D2-E materialized the preregistered `min(DINO_rank,XFeat_rank)` plane for all 100 fresh-development cases. The canonical joint score-set is `1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831` and the full joint plane is `cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520`. The one-shot composition authorization is consumed. A zero-model independent joint-plane audit is required before labels or any threshold/risk evaluation can open.


### R2.10-D3-A label protocol recovery

The label-free candidate plane for `PO-DINO-XFEAT-CONJ-v1` is formally closed after an independent 100-case joint-plane audit. Before any fresh-development label is created, the project must recover or prospectively freeze the operational `accept / borderline / reject` review rubric. The repository preserves the historical label schema and evaluator semantics but not the labeling rubric itself. Fresh100 review/labels, discrimination evaluation, thresholds, risk-budget adjudication and holdout100 all remain locked.
