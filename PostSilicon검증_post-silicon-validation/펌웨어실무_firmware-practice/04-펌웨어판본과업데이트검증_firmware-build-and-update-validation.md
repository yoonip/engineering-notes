# 펌웨어 판본과 업데이트 검증 | Firmware Build Identity and Update Validation

[펌웨어 실무 목차](README.md) · [호환성 행렬과 회귀 판정](../심화검증_advanced/32-호환성행렬과회귀판정_compatibility-and-regressions.md) · [슬롯 선택과 롤백 사례](../../설계와검증사례_engineering-cases/중단된업데이트의슬롯선택과롤백_firmware-ab-update.md)

같은 버전 문자열이 UART에 나와도 빌드 옵션, 타깃 보드, 부트로더 설정, 패키징 과정이 다를 수 있습니다. 펌웨어 업데이트가 성공했다고 판단하려면 전송한 파일, 실제로 검증·선택된 이미지, 첫 부팅에서 실행한 기능 시험, 재부팅 뒤 확정 상태를 각각 확인합니다.

## 제품에 넣은 산출물을 식별하기

| 단계 | 남길 자료 | 판단에 쓸 정보 |
| --- | --- | --- |
| 소스에서 ELF까지 | 소스 커밋, 의존성, 보드 정의, 툴체인·빌드 옵션, ELF와 맵 파일 | 같은 코드가 같은 메모리 배치와 하드웨어 조건으로 컴파일됐는지 확인합니다. |
| 배포 이미지 생성 | ELF에서 변환한 바이너리, 이미지 헤더, 버전·대상 제품, 빌드 산출물 해시 | 배포한 파일의 바이트, 대상, 서명 정책을 추적합니다. |
| 장비에서 실행 | 부트로더와 선택 슬롯, 부팅 시도 번호, 펌웨어가 보고한 빌드 식별자와 리셋 원인 | 파일을 전송한 장비와 실제로 새 버전을 실행한 장비를 연결합니다. |
| 기능과 복구 확인 | 초기화, 주변 장치, 설정·데이터 형식, 복구 뒤 상태와 원시 로그 | 버전 문자열만으로는 판정하기 어려운 동작을 확인합니다. |

