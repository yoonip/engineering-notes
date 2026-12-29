# UART 수신은 끝났는데 완료 통지가 다시 나온 이유

[즉시 반환·응용 호환성 4조건 PDF](reports/r91/REPORT_EN.pdf) · [v4 수정·10조건 영문 PDF](reports/r89/REPORT_EN.pdf) · [동일 내용 Markdown](reports/r89/REPORT_EN.md) · [취소 경계 2조건 영문 해설](reports/r90/ADDENDUM_EN.md)

[English](README.en.md) · [AMD 제보](https://adaptivesupport.amd.com/s/question/0D5Pd00002FXGElKAP/zynq7000-uartps-317-duplicate-recvdata-for-one-completed-request-with-rx-trigger-and-timeout-pending) · [원인 코드와 관측 해설](analysis.ko.md) · [제출 보고서](submission/01_uartps_report.pdf) · [후속 보고서](submission/04_uartps_followup_report.pdf)

Zynq-7000의 PS UART에서 100 byte가 모두 맞게 수신됐지만, 한 수신 요청에 대한 완료 콜백이 같은 인터럽트 처리 안에서 두 번 호출됐습니다. 데이터가 두 번 전송된 현상이 아니라 드라이버가 완료 사실을 두 번 알린 현상입니다.

Vitis 2025.2의 UARTPS 3.17 드라이버와 공식 인터럽트 예제를 바탕으로, 인터럽트의 원인·콜백 순서·요청 잔량·실제 수신 데이터를 함께 기록했습니다. 이 프로젝트는 이전의 [XDMA PCIe 송신 RTL 사례](../ax7015b-xdma-c2h-early-tlast/README.md)와 별개인 PS UART standalone C 드라이버 사례입니다.

## 확인한 결과

| 구분 | 관측과 해석 | 근거 |
| --- | --- | --- |
| 공식 예제 기반 실물 대조 | 마지막 수신 처리를 지연하면 원본 → 수정 후보 → 원본에서 완료 통지 수가 2 → 1 → 2. 100 byte는 모두 일치 | [원자료 발췌](evidence/r87/data/summary.csv), [콜백](evidence/r87/data/main_callbacks.csv) |
| 같은 IRQ의 처리 순서 | RX trigger 처리에서 완료 통지 후, 같은 저장된 원인 비트의 timeout 분기가 다시 완료 통지 | [공급사 ISR](evidence/r87/vendor/xuartps_intr.c), [수정 후보 diff](evidence/r87/diffs/candidate_v3_functional.diff) |
| 다음 수신 요청 경계 | 8-byte A 다음에 4-byte B를 등록한 6개 실물 조건에서 A/B 데이터와 경계 표식 일치 | [6개 조건](evidence/r88/trials.csv) |
| 후보의 한계 | B의 마지막 2 byte를 함께 보낸 4개 조건에서, 원본과 후보 모두 별도 timeout IRQ로 B의 완료 통지를 반복 | [IRQ별 관측](evidence/r88/irq_observations.csv) |
| 분할 도착 대조 | 마지막 2 byte를 한 byte씩 보낸 2개 조건에서는 부분 수신 TOUT(3) 뒤 DATA(4) | [콜백 순서](evidence/r88/callbacks.csv) |

같은 인터럽트 안의 중복 억제는 요청 전체의 exactly-once 보장과 다릅니다. `RxReported`는 IRQ에 들어올 때마다 0부터 시작하기 때문에 나중에 발생한 timeout을 기억하지 못합니다. 또한 `DATA(4)`는 현재 요청의 누적 수신량 4 byte라는 뜻이지, 이전 콜백 이후 새로 4 byte가 더 들어왔다는 뜻이 아닙니다.

<!-- R89 START -->
## 후속 수정 v4와 실물 검증

별도 timeout에서 완료를 반복하는 원인을 확인한 뒤, 수신 처리 함수에 들어올 때부터 잔량이 0이면 통지하지 않는 조건을 추가했습니다. 같은 IRQ의 중복을 막는 v3는 유지했습니다. timeout 자체를 모두 끈 변경은 아닙니다.

| 새 실물 조건 | 결과 | 의미 |
| --- | --- | --- |
| A8 → B4의 등록 시점·분할 도착 4조건 | v4에서 A/B 각각 완료 1회, 데이터·가드 일치 | 뒤늦은 timeout IRQ가 있어도 재통지 없음; 부분 timeout 유지 |
| 다음 C4를 등록하고 2+1+1 byte 수신 3조건 | v3 대조와 v4에서 TOUT(2) → TOUT(3) → DATA(4) | 다음 요청의 진행과 데이터 보존 |
| C4가 FIFO에 있어 Recv가 즉시 4를 반환한 3조건 | v3는 나중에 DATA(4), v4는 추가 콜백 없음; 데이터는 모두 일치 | 동기 반환과 콜백 계약 경계 |

새 10조건에서 IRQ 36회·콜백 32회를 기록했고, 사용한 모든 버퍼·가드와 복원 검사가 맞았습니다. 동기 반환으로 끝난 요청에 콜백이 꼭 필요한지는 API 계약 확인이 필요합니다. v4를 모든 사용법에 적용되는 공식 수정본으로 부르지 않습니다.

[10조건 관측표](evidence/r89/trials.csv) · [콜백](evidence/r89/callbacks.csv) · [IRQ](evidence/r89/irq_observations.csv) · [소스 diff](evidence/r89/candidate_v4_functional.diff) · [범위와 필드 설명](evidence/r89/README.md)

v4와 이 10조건은 최초 AMD 제출 및 R88 후속 답글 뒤의 결과입니다. 아래의 기존 제출 파일은 소급해서 고치지 않았습니다. R89와 R90 자료는 이후 R91 답글의 통합 ZIP에 포함해 AMD에 제출했습니다.
<!-- R89 END -->

<!-- R90 START -->
## 취소 뒤 다음 수신까지 확인한 두 조건

B4를 2 byte 받은 뒤 길이 0의 `Recv`로 취소하고, 요청이 없는 동안 다음 패턴의 1 byte를 FIFO에 넣었습니다. RX trigger 기준은 2 byte이므로 timeout 경로를 관측하는 조건입니다. 이후 C4를 등록해 FIFO의 1 byte를 즉시 반환받고 나머지를 이어 받았습니다.

| 비교 | 이전 후보 v3 | v4 |
| --- | --- | --- |
| 취소 뒤 timeout | DATA(0) | IRQ는 관측, 콜백 없음 |
| C 요청 | 반환 1 → TOUT(2) → DATA(4) → DATA(4) | 반환 1 → TOUT(2) → DATA(4) |
| 실제 데이터·가드·복원 | 모두 일치 | 모두 일치 |

대조군은 AMD 원본이 아닌 이전 수정 후보 v3입니다. 요청이 없는 FIFO에 임의의 양이 들어오는 모든 경우까지 확인한 것은 아닙니다. [두 조건과 한계](evidence/r90/README.md) · [관측표](evidence/r90/trials.csv).

R89 10조건과 R90 2조건을 합해 12개 실물 조건·IRQ 46회·콜백 40회를 확인했습니다. 이 수치는 조건별 증거의 범위이며 장시간 신뢰성 평가 수치가 아닙니다.
<!-- R90 END -->


<!-- R91 START -->
## 즉시 수신 완료와 응용 호환성: 새 실물 4조건

v4는 기존 응용에 그대로 적용할 수 있는 수정본으로 입증되지 않았습니다. FIFO에 미리 들어온 4 byte를 `XUartPs_Recv`가 즉시 반환하는 조건에서, callback만 기다리는 응용은 stock에서 다음 요청으로 진행했지만 v4에서는 진행하지 않았습니다. 실제 A 버퍼는 두 경우 모두 맞았습니다. 데이터 손실이 아니라 완료 인식 방식의 호환성 문제입니다.

| 공개 trial | 드라이버·응용 | Recv 즉시 반환 | A에 대한 callback | 응용과 다음 B4 요청 |
| --- | --- | --- | --- | --- |
| 1 | Stock · callback-only · FIFO 4 byte | 4 | DATA(4) 두 번 | A 완료 1회 인식; B 정상 완료 |
| 2 | v4 · callback-only · FIFO 4 byte | 4 | 없음 | A 내용 일치; 제한 시간 내 완료 인식 없음; B 미등록 |
| 3 | v4 · return-aware · FIFO 4 byte | 4 | 없음 | 반환값으로 A 완료 인식; B 정상 완료 |
| 4 | v4 · return-aware · FIFO 2 byte | 2 | TOUT(2) → DATA(4) | A와 B 정상 완료 |

`callback-only`는 callback의 누적 수신 수를 이용하고, `return-aware`는 초기 반환값도 반영합니다. callback 값은 누적이므로 `return 2 + DATA(4) = 6`으로 더하지 않습니다. 초기 수신·응용 상태 기록 중 CPU IRQ를 막아 순서 경쟁을 제외했고, 중복 callback과 응용의 중복 진행을 구분하도록 완료 latch를 뒀습니다. 공식 예제 자체의 재실행이 아닌 해당 소비자 패턴을 확장한 별도 계측 C 프로그램입니다.

다음 B를 등록한 세 조건 모두 반환 0 → TOUT(1) → DATA(4), B 데이터 `B1 B2 B3 B4` 일치였습니다. 4조건의 IRQ 15회·callback 10회, 모든 A 데이터와 guard, 복원 기록을 독립 대조했습니다. 이 수치는 조건별 관측이며 일반 부하의 오류 발생률이 아닙니다.

공식 API는 interrupt mode의 완료 callback과 즉시 반환값을 설명하지만, 즉시 전량 반환한 경우 callback을 생략한다는 예외를 명시하지 않습니다. 공식 예제는 수신 등록 뒤 송신하므로 초기 반환이 0이라는 전제로 반환값을 무시합니다. AMD가 의도한 전량 즉시 반환의 callback 계약은 아직 미확정입니다. `RemainingBytes == 0`만으로 이미 통지한 완료와 즉시 수신했지만 통지하지 않은 완료를 구분할 수 없습니다.

[4조건 보고서 PDF](reports/r91/REPORT_EN.pdf) · [Markdown](reports/r91/REPORT_EN.md) · [선별 관측과 필드 설명](evidence/r91/README.md) · [관측표](evidence/r91/trials.csv) · [callback](evidence/r91/callbacks.csv) · [API 원문](https://github.com/Xilinx/embeddedsw/blob/145cea8fcf98268c8b163f732c181f008e887e53/XilinxProcessorIPLib/drivers/uartps/src/xuartps.c#L270)
<!-- R91 END -->

## AMD에 제보한 범위

2026년 12월 29일에 [원글](https://adaptivesupport.amd.com/s/question/0D5Pd00002FXGElKAP/zynq7000-uartps-317-duplicate-recvdata-for-one-completed-request-with-rx-trigger-and-timeout-pending)과 후속 실물 관측을 게시했습니다. 등록 후 새로고침으로 본문·작성자·첨부파일을 확인했습니다. 아래는 실제 게시 화면입니다.

![UARTPS 중복 완료 통지에 관한 AMD 원글](images/amd-question.png)

[원글 첨부 화면](images/amd-question-attachments.png) · [후속 답글](images/amd-followup.png) · [후속 첨부 화면](images/amd-followup-attachment.png)

제보는 완료 콜백의 의도된 규약과 수정 방향에 대한 검토 요청입니다. 마지막 게시 확인 시점에 이 UART 건에 대한 AMD 답변은 없었습니다. AMD가 재현을 확인한 이전 XDMA 건의 상태를 이 UART 건에 적용하지 않습니다. 공식 패치 채택이나 수정 버전 확정도 주장하지 않습니다.

## API 호환성 후속 답글 등록

2026년 12월 29일 페이지 표시 시각 10:47 AM에 새 호환성 결과와 계약 확인 질문을 등록했고, 새로고침 후 작성자·본문·첨부파일을 확인했습니다. 이 답글에는 R89의 10조건, R90의 취소 2조건, R91의 응용 4조건이 포함된 보고서·관측 ZIP을 첨부했습니다. 이는 작성자가 추가 결과를 제출한 기록이며 AMD의 원인 확인이나 수정 승인 기록은 아닙니다.

![실제 AMD 후속 답글과 첨부파일](images/amd-api-compatibility-followup.png)

[실제 게시 문장](submission/05_amd_api_compatibility_followup.txt) · [실제 첨부 ZIP](submission/05_uartps_api_compatibility_report_and_data.zip) · [등록 확인 기록](submission/05_publication_receipt.json)

## 실험 구성과 자료 읽기

```mermaid
flowchart LR
    A["공식 예제 또는 계측 C 코드"] --> B["XUartPs_Recv<br/>버퍼와 요청 길이 등록"]
    B --> C["PS UART0<br/>내부 loopback"]
    C --> D["GIC → UARTPS ISR<br/>RX trigger / timeout 처리"]
    D --> E["콜백·잔량·IRQ 순서 기록"]
    C --> F["실제 수신 버퍼"]
    E --> G["통지 순서와 데이터 대조"]
    F --> G
```

- [영문 원본 보고서](submission/01_uartps_report.pdf): 공식 예제에서 바꾼 부분, 비교 조건, 원인 코드와 한계.
- [원본 공개 패키지](submission/02_uartps_public_review.zip): 공급사 소스, 후보 diff, 예제 계측 코드와 선택 CSV. [파일별 열람](evidence/r87/README.md).
- [후속 보고서와 데이터 ZIP](submission/03_uartps_followup_report_and_data.zip): 다음 요청 등록 시점과 마지막 byte 도착 방식의 대조.
- [게시 원문](submission/01_amd_question.txt)과 [후속 답글 원문](submission/02_amd_followup.txt): 실제 제출한 문장 보존.
- [SHA-256 목록](SHA256SUMS.txt): 이 저장소에 올린 파일의 무결성 확인.

공식 예제 기반 9개 조건과 별도 계측 프로그램의 6개 조건은 서로 다른 시험입니다. 내부 loopback이며 외부 UART 배선·신호 품질이나 일반 부하에서의 발생률을 측정한 것은 아닙니다. BSP의 입력 클록 메타데이터와 실제 설정이 다른 점도 보고서에 기록했습니다. 공개 소스 묶음은 고정 환경의 분석 자료이며 다른 보드에서 그대로 실행하는 범용 재현기는 아닙니다.

Yoon Il Pyung · [GitHub](https://github.com/yoonip) · [dlfvud777@naver.com](mailto:dlfvud777@naver.com)
