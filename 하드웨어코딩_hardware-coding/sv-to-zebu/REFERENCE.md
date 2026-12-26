# 언어 표준과 개발 도구 문서

문법이 합법인지, 사용 중인 도구가 그 기능을 구현했는지, 합성할 수 있는지는 다른 질문입니다. 예를 들어 클래스의 동적 배열은 테스트벤치에 유용합니다. 같은 메모리를 회로로 구현하려면 저장할 최대 항목 수, 지연과 읽기 포트 수를 정해야 합니다.

| 분야 | 먼저 확인할 항목 |
|---|---|
| SystemVerilog | [IEEE 1800](https://www.accellera.org/downloads/ieee)의 실행 순서, 데이터 타입, 클래스와 제약 무작위화 규칙 |
| APB와 AXI | [Arm AMBA 사양](https://www.arm.com/architecture/system-architectures/amba/amba-specifications)의 전송 완료 조건, 채널별 수락과 스트로브 |
| AXI4-Stream | [Arm IHI 0051B](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=18)의 핸드셰이크와 패킷 경계 |
| UVM | [Accellera 클래스 참조와 구현](https://accellera.org/downloads/standards/uvm)의 팩토리, 시퀀스, 레지스터 모델 |
| 시뮬레이터 | [Icarus 컴파일과 실행](https://steveicarus.github.io/iverilog/usage/getting_started.html)의 컴파일 대상과 실행 파일 |
| FPGA | [AMD UG908](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/Using-the-ILA-Default-Dashboard)의 ILA 관찰과 트리거 설정 |
| 디버깅 | [Synopsys Verdi](https://www.synopsys.com/verification/debug/verdi.html)의 설계 계층과 파형 분석 |
| 에뮬레이션 | [Synopsys ZeBu](https://www.synopsys.com/verification/emulation-prototyping/emulation.html)의 호스트 연동, 트랜잭터와 디버깅 |

## 규격과 예제 사양을 구별하는 방법

APB에서 `PREADY`를 언제 표본화해야 하는지는 버스 규칙입니다. CONTROL을 오프셋 0에 배치하고 ID 쓰기에 오류를 내는 것은 이 예제의 장치 사양입니다. 다른 주변장치라면 같은 버스를 사용하면서 주소와 오류 조건이 달라도 됩니다.

동일한 관점으로 UART의 프레임 형식, SPI의 샘플링 에지, FIFO가 가득 찼을 때의 동시 읽기와 쓰기 정책을 표로 만드세요. 상대 장치와 일치해야 하는 조건, 모듈 내부의 구현 선택, 시험용 설정을 각각 한 줄씩 구분합니다. 포트 이름이 같아도 이 세 가지가 다르면 곧바로 연결할 수 없습니다.
