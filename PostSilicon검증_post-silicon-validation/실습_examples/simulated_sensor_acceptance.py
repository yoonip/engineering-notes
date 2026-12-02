from dataclasses import dataclass  # 시각과 데이터를 시험 기록으로 묶습니다.
from typing import Sequence  # 읽기만 하는 순서 있는 입력의 형식을 나타냅니다.

DEADLINE_US = 120_000  # 120 ms를 로그와 같은 마이크로초 단위로 기록합니다.
EXPECTED_ID = 4  # 독립 테스트 벡터에 적은 첫 프레임 ID입니다.
EXPECTED_SAMPLE = 0x1234  # 장치 쪽 알고리즘을 호출하지 않고 정한 기대값입니다.


@dataclass(frozen=True)
class Frame:  # 수집기에서 확인한 프레임 한 건의 기록입니다.
    time_us: int  # 수집기의 한 시간축을 사용합니다.
    transport_ok: bool  # 정해진 프레임 형식·무결성 확인 결과입니다.
    frame_id: int  # 응답에서 읽은 ID입니다.
    sample: int  # 응답의 16비트 샘플입니다.


def accept(
    reset_release_us: int | None, capture_end_us: int, frames: Sequence[Frame],
) -> tuple[str, str]:
    times = [frame.time_us for frame in frames]  # 캡처에 포함된 시각만 모읍니다.
    if times != sorted(times) or any(time > capture_end_us for time in times):
        raise ValueError("frame timestamps disagree with capture")  # 순서나 관측 범위가 깨진 기록은 거부합니다.
    if reset_release_us is None or reset_release_us > capture_end_us:
        return "INCONCLUSIVE", "NOT_OBSERVED"  # 유효한 기준 에지가 없으므로 두 요구사항을 연결할 수 없습니다.

    deadline = reset_release_us + DEADLINE_US  # 리셋 해제와 같은 시계에서 기한을 계산합니다.
    first = next(  # 생성식에서 리셋 해제 이후의 첫 번째 유효 프레임을 선택합니다.
        (frame for frame in frames if frame.time_us >= reset_release_us and frame.transport_ok),
        None,  # 어떤 프레임도 조건에 맞지 않으면 None을 반환합니다.
    )
    if first is None:
        timing = "FAIL" if capture_end_us >= deadline else "INCONCLUSIVE"  # 기한까지 기다린 경우만 유실로 판단합니다.
        return timing, "NOT_OBSERVED"  # 데이터가 없어 그 내용은 판단할 수 없습니다.

    timing = "PASS" if first.time_us <= deadline else "FAIL"  # 정확히 마감에 온 응답도 허용합니다.
    observed = first.frame_id, first.sample  # 관측값 두 개를 튜플로 묶습니다.
    data = "PASS" if observed == (EXPECTED_ID, EXPECTED_SAMPLE) else "FAIL"  # 기대 벡터와 쌍을 비교합니다.
    return timing, data  # 시간과 내용의 판정을 독립적으로 반환합니다.


if __name__ == "__main__":  # 이 파일을 직접 실행할 때 교육용 입력을 검사합니다.
    release = 1_000  # 수집기의 원점 뒤 1 ms에서 RESET_N이 해제됐다고 가정합니다.
    pass_frame = Frame(121_000, True, 4, 0x1234)  # 정확히 120 ms에 도착합니다.
    cases = [
        ("on_deadline", release, 121_000, [pass_frame], ("PASS", "PASS")),
        ("late", release, 140_000, [Frame(121_001, True, 4, 0x1234)], ("FAIL", "PASS")),
        ("handoff_example", release, 150_000, [Frame(142_000, True, 4, 0x1234)], ("FAIL", "PASS")),  # 인계 사례의 141 ms입니다.
        ("wrong_sample", release, 140_000, [Frame(120_000, True, 4, 0x1235)], ("PASS", "FAIL")),
        ("no_frame", release, 140_000, [], ("FAIL", "NOT_OBSERVED")),
        ("short_capture", release, 120_999, [], ("INCONCLUSIVE", "NOT_OBSERVED")),
        ("no_trigger", None, 140_000, [pass_frame], ("INCONCLUSIVE", "NOT_OBSERVED")),
        ("skip_invalid_transport", release, 140_000, [Frame(70_000, False, 4, 0x1234), pass_frame], ("PASS", "PASS")),
    ]
    for name, t0, stop, frames, expected in cases:  # 각 행의 입력과 독립 기대값을 꺼냅니다.
        result = accept(t0, stop, frames)  # 같은 판정 함수에서 시간과 데이터를 확인합니다.
        if result != expected:
            raise SystemExit(f"{name}: expected {expected}, got {result}")  # 기대와 다르면 실패로 종료합니다.
        print(name, *result)  # 별표는 튜플의 두 판정을 따로 출력하는 데 사용합니다.
