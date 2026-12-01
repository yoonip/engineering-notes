# 멀티모달 요청의 첨부와 취소 | Attachments and Cancellation in Multimodal Requests

[언어·음성·멀티모달 AI](../README.md) · [Windows 오디오 캡처와 WAV](윈도우오디오캡처와WAV_windows-audio-capture-wav.md)

화면과 음성을 함께 다루는 데스크톱 앱에서는 화면에 표시된 첨부와 실제로 전송하는 첨부가 일치해야 합니다. 화면 이미지를 선택한 뒤 질문을 쓰는 중에 녹음이 끝나거나, 전사를 취소한 직후 다음 요청이 시작될 수 있기 때문입니다. 이 글은 이러한 요청을 보내는 시점과 완료 결과를 반영하는 조건을 정리합니다.

## 첨부와 전송 시점

| 동작 | 화면에서 바뀌는 내용 | 요청에 포함되는 내용 |
| --- | --- | --- |
| 화면 영역 선택 또는 이미지 열기 | 미리보기·크기를 표시합니다. | 아직 전송 요청을 만들지 않습니다. |
| 녹음 종료 | 입력 장치·길이·형식을 표시합니다. | 아직 전송 요청을 만들지 않습니다. |
| 음성 전사 실행 | 대상 음성을 표시하고 전사 상태를 갱신합니다. | 선택 시점의 오디오와 전사 설정을 보냅니다. |
| 질문 보내기 | 질문과 첨부의 전송 상태를 표시합니다. | 누른 시점의 질문·선택 첨부·설정을 복사해 보냅니다. |

전송용 복사본에는 본문, 첨부 이름·형식·크기, 실제 바이트 또는 소유권이 정해진 스트림이 필요합니다. 전송 요청을 만들 때 사용자가 나중에 바꿀 수 있는 화면 변수나 파일 경로를 그대로 넘기면, 전송하는 동안 다른 파일이 읽힐 수 있습니다. 큰 파일은 불필요하게 복사하지 않도록 읽기와 수명 규칙을 먼저 정합니다.

예를 들어 1MiB PNG를 Base64로 변환하면 `4 × ceil(1,048,576 / 3) = 1,398,104`바이트의 ASCII 문자열이 됩니다. 이는 JSON의 다른 필드를 더하기 전의 값입니다. 바이트 한도를 둘 때는 원본 파일, 요청 본문, 메모리 사용량의 한도가 각각 어디에 적용되는지 확인합니다. [RFC 4648 §4 Base 64 Encoding](https://www.rfc-editor.org/rfc/rfc4648.html#section-4)

## 취소한 요청이 뒤늦게 끝나는 경우

취소는 작업에 중지를 요청하는 신호입니다. 요청을 보내는 작업과 화면에 결과를 쓰는 작업은 각자 취소 여부를 확인할 수 있습니다. 앱에서는 `CancellationToken`을 HTTP 요청에 전달하고, 완료 결과를 표시하기 전에 그 결과가 현재 요청의 것인지 확인합니다. WPF 화면 요소를 변경하는 코드는 해당 화면의 `Dispatcher`에서 실행합니다. [Microsoft의 .NET 취소 모델](https://learn.microsoft.com/en-us/dotnet/standard/threading/cancellation-in-managed-threads), [WPF 스레딩 모델](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/threading-model)

예를 들어 음성 A의 전사를 시작했다가 취소하고 음성 B의 전사를 시작했다고 가정합니다. 화면에 저장한 최신 작업 번호가 B라면 뒤늦게 완료된 A 결과는 반영하지 않습니다. 취소 호출과 응답 완료가 가까운 시점에 일어날 수 있으므로, 최신 작업 번호 비교는 화면 갱신 직전에 수행합니다. 같은 방식으로 이전 작업의 종료 처리가 새 작업의 취소 버튼을 비활성화하는 문제도 막을 수 있습니다.

## 네트워크 없이 먼저 확인할 시나리오

| 입력과 순서 | 확인할 결과 |
| --- | --- |
| A를 전송한 직후 화면에서 첨부를 B로 교체합니다. | 첫 요청은 A를 포함하고 다음 요청은 B를 포함합니다. |
| A 요청을 대기 상태로 두고 취소한 뒤 B를 완료시킵니다. 마지막에 A를 완료시킵니다. | 화면에는 B의 응답이 남습니다. |
| 첨부 취득 중 오류가 발생하도록 합니다. | 이전 첨부가 새 첨부의 이름으로 표시되지 않습니다. |
| 요청 본문에 대한 서버 오류를 모의 응답합니다. | 오류가 표시되고, 사용자가 첨부를 확인해 다시 전송할 수 있습니다. |

이 표는 모의 HTTP 응답과 가상 첨부를 이용한 시험 설계입니다. 실제 서비스 연결에서는 별도로 요청의 허용 형식, 크기 한도, 취소 시 동작을 확인합니다. [HttpClient.SendAsync의 취소 토큰 인수](https://learn.microsoft.com/en-us/dotnet/api/system.net.http.httpclient.sendasync?view=netframework-4.8)

## English

Snapshot the selected attachments, text, and settings when the user submits. Pass a cancellation token to the HTTP request and check request identity immediately before updating WPF controls. Test with simulated responses that complete out of order, including a cancelled request that returns after a newer one.
