# LiteX 부팅 후 RAM에서 단어 순서 확인하기 | Checking word order in RAM after the LiteX boot

값이 서로 다른 두 단어의 자리를 바꿔도 덧셈 결과는 그대로입니다. AX7015B에서 부팅할 때마다 다른 입력을 주고, 메모리의 값과 읽은 순서를 따로 확인했습니다. [두 번의 실측에서 뽑은 값](samples.json)을 [파이썬 검산기](replay.py)에 넣으면 첫 두 단어의 자리를 바꾼 사본이 어떻게 구별되는지 볼 수 있습니다.

An ordinary sum stays the same when two memory words exchange positions. This exercise uses two hardware boots with different inputs. The replay reconstructs each memory image, then swaps two words in a copy to test whether a second check detects the change.

## 실제 부팅 경로

필드 프로그래머블 게이트 배열(Field-Programmable Gate Array, FPGA)에 LiteX로 구성한 시스템 온 칩(System on Chip, SoC)을 올렸습니다. VexRiscv는 정수와 곱셈·나눗셈 명령을 지원하는 32비트 RISC-V 프로세서입니다. 여기서는 프로세서와 메모리, 타이머를 모두 FPGA 내부에 구현했습니다.

~~~text
50 MHz VexRiscv → LiteX BIOS → serial console
                         │
                  copy 4,096 bytes
                         ↓
             application in RAM → timer and memory checks → serial report
~~~

기본 입출력 시스템(Basic Input/Output System, BIOS)이 기동하면 32 KiB 주기억장치를 시험합니다. 콘솔에서는 읽기 전용 메모리(Read-Only Memory, ROM)에 들어 있는 응용 프로그램 한 페이지를 임의 접근 메모리(Random Access Memory, RAM)로 복사하고 양쪽의 32비트 순환 중복 검사(Cyclic Redundancy Check, CRC) 값을 비교합니다. 그 뒤 복사한 프로그램을 실행합니다. 두 번째 부팅은 같은 FPGA 구성에서 내부 시스템만 리셋했습니다.

A real LiteX BIOS ran on a 50 MHz VexRiscv core. It tested 32 KiB of on-chip main RAM. The console copied a 4 KiB application page from ROM to RAM, checked both CRCs and transferred control to the copy. The second boot reset the soft system inside the same FPGA configuration. The serial link stayed inside the FPGA and the host used a hardware debug interface to read it.

## 합계가 보존하는 정보

[응용 프로그램](app.c)은 받은 입력으로 32비트 단어 1,024개를 만듭니다. 순번이 i인 단어의 저장 위치는 `(613 × i + 73) mod 1024`입니다. 613과 1,024는 서로소라서 모든 위치를 한 번씩 채웁니다. 재계산할 때는 저장 위치에서 순번을 역산합니다. [진입 코드](stage.S)는 스택을 준비하고 [링커 스크립트](stage.ld)는 코드와 상수가 복사할 한 페이지에 들어가도록 제한합니다.

주소 순으로 한 단어씩 읽어 합계를 구합니다. 별도 검사에서는 이전 값을 왼쪽으로 다섯 비트 회전한 뒤 새 단어와 배타적 논리합(exclusive OR, XOR)을 취합니다. 첫 두 단어의 순서를 바꾸는 실험은 저장된 결과로 재구성한 사본에서 진행했습니다.

| 입력 / Seed | 실측 합계 / Sum | 실측 회전 검사 / Fold | 사본의 첫 두 단어 교환 / Swapped in replay |
|---|---|---|---|
| 195e4148 | 8b9e9400 | c43e93fe | f630b390 |
| 29770278 | 3cc58c00 | 59038b47 | 44116c8b |

The firmware scatters 1,024 words across RAM. The verifier uses the modular inverse of 613 to reconstruct the logical index for each physical address. It then adds the words and independently rotates a 32-bit state left by five before combining it with each word using XOR. Swapping the first two words leaves both sums unchanged and changes both folds. Other permutations can collide.

## 저장된 표본 재계산 | Offline replay

이 폴더에서 Python 3.10 이상으로 실행합니다. 표의 16진수는 각 실행의 입력과 결과입니다. 16개씩 뽑은 단어를 하나씩 골라 최하위 비트를 바꾼 사본 32개도 검사합니다.

~~~console
python -I -B replay.py
seed=195e4148 order=c43e93fe swapped=f630b390
seed=29770278 order=59038b47 swapped=44116c8b
boots=2 samples=32 rejected=32
~~~

The replay uses the Python standard library. It checks both input-dependent patterns, the recorded copy CRCs for equality, the scratch register, the timer event setting and clearing, and 16 returned words per boot. It rejects each of 32 separate one-bit changes to those words. The recorded 49,887 timer cycles cover the RAM loops in each run. Timing and polling counts are observations and the replay cannot measure them again.

## 범위 | Scope

내부 직렬 인터페이스는 범용 비동기 송수신기(Universal Asynchronous Receiver/Transmitter, UART)입니다. 외부 직렬 케이블이나 전원 차단 후 자동 기동은 이번 실험의 범위에서 제외했습니다. 응용 프로그램의 레지스터 주소는 해당 LiteX 빌드가 생성한 값이 필요합니다. 공개 파일에는 생성된 회로와 BIOS 바이너리, 장비 제어 코드가 없습니다. AI 에이전트가 회로 설계, 코드 작성과 검산에 참여했습니다.

The C and assembly files document the second stage. Building it requires the original configuration’s register definitions. The public example omits generated logic, BIOS binaries and board-control scripts. The test covers an internal reset. It does not establish cold-boot behavior or external serial signal quality. An AI agent helped design, implement and check this experiment.
