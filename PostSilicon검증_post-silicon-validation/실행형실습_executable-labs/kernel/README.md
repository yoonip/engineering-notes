# Linux software-only counter driver

빌드된 커널 모듈 예제입니다. 실제 MMIO나 DMA를 사용하지 않습니다.

| 인터페이스 | 역할 |
| --- | --- |
| misc_register / misc_deregister | 장치 등록·해제 |
| single_open / seq_read / single_release | 카운터 읽기와 버퍼 수명 관리 |
| copy_from_user | 사용자 입력을 커널 버퍼로 복사; 실패 시 -EFAULT |
| atomic64_inc / atomic64_set | 공유 카운터의 원자적 상태 변경 |
| mode 0600 | 기본 장치 권한을 소유자 읽기·쓰기로 제한 |

## 별도 VM 런타임 검증 계획 (미실행)

빌드 결과와 VM 커널 버전 일치 확인 후 해당 테스트 VM에서만 모듈을 로드합니다.

| 입력 | 예상 |
| --- | --- |
| 새로 등록한 장치 read | 0 및 newline |
| inc와 newline 1회 쓰기 | 다음 open/read에서 1 |
| reset과 newline | 다음 open/read에서 0 |
| 잘못된 명령 또는 길이 | -EINVAL |
| 동일 파일에 대한 작은 read | seq_file의 read/offset 동작 |
| 동시 inc | reset을 하지 않는 조건에서 전체 성공 write 수와 일치 |
| module unload | 열린 파일이 없을 때 장치 해제 |

실제 platform/PCI driver와 달리 reg, IRQ, DMA resource를 사용하지 않습니다. [Linux driver APIs](https://docs.kernel.org/driver-api/index.html)
