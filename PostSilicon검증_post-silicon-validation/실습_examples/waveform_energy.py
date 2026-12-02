from math import isfinite  # 측정 데이터에 NaN이나 무한값이 들어왔는지 확인합니다.


def energy_and_average(samples):  # (초, 볼트, 암페어) 관측값에서 에너지와 평균 전력을 구합니다.
    rows = list(samples)  # 반복자를 한 번 읽어 시작·종료와 이웃 표본을 비교합니다.
    if len(rows) < 2:  # 시간을 적분하려면 적어도 두 시각이 필요합니다.
        raise ValueError("need at least two samples")
    if any(not isfinite(value) for row in rows for value in row):  # 모든 채널과 시각의 유효성을 확인합니다.
        raise ValueError("non-finite sample")
    accumulated = 0.0  # 줄 단위 에너지를 합산할 변수입니다.
    for (t0, v0, i0), (t1, v1, i1) in zip(rows, rows[1:]):  # 인접 표본을 순서대로 묶습니다.
        elapsed = t1 - t0  # 두 표본 사이의 초 단위 간격입니다.
        if elapsed <= 0:  # 중복 시각이나 시간 역행을 거부합니다.
            raise ValueError("timestamps must strictly increase")
        accumulated += (v0 * i0 + v1 * i1) / 2 * elapsed  # 양 끝 전력의 평균과 시간으로 근사 면적을 구합니다.
    return accumulated, accumulated / (rows[-1][0] - rows[0][0])  # 줄과 전체 시간으로 나눈 와트를 반환합니다.


if __name__ == "__main__":  # 이 파일을 실행할 때만 가상 표본을 사용합니다.
    readings = [(0.0, 1.0, 2.0), (0.001, 1.0, 4.0), (0.003, 1.0, 2.0)]  # 전압·전류 쌍을 같은 시각으로 둡니다.
    energy, mean = energy_and_average(readings)  # 튜플에 담긴 에너지와 평균 전력을 나눠 받습니다.
    print(f"energy={energy:.6f} J, average={mean:.3f} W")  # 소수점 형식을 고정해 결과를 출력합니다.
