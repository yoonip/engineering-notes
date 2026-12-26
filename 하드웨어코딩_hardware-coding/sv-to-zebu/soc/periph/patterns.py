"""SV 단독 실습에서 회로만 골라냅니다. 소스 파일을 수정하지 않습니다."""
from pathlib import Path
import re

# 이 스크립트를 다른 폴더에서 호출해도 항상 같은 프로젝트 루트를 사용합니다.
root = Path(__file__).resolve().parents[1]
source = root.parent / "systemverilog" / "rtl"
out = root / "build" / "io_patterns.sv"
# 파일 순서를 고정해 시뮬레이션과 합성 입력을 정확하게 비교할 수 있습니다.
blocks = {"gray": "gray_codec", "lanes": "lane_pack", "matcher": "detect101",
          "pipeline": "mul_bias", "population": "popcount",
          "priority": "priority_low", "saturate": "sat8"}
lines = ["`timescale 1ns/1ps", "`default_nettype none"]
for name, mod in blocks.items():
    text = (source / (name + ".sv")).read_text(encoding="utf8")
    # 테스트벤치의 지연문과 종료 명령을 하드웨어 파일에서 분리합니다.
    matches = re.findall(r"^module\s+" + mod + r"\b.*?^endmodule\b", text, re.M | re.S)
    if len(matches) != 1:
        raise ValueError(f"{name}.sv must contain exactly one {mod} design module")
    rtl = matches[0]
    if mod == "detect101":
        # 단독 시험은 매 클록마다 입력이 있습니다. 여기서는 쓰기 승인 에지만 샘플입니다.
        for before, after in [
            ("clk,rst,bit_in", "clk,rst,ce,bit_in"),
            ("    else begin\n      state<=next_state;", "    else if (ce) begin\n      state<=next_state;")
        ]:
            if rtl.count(before) != 1:
                raise ValueError("Review detect101 enable insertion after editing matcher.sv")
            rtl = rtl.replace(before, after)
    lines.extend(["// systemverilog/rtl/" + name + ".sv", rtl])
lines.append("`default_nettype wire")
out.parent.mkdir(exist_ok=True)
# 중간 산출물은 언제든 다시 만들 수 있도록 build 안으로만 보냅니다.
out.write_bytes(("\n".join(lines) + "\n").encode("utf8"))
