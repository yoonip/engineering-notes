# Windows 오디오 캡처와 WAV | Windows Audio Capture and WAV

[언어·음성·멀티모달 AI](../README.md)

음성 인식에 전달할 WAV를 만들려면 먼저 Windows에서 어느 장치의 소리를 읽을지 정해야 합니다. 마이크는 입력 장치에서 소리를 받습니다. WASAPI 루프백은 선택한 출력 장치에서 재생되는 오디오를 읽습니다. 같은 컴퓨터에서도 헤드셋으로 재생하는 소리와 스피커로 재생하는 소리는 다른 출력 장치에 속할 수 있습니다. [Microsoft의 WASAPI 루프백 설명](https://learn.microsoft.com/en-us/windows/win32/coreaudio/loopback-recording)

## 장치에서 WAV까지

```mermaid
flowchart LR
    A["마이크 입력 장치"] --> C["WASAPI 캡처 스트림"]
    B["선택한 출력 장치의 재생 음성"] --> C
    C --> D["패킷의 프레임과 형식 읽기"]
    D --> E["채널·표본 형식 변환"]
    E --> F["WAV 헤더와 PCM 기록"]
    F --> G["길이·채널·표본률 검사"]
```

| 단계 | 확인할 내용 |
| --- | --- |
| 장치 선택 | 마이크는 캡처 엔드포인트, 루프백은 렌더 엔드포인트를 엽니다. WASAPI 루프백은 공유 모드에서 사용합니다. |
| 형식 확인 | 공유 모드의 믹스 형식에서 표본률, 채널 수, 프레임당 바이트 수, 정수 PCM인지 부동소수점인지 확인합니다. 입력이 PCM16이라는 가정으로 읽으면 데이터가 손상될 수 있습니다. |
| 패킷 읽기 | `GetBuffer`를 호출해 프레임 수와 플래그를 확인합니다. 비어 있지 않은 패킷을 읽었으면 다음 패킷을 가져오기 전에 `ReleaseBuffer`를 호출합니다. 무음으로 표시된 프레임은 변환된 PCM16에 0으로 기록합니다. |
| 형식 변환 | 모노가 필요한 경우 좌우 채널을 어떻게 합칠지 정합니다. 표본률을 바꿀 때에는 실제 리샘플링을 수행하고, 그 결과의 표본률을 WAV에 기록합니다. |
| 결과 확인 | WAV의 프레임 수·표본률·채널 수를 다시 읽어 예상 길이와 비교합니다. 청취로 무음, 끊김, 클리핑도 확인합니다. |

믹스 형식은 오디오 엔진의 내부 처리 형식입니다. 부동소수점 입력을 PCM16으로 바꾸는 경우 입력을 표현 가능한 범위로 제한하고 반올림 방식을 정합니다. 스테레오 신호를 `(L + R) / 2`로 합치면 좌우가 같은 소리는 유지되지만, 위상이 반대인 신호는 상쇄될 수 있습니다. 예를 들어 한 프레임의 값이 `0.5`와 `-0.5`이면 모노 결과는 `0.0`입니다. [GetMixFormat](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudioclient-getmixformat), [GetBuffer](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiocaptureclient-getbuffer), [캡처 패킷 처리](https://learn.microsoft.com/en-us/windows/win32/coreaudio/capturing-a-stream)

## 프레임 수로 용량 계산하기

모노 PCM16에서는 한 프레임에 2바이트가 들어갑니다. 스테레오 PCM16에서는 같은 시점의 좌우 표본이 한 프레임을 이루므로 4바이트입니다. PCM 데이터 크기는 `표본률 × 녹음 시간 × 채널 수 × 표본당 바이트 수`로 계산합니다.

| 가정 | 1초의 PCM 데이터 | 90초의 PCM 데이터 |
| --- | ---: | ---: |
| 16 kHz, 모노, PCM16 | 32,000 B | 2,880,000 B |
| 48 kHz, 모노, PCM16 | 96,000 B | 8,640,000 B |
| 48 kHz, 스테레오, PCM16 | 192,000 B | 17,280,000 B |

이 값은 PCM 데이터만 계산한 것입니다. WAV 컨테이너에는 형식과 데이터 길이를 담는 청크가 추가됩니다. 단순 PCM 파일에는 흔히 44바이트 헤더가 붙지만, 추가 청크가 있는 파일에서는 데이터 위치가 달라질 수 있습니다. 파일 전체에서 첫 44바이트를 일괄 제거하기보다 WAV를 읽을 수 있는 파서를 사용합니다. [Microsoft의 RIFF 구조 설명](https://learn.microsoft.com/en-us/windows/win32/xaudio2/resource-interchange-file-format--riff-), [WAVEFORMATEX](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatex)

## 장치 없이 확인하는 WAV 예제

아래 자체 예제는 모노 PCM16 합성 신호 1초를 메모리에 기록하고 다시 읽습니다. 녹음 장치와 외부 API는 필요하지 않습니다.

```python
import io  # 메모리에서 파일처럼 읽고 쓸 버퍼를 만듭니다.
import math  # 사인파를 계산합니다.
import struct  # 정수 표본을 바이트로 변환합니다.
import wave  # WAV 형식 정보를 기록하고 다시 읽습니다.

rate = 16_000  # 1초에 읽을 표본 수입니다.
wav = io.BytesIO()  # 외부 파일 대신 메모리에 WAV를 만듭니다.
with wave.open(wav, "wb") as writer:  # 블록이 끝날 때 WAV 기록을 마칩니다.
    writer.setparams((1, 2, rate, 0, "NONE", "not compressed"))  # 모노, 표본당 2바이트, 비압축 PCM입니다.
    samples = (round(8192 * math.sin(2 * math.pi * 440 * i / rate)) for i in range(rate))  # 440 Hz의 한 초를 만듭니다.
    writer.writeframes(b"".join(struct.pack("<h", sample) for sample in samples))  # 표본을 리틀엔디언 16비트로 저장합니다.

wav.seek(0)  # 메모리 버퍼의 처음으로 돌아갑니다.
with wave.open(wav, "rb") as reader:  # 저장된 헤더와 데이터를 읽습니다.
    assert (reader.getnchannels(), reader.getsampwidth(), reader.getframerate()) == (1, 2, rate)  # 형식이 일치하는지 확인합니다.
    assert reader.getnframes() == rate  # 프레임 수가 1초 분량인지 확인합니다.
    print(len(reader.readframes(rate)), "bytes")  # PCM 데이터 크기 32000바이트를 확인합니다.
```

예상 값은 `32000 bytes`입니다. 이 검사에서는 파일 형식과 데이터 길이를 확인합니다. 실제 장치에서 루프백이 작동하는지 확인하려면 동일한 공개 테스트 신호를 선택한 출력 장치로 재생하고, 생성 파일의 길이와 소리를 확인합니다. 장치 변경과 무음 구간도 따로 검사합니다. [Python의 wave 모듈](https://docs.python.org/3/library/wave.html)

## 앱 화면과 음성 인식 단계

사용자가 녹음을 시작하고 중지한 뒤 파일 길이와 입력 장치를 확인할 수 있도록 화면 상태를 나눕니다. 음성 인식 전송은 첨부 확인 뒤에 별도 동작으로 제공합니다. 캡처와 파일 변환을 백그라운드에서 수행하는 WPF 앱은 진행 표시와 버튼 상태를 UI 스레드에서 갱신합니다. 장치 재연결로 이전 녹음 작업이 늦게 끝날 수 있으므로, 현재 녹음과 완료 결과가 같은 작업인지 확인한 뒤 첨부합니다. [Microsoft의 WPF 스레딩 모델](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/threading-model)

## English

WASAPI loopback reads playback from a selected render endpoint in shared mode. Microphone capture uses a capture endpoint. Read each packet using its actual channel count and sample format, then convert it to the WAV format required by the receiving application. The in-memory example writes one second of 16 kHz mono PCM16 and checks the 32,000-byte payload. Hardware routing and capture continuity require separate device checks.
