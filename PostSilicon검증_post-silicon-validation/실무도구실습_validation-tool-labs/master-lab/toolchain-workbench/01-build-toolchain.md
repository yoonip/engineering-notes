# 01. 실제 컴파일러, 빌드 도구, 테스트 도구 사용법

[목차](README.md)

## 한 파일 컴파일과 프로젝트 빌드

gcc main.c -o main은 작은 프로그램을 만들 수 있다. 그러나 드라이버 검증기와 firmware가 여러 소스, 헤더, library, target ABI, linker script, compiler flag를 가지면 수동 명령 관리가 어렵다. CMake는 규칙을 생성하고 Ninja/Make가 명령을 실행한다. CTest는 등록된 테스트를 실행한다.

~~~mermaid
flowchart LR
  M["CMakeLists.txt"] --> C["cmake configure/generate"]
  C --> N["build.ninja or Makefile"]
  N --> B["Ninja/Make"]
  B --> G["GCC/Clang + linker"]
  G --> E["ELF executable"]
  E --> T["CTest"]
  T --> J["JUnit + stdout/stderr"]
~~~

| 도구 | 설치 확인 | 실제 책임 |
| --- | --- | --- |
| GCC | gcc --version | C compilation, assembler/linker driver |
| Clang | clang --version | C compilation, LLVM target support 및 analysis |
| Make | make --version | dependency와 recipe 실행 |
| Ninja | ninja --version | build.ninja의 dependency 실행 |
| CMake | cmake --version | 구성/생성, compiler·library 탐색 |
| CTest | ctest --version | 등록된 시험 실행, timeout, 결과 수집 |
| LLD | ld.lld --version | 지원 ELF object 링크 |
| GNU Binutils | readelf --version | ELF header, symbols, relocations 등의 검사 |
| LLVM ObjDump | llvm-objdump --version | target instruction disassembly |
| gcov / llvm-cov | gcov --version / llvm-cov --version | 서로 다른 coverage instrumentation 분석 |
| Git | git --version | revision과 소스 객체 식별 |

## 설치 환경 확인

~~~bash
for tool in gcc clang cmake ctest make ninja ld.lld \
  readelf objdump llvm-objdump nm size addr2line \
  gcov llvm-profdata llvm-cov git python3; do
  command -v "$tool" || printf 'MISSING: %s\n' "$tool"
done
~~~

Ubuntu/Debian 계열 패키지 예시:

~~~bash
sudo apt update
sudo apt install build-essential clang llvm lld cmake ninja-build \
  binutils git python3
~~~

gcov는 GCC와 호환되는 버전, llvm-profdata와 llvm-cov는 Clang instrumentation과 호환되는 버전을 선택한다. 배포판에 따라 clang-17, llvm-cov-17처럼 suffix가 붙을 수 있다. 본 runner는 표준 명령 이름을 PATH에서 찾는다. 설치된 환경에서 일관된 버전을 선택한다. 임의 symlink나 파일 덮어쓰기를 하지 않는다. CMake 3.21 이상 및 각 coverage/target 옵션을 지원하는 도구가 필요하다.

Windows에서는 다음으로 설치 위치와 WSL 상태를 확인할 수 있다.

~~~powershell
Get-Command gcc,clang,cmake,ninja,make,openocd,arm-none-eabi-gcc,python,git -ErrorAction SilentlyContinue | Select-Object Name,Source
wsl --status
~~~

이 프로젝트는 Linux/POSIX pthread를 사용한다. WSL에서 host C 빌드가 되더라도 PCIe/JTAG/USB 접근이 자동 제공되는 것은 아니다.

## CMakeLists.txt 해석

- project: 언어를 C로 지정.
- CMAKE_C_STANDARD 11: stdatomic.h 등 C11 기능 선택.
- find_package(Threads REQUIRED): pthread 지원 탐색.
- add_executable: 소스와 실행 파일 target 선언.
- target_link_libraries / target_compile_options / target_link_options: target별 옵션.
- enable_testing / add_test: 정상, 오류 검출, 동시성 시험 등록.
- TIMEOUT: 호스트 시험 실행 시간 제한.

CMake cache는 compiler, generator 및 library 탐색과 관련된 상태를 보유한다. GCC에서 Clang으로 바꾸거나 Ninja에서 Make로 바꿀 때 동일 build directory를 계속 쓰지 않는다.

## GCC + Ninja + CTest 직접 실행

~~~bash
cmake -S . -B manual-gcc -G Ninja \
  -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Debug \
  -DLAB_INSTRUMENT=gcccov -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build manual-gcc --parallel 2 --verbose
ctest --test-dir manual-gcc --output-on-failure \
  --output-junit "$PWD/manual-gcc/junit.xml"
~~~

-S는 소스 위치, -B는 build tree, -G는 generator, -D는 cache 변수이다. --verbose는 실제 compiler/linker 명령을 보여준다. compile_commands.json은 translation unit별 compilation command를 기록한다. 빌드 성공이 실행 성공을 뜻하지 않아 CTest가 별도 단계이다.

~~~bash
ninja -C manual-gcc -t targets
ninja -C manual-gcc -n
ctest --test-dir manual-gcc -N
~~~

-n의 dry run과 -N의 test 목록 표시는 실제 실행 결과가 아니다. 위 보조 명령은 추가 예시다.

## Clang + Make + LLVM coverage

~~~bash
cmake -S . -B manual-clang -G "Unix Makefiles" \
  -DCMAKE_C_COMPILER=clang -DCMAKE_BUILD_TYPE=Debug \
  -DLAB_INSTRUMENT=llvmcov
cmake --build manual-clang --parallel 2
LLVM_PROFILE_FILE="$PWD/manual-clang/%p.profraw" \
  ctest --test-dir manual-clang --output-on-failure \
  --output-junit "$PWD/manual-clang/junit.xml"
~~~

%p는 프로세스 ID에 따라 profile 파일을 분리한다. LLVM coverage는 raw profile → llvm-profdata merge → llvm-cov report/export로 연결한다. 자세한 명령은 02장에 있다.

## 문제 해결

| 증상 | 첫 확인 | 다음 조치 |
| --- | --- | --- |
| command not found | command -v, PATH | 정확한 패키지/설치 위치 |
| compiler identification 실패 | configure log | compiler/target/sysroot/library |
| undefined reference | 링크 명령, nm | 빠진 object/library, ABI |
| multiple definition | nm, map | 중복 정의와 source 등록 |
| generator mismatch | CMakeCache.txt | 새 build directory |
| no tests found | ctest -N, add_test | 등록/실행 위치 |
| profiling mismatch | compiler/coverage tool version | 호환 버전의 profile reader |
| cross object 실행 오류 | file/readelf -h | host ISA와 target ISA 구분 |

공식 문서: [CMake generators](https://cmake.org/cmake/help/latest/manual/cmake-generators.7.html), [CTest](https://cmake.org/cmake/help/latest/manual/ctest.1.html), [GCC](https://gcc.gnu.org/onlinedocs/), [Clang](https://clang.llvm.org/docs/), [Cross Compilation](https://clang.llvm.org/docs/CrossCompilation.html), [Ninja](https://ninja-build.org/).

실제 배치는 [검증 결과](05-verified-results.md)를 참고한다. 설치 예시는 사용자 시스템에서 실행하지 않았다.
