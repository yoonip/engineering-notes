# AX7015B에서 DMA 데이터와 설계 경고 확인 | AX7015B DMA validation

AX7015B의 PCI Express(PCIe) 장치와 Linux 호스트 사이에서 데이터를 한 번에 256바이트씩 주고받았습니다. 여기서는 전송된 바이트가 일치하는지, 설계 경고가 왜 남았는지, 이후 드라이버 수정이 입력 검사를 바꿨는지를 각각 확인합니다.

[보드 구성과 학습 순서](../../PostSilicon검증_post-silicon-validation/AX7015B실습_zynq-lab.md) · [검산 코드](verify.py) · [전송 기록](records/accepted.csv) · [프로젝트 목록](../README.md)

## 1. 호스트가 보낸 값이 그대로 돌아왔는지 확인하기

DMA(Direct Memory Access)는 장치가 호스트의 메모리와 데이터를 교환하는 방식입니다. 이 시험에서 보드 쪽 저장소는 FPGA 내부에 구현한 4 KiB RAM입니다. 방향마다 전송 정보를 담은 descriptor 하나를 사용했습니다. 이 초기 D018 시험에서 호스트는 완료 상태를 반복해서 읽었습니다.

~~~mermaid
sequenceDiagram
    participant H as Linux 호스트 메모리
    participant X as PCIe 및 XDMA
    participant R as FPGA 내부 AXI RAM
    H->>X: ① H2C 송신 버퍼 256 B
    X->>R: ② AW 쓰기 주소와 W 데이터 32회
    R-->>X: ③ B 쓰기 응답 OKAY
    X->>R: ④ AR 읽기 주소
    R-->>X: ⑤ R 데이터 32회
    X->>H: ⑥ C2H 수신 버퍼 256 B
~~~

ILA(Integrated Logic Analyzer)는 FPGA 내부 신호를 clock에 맞춰 저장합니다. AXI(Advanced eXtensible Interface)에서 송신 측의 VALID와 수신 측의 READY가 같은 상승 에지에 모두 1이면 해당 데이터가 수락됩니다. VALID만 보고 세면 상대가 기다리게 한 데이터를 여러 번 읽을 수 있습니다.

[두 캡처에서 수락된 행만 추출한 CSV](records/accepted.csv)에는 첫 왕복의 주소, 데이터와 응답 67행이 있습니다. 각 원본은 2,048개 표본입니다. [원본 및 추출본 SHA-256](records/capture.json)을 함께 기록했습니다.

|방향|주소 수락|첫 데이터 ~ 마지막 데이터|응답과 확인 항목|
|---|---:|---:|---|
|H2C (Host to Card)|AW 512|W 518~549|B 551, 쓰기 대상 8바이트 모두 활성|
|C2H (Card to Host)|AR 512|R 514~545|모든 R 응답 OKAY, 마지막 전송에서 RLAST|

두 창의 512는 각각의 trigger 위치입니다. 서로 다른 창의 번호를 빼서 왕복 지연을 구할 수 없습니다. 한 창에서 125 MHz clock 한 주기는 8 ns입니다. 쓰기 주소에서 응답까지는 (551 − 512) × 8 = 312 ns입니다.

첫 W 데이터는 `d2340e98b6c86244`입니다. 낮은 주소부터 8바이트를 복원하면 `44 62 c8 b6 98 0e 34 d2`가 됩니다. [check_trace](verify.py)는 각 64 bit 값을 little-endian 순서로 풀고, 방향마다 32개를 이어 붙여 256바이트 전체와 기준 해시를 확인합니다. 당시 정상 시험은 10왕복이며 여기서 직접 검산할 수 있는 ILA 자료는 첫 왕복입니다.

## 2. 시뮬레이션은 통과했는데 배치·배선 뒤 경고가 발생한 이유

2026년 12월 4일의 [모의시험 결과 및 구현 후 설계 규칙 검사 요약](records/ram.json)입니다. REQP-1839는 이 설계에서 블록 RAM을 제어하는 비동기 경로에 관한 경고였습니다.

