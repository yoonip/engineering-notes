STAGES = (  # 같은 요청에서 비교할 관측점 순서를 튜플로 정합니다.
    "submit", "irq", "driver_done", "runnable", "running", "returned",
)

SAMPLES_US = (  # 같은 단조 시계에 맞췄다고 가정한 교육용 데이터입니다.
    ("submit", 0), ("irq", 90), ("driver_done", 110),
    ("runnable", 115), ("running", 160), ("returned", 170),
)


def intervals(samples):  # 관측점과 정수 시각 쌍을 받아 구간별 시간을 계산합니다.
    events = tuple(samples)  # 순회 가능한 입력을 한 번 읽어 고정된 순서의 튜플로 만듭니다.
    if tuple(name for name, _ in events) != STAGES:  # 첫 값만 꺼내 단계 누락·중복·순서를 함께 확인합니다.
        raise ValueError("missing, repeated, or unexpected stage")  # 비교 조건을 만족하지 않으면 계산을 중지합니다.

    differences = {}  # 구간 이름과 소요 시간을 보관하는 딕셔너리입니다.
    for (start, before), (end, after) in zip(events, events[1:]):  # 바로 이웃한 관측점 두 개를 꺼냅니다.
        if after < before:  # 같은 시간축에서 다음 사건이 먼저면 계산 조건이 깨진 것입니다.
            raise ValueError("timestamp moved backward")  # 로그 상관관계나 시계 설정을 다시 확인하게 합니다.
        differences[(start, end)] = after - before  # 순서가 같은 사건의 정수 시각 차이를 저장합니다.
    return differences  # 호출하는 쪽에서 구간별 결과를 읽을 수 있게 반환합니다.


if __name__ == "__main__":  # 이 파일을 직접 실행할 때 교육용 데이터만 분석합니다.
    for (start, end), duration in intervals(SAMPLES_US).items():  # 딕셔너리를 구간과 시간으로 나눠 순회합니다.
        print(f"{start} -> {end}: {duration} us")  # f 문자열에서 구간 이름과 시간을 출력합니다.
