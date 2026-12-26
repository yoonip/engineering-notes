# 먼저 상위 Makefile의 설계 목록을 생성합니다. VCS가 없는 공개 회귀와 분리합니다.
.PHONY: uvm uvm-negative
uvm: build/design.f dv/soc_uvm.sv dv/run.sh
	bash dv/run.sh normal

uvm-negative: build/design.f dv/soc_uvm.sv dv/run.sh
	bash dv/run.sh negative
