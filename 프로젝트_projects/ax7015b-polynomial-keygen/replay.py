"""공개 집계표와 회로의 계산 횟수를 대조합니다. 키와 시험 입력은 읽지 않습니다."""
import csv  # 보드와 모의실험에서 선별한 표를 읽습니다.
import hashlib  # 공개 집계표가 바뀌었는지 확인합니다.
import itertools  # 작은 예제의 가능한 계수 조합을 만듭니다.
from pathlib import Path  # 실행한 위치와 관계없이 이 파일 옆에서 표를 찾습니다.

HERE = Path(__file__).resolve().parent
# 아래 두 확인값은 공개 집계표의 바이트에만 적용합니다.
CHECKSUM = {
    "cases.csv": "415ffc34cf577a51368c7b7cba0d8bb58c97b6be1ab3986624f27cbfe8f8ff8e",
    "counts.csv": "1b8802f1631413969be377980c0e2600752a06b049ca14b2f0d950ebc78ca2f0",
}


def check(valid, where):
    if not valid:  # 불일치를 발견한 위치에서 바로 중단합니다.
        raise ValueError(f"확인 실패 {where}")


def read_table(name, header):
    raw = (HERE / name).read_bytes().replace(b"\r\n", b"\n")  # 줄 끝을 같은 방식으로 셉니다.
    check(hashlib.sha256(raw).hexdigest() == CHECKSUM[name], name)
    table = csv.reader(raw.decode("ascii").splitlines())
    check(next(table, []) == header.split(), (name, "열 이름"))
    return list(table)


def check_cases():
    header = "case pair_words aux_words range0 range1 range2 range3 ek_match dk_match hash_match simulation_match"
    rows = read_table("cases.csv", header)
    check(len(rows) == 25, "시험 수")
    bins = [0, 0, 0, 0]  # 계수를 네 구간으로 모은 빈도입니다.
    total = 0
    for i, row in enumerate(rows, 1):
        case, pairs, aux, *rest = map(int, row)
        counts, matches = rest[:4], rest[4:]
        check((case, pairs, aux) == (i, 768, 24), ("순서와 워드 수", i))
        check(min(counts) >= 0 and sum(counts) == 2 * pairs, ("계수 빈도", i))
        check(matches == [1, 1, 1, 1], ("보존한 비교 판정", i))
        bins = [a + b for a, b in zip(bins, counts)]  # 같은 구간끼리 더합니다.
        total += pairs + aux  # 32비트 워드 단위의 전송 수입니다.
    check((total, sum(bins)) == (19800, 38400), "전체 기록 크기")
    print(f"실물 집계 {len(rows)}건, 전체 {total}워드, 계수 {sum(bins)}개")
    print("네 구간의 빈도", *bins)
    return len(rows)


def check_counts(n):
    rows = read_table("counts.csv", "metric board simulation")
    seen = {}
    for name, board, sim in rows:
        check(name not in seen and int(board) == int(sim), ("회로와 모의실험", name))
        seen[name] = int(board)
    # 키 생성 한 건에서 6개 다항식에 7단계 변환을, 9개 곱에 128쌍씩의 연산을 적용합니다.
    butterflies = n * 6 * 7 * 128
    products = n * 9 * 128
    source_pairs = n * (6 + 9) * 128  # 입력 다항식과 행렬의 계수 쌍을 합합니다.
    # 한 쌍 읽기에 3회, 변환 후 저장에 2회, 버터플라이에 7회, 기본 곱에 10회입니다.
    arithmetic = n * 6 * 128 * (3 + 2) + 7 * butterflies + 10 * products
    # 아래 두 수치는 입력에 따라 변하므로 공개 기록에서 가져옵니다.
    permutations = seen["permutations"]
    rejected = seen["rejected_candidates"]
    matrix_blocks = permutations - n * (1 + 6 + 9)  # 초기 확장, 작은 계수 생성, 마지막 해시를 뺍니다.
    tested = n * 9 * 256 + rejected  # 행렬에 필요한 계수와 버린 후보를 합합니다.
    # 한 번에 후보 112개를 공급합니다. 다항식마다 마지막 블록에서 최대 111개가 남습니다.
    check(0 <= matrix_blocks * 112 - tested <= n * 9 * 111, "행렬 후보 수")
    prep = n * (52 + 6 * (52 + 128) + 9) + 51 * matrix_blocks + tested
    finish = n * (1 + 2 * 1224 + 9 * 52)  # 해시용 자료 조립과 순열의 시계 수입니다.
    all_cycles = prep + arithmetic + finish + 2  # 단계 전환에 두 번 더 필요합니다.
    expected = dict(butterflies=butterflies, base_products=products, source_pairs=source_pairs,
                    arithmetic_cycles=arithmetic, batch_cycles=all_cycles,
                    permutations=permutations, rejected_candidates=rejected)
    check(seen == expected, "내부 계수와 단계별 계산")
    print(f"변환의 버터플라이 {butterflies}회, 계수 쌍의 곱 {products}회")
    print(f"준비 {prep}회, 산술 {arithmetic}회, 마지막 해시 {finish}회, 전환 2회")
    print(f"총 {all_cycles}회, 50 MHz로 환산한 내부 시간 {all_cycles / 50000:.5f} ms")


def toy_product():
    # 교육용 예제에서만 17로 나눈 나머지를 쓰고 x²를 4로 바꿉니다.
    n = 0
    for a, b, c, d in itertools.product(range(17), repeat=4):
        coeff = [0, 0, 0]  # 일반 다항식 곱의 상수항, 일차항, 이차항입니다.
        for i, left in enumerate((a, b)):
            for j, right in enumerate((c, d)):
                coeff[i + j] += left * right
        reduced = ((coeff[0] + 4 * coeff[2]) % 17, coeff[1] % 17)
        direct = ((a * c + 4 * b * d) % 17, (a * d + b * c) % 17)
        check(reduced == direct, "작은 다항식의 두 계산법")
        n += 1
    print(f"교육용 다항식 곱 {n}가지 일치")


def check_modulo():
    # 회로의 모듈러 곱셈기에서 가능한 곱의 상한까지 모든 정수를 대입합니다.
    q = 3329
    reciprocal = (1 << 24) // q  # 2의 24제곱을 q로 나눈 몫입니다.
    limit = (q - 1) * (q - 1)
    corrections = 0
    for value in range(limit + 1):
        estimate = (value * reciprocal) >> 24  # 하위 24비트를 버려 몫을 근사합니다.
        remainder = value - q * estimate
        if remainder >= q:
            remainder -= q  # 회로와 같이 한 번만 뺍니다.
            corrections += 1
        if remainder != value % q:
            raise ValueError(("나머지가 다른 입력", value))
    print(f"정수 {limit + 1}개 나머지 일치, 한 번 뺀 경우 {corrections}개")


if __name__ == "__main__":
    check_counts(check_cases())  # 공개한 두 표만 읽고 내부 횟수를 대조합니다.
    toy_product()  # 작은 수로 두 계수를 함께 계산하는 원리를 확인합니다.
    check_modulo()  # 정수 연산의 결과를 Python의 나머지와 비교합니다.
