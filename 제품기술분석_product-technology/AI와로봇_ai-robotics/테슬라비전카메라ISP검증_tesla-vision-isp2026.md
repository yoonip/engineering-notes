# Tesla Vision · 이미지 센서 · ISP — 카메라 기반 Physical AI의 입력 계층

**2026-12-28 KST · 독립적인 공개자료 기반 엔지니어링 설계 검토.** Tesla 내부 자료, 실제 장비 측정 또는 제품 적합 판정이 아니다. 공식 공개 사실, 회사 주장, 연구 문헌, 설명용 가정을 구별한다. [공통 실험 소스](../tesla-extended-technology-lab.js) · [실행 결과](../tesla-extended-technology-lab-results.json) (72개 교육용 assertion). 제품 시험은 NOT RUN. 실제 차량/외부 시스템 접속·패킷 송신·설정 변경을 수행하지 않았다.

## 1. 공개 근거: 센서 구성과 적용 범위
한국 및 미국 Model 3 소유자 매뉴얼의 현재 카메라 설명은 windshield 위 전방 카메라 2개, 양쪽 door pillar, front fender, 후면 및 장착된 경우 추가 전방 bumper camera, cabin camera를 구분한다. 실제 장착 구성은 모델·제조시기·지역에 따라 달라질 수 있다. 이 목록을 모든 Tesla 차량에 동일 적용하지 않는다. 일부 기능은 카메라 자체 보정이 완료되어야 사용 가능하며 한국 매뉴얼은 보통 32–40km의 보정 주행을 언급한다. 이는 보정 알고리즘의 실제 정확도를 공개하는 수치가 아니다.

Tesla는 일부 시장 Model 3/Y의 카메라 기반 Vision을 공식 설명한다. 센서 수·radar 유무·기능 지원은 세대·시장에 따라 확인한다. Vision 전략이 모든 환경의 물리적 관측 가능성을 보장하는 것은 아니다. 매뉴얼도 렌즈 오염·가림의 영향 및 운전자 직접 확인 의무를 강조한다.

## 2. 빛에서 AI tensor까지
~~~mermaid
flowchart TD
  L[Scene photons and optics] --> S[Image sensor / exposure]
  S --> R[Raw sampling and digitization]
  R --> I[Image signal processor]
  I --> T[Timestamp and calibration metadata]
  I --> M[Image buffers and memory]
  M --> N[Neural encoder]
  T --> N
  N --> O[Downstream representations]
~~~

일반 카메라 pipeline이다. 실제 Tesla sensor part, pixel count, ADC bit depth, HDR scheme, interface, ISP order 및 exposure policy는 확인되지 않았다.

## 3. Photon statistics, SNR, dynamic range
광전 변환으로 N개의 전자를 얻는 이상화된 shot noise 표준편차는 sqrt(N)이다. 독립 read noise σr을 가정하면 total noise=sqrt(N+σr²), SNR=20log10(N/σtotal) dB. 포화 한계는 full-well capacity, analog chain, ADC, gain 설정에 따라 달라진다. 실험은 가상 full well 12,000e-, read noise 3e-를 가정하고 signal을 clipping했다. 포화 구간의 SNR 값은 현실적인 sensor fidelity를 나타내지 않는다.

| Expected electrons | Clipped signal e- | Combined noise e- | Approx SNR dB | Saturated |
| ---: | ---: | ---: | ---: | --- |
| 10 | 10 | 4.359 | 7.21 | NO |
| 100 | 100 | 10.440 | 19.63 | NO |
| 1000 | 1000 | 31.765 | 29.96 | NO |
| 10000 | 10000 | 100.045 | 40.00 | NO |
| 40000 | 12000 | 109.586 | 40.79 | YES |

~~~mermaid
xychart-beta
  title "Idealized sensor SNR before/at saturation"
  x-axis ["10","100","1000","10000","40000"]
  y-axis "dB" 0 --> 45
  line [7.212,19.626,29.961,39.996,40.789]
~~~
위 chart는 모델의 근사이며 정확한 숫자는 실행 JSON과 표를 기준으로 한다. 높은 gain이 photon 수를 늘리는 것은 아니며 saturation 후에는 밝기·색상·텍스처가 손실될 수 있다.

## 4. Exposure와 motion blur
정규화된 pinhole model에서 lateral object motion의 image displacement는 Δu ≈ f_px (v_lateral/Z) Δt. 가상 f=900px, Z=20m. 노출 중의 움직임이 길수록 blur가 증가할 수 있다. 실제 움직임·depth·rolling shutter·ego motion은 복잡하다.

| Relative lateral speed m/s | Exposure ms | Approx blur px |
| ---: | ---: | ---: |
| 5 | 1 | 0.225 |
| 5 | 5 | 1.125 |
| 5 | 15 | 3.375 |
| 15 | 1 | 0.675 |
| 15 | 5 | 3.375 |
| 15 | 15 | 10.125 |
| 30 | 1 | 1.35 |
| 30 | 5 | 6.75 |
| 30 | 15 | 20.25 |

