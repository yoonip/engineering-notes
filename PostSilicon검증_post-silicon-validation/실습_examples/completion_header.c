#include <stddef.h>  // size_t를 사용합니다.
#include <stdint.h>  // 고정 폭 정수형을 사용합니다.
#include <stdio.h>   // 결과를 printf로 출력합니다.

enum result { MATCH, SHORT_HEADER, UNKNOWN_VERSION, WRONG_REQUEST, OLD_EPOCH, WRONG_LENGTH, DEVICE_ERROR };

static uint16_t read_le16(const uint8_t *bytes) {  // 이미 두 바이트 이상 있음을 확인한 뒤 호출합니다.
    return (uint16_t)((uint32_t)bytes[0] | ((uint32_t)bytes[1] << 8));  // 낮은 자리부터 정수로 조립합니다.
}

static enum result classify(const uint8_t *response, size_t count, uint16_t request, uint16_t epoch) {
    const size_t header_size = 8;  // 프로토콜에 정의한 공통 헤더 길이입니다.

    if (count < header_size) {  // 이후 필드에 접근하기 전에 실제 바이트 수부터 확인합니다.
        return SHORT_HEADER;
    }
    if (response[0] != 1u) {  // 첫 바이트는 지원해야 할 메시지 판본입니다.
        return UNKNOWN_VERSION;
    }
    if (read_le16(response + 2) != request) {  // 요청 식별자가 현재 요청과 같은지 확인합니다.
        return WRONG_REQUEST;
    }
    if (read_le16(response + 4) != epoch) {  // 같은 번호라도 이전 리셋의 응답이면 구분합니다.
        return OLD_EPOCH;
    }
    if (read_le16(response + 6) != count - header_size) {  // 선언한 본문 길이와 실제 남은 길이를 비교합니다.
        return WRONG_LENGTH;
    }
    if (response[1] != 0u) {  // 정합한 헤더에 장치가 오류를 보고했으면 별도로 판정합니다.
        return DEVICE_ERROR;
    }
    return MATCH;  // 응답 메타데이터가 일치합니다. 본문의 내용은 별도 시험에서 비교합니다.
}

int main(void) {
    const uint8_t normal[] = {1, 0, 1, 2, 7, 0, 2, 0, 0x34, 0x12};  // 판본 1, 요청 513, 세대 7, 2바이트입니다.
    const uint8_t old[] = {1, 0, 1, 2, 6, 0, 2, 0, 0x34, 0x12};  // 직전 세대의 응답입니다.
    const uint8_t wrong_size[] = {1, 0, 1, 2, 7, 0, 3, 0, 0x34, 0x12};  // 길이는 3이라고 했지만 본문은 2바이트입니다.
    const uint8_t failed[] = {1, 3, 1, 2, 7, 0, 0, 0};  // 상태 3을 보고하고 본문은 없습니다.
    const uint8_t v2[] = {2, 0, 1, 2, 7, 0, 0, 0};  // 지원하지 않는 메시지 판본입니다.
    const struct {
        const char *name;  // 실습에서 출력할 이름입니다.
        const uint8_t *reply;  // 로컬 배열을 가리키는 읽기 전용 포인터입니다.
        size_t length;  // 해당 배열에서 받은 것으로 가정하는 길이입니다.
        uint16_t request;  // 호스트가 기다리는 요청 번호입니다.
        enum result expected;  // 헤더 명세에서 독립적으로 정한 기대 결과입니다.
    } cases[] = {
        {"valid_header", normal, sizeof normal, 513, MATCH},
        {"short_header", normal, 7, 513, SHORT_HEADER},
        {"different_request", normal, sizeof normal, 514, WRONG_REQUEST},
        {"old_epoch", old, sizeof old, 513, OLD_EPOCH},
        {"wrong_payload_length", wrong_size, sizeof wrong_size, 513, WRONG_LENGTH},
        {"device_error", failed, sizeof failed, 513, DEVICE_ERROR},
        {"unknown_version", v2, sizeof v2, 513, UNKNOWN_VERSION},
    };
    int all_matched = 1;  // 한 건이라도 기대 결과와 다르면 종료 상태를 실패로 반환합니다.

    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {  // 배열에서 정확히 초기화한 행 개수만 순회합니다.
        const enum result observed = classify(cases[i].reply, cases[i].length, cases[i].request, 7);
        const int matched = observed == cases[i].expected;  // 판정기가 반환한 값과 독립 기대값을 대조합니다.
        printf("%s %s\n", cases[i].name, matched ? "PASS" : "FAIL");  // 삼항 연산으로 대조 결과를 표시합니다.
        all_matched &= matched;  // 모든 테스트의 비교가 성립했는지 누적합니다.
    }
    return all_matched ? 0 : 1;  // 표준적인 프로그램 종료 코드를 반환합니다.
}
