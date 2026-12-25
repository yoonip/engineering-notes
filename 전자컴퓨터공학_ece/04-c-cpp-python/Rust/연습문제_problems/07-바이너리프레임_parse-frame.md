# 길이 접두사 바이너리 프레임

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

첫 2바이트는 little-endian u16 길이, 이후는 payload인 단일 프레임입니다. 길이가 정확히 일치하는 경우에만 빌린 payload를 반환합니다.

## 풀이와 문법

`frame.len() < 2`이면 `MissingHeader`입니다. `u16::from_le_bytes`로 길이 필드를 디코딩합니다. `&frame[2..]`로 새 복사 없이 슬라이스를 빌리고 길이가 다르면 `LengthMismatch`를 반환합니다.

## 정당성 및 비용

헤더의 두 바이트가 존재한 뒤에만 인덱싱합니다. 반환 슬라이스의 수명은 입력을 빌린 기간에 연결됩니다. 입력 데이터 복사 없이 시간/추가 공간 O(1)입니다. CRC, 스트림 재조립 및 프로토콜 인증은 다루지 않습니다.

## 예제와 검증

[2,0,10,20] → Ok([10,20]); [1] → MissingHeader; [2,0,4] → LengthMismatch. 256바이트와 포인터 동일성도 검사합니다.

## English

Decode an exact little-endian length prefix and borrow the payload. No payload allocation or copy is needed.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