1ms와 15ms exposure는 광량 확보와 motion blur의 상충 조건이다. 짧은 exposure가 언제나 우수한 것은 아니며 어두운 곳의 noise 및 HDR을 함께 검토해야 한다. 실제 Tesla exposure setting을 추정하지 않는다.

## 5. ISP와 neural network의 공동 검증
| 과정(일반) | 역할 | 실패 영향 |
| --- | --- | --- |
| Black level | 센서 offset 보정 | 암부 편향 |
| Demosaic | color sample reconstruction | edge/texture artifacts |
| White balance | illuminant compensation | color/state mismatch |
| HDR fusion | dynamic range expansion | ghosting, temporal mismatch |
| Denoising | random noise suppression | small-feature loss |
| Tone mapping | output intensity mapping | signal/sign contrast |
| Geometry correction | distortion correction | metric alignment errors |
| Resize/normalize | model input preparation | scale, layout and numerical mismatch |

실제 Tesla pipeline에서 어떤 과정이 실행되는지, 또는 learned preprocessing을 사용하는지는 미공개다. Training distribution과 deployed ISP가 다르면 domain shift가 생길 수 있다. camera/ISP update 후 downstream semantic regression을 요구한다.

## 6. Calibration과 clock
Pinhole projection s p = K [R|t] P_h. Intrinsic matrix K, rotation R, translation t, distortion, sensor timestamp가 함께 검증 대상이다. 차량의 자가 보정은 관측 가능한 도로 특징과 기하 정합을 이용할 수 있지만 실제 Tesla calibration method는 추정하지 않는다.
기존 [Reality View 심화 보고서](테슬라리얼리티뷰의실시간생성과실리콘검증_tesla-reality-view2026.md)의 synthetic clock and geometry experiments와 연결한다. 독립 기준 target, calibrated reference, timestamp uncertainty, valid operating conditions를 함께 기록한다.

## 7. Sensor bring-up 및 SI/PI
Generic image sensor path에는 regulated power rails, clock/reset, configuration interface, high-speed image link, ISP DMA와 memory가 있다. 제품별 실제 MIPI CSI-2, GMSL, FPD-Link 등 적용 여부는 확인하지 않았다. 실물 벤치에서는 제조사가 승인한 입력 pattern, data capture, frame count, timestamp, link integrity, calibrated optical conditions, temperature를 사용한다. 실제 차량 내부 bus 접근·pinout·설정은 범위에 포함하지 않는다.

## 8. Scenario validation
| 조건 | 비교할 독립 증거 |
| --- | --- |
| Low light | SNR and small-object semantic recall |
| Backlight | saturation/HDR and state fidelity |
| Motion | blur and timing-ground-truth alignment |
| Rain/snow/dirt | visibility and documented unavailable state |
| Calibration variation | reprojection/metric error and validity |
| Multi-camera mismatch | synchronized reference and common scene |
| Image pipeline update | before/after same input, downstream metrics |

시험은 승인된 광학 벤치·simulator·폐쇄 시험 환경에서만 설계한다. 실제 도로에서 위험한 조건을 만들거나 차량 안전장치를 변경하지 않는다.

## 9. DVP&R
| ID | Test | Evidence | Product |
| --- | --- | --- | --- |
| CAM-01 | Sensor startup | approved clock/reset and valid frames | NOT RUN |
| CAM-02 | Noise and dynamic range | calibrated reference optical bench | NOT RUN |
| CAM-03 | Exposure and motion | controlled motion and timing evidence | NOT RUN |
| CAM-04 | Image integrity | golden pattern, frame and error counters | NOT RUN |
| CAM-05 | ISP numerical consistency | fixed reference inputs and outputs | NOT RUN |
| CAM-06 | Geometry calibration | independent projection error | NOT RUN |
| CAM-07 | Timestamp alignment | calibrated common clock/epoch | NOT RUN |
| CAM-08 | Thermal/environment | qualified condition matrix | NOT RUN |
| CAM-09 | Obstruction and validity | independent scenario and state evidence | NOT RUN |
| CAM-10 | Downstream regression | independent semantic and system evaluation | NOT RUN |

## 10. 출처
- [Model 3 한국 소유자 매뉴얼, Cameras](https://www.tesla.com/ownersmanual/model3/en_kr/GUID-682FF4A7-D083-4C95-925A-5EE3752F4865.html).
- [Model 3 미국 소유자 매뉴얼, Cameras](https://www.tesla.com/ownersmanual/model3/en_us/GUID-682FF4A7-D083-4C95-925A-5EE3752F4865.html).
- [Tesla Autopilot support](https://www.tesla.com/en_gb/support/autopilot), 시장별 vision 설명.
- [Tesla SI & Robotics](https://www.tesla.com/SI), 공개 개발 목표.
- [EMVA 1288](https://www.emva.org/standards-technology/emva-1288/), 일반 산업 이미지 센서 characterization 기준 참고.
