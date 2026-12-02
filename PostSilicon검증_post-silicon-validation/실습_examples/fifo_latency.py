from itertools import accumulate  # 단일 요청 방식의 누적 완료 시각을 계산합니다.


def fifo_window(arrivals_ms, service_ms):  # FIFO 서버 한 대의 요청 시각과 서비스 시간을 받습니다.
    if len(arrivals_ms) != len(service_ms):  # 요청 하나마다 처리 시간이 하나 있어야 합니다.
        raise ValueError("arrival and service lengths differ")  # 서로 맞지 않는 입력에서 계산을 멈춥니다.
    if any(a < 0 for a in arrivals_ms) or any(t <= 0 for t in service_ms):  # 시각과 처리 시간의 범위를 검사합니다.
        raise ValueError("invalid arrival or service time")  # 음수 시각과 양수가 아닌 처리 시간을 거부합니다.
    if any(a > b for a, b in zip(arrivals_ms, arrivals_ms[1:])):  # 이웃 시각을 짝지어 등록 순서를 확인합니다.
        raise ValueError("arrivals must be sorted")  # FIFO 입력의 정렬 조건을 명시합니다.

    completion = 0  # 서버는 시간 0에 다음 요청을 받을 수 있습니다.
    latencies = []  # 도착부터 완료까지 걸린 시간을 모읍니다.
    for arrival, duration in zip(arrivals_ms, service_ms):  # 각 요청의 도착과 처리 시간을 함께 순회합니다.
        start = max(arrival, completion)  # 도착하고 이전 요청도 끝나야 시작할 수 있습니다.
        completion = start + duration  # 현재 요청의 완료 시각을 다음 행에서 사용합니다.
        latencies.append(completion - arrival)  # 처리와 대기를 합친 시간을 추가합니다.
    return latencies  # 원래 요청 순서대로 계산한 지연 시간입니다.


if __name__ == "__main__":  # 이 파일을 직접 실행할 때 고정 시나리오를 봅니다.
    service = [1, 1, 8, 1, 1]  # 세 번째 요청만 오래 걸린다고 가정합니다.
    closed_arrivals = [0, *accumulate(service[:-1])]  # 이전 요청이 끝나자마자 다음 요청을 만듭니다.
    print("periodic:", fifo_window([0, 2, 4, 6, 8], service))  # 2 ms마다 도착하는 경우입니다.
    print("closed:", fifo_window(closed_arrivals, service))  # 동시에 요청을 하나만 유지하는 경우입니다.
