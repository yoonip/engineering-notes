#include <stddef.h>  // size_t를 선언하는 표준 헤더입니다.
#include <stdint.h>  // uint32_t와 UINT32_C를 선언하는 표준 헤더입니다.
#include <stdio.h>   // puts와 fprintf를 선언하는 표준 헤더입니다.

static uint32_t decode_state(uint32_t status) {  // 함수 안에서 32비트 상태값을 해석합니다.
    return (status >> 4) & UINT32_C(0x3);  // 비트 [5:4]를 내리고 하위 두 비트만 남깁니다.
}

int main(void) {  // 인자 없이 실행하는 프로그램의 시작점입니다.
    const struct {  // 샘플 값과 독립적으로 정한 기대값을 묶는 구조체입니다.
        uint32_t status;  // 장치에서 읽었다고 가정한 32비트 상태값입니다.
        uint32_t expected;  // 0~3 중 비트 [5:4]가 뜻할 값입니다.
    } cases[] = {  // 구조체 배열을 네 가지 상태와 주변 비트 조건으로 초기화합니다.
        {UINT32_C(0x00000000), UINT32_C(0)},  // 관심 비트가 모두 0입니다.
        {UINT32_C(0x00000010), UINT32_C(1)},  // 비트 4만 켭니다.
        {UINT32_C(0x80000025), UINT32_C(2)},  // 비트 5와 관심 범위 밖을 함께 켭니다.
        {UINT32_C(0xffffffff), UINT32_C(3)},  // 모든 비트가 켜져도 두 비트만 읽습니다.
    };
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {  // 배열 전체를 한 번 순회합니다.
        if (decode_state(cases[i].status) != cases[i].expected) {  // 함수 결과와 예상값을 비교합니다.
            fprintf(stderr, "FAIL case %zu\n", i);  // 실패한 배열 인덱스를 표준 오류에 남깁니다.
            return 1;  // 0이 아닌 종료값으로 실패를 알립니다.
        }
    }
    puts("PASS 4 register field cases");  // 모든 기대값에 맞았을 때 한 번 출력합니다.
    return 0;  // 운영체제에 성공을 알립니다.
}
