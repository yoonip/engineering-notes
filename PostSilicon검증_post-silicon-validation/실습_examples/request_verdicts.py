from dataclasses import dataclass  # 기록의 필드와 초기화 메서드를 정의할 때 사용합니다.
from enum import Enum  # 정해진 판정 이름만 사용합니다.


class Verdict(Enum):  # 결과가 기록되는 다섯 가지 상태입니다.
    NOT_SUBMITTED = "NOT_SUBMITTED"  # 계측 종료 전 장치에 제출되지 않았습니다.
    TIMED_OUT = "TIMED_OUT"  # 제출됐지만 계측 종료까지 응답이 관측되지 않았습니다.
    LATE = "LATE"  # 응답은 관측됐고 요청의 마감 시간보다 늦었습니다.
    MISMATCH = "MISMATCH"  # 제시간에 받은 값이 기대값과 다릅니다.
    PASS = "PASS"  # 제시간에 받은 값이 기대값과 같습니다.


@dataclass(frozen=True)  # 초기 생성 이후 필드를 바꾸지 않는 레코드입니다.
class Row:  # 요청 한 건의 원래 입력과 관측값을 묶습니다.
    request_id: int  # 계측 구간에서 요청을 구분하는 번호입니다.
    scheduled_ns: int  # 부하 발생기가 요청을 내기로 한 시각입니다.
    submitted_ns: int | None  # 실제 제출 시각입니다. 미제출은 None입니다.
    completed_ns: int | None  # 응답 관측 시각입니다. 응답이 없으면 None입니다.
    expected: bytes  # 장치와 별도로 계산한 기대 바이트입니다.
    observed: bytes | None  # 응답에 들어 있던 바이트입니다.


def classify(row: Row, budget_ns: int, window_end_ns: int) -> Verdict:  # 입력 행과 시험 조건을 받아 상태를 반환합니다.
    if budget_ns <= 0 or row.scheduled_ns + budget_ns > window_end_ns:  # or로 두 판정 불가 조건을 확인합니다.
        raise ValueError("window must include the request deadline")  # 마감을 볼 수 없는 기록은 판정할 수 없습니다.
    if row.submitted_ns is None:  # is None은 제출 시각이 빠졌는지 확인합니다.
        if row.completed_ns is not None or row.observed is not None:  # 미제출 행에 응답이 있는지 봅니다.
            raise ValueError("response without submission")  # 제출 기록 없이 응답이 매칭되면 기록 오류입니다.
        return Verdict.NOT_SUBMITTED  # 제출되지 않은 요청은 별도 상태로 돌려줍니다.
    if not row.scheduled_ns <= row.submitted_ns <= window_end_ns:  # 연쇄 비교로 제출 시각의 범위를 확인합니다.
        raise ValueError("invalid submission timestamp")  # 제출이 예정 전 또는 계측 창 뒤라면 기록 오류입니다.
    if row.completed_ns is None:  # 응답 시각이 없다면 별도 분기로 들어갑니다.
        if row.observed is not None:  # 완료 시각 없이 관측값만 있는지 확인합니다.
            raise ValueError("payload without completion")  # 도착 시각 없이 결과만 적힌 기록을 거부합니다.
        return Verdict.TIMED_OUT  # 관측 창 내 응답이 없었던 상태입니다.
    if not row.submitted_ns <= row.completed_ns <= window_end_ns or row.observed is None:  # 순서와 응답값을 확인합니다.
        raise ValueError("invalid completion record")  # 제출·완료 순서와 데이터 유무를 함께 검사합니다.
    if row.completed_ns - row.scheduled_ns > budget_ns:  # 예정부터 도착까지 걸린 시간을 마감과 비교합니다.
        return Verdict.LATE  # 정확히 마감 시각에 받은 응답은 이 정책에서는 통과 범위입니다.
    return Verdict.PASS if row.observed == row.expected else Verdict.MISMATCH  # 내용까지 대조합니다.


def main() -> None:  # 계측 장비 없이 판정 규칙을 확인합니다.
    samples = (  # 가상의 시간·바이트와 손으로 정한 기대 결과입니다.
        (Row(1, 0, 1, 5, b"OK", b"OK"), Verdict.PASS),  # b 접두사는 바이트열이고, 이 건은 정확히 마감에 도착합니다.
        (Row(2, 0, None, None, b"OK", None), Verdict.NOT_SUBMITTED),  # 시각 두 개가 비어 있는 미제출입니다.
        (Row(3, 0, 1, None, b"OK", None), Verdict.TIMED_OUT),  # 제출 시각은 있고 완료 시각은 없습니다.
        (Row(4, 0, 1, 6, b"OK", b"OK"), Verdict.LATE),  # 값은 같지만 마감을 넘겼습니다.
        (Row(5, 0, 1, 4, b"OK", b"NO"), Verdict.MISMATCH),  # 제시간에 도착했지만 내용이 다릅니다.
    )
    for row, expected in samples:  # 각 행을 판정하고 알려진 답에 맞는지 확인합니다.
        verdict = classify(row, budget_ns=5, window_end_ns=10)  # 키워드 인자로 가상 시험 조건을 지정합니다.
        if verdict != expected:  # 함수 결과를 손으로 정한 기대 판정과 비교합니다.
            raise SystemExit(f"request {row.request_id}: expected {expected.value}, got {verdict.value}")  # f 문자열에 실패를 기록하고 종료합니다.
        print(row.request_id, verdict.value)  # 요청 번호와 판정 이름을 출력합니다.


if __name__ == "__main__":  # 이 파일을 직접 실행할 때 예제를 실행합니다.
    main()  # 예제 다섯 건을 실행합니다.
