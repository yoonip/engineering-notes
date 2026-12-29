# 55. MONAI·cuCIM — 의료영상의 3D tensor, tiled image I/O 및 segmentation 검증

기준일 2026-12-29. [목차](README.md). 공개 MONAI/cuCIM 자료 기반 독립 software architecture review. 실제 의료영상/환자 데이터, GPU training, model inference 및 임상 평가는 NOT_RUN. 합성 binary masks와 window coverage만 CPU에서 실행했다. 의료적 판단이나 임상 사용 권고가 아니다.

## 1. Medical imaging은 일반 2D image와 무엇이 다른가

CT/MRI volume은 단순 pixel matrix가 아니라 voxel spacing, orientation, physical coordinate, acquisition protocol 및 metadata를 갖는다. Pathology whole-slide image는 매우 큰 multi-resolution tiled image일 수 있다. 동일한 array shape라도 물리적 공간이 같지 않을 수 있다.

| component | 역할 |
|---|---|
| MONAI Core | 의료영상 연구용 학습/변환 workflow |
| MONAI Label | annotator와 AI-assisted labeling integration |
| MONAI bundle/model zoo | versioned model/config workflow |
| cuCIM | accelerated multidimensional image I/O/processing |
| NV-Segment | 공개 3D segmentation research model 계열 |

공식 NVIDIA cuCIM 문서는 tiled/multi-resolution TIFF, SVS 등 지원 format과 scikit-image/OpenSlide 스타일 interface를 설명한다 [1]. MONAI Label 공개 문서는 여러 viewer/annotation workflow를 다룬다 [2]. NV-Segment-CT model card는 연구 목적이며 clinical usage가 아니라고 명시한다 [3]. 실제 임상 승인 상태를 보장하지 않는다.

~~~mermaid
flowchart LR
    A[Permitted volume or tiled image] --> B[IO and metadata]
    B --> C[Orientation / spacing transforms]
    C --> D[Patch or sliding-window inference]
    D --> E[Reconstruct and map to original space]
    E --> F[Independent technical evaluation]
~~~

## 2. Volume memory 계산

가상의 512×512×400 single-channel volume:
- voxel count 104,857,600.
- int16 raw = 200 MiB.
- FP32 conversion = 400 MiB.
- 8-class FP32 logits = 3,200 MiB (3.125 GiB).

Activations, temporary tensors, original image, labels, metadata, model weights, overlap buffers 및 framework overhead는 제외한다. Patch inference로 memory를 줄일 수 있지만 patch boundary, blending, spatial context 및 reconstruction이 추가 검증 영역이다.

## 3. Voxel spacing과 physical units

예: x,y spacing 0.7 mm, z spacing 2 mm의 voxel은 physical volume=0.98 mm³. 10,000 voxels의 단순 segmentation volume은 9,800 mm³=9.8 cm³. 실제 의학적 측정에는 정확한 metadata, segmentation quality, calibration 및 전문적 검토가 필요하며 이 계산은 합성 geometry 예시다.

Resampling에서 image intensity에는 continuous interpolation을 적용할 수 있지만 discrete segmentation label에는 적절한 label-preserving interpolation을 사용한다. 임의의 transformation을 적용하기 전에 affine, orientation, spacing 및 original-coordinate mapping을 확인한다.

## 4. Sliding-window inference

~~~mermaid
flowchart TD
    A[Input volume] --> B[Overlapping patches]
    B --> C[Model predictions per patch]
    C --> D[Weighted aggregation]
    D --> E[Full output volume]
    F[Patch coordinates and coverage] -.-> D
~~~

[실행 코드](numerics_reference_lab.mjs)의 1D coverage model:
input length=11, window=4, step=3. 마지막 window를 끝에 맞추어 coverage를 확인했다.
~~~text
coverage = [1,1,1,2,1,1,2,2,2,2,1]
~~~
모든 index가 최소 한 번 포함된다. 이 모델은 실제 MONAI sliding-window inferer의 padding/blending/3D semantics를 구현하지 않는다.

## 5. Dice coefficient와 metric limitations

Dice=2|P∩G|/(|P|+|G|).
실제 synthetic masks P=[1,1,0,0], G=[1,0,1,0], intersection=1, sizes=2/2 → Dice=0.5. 두 mask가 empty면 이 코드에서는 Dice=1을 정의했다. Framework별 empty-case policy가 다를 수 있으므로 evaluator config를 확인한다.

| metric | 의미 |
|---|---|
| Dice | overlap similarity |
| IoU | intersection/union |
| sensitivity/recall | reference positive coverage |
| surface distance | boundary error in physical units |
| Hausdorff-type metric | extreme boundary discrepancies |
| volume difference | estimated segmented volume difference |

Mean Dice가 높다고 작은 structure의 failure, 특정 subgroup의 오류 또는 clinically valid output이 보장되지 않는다. Patient-level split, acquisition-domain holdout, label agreement, external validation을 구분한다. 본 연구는 실제 patient-level 데이터를 사용하지 않았다.

## 6. cuCIM과 tiled whole-slide images

가상의 100,000×100,000 RGB8 image를 전체 decoded array로 만들면 30 GB raw payload가 필요하다. Tiled multi-resolution image에서는 필요한 level과 region만 읽어 I/O와 memory pressure를 줄일 수 있다.

| 단계 | 검증 |
|---|---|
| tile read | coordinate, level, edge tile |
| decompression | supported codec |
| image processing | layout/color and numerical reference |
| patch assembly | valid coverage and coordinates |
| output | source position and transform provenance |

Level coordinate와 full-resolution coordinate의 mapping이 틀리면 segmentation output이 다른 위치에 표시될 수 있다. Actual tile size, compression, storage layout, caching 및 supported format은 file metadata와 library version을 확인한다.

## 7. Model and dataset provenance

- approved data rights and de-identification.
- train/validation/test split by independent case where relevant.
- exact model weight/config hash and license.
- intensity normalization, spacing and orientation contract.
- inverse transform and output mapping.
- technical quality report with subgroup and uncertainty.
- clinical use requires separate qualified review and applicable authorization.

Public research model을 내려받을 수 있다는 것과 clinical deployment 가능 여부는 별개다.

## 8. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| MED01 | dataset governance | permitted source, no sensitive logs |
| MED02 | image metadata | spacing/orientation/affine |
| MED03 | I/O | tile/volume coordinate reference |
| MED04 | transforms | image and label semantics |
| MED05 | patch | no uncovered samples |
| MED06 | aggregation | overlap and edge handling |
| MED07 | metrics | Dice/empty-case/reference |
| MED08 | output | original-space mapping |
| MED09 | reproducibility | weights/config/runtime |
| MED10 | memory | measured peak and latency |
| MED11 | generalization | independent held-out data |
| MED12 | acceptance | research scope, expert review |

## 출처
- [1] [NVIDIA cuCIM documentation](https://docs.nvidia.com/cucim/latest/)
- [2] [MONAI Label documentation](https://monai.readthedocs.io/projects/label/en/latest/)
- [3] [NVIDIA NV-Segment-CT research model card](https://huggingface.co/nvidia/NV-Segment-CT)
- [4] [NVIDIA MONAI Toolkit](https://docs.nvidia.com/clara/monai/)