|설계|RAM 검사 수|거래 수|표시된 REQP-1839|변경 내용|
|---|---:|---:|---:|---|
|cad02|34,708|563|20|비동기 reset을 쓰는 제어 회로. 보고서 표시 상한에 도달했습니다.|
|cad03|34,749|564|1|상태와 주소 저장에 동기 reset을 적용했습니다. RAM 쓰기 허용 신호에 경로가 남았습니다.|
|cad04|36,427|566|0|쓰기 주소·데이터·바이트 선택을 먼저 저장한 다음 RAM에 반영했습니다.|

최종 [axi_dma_ram.v](ram/axi_dma_ram.v)의 `wr_commit_q`는 쓰기 반영을 기다리는 데이터가 있다는 뜻입니다. 이 값이 1인 동안 쓰기 응답 BVALID를 낮게 유지합니다. [시험 코드](ram/tb_axi_dma_ram.sv)에서는 주소·데이터 순서, 길이 및 마지막 전송 조건을 확인할 수 있습니다. 첫 두 설계도 기능 시뮬레이션은 통과했습니다. 구현된 RAM에 어떤 신호가 연결됐는지는 배치·배선 결과로 따로 확인해야 했습니다.

## 3. Linux 드라이버가 커널 스택을 사용한 방식

12월 8~9일의 [빌드 기록](records/stack.json)입니다. 초기 [38단계 계획 생성 코드](plan/step38/n3_plan.h)는 함수 안에서 큰 임시 계획을 만들었습니다. 양방향 16개씩, descriptor마다 32 bit 정수 8개이므로 words 배열만 2 × 16 × 8 × 4 = 1,024바이트입니다.

[39단계 코드](plan/step39/n3_plan.h)에서는 `n3_validate`가 작은 메타데이터로 입력을 먼저 검사합니다. 성공했을 때만 `n3_emit_validated`가 호출자 소유의 공간에 기록합니다. 드라이버 호출부도 장치별 작업 공간을 잠금 안에서 사용하도록 변경했습니다. 이 저장소에는 계획 생성에 관련된 두 헤더를 공개합니다.

|단계|변경|함수 프레임 경고|별도 스택 보고서 최대값|허용 / 거부|
|---|---|---:|---:|---:|
|38|초기 구현|4|미수집|814 / 49|
|39|검사와 출력 분리|0|728 B|814 / 49|
|40|세션 조건 고정|0|712 B|814 / 49|
|56|반복 실행 조건 제한|0|712 B|814 / 49|

38단계의 경고 값은 1,216, 1,176, 1,056, 1,096바이트입니다. 경고 기준은 1,024바이트였습니다. 이 표의 네 단계는 빌드와 입력 검사 범위입니다. 호출 경로 전체의 최대 스택 사용량이나 새 실물 DMA 처리량은 측정하지 않았습니다.

## 4. Python으로 결과 검산

이 폴더에서 Python 3.10 이상으로 실행합니다. 외부 패키지와 보드가 필요하지 않습니다.

~~~sh
python -B verify.py
git diff --no-index -- plan/step38/n3_plan.h plan/step39/n3_plan.h
~~~

첫 명령은 캡처에서 수락된 256바이트와 검증 자료의 해시를 대조합니다. 메모리 안에 만든 복사본의 1 bit를 뒤집은 후 비교가 실패하는지도 확인합니다. 두 번째 명령은 두 소스가 다르면 종료 코드 1을 반환합니다. RAM 합성, 커널 모듈 빌드 및 보드 구동은 이 명령에 포함되지 않습니다.

## English

The first captured round trip contains 32 accepted 64-bit beats in each direction. The two ILA windows have independent triggers. Run `python -B verify.py` to compare the payload, reject a one-bit mutation and verify selected report fields and source hashes. The RTL simulation counts, routed warnings and later host builds describe separate checks. The published files are a review subset of the project. AI tools assisted with implementation and analysis.
