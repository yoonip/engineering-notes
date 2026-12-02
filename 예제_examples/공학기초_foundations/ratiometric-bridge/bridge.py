"""Compute unloaded bridge node voltages and an ideal normalized ADC output."""

from math import isfinite  # 전압과 저항에 무한대나 NaN이 들어왔는지 확인합니다.


def bridge_nodes(
    excitation_v: float,
    left_top_ohm: float,
    left_bottom_ohm: float,
    right_top_ohm: float,
    right_bottom_ohm: float,
) -> tuple[float, float]:
    """Return the two midpoint voltages, relative to the bridge's lower terminal."""
    if not isfinite(excitation_v) or excitation_v <= 0:
        raise ValueError("bridge excitation must be finite and positive")
    arms = (left_top_ohm, left_bottom_ohm, right_top_ohm, right_bottom_ohm)
    if not all(isfinite(arm) and arm > 0 for arm in arms):
        raise ValueError("bridge arms must be finite and positive")

    left = excitation_v * (left_bottom_ohm / (left_top_ohm + left_bottom_ohm))
    right = excitation_v * (right_bottom_ohm / (right_top_ohm + right_bottom_ohm))
    return left, right  # 두 노드 전압을 함께 저장해 차동·공통 모드를 계산합니다.


def bridge_terminal_voltage(
    source_v: float, bridge_input_ohm: float, exc_leads_total_ohm: float
) -> float:
    """Return the voltage across the bridge, including its excitation lead drop."""
    if not isfinite(source_v) or source_v <= 0:
        raise ValueError("source voltage must be finite and positive")
    if not isfinite(bridge_input_ohm) or bridge_input_ohm <= 0:
        raise ValueError("bridge input resistance must be finite and positive")
    if not isfinite(exc_leads_total_ohm) or exc_leads_total_ohm < 0:
        raise ValueError("excitation lead resistance must be finite and nonnegative")
    return source_v * (bridge_input_ohm / (bridge_input_ohm + exc_leads_total_ohm))


def ideal_adc_fraction(differential_v: float, reference_v: float, gain: float = 1.0) -> float:
    """Return ideal bipolar full-scale fraction, without clipping or quantization."""
    if not isfinite(differential_v):
        raise ValueError("differential voltage must be finite")
    if not isfinite(reference_v) or reference_v <= 0:
        raise ValueError("ADC reference must be finite and positive")
    if not isfinite(gain) or gain <= 0:
        raise ValueError("gain must be finite and positive")

    fraction = gain * (differential_v / reference_v)  # 이상 ADC의 부호 있는 풀스케일 비율입니다.
    if abs(fraction) > 1:
        raise ValueError("ideal differential input is out of range")
    return fraction