다음은 로컬 산출물의 동일성을 비교하는 예입니다. 해시는 파일의 바이트가 같은지 확인하는 도구입니다. 예상 해시의 출처가 신뢰되고 무결성이 유지되어야 그 비교를 출처 증거로 사용할 수 있습니다. 서명 검증에서는 장비에 설정한 신뢰 정책을 따릅니다. ELF의 빌드 ID 노트는 빌드 옵션과 툴체인에 따라 없을 수 있으므로 유무 자체를 기록합니다. [GNU readelf의 notes](https://sourceware.org/binutils/docs/binutils/readelf.html) · [GNU Coreutils의 sha256sum 매뉴얼](https://man7.org/linux/man-pages/man1/sha256sum.1.html) · [MCUboot Signed Images](https://docs.mcuboot.com/signed_images.html)

```sh
readelf -n firmware.elf  # 로컬 ELF에서 빌드 ID 등 사용 가능한 노트를 봅니다.
sha256sum firmware.elf candidate.img  # 비교할 두 산출물의 SHA-256 해시를 기록합니다.
```

## 업데이트에서 나눠 볼 상태

아래 그림은 제품이 검증되지 않은 새 이미지를 한 번 시도하고 건강 확인 뒤 확정하는 정책을 가정한 것입니다. MCUboot에서는 선택한 전략과 설정에 따라 시험 부팅과 복구, 이미지 복사·이동·선택 방법이 달라집니다. 제품 기획에서 쓰는 A/B라는 말이 특정 슬롯 스왑 방식 하나를 뜻하지는 않습니다. [MCUboot 부트로더 설계, Swap Types와 Resuming an Interrupted Swap](https://docs.mcuboot.com/design.html)

```mermaid
flowchart LR
  A["기존 판본이 실행 중"] --> B["후보 이미지를 받음"]
  B --> V["완전성·인증·호환성 확인"]
  V --> T["제품 정책에 따라 시험 부팅"]
  T --> H["주변 장치와 데이터 확인"]
  H --> P["건강 확인 뒤 확정"]
  V -.-> U["후보를 보류하고 기존 판본 유지"]
  T -.-> R["지원되는 복구 절차"]
  H -.-> R
```

| 중단 지점 | 남길 근거 | 재시작 뒤 확인 |
| --- | --- | --- |
| 후보 기록 중 | 전송 구간과 실제 기록한 범위 | 불완전한 파일을 실행 후보로 잘못 선택하지 않는지 봅니다. |
| 이미지 검증 후, 선택 확정 전 | 파일 식별자·검사 결과·확정 상태의 구분 | 정책이 요구하는 기존 또는 복구 이미지로 시작하는지 확인합니다. |
| 슬롯 이동·교환 상태 기록 중 | 부팅 상태와 진행 기록, 다음 재시작에서 처리한 단계 | 문서화된 재개·중단 경로를 통해 유효한 상태로 돌아오는지 확인합니다. |
| 시험 부팅 중, 건강 확인 이전 | 새 이미지의 초기화 결과, 리셋 이유, 확정 기록의 유무 | 해당 정책에서 다시 시도하거나 허용된 기존 이미지로 돌아오는지 확인합니다. |
| 건강 확인과 확정 이후 | 확정 시점, 실제 시작한 판본, 데이터 형식 | 예정된 재부팅 후 같은 판본이 부팅되고 설정이 유효한지 확인합니다. |

제품이 허용하는 시험 실패 후 복귀와, 보안 정책이 이전 취약 버전의 설치를 제한하는 동작은 목적이 다릅니다. 복구 이미지도 제품이 허용한 판본과 인증 조건을 만족해야 합니다. 펌웨어 자체가 이전 판본으로 돌아오더라도 설정 데이터가 이미 새 형식으로 바뀌었다면 기능이 복구되지 않을 수 있습니다. 시험할 때는 이미지 호환성과 데이터 호환성을 별도 항목으로 남깁니다. [MCUboot, Downgrade Prevention](https://docs.mcuboot.com/design.html#downgrade-prevention) · [NIST SP 800-193, 보호·검출·복구](https://csrc.nist.gov/pubs/sp/800/193/final)

## 오프라인 실습 · 전송 완료와 확정 상태를 구별하기

다음 코드는 지원되는 정책을 가정한 작은 선택 모델입니다. `A`는 항상 유효한 기존 이미지이고 `B`는 검증된 뒤 시험과 확정을 거치는 후보입니다. 이 모델에는 플래시나 서명 연산이 없으며 장치에 연결하지 않습니다. 상태별 기대값을 써 놓고 제품의 실제 시험을 설계할 때 어떤 증거가 빠졌는지 확인하는 용도입니다.

```python
def selected(verified, pending, tried, confirmed):  # 재시작 직전의 네 가지 가상 상태를 읽습니다.
    if not verified:  # 기록을 마치지 않았거나 검증이 안 된 후보는 실행하지 않습니다.
        return "A"  # 제품이 허용한 기존 이미지를 선택합니다.
    if confirmed:  # 건강 검사를 통과해 확정상태가 보존된 경우입니다.
        return "B"  # 같은 후보를 다시 실행합니다.
    if pending and not tried:  # 아직 한 번도 시험 부팅하지 않은 유효 후보입니다.
        return "B"  # 제품의 시험 부팅 대상으로 선택합니다.
    return "A"  # 첫 시험을 끝내지 못하고 재시작했다면 허용된 기존 판본으로 돌아옵니다.

cases = [  # 아래 튜플들의 마지막 문자는 사전에 정한 판정값입니다.
    ("recording", (False, False, False, False), "A"),  # 후보를 쓰던 중입니다.
    ("verified", (True, False, False, False), "A"),  # 확인했으나 시험 선택을 기록하지 않았습니다.
    ("first trial", (True, True, False, False), "B"),  # 다음 재시작에서 처음 시험합니다.
    ("unconfirmed reset", (True, True, True, False), "A"),  # 확정하기 전에 재시작했습니다.
    ("confirmed reset", (True, True, True, True), "B"),  # 확정한 뒤 다시 실행합니다.
]
for name, inputs, expected in cases:  # 상태와 사전 기대값을 한 줄씩 읽습니다.
    result = selected(*inputs)  # 튜플을 네 입력 인자로 펼칩니다.
    if result != expected:  # 상태별 기대 결과에 대조합니다.
        raise AssertionError((name, result, expected))  # 첫 판정 차이를 드러냅니다.
    print(f"{name}: {result}")  # 가상 부팅 선택을 로컬 출력으로 확인합니다.
```

로컬 실행에서 `recording: A`, `verified: A`, `first trial: B`, `unconfirmed reset: A`, `confirmed reset: B`를 확인했습니다. 실제 검증 기록에는 파일 해시, 장비 리비전, 확인된 중단 지점, 재시작에서 읽은 이미지와 설정, 상태의 최종 판정, 재현 절차를 남깁니다. 한 모델로는 원자성이나 전원 손실 때의 플래시 동작을 확인할 수 없으므로 장치와 시험 장비에서 얻은 관측값을 별도로 관리합니다.

## English summary

Track the source, ELF, released image, boot selection, and health confirmation as separate evidence. An offline A/B selection model tests interrupted states and keeps recovery policy separate from image authentication and data migration.
