from math import ceil, expm1, isfinite, log1p  # 경계값 계산에 쓰는 표준 수학 함수입니다.


def zero_failure_upper(n, confidence=0.95):  # 실패가 0건일 때 단측 상한을 계산합니다.
    if type(n) is not int or n <= 0:  # 시험 단위 개수는 양의 정수로 받습니다.
        raise ValueError("n must be a positive integer")  # 빈 표본 등을 잘못 셀 수 없도록 합니다.
    if not 0.0 < confidence < 1.0:  # 신뢰수준은 0과 1을 제외한 비율입니다.
        raise ValueError("confidence must be between 0 and 1")  # 잘못된 로그 입력을 거부합니다.
    return -expm1(log1p(-confidence) / n)  # 1 - (1 - confidence)^(1/n)을 정밀하게 계산합니다.


def required_trials(target_upper, confidence=0.95):  # 무실패 기준을 검증할 최소 개수를 계산합니다.
    if not 0.0 < target_upper < 1.0 or not 0.0 < confidence < 1.0:  # 두 비율의 정의역을 확인합니다.
        raise ValueError("target and confidence must be between 0 and 1")  # 0% 등을 요구한 입력을 거부합니다.
    estimate = log1p(-confidence) / log1p(-target_upper)  # 1에 가까운 수를 만들지 않고 로그를 계산합니다.
    if not isfinite(estimate) or estimate >= 2**52:  # 개수 한 개 차이를 정확히 확인할 수 있는 범위를 제한합니다.
        raise ValueError("requested count exceeds the calculation range")  # 실습 코드의 수치 범위를 명시합니다.
    n = max(1, ceil(estimate))  # 수식을 정수로 올림하고 최소 한 건을 확인합니다.
    if n > 1 and zero_failure_upper(n - 1, confidence) <= target_upper:  # 정수 경계의 반올림을 대조합니다.
        return n - 1  # 한 개 앞도 기준을 만족하면 그 값을 사용합니다.
    return n + int(zero_failure_upper(n, confidence) > target_upper)  # 기준을 넘으면 한 개 더 셉니다.


if __name__ == "__main__":  # 파일을 직접 실행할 때 고정 예시의 계산을 출력합니다.
    print(f"0/60 upper: {zero_failure_upper(60):.2%}")  # :.2%는 비율을 소수 두 자리 백분율로 표시합니다.
    print(f"1% target trials: {required_trials(0.01)}")  # 1% 이하를 확인할 독립 시험 수를 출력합니다.
