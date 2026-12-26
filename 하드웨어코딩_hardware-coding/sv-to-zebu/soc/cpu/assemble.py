"""부트 진단을 기계어 ROM과 예상 MMIO 순서표로 변환합니다. 외부 컴파일러는 필요하지 않습니다."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent


def signed(value, width):
    # 범위를 먼저 확인합니다. 무조건 잘라 버리면 긴 분기가 엉뚱한 주소를 가리킵니다.
    if not -(1 << (width - 1)) <= value < (1 << (width - 1)):
        raise ValueError((value, width))
    return value & ((1 << width) - 1)


def encode(pc, name, d, a, b, labels):
    # 호출부의 필드 순서는 어셈블리 표기와 같습니다. d는 SW의 데이터, 분기의 첫 레지스터이기도 합니다.
    if name == 'LUI':
        if not 0 <= a < (1 << 20):
            raise ValueError(a)
        return (a << 12) | (d << 7) | 0x37
    if name in ('ADDI', 'ANDI', 'LW'):
        funct, opcode = {'ADDI': (0, 0x13), 'ANDI': (7, 0x13), 'LW': (2, 0x03)}[name]
        return (signed(b, 12) << 20) | (a << 15) | (funct << 12) | (d << 7) | opcode
    if name == 'SW':
        u = signed(b, 12)
        return ((u >> 5) << 25) | (d << 20) | (a << 15) | (2 << 12) | ((u & 31) << 7) | 0x23
    if name in ('BEQ', 'BNE'):
        u = signed(labels[b] - pc, 13)
        if u & 3:
            raise ValueError('분기 대상은 워드 경계에 있어야 합니다.')
        return (((u >> 12) << 31) | (((u >> 5) & 63) << 25) | (a << 20) |
                (d << 15) | (int(name == 'BNE') << 12) | (((u >> 1) & 15) << 8) |
                (((u >> 11) & 1) << 7) | 0x63)
    return {'EBREAK': 0x00100073, 'ILLEGAL': 0}[name]


class Program:
    def __init__(self):
        self.code = []  # 1차 순회에서는 라벨 이름을 남겨 전방 분기를 허용합니다.
        self.labels = {}
        self.trace = ['op,addr,data,pc']
        self.page = None

    def emit(self, why, name, d=0, a=0, b=0):
        self.code.append((name, d, a, b, why))

    def label(self, name):
        if name in self.labels:
            raise ValueError(name)
        self.labels[name] = 4 * len(self.code)

    def li(self, reg, value, why):
        # 하위 12비트를 부호 있는 값으로 쓸 수 있도록 상위 20비트를 반올림합니다.
        if not 0 <= value <= 0xffffffff:
            raise ValueError(value)
        low = (value & 0xfff) - (0x1000 if value & 0x800 else 0)
        high = ((value - low) >> 12) & 0xfffff
        if high:
            self.emit(why + ' 상위 부분을 먼저 준비합니다.', 'LUI', reg, high)
        self.emit(why + ' 하위 부분까지 확정합니다.', 'ADDI', reg, reg if high else 0, low)

    def io(self, op, addr, value, purpose):
        if addr & 3 or not 0 <= addr <= 0xffffffff or op not in ('W', 'R', 'P'):
            raise ValueError((op, addr))
        page, off = divmod(addr, 4096)
        if self.page != page:
            self.emit(f'0x{page:05x}000 페이지를 선택합니다.', 'LUI', 1, page)
            self.page = page
        self.li(2 if op == 'W' else 4, value, '쓰기값입니다.' if op == 'W' else '비교 기준입니다.')
        if op == 'P':
            tag = f'poll_{len(self.trace)}'
            self.emit('응답까지 완료한 폴링을 최대 2,047회로 제한합니다.', 'ADDI', 6, 0, 2047)
            self.label(tag)
        self.trace.append(f'{op},{addr:08x},{value:08x},{len(self.code)*4:08x}')
        if op == 'W':
            self.emit(purpose, 'SW', 2, 1, off)
            return
        self.emit(purpose, 'LW', 3, 1, off)
        if op == 'R':
            self.emit('읽은 값이 기대값과 다르면 실패 주소에 멈춥니다.', 'BNE', 3, 4, 'fail')
            return
        if addr == 0x3004:
            self.emit('작업 실패 비트는 진행 상태와 분리해서 검사합니다.', 'ANDI', 5, 3, 4)
            self.emit('오류를 이미 알았다면 더 기다리지 않습니다.', 'BNE', 5, 0, 'fail')
        self.emit('정확한 상태가 되면 다음 진단으로 넘어갑니다.', 'BEQ', 3, 4, tag + '_ok')
        self.emit('응답을 받은 뒤에만 남은 허용 횟수를 줄입니다.', 'ADDI', 6, 6, -1)
        self.emit('예산이 남으면 같은 상태 레지스터를 다시 읽습니다.', 'BNE', 6, 0, tag)
        self.emit('예산을 모두 썼으므로 정상 완료로 오인하지 않습니다.', 'BEQ', 0, 0, 'fail')
        self.label(tag + '_ok')

    def render(self):
        out = [
            "`timescale 1ns/1ps // 이 ROM은 assemble.py가 생성합니다.",
            "`default_nettype none // 명령어 배선의 오탈자를 검출합니다.",
            "module boot_rom(input wire [31:0] pc, output logic [31:0] insn); // PC는 바이트 주소입니다.",
            "    always @* begin // 이번 설계에서는 명령을 같은 주기에 읽습니다.",
            "        case (pc) // 상위 비트를 버리면 범위 밖 주소가 처음으로 감길 수 있습니다."
        ]
        for index, (name, d, a, b, why) in enumerate(self.code):
            pc = 4 * index
            word = encode(pc, name, d, a, b, self.labels)
            if name in ('BEQ', 'BNE'):
                args = f'x{d},x{a},0x{self.labels[b]:04x}'
            elif name in ('LW', 'SW'):
                args = f'x{d},{b}(x{a})'
            elif name == 'LUI':
                args = f'x{d},0x{a:x}'
            elif name in ('ADDI', 'ANDI'):
                args = f'x{d},x{a},{b}'
            else:
                args = ''
            out.append(f"            32'h{pc:08x}: insn=32'h{word:08x}; // {name} {args}  {why}")
        out.extend([
            "            default: insn=32'h00000000; // 범위 밖 실행은 미지원 명령으로 실패시킵니다.",
            "        endcase // 모든 PC에 값을 주므로 저장 소자가 필요하지 않습니다.",
            "    end // 명령 포트는 절대 MMIO를 기다리지 않습니다.",
            "endmodule // 데이터 장치와 독립된 명령 ROM입니다.",
            "`default_nettype wire // 다음 소스에서 사용할 기본값을 복구합니다."
        ])
        return {'boot_rom.sv': '\n'.join(out) + '\n', 'transactions.csv': '\n'.join(self.trace) + '\n'}


def boot():
    p = Program()
    io = p.io
    for page, value, name in [(0x1000, 0x123, 'APB'), (0x1100, 0x456, 'AXI4-Lite')]:
        io('W', page + 4, value, name + '의 임시 레지스터에 서로 다른 값을 기록합니다.')
        io('R', page + 4, value, name + ' 쓰기가 반영된 뒤에 읽습니다.')
        io('R', page + 8, 0x53495001, name + '의 읽기 전용 식별자를 확인합니다.')
    io('W', 0x1200, 0x67a, '초깃값이 없는 RAM에 알려진 값을 먼저 저장합니다.')
    io('R', 0x1200, 0x67a, '동기 RAM의 읽기 지연 뒤에 비교합니다.')
    io('W', 0x1300, 0x17f, '127과 1을 더해 양의 포화를 유도합니다.')
    io('R', 0x1300, 0x17f, '결과 127과 포화 표시를 함께 확인합니다.')
    io('W', 0x1304, 0x45, '빈 FIFO에 한 바이트를 넣습니다.')
    io('R', 0x1304, 0x45, '읽기 한 번에 한 항목을 꺼냅니다.')
    io('W', 0x1308, 3, 'PWM 듀티 요청을 세 칸으로 설정합니다.')
    io('R', 0x1308, 3, '요청값을 확인합니다. 실제 펄스 폭은 외부에서 측정합니다.')
    io('W', 0x130c, 1, '주기 펄스 발생기를 시작합니다.')
    io('R', 0x130c, 1, '활성화 설정이 유지되는지 읽습니다.')
    io('W', 0x1310, 0x55, 'UART로 교번하는 비트열을 전송합니다.')
    io('R', 0x1310, 0x55, '직렬 루프백 수신을 기다립니다.')
    io('W', 0x1314, 0x3c, 'SPI로 앞뒤에 0이 있는 패턴을 전송합니다.')
    io('R', 0x1314, 0x3c, '수신한 한 바이트의 위치를 검사합니다.')
    for i, bit in enumerate((1, 0, 1)):
        io('W', 0x131c, bit, f'101 검출기에 {i+1}번째 비트를 입력합니다.')
    io('R', 0x131c, 1, '세 번째 입력까지의 검출 결과를 확인합니다.')
    io('W', 0x1320, 0x123, '곱셈과 바이어스 입력을 한 워드에 넣습니다.')
    io('R', 0x1320, 7, '파이프라인의 3×2+1 결과를 확인합니다.')
    io('W', 0x1324, 0x555, '논리 연산기의 입력을 고정합니다.')
    io('W', 0x1328, 5, '0번과 2번 바이트를 선택합니다.')
    io('R', 0x1328, 5, '레인 마스크 저장을 확인합니다.')
    io('R', 0x132c, 0x55, '두 레인을 모은 결과에서 비선택 영역도 확인합니다.')
    io('R', 0x1330, 4, '하위 여덟 비트의 1을 셉니다.')
    io('R', 0x1334, 1, '낮은 순번이 먼저 승인되는지 확인합니다.')
    io('R', 0x1338, 7, '이진수 5를 Gray 코드로 바꿉니다.')
    io('R', 0x133c, 5, '역변환으로 원래 값을 복원합니다.')
    io('W', 0x2000, 0x234, 'ECC 전체 워드를 낮은 값으로 초기화합니다.')
    io('W', 0x2004, 0x345, '높은 절반만 교체합니다.')
    io('R', 0x2000, 0x234, '부분 쓰기가 낮은 절반을 훼손하지 않았는지 확인합니다.')
    io('R', 0x2004, 0x345, '높은 절반이 교체됐는지 확인합니다.')
    io('P', 0x3014, 1, 'DMA 전력이 안정되고 접근이 허용될 때까지 기다립니다.')
    io('W', 0x3000, 1, '고정된 읽기 작업을 한 번 시작합니다.')
    io('P', 0x3004, 2, '진행 표시가 내려가고 완료만 남기를 기다립니다.')
    io('R', 0x3008, 0x2cb3, '필터를 통과한 데이터의 합계를 검사합니다.')
    io('R', 0x300c, 512, '누락과 중복을 찾기 위해 개수도 검사합니다.')
    io('W', 0x3010, 1, '결과를 확인한 뒤 절전을 요청합니다.')
    io('P', 0x3014, 2, '전력 제어기가 절전 상태에 도달하기를 기다립니다.')
    io('W', 0x3010, 0, '항상 켜진 제어부에서 복귀를 요청합니다.')
    io('P', 0x3014, 1, '재기동을 확인한 뒤에만 정상 종료합니다.')
    p.emit('진단이 모두 통과했으므로 실행을 멈춥니다.', 'EBREAK')
    p.label('fail')
    p.emit('비교 실패나 시간 초과를 trap으로 전달합니다.', 'ILLEGAL')
    return p


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true', help='명시한 경우에만 ROM과 순서표를 갱신합니다.')
    args = parser.parse_args()
    program = boot()
    for filename, content in program.render().items():
        file = HERE / filename
        if args.write:
            file.write_bytes(content.encode('utf-8'))
        elif file.read_text(encoding='utf-8') != content:
            raise SystemExit(f'Out of sync: {filename}. Review changes then run python3 cpu/assemble.py --write')
    print(f"ROM words={len(program.code)} MMIO={len(program.trace)-1} ebreak=0x{program.labels['fail']-4:04x} fail=0x{program.labels['fail']:04x}")
