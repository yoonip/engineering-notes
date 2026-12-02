"""Illustrative LDO dropout, ripple clipping and steady-state heat model."""

import math
from dataclasses import dataclass
from typing import NamedTuple


def require_nonnegative(**values: float) -> None:
    for name, value in values.items():
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and nonnegative")


@dataclass(frozen=True)
class LdoModel:
    target_v: float
    pass_ohms: float
    ground_a: float
    thermal_c_per_w: float
    rated_a: float

    def __post_init__(self) -> None:
        require_nonnegative(
            target_v=self.target_v, pass_ohms=self.pass_ohms, ground_a=self.ground_a,
            thermal_c_per_w=self.thermal_c_per_w, rated_a=self.rated_a,
        )
        if min(self.target_v, self.pass_ohms, self.thermal_c_per_w, self.rated_a) <= 0:
            raise ValueError("target voltage, resistance, thermal coefficient and rating must be positive")


class RippleSample(NamedTuple):
    phase_s: float
    input_v: float
    output_v: float
    dropout: bool


MODEL = LdoModel(target_v=3.30, pass_ohms=0.80, ground_a=0.0001,
                 thermal_c_per_w=80.0, rated_a=0.30)


def static_output(model: LdoModel, input_v: float, load_a: float) -> float:
    require_nonnegative(input_v=input_v, load_a=load_a)
    available_v = input_v - model.pass_ohms * load_a
    return max(0.0, min(model.target_v, available_v))


def ripple_cycle(
    model: LdoModel, input_dc_v: float, input_peak_v: float, load_a: float,
    psrr_db: float, frequency_hz: float = 100_000.0, samples: int = 400,
) -> list[RippleSample]:
    """Assume fixed PSRR near the setpoint, then clip to the pass limit at each phase."""
    require_nonnegative(input_dc_v=input_dc_v, input_peak_v=input_peak_v,
                        load_a=load_a, psrr_db=psrr_db, frequency_hz=frequency_hz)
    if frequency_hz == 0 or samples < 4 or samples % 4:
        raise ValueError("use positive frequency and a sample count divisible by four")
    if input_peak_v > input_dc_v:
        raise ValueError("the modeled input waveform must stay nonnegative")
    gain = 10.0 ** (-psrr_db / 20.0)
    trace = []
    for index in range(samples + 1):
        phase = index / samples
        ripple_v = input_peak_v * math.sin(math.tau * phase)
        input_v = input_dc_v + ripple_v
        requested_v = model.target_v + gain * ripple_v
        available_v = input_v - model.pass_ohms * load_a
        output_v = max(0.0, min(requested_v, available_v))
        trace.append(RippleSample(phase / frequency_hz, input_v, output_v,
                                  available_v < requested_v))
    return trace


def power_loss(model: LdoModel, input_v: float, output_v: float, load_a: float) -> float:
    require_nonnegative(input_v=input_v, output_v=output_v, load_a=load_a)
    if output_v > input_v:
        raise ValueError("external output drive and reverse current are outside the model")
    return (input_v - output_v) * load_a + input_v * model.ground_a


def junction_temperature(model: LdoModel, ambient_c: float, loss_w: float) -> float:
    require_nonnegative(loss_w=loss_w)
    if not math.isfinite(ambient_c):
        raise ValueError("ambient temperature must be finite")
    return ambient_c + model.thermal_c_per_w * loss_w


def continuous_load_limit(
    model: LdoModel, input_v: float, ambient_c: float, junction_limit_c: float,
) -> float:
    """Combine static pass, power and rated-current bounds at the nominal output."""
    require_nonnegative(input_v=input_v)
    if not math.isfinite(ambient_c) or not math.isfinite(junction_limit_c):
        raise ValueError("temperatures must be finite")
    headroom_v = input_v - model.target_v
    if headroom_v <= 0:
        return 0.0
    remaining_w = ((junction_limit_c - ambient_c) / model.thermal_c_per_w
                   - input_v * model.ground_a)
    return max(0.0, min(model.rated_a, headroom_v / model.pass_ohms,
                        remaining_w / headroom_v))


def main() -> None:
    print("Illustrative model only")
    for input_dc in (3.70, 3.48):
        waveform = ripple_cycle(MODEL, input_dc, 0.05, 0.20, 40.0)
        out_v = [point.output_v for point in waveform]
        print(f"VIN={input_dc:.2f} V, 100 mVpp: output minimum={min(out_v):.4f} V, "
              f"ripple={(max(out_v) - min(out_v)) * 1000:.3f} mVpp, "
              f"dropout={any(p.dropout for p in waveform)}")
    for input_v, load_a in ((4.0, 0.20), (5.5, 0.20), (5.5, 0.30)):
        loss_w = power_loss(MODEL, input_v, MODEL.target_v, load_a)
        tj_c = junction_temperature(MODEL, 55.0, loss_w)
        print(f"VIN={input_v:.1f} V, load={load_a * 1000:.0f} mA: "
              f"P={loss_w:.5f} W, TJ={tj_c:.3f} C")
    cap = continuous_load_limit(MODEL, 5.5, 55.0, 100.0)
    print(f"5.5 V input: largest modeled continuous load = {cap * 1000:.3f} mA")


if __name__ == "__main__":
    main()
