# Boot 이미지 검사: 길이, 주소, CRC의 복합 계약

[실행 코드](../src/boot.rs) · [검사 코드](../tests/boot.rs) · [Python 기준 생성기](../tools/generate_boot_fixture.py)

## 1. 왜 필요한가

부트로더가 입력 이미지의 길이와 주소를 그대로 신뢰하면 정상 CRC를 가진 잘못된 이미지도 허용할 수 있습니다. 헤더에 기록된 주소와 실행 진입점의 관계, 정수 오버플로, 메모리 허용 구간을 각각 검증해야 합니다. 이 프로젝트는 실제 부트로더가 아니라 호스트에서 검증 정책을 연습하기 위한 SVIM 형식입니다.

## 2. 정의한 바이너리 레이아웃

모든 u32 값은 little-endian입니다. 32바이트 헤더 뒤에는 정확히 선언된 길이의 payload가 이어집니다.

| 바이트 오프셋 | 크기 | 의미 |
|---:|---:|---|
| 0 | 4 | Magic SVIM |
| 4 | 1 | Version 1 |
| 5 | 3 | Flags/reserved, 0 |
| 8 | 4 | Load address |
| 12 | 4 | Entry address |
| 16 | 4 | Payload length |
| 20 | 4 | Payload CRC32 |
| 24 | 4 | Reserved, 0 |
| 28 | 4 | Header CRC32, 바이트 0..28 |
| 32 | n | Payload |

헤더 CRC를 맞추더라도 reserved field를 변경하거나 길이의 계약을 위반하는 이미지가 허용되지 않도록 각각 검사합니다. CRC32/ISO-HDLC의 알려진 체크 벡터는 123456789 → 0xcbf43926입니다.

## 3. 코드 흐름과 정수 안전성

| 함수/표현 | 필요한 이유 |
|---|---|
| get(..HEADER) | 헤더보다 짧은 파일에서 직접 인덱스 접근 전에 거절합니다. |
| from_le_bytes | 호스트 엔디언에 의존하지 않고 필드를 읽습니다. |
| checked_add 및 try_from | 주소/길이 덧셈과 타입 변환의 오버플로를 검출합니다. |
| HEADER.checked_add(length) == Some(image.len()) | 잘리거나 뒤에 불필요한 바이트가 붙은 파일을 거절합니다. |
| load, end, window.limit | [load,end) 전체가 허용 구간 및 32비트 주소 영역 안에 있어야 합니다. |
| entry >= load && entry < end | 진입점이 실제 payload의 범위 안에 있어야 합니다. |
| entry & 3 | 직접 정의한 4바이트 정렬 계약입니다. ARM Thumb 포인터의 비트 규칙과 다릅니다. |
| Image<'_>의 payload | 복사하지 않은 borrow이며 입력 이미지보다 오래 살아남을 수 없습니다. |

## 4. 실제 검사 사례

| 사례 | 기대 |
|---|---|
| load=0x1000, entry=0x1000, 16바이트 payload | 정상, 원본 슬라이스를 반환 |
| 48바이트 정상 이미지의 각 384비트 중 하나를 반전 | 모두 거절 |
| 0~47바이트로 잘린 정상 이미지 | 모두 거절 |
| 예약 비트/버전 수정 후 헤더 CRC 재계산 | 해당 계약 오류로 거절 |
| entry=0x1010, end=0x1010 | exclusive end이므로 거절 |
| 0xfffffffc에 4바이트 | 32비트 주소 끝까지 허용 |
| 동일 주소에 5바이트 | 범위를 초과하므로 거절 |

Python 생성기는 struct.pack으로 헤더를 직렬화하고 zlib.crc32를 이용합니다. Rust의 CRC 구현을 Python에 복사하지 않았으므로 서로 다른 구현을 실제 교차 검사합니다. 두 구현 모두 표준 체크 벡터 및 포맷 계약을 만족해야 합니다. 검증 당시 Python으로 만든 9바이트 payload 이미지의 실제 Rust CLI 출력은 PASS BOOT load=0x1000 entry=0x1000 bytes=9입니다.

## 5. 실무 확장 시 필요한 것

실제 boot image 검사기는 해당 포맷의 공식 명세와 버전, 서명 및 신뢰의 루트, anti-rollback, 보호 메모리 구역, decompression 이후 크기, flash/DDR 정책, load/entry의 CPU별 의미, 이미지 실행 권한을 별도로 고려해야 합니다. 이 예제는 신뢰할 수 없는 입력의 구조적 검사와 작은 독립 참조 모델을 학습합니다.
