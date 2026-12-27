# 388. MIPI CSI-2 & DSI — 이미지 센서와 디스플레이 data path

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

MIPI CSI-2는 image sensor 등의 camera data 전달에, DSI/DSI-2는 display 관련 data/command 전달에 활용되는 interface 표준 계열이다. packet/frame 표현과 D-PHY/C-PHY 등의 physical transport를 구분한다.

## 2. 내부 구조와 동작

```text
Camera → CSI-2 packetizer → PHY lanes → Receiver/ISP | Display engine → DSI packet/PHY → Panel
```

- CSI-2의 virtual channel, data type, frame/line marker, payload length 및 error check는 generation과 supported mode의 규격에 따른다.
- DSI 계열의 command/video mode 및 display timing, pixel format, panel initialization을 구분한다. CSI-2 receiver와 동일 protocol로 취급하지 않는다.
- D-PHY/C-PHY의 lane/trio, signaling 및 rate 계산은 서로 다르다. bandwidth budget에는 pixel rate, bits per pixel, blanking 및 overhead를 고려한다.

## 3. 세 가지 이해 사례

1. 1920×1080, 60 frame/s, 10-bit pixel의 가상 active-only rate는 약 1.244 Gbit/s다. 실제 bus rate는 packing/overhead 등의 영향을 받는다.
2. frame CRC error가 없더라도 virtual channel이나 pixel format을 잘못 해석하면 영상 결과가 틀릴 수 있다.
3. panel command communication은 성공하지만 video stream timing이 맞지 않으면 정상 화면이 나오지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

protocol/PHY version, lane mapping/rate, virtual channel/data type, frame/line counts, pixel format, ECC/CRC, clock timing 및 image reference를 확인한다.

## 5. 면접에서 설명하기

**질문:** CSI-2와 DSI는 둘 다 MIPI이므로 직접 호환되는가?

**답:** 아니다. camera/display의 protocol과 전송 방향·용도가 다르다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [258-serdes-alignment](258-serdes-alignment.md) · [193-tensor-layout](193-tensor-layout.md) · [256-pcs-pma-phy](256-pcs-pma-phy.md)

- <https://www.mipi.org/specifications/csi-2>
- <https://www.mipi.org/specifications/dsi-2>
- <https://www.mipi.org/specifications/d-phy>

[전체 개념 목차](README.md)
