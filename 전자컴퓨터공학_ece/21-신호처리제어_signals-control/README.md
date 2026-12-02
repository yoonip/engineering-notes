# 신호처리와 제어 | Signals, DSP & Control

[전체 목차](../../분야별목차_CATALOG.md) · [처음으로](../../README.md)

신호처리는 관측한 데이터를 변환·필터링·분석하는 분야이고, 제어는 원하는 동작에 가까워지도록 시스템 입력을 결정하는 분야입니다. 센서 신호를 처리한 결과는 상태 추정과 피드백 제어에 쓰입니다.

## 샘플링과 변환

연속 신호를 일정한 간격으로 관측하면 이산 신호가 됩니다. 대역이 제한된 신호를 복원할 때는 표본화 조건과 anti-aliasing 필터를 함께 고려합니다. Fourier 변환은 주파수 성분, Laplace·Z 변환은 연속·이산 시스템의 동작을 해석합니다. FFT는 DFT를 빠르게 계산하는 알고리즘입니다.

## 필터와 피드백

FIR은 유한한 impulse response를, IIR은 피드백을 포함한 재귀 구조를 갖습니다. PID는 오차의 현재값·누적·변화율을 이용합니다. 적분기는 정상상태 오차를 줄일 수 있지만 포화 상황에서는 windup을 일으킬 수 있고, 미분 항은 고주파 잡음에 민감합니다.

상태공간 모델은 내부 상태와 입력·출력의 관계를 표현합니다. LQR은 이차 비용을 최소화하는 제어, MPC는 제약을 포함한 미래 구간의 최적화에 기반합니다. Kalman filter는 모델과 관측의 불확실성을 결합하고 EKF·UKF는 비선형 시스템으로 확장하는 방법입니다. System identification은 측정 데이터에서 모델을 추정합니다.

## 관련 기술

FFT, FIR/IIR, PID, State Space, LQR/LQG, MPC, Kalman/EKF/UKF, System Identification, SciPy Signal, MATLAB Control

## 참고 자료

- [SciPy documentation](https://docs.scipy.org/doc/scipy/)


## 개념·유도·모델·검증

[기초부터 읽기](../../공학기초_foundations/README.md)

- [피드백 제어: 오차를 줄이는 힘의 한계](해설_notes/피드백제어_feedback-discrete-model.md)
- [샘플링과 aliasing: 숫자로 바꾼 뒤에는 되돌릴 수 없는 정보](해설_notes/샘플링과aliasing_sampling-aliasing.md)
- [DFT의 스펙트럼 누설과 윈도 함수](해설_notes/스펙트럼누설과윈도_dft-leakage-and-windowing.md)
- [잡음의 전력 스펙트럼 밀도와 Welch 평균](해설_notes/잡음밀도와Welch평균_noise-psd-and-welch.md)
- [IIR 노치 필터와 블록 사이의 상태](해설_notes/IIR노치필터와블록상태_iir-notch-and-stream-state.md)

## English

Signal processing transforms, filters, and analyzes observations. Control chooses system inputs to produce desired behavior. Sensor signals connect these fields through state estimation and feedback.

### Sampling and transforms

Sampling a continuous signal at fixed intervals produces a discrete-time signal. Reconstructing a band-limited signal depends on sampling conditions and anti-aliasing filtering. The Fourier transform reveals frequency components; Laplace and Z transforms describe continuous- and discrete-time systems. The FFT is an efficient algorithm for computing the DFT.

### Filters and feedback

FIR filters have a finite impulse response; IIR filters use recursive feedback. PID combines present error, accumulated error, and rate of change. Integration can reduce steady-state error but may cause windup under saturation. The derivative term is sensitive to high-frequency noise.

A state-space model relates internal states, inputs, and outputs. LQR minimizes a quadratic cost, while MPC optimizes over a future horizon with constraints. A Kalman filter combines model and observation uncertainty; EKF and UKF extend this approach to nonlinear systems. System identification estimates a model from measurements.


### Concepts, derivations, models, and verification

[Foundations reading guide](../../공학기초_foundations/README.md#english)

- [Feedback and discrete-time models](해설_notes/피드백제어_feedback-discrete-model.md#english)
- [Sampling and aliasing](해설_notes/샘플링과aliasing_sampling-aliasing.md#english)
- [DFT leakage and window functions](해설_notes/스펙트럼누설과윈도_dft-leakage-and-windowing.md#english)
- [Noise power spectral density and Welch averaging](해설_notes/잡음밀도와Welch평균_noise-psd-and-welch.md#english)
- [IIR notch filters and state across blocks](해설_notes/IIR노치필터와블록상태_iir-notch-and-stream-state.md#english)


## 심화 해설 | Advanced article

- [이산 PI 제어: 표본 주기, 안정성과 적분 포화](해설_notes/이산PI와적분포화_sampled-pi-antiwindup.md) · [English](해설_notes/이산PI와적분포화_sampled-pi-antiwindup.md#english)
- [CIC 필터로 표본율 낮추기](해설_notes/CIC와표본율낮추기_cic-decimation.md) · [English](해설_notes/CIC와표본율낮추기_cic-decimation.md#english)
- [저역통과 필터의 이산화와 주파수 왜곡](해설_notes/저역통과필터의이산화_lowpass-discretization.md) · [English](해설_notes/저역통과필터의이산화_lowpass-discretization.md#english)
- [PID 미분 킥과 측정값 미분](해설_notes/PID미분킥과측정값미분_pid-derivative-kick-and-filter.md) · [English](해설_notes/PID미분킥과측정값미분_pid-derivative-kick-and-filter.md#english)
- [이득 교차 주파수와 지연 여유](해설_notes/이득교차와지연여유_gain-crossover-and-delay-margin.md) · [English](해설_notes/이득교차와지연여유_gain-crossover-and-delay-margin.md#english)
