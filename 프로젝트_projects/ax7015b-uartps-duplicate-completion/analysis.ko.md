# UARTPS 완료 통지의 원인 경로와 검증 범위

Yoon Il Pyung · [GitHub](https://github.com/yoonip) · [dlfvud777@naver.com](mailto:dlfvud777@naver.com)

## 수신 데이터와 완료 통지는 서로 다른 관측값

`XUartPs_Recv`는 수신 버퍼와 목표 길이를 드라이버에 등록합니다. 이미 FIFO에 있던 byte는 호출 중 읽을 수 있고, 남은 부분은 인터럽트 처리에서 채웁니다. 애플리케이션의 콜백은 그 진행이나 완료를 통지받습니다. 따라서 버퍼가 올바른지와 통지가 몇 번 왔는지를 따로 확인해야 합니다.

이 사례의 공식 예제 콜백은 완료 시 누적 수신 수를 100으로 대입합니다. 같은 대입이 두 번 있어도 데이터 비교는 통과할 수 있습니다. 실제로 100 byte가 모두 맞았고 예제는 성공을 반환했습니다. 그래서 이 결과를 공식 예제의 데이터 손실이나 잘못된 성공 판정으로 부르지 않았습니다.

## 같은 IRQ에서 두 번 통지하는 경로

아래 번호는 [보존한 공급사 C 소스](evidence/r87/vendor/xuartps_intr.c)의 줄 번호입니다.

| C 코드 위치 | 처리 | 실물 관측과 연결 |
| --- | --- | --- |
| 171–175 | IMR과 ISR을 읽어 활성 원인을 `IsrStatus`에 저장 | RX trigger·TX empty·timeout이 함께 유효 |
| 178–182, 331–344 | RX 데이터 처리 후 잔량이 0이면 완료 콜백 | 첫 DATA(100) |
| 184–188 | 송신 처리 | 중간 SENT(100) |
| 197–200, 286–309 | 같은 저장 원인의 timeout 분기를 실행; 잔량이 이미 0이어도 완료 콜백 | 두 번째 DATA(100) |
| 207–209 | 인터럽트 상태 clear | 앞서 두 분기가 실행된 뒤 처리 |

`0x001`은 이 UART의 RX FIFO trigger 비트입니다. 이름이 `RXOVR`이지만 overrun 오류 비트와 다릅니다. overrun 오류는 `0x020`, timeout은 `0x100`입니다. 완료 중복 조건의 활성 원인에 overrun 오류는 없었습니다.

같은 IRQ 안의 콜백 순서, 원본 → 후보 → 원본의 변화, timeout만 마스크한 대조가 이 처리 경로를 뒷받침합니다. 드라이버가 읽기 직전의 MMIO 값은 여러 번에 걸쳐 읽은 관측이며, 내부 읽기를 원자적으로 캡처한 하드웨어 trace는 아닙니다.

## 왜 첫 수정 후보로는 다음 timeout이 해결되지 않는가

[후보 diff](evidence/r87/diffs/candidate_v3_functional.diff)의 `RxReported`는 한 번의 ISR 호출 안에서만 유효합니다. RX 데이터 분기가 완료 콜백을 보냈으면 그 IRQ의 timeout 분기를 건너뜁니다. 그러나 다음 IRQ에서는 새 지역 변수가 0으로 시작합니다.

```text
IRQ 2: B 잔량 2 → 마지막 2 byte 수신 → 잔량 0 → DATA(4)
IRQ 3: timeout만 발생 → B 잔량은 이미 0 → DATA(4) 재통지
```

이 순서는 [후속 실물 데이터](evidence/r88/trials.csv)의 1–4번 조건에서 원본과 후보 모두 나타났습니다. 완료된 요청과 아직 진행 중인 새 요청을 구분하려면 같은 IRQ의 지역 플래그만으로 충분하지 않습니다. 어떤 요청 생명주기를 드라이버가 보장해야 하는지는 공급사의 API 규약 확인과 함께 검토해야 합니다.

## 다음 요청을 언제 등록했는가

A는 8 byte, B는 4 byte입니다. 첫 인터럽트를 처리하기 전에 A8+B2를 UART에 넣었습니다. A 완료 때 B를 등록하면 `XUartPs_Recv`가 FIFO의 B2를 즉시 반환하고 잔량 2를 남겼습니다. 이후 나머지 B2를 한꺼번에 보내거나 1 byte씩 나눴습니다.

‘처리 반환 뒤 등록’은 GIC 처리 함수가 반환한 뒤, CPU의 IRQ 예외에서 돌아가기 전입니다. 일반 main loop에서 임의의 시각에 등록했다는 뜻이 아닙니다. ‘콜백 내 등록’은 A의 완료 콜백이 실행되는 동안 B를 등록했다는 뜻입니다. 여섯 조건 모두 A/B 내용과 양쪽 경계 표식이 맞았지만, 이것이 모든 callback re-arming 동작에 대한 보장은 아닙니다.

## 제보에서 확정한 것과 아직 확인할 것

- 확인: 제어된 조건에서 완료 콜백 중복, 원인 분기의 실행 순서와 후보 변경의 영향.
- 확인: 여섯 후속 조건에서 다음 버퍼 내용 및 경계 표식 일치; 별도 timeout IRQ의 후보 한계.
- 미확정: exactly-once가 공식 API 계약인지, 공급사가 원하는 수정 방법, 다른 플랫폼·연속 스트림·오류 조합에 대한 회귀 범위.
- 미측정: 외부 UART 전기적 신호와 실제 baud, 일반 업무 부하의 발생 빈도.

소스 기준은 [xilinx_v2025.2 UARTPS ISR](https://github.com/Xilinx/embeddedsw/blob/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps/src/xuartps_intr.c) 및 [공식 인터럽트 예제](https://github.com/Xilinx/embeddedsw/blob/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps/examples/xuartps_intr_example.c)입니다. 정확한 해시와 이후 공개 소스 대조 범위는 [provenance](evidence/r87/PROVENANCE.md)와 [선행 사례 검토](evidence/r87/PRIOR_ART.md)에 있습니다.

<!-- R89 START -->
## 후속 후보: 처리 함수 진입 시 잔량 확인

v4는 receive-data와 receive-timeout helper 둘 다 진입 시 `InstancePtr->ReceiveBuffer.RemainingBytes == 0U`이면 반환합니다. 진입부터 끝난 요청에는 새 완료 통지를 보내지 않지만, 잔량이 있는 상태로 들어와 FIFO를 읽은 뒤 0이 된 요청에는 완료를 통지합니다.

callback이 B나 C를 등록하면 이후의 잔량은 새 요청 상태입니다. 따라서 callback 이후의 잔량만 보고 같은 IRQ의 의미를 다시 판단하지 않고, 기존 `RxReported`도 유지했습니다. [stock 대비 diff](evidence/r89/candidate_v4_functional.diff)에서 두 진입 조건과 같은 IRQ 억제를 함께 볼 수 있습니다.

실물 10조건에서 비동기 요청의 재통지를 억제하면서 다음 요청·부분 timeout을 유지했습니다. 반면 FIFO에서 전량을 즉시 받은 요청은 `Recv`가 4를 반환한 뒤 추가 callback이 없습니다. 데이터가 맞는 것과 callback만 기다리는 애플리케이션의 호환성은 별도이므로, 이를 API 계약 경계로 기록했습니다. [관측과 제한](evidence/r89/README.md).
<!-- R89 END -->

## API 계약을 분리해 확인한 R91

공식 `XUartPs_Recv`는 즉시 읽은 byte 수를 반환합니다. FIFO에 전량이 있었다면 `RemainingBytes`가 호출 안에서 0이 됩니다. 이 함수 안에서는 통상적인 완료 callback을 직접 호출하지 않습니다. stock의 이후 IRQ helper는 잔량 0을 완료로 해석해 통지하지만, v4는 helper 진입 시 잔량 0이면 빠져나갑니다.

이 때문에 다른 두 상태가 같은 잔량 값에 겹칩니다.

1. 비동기 수신이 끝나 이미 완료 통지를 보낸 상태.
2. Recv 호출 중 전량을 읽었으나 완료 통지는 아직 보내지 않은 상태.

R91에서는 main context에서 FIFO를 4 byte 채우고 Recv를 호출했습니다. stock은 DATA(4)를 같은 IRQ에서 두 번 보냈고, callback의 누적 count만 사용하는 응용도 완료를 인식했습니다. v4는 똑같은 4 byte를 반환하고 버퍼도 맞았으나 callback이 없어 응용의 count가 0에 머물렀습니다. 제한 시간이 지나 다음 B 요청은 등록하지 않았습니다. v4에서 반환값도 처리하는 응용은 정상 진행했습니다. 따라서 v4의 callback-only 호환성 문제는 이제 가정이 아니라 이 네 조건에서 관측한 결과입니다.

반환 2와 이후 DATA(4)는 합계 6이 아닙니다. 첫 값은 동기적으로 받은 양, 두 번째는 해당 요청의 누적 수신량입니다. 시험은 초기 반환 기록까지 IRQ를 mask해 두 경로의 경합을 제외했습니다. 이 통제 없이 반환값을 덮어쓰는 일반 응용의 경쟁 상태까지 해결했다는 뜻은 아닙니다.

공식 API의 완료 callback 설명에는 즉시 전량 반환을 제외한다는 명시가 없으며, 공식 예제의 초기 0 반환 전제만으로 생략이 의도됐다고 확정할 수 없습니다. AMD에 정확한 계약과 취소 뒤 통지 의미를 질의하는 단계입니다. Recv 안에 callback을 단순 추가하면 ISR context라는 기존 전제와 재진입 특성을 바꿀 수 있어 검증된 대안으로 제시하지 않습니다.

[R91 보고서](reports/r91/REPORT_EN.md) · [공개 관측값](evidence/r91/README.md). R87~R90의 보존된 제출물과 결과는 변경하지 않았습니다.
