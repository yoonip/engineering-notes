"""Calculate milliohms from synthetic, time-stamped voltage and current readings."""

from dataclasses import dataclass  # 서로 관련된 측정값을 하나의 객체에 묶습니다.
from math import isfinite  # 무한대나 숫자로 정의되지 않은 값을 거릅니다.


@dataclass(frozen=True)  # 읽고 난 원시값을 실수로 수정하지 못하게 합니다.
class Reading:
    time_us: int  # 전압 적분 구간의 중심 시각을 마이크로초로 저장합니다.
    current_ma: float  # 전류의 방향을 부호로 나타내고 mA로 저장합니다.
    voltage_uv: float  # 같은 시각의 감지 전압을 µV로 저장합니다.

    def __post_init__(self) -> None:  # 객체를 만든 직후 입력을 확인합니다.
        if type(self.time_us) is not int:  # 같은 간격을 오차 없이 비교할 수 있도록 정수 시점을 받습니다.
            raise ValueError("timestamp must be an integer number of microseconds")
        if not (isfinite(self.current_ma) and isfinite(self.voltage_uv)):
            raise ValueError("current and voltage must be finite")


def reversal_milliohms(positive: Reading, negative: Reading) -> float:
    """Estimate resistance with two readings and a constant voltage offset."""
    if not (positive.current_ma > 0 > negative.current_ma):  # 전류 부호 순서를 검사합니다.
        raise ValueError("expected positive then negative current")
    if positive.time_us >= negative.time_us:  # 두 전압을 읽은 순서를 확인합니다.
        raise ValueError("timestamps must increase")
    voltage_difference = positive.voltage_uv - negative.voltage_uv  # 공통 오프셋을 뺍니다.
    current_difference = positive.current_ma - negative.current_ma  # 실제 부호 전류의 차이입니다.
    return voltage_difference / current_difference  # µV를 mA로 나누면 mΩ입니다.


def delta_milliohms(first: Reading, middle: Reading, last: Reading) -> float:
    """Estimate resistance with three evenly spaced readings and linear drift."""
    if not (first.current_ma > 0 > middle.current_ma and last.current_ma > 0):
        raise ValueError("expected positive, negative, positive current")
    interval_us = middle.time_us - first.time_us  # 첫 두 전압의 중심 시각 차이입니다.
    if interval_us <= 0 or last.time_us - middle.time_us != interval_us:
        raise ValueError("timestamps must increase at equal intervals")
    weighted_voltage = first.voltage_uv - 2 * middle.voltage_uv + last.voltage_uv
    weighted_current = first.current_ma - 2 * middle.current_ma + last.current_ma
    return weighted_voltage / weighted_current  # 전압과 전류에 같은 가중치를 씁니다.
