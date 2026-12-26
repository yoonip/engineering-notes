SV_DEMOS := saturate lanes packet population tristate matcher pipeline parallel gray priority
SV_CHECKS := modports reorder polymorphism workers constrained
VCS ?= vcs

.PHONY: sv-examples sv-advanced $(addprefix sv-,$(SV_DEMOS))
sv-examples: $(addprefix sv-,$(SV_DEMOS))

$(addprefix sv-,$(SV_DEMOS)): sv-%: systemverilog/rtl/%.sv | build
	$(IV) $(IVFLAGS) -s tb_$* -o build/sv_$*.vvp $<
	$(VVP) build/sv_$*.vvp

sv-advanced: | build
	@set -euo pipefail; \
	command -v "$(VCS)" >/dev/null || { echo "VCS executable missing" >&2; exit 2; }; \
	dir=$$(mktemp -d build/sv-advanced.XXXXXX); \
	echo "RUN_DIR=$$dir"; \
	root=$$PWD; \
	for name in $(SV_CHECKS); do \
	  (mkdir "$$dir/$$name" && cd "$$dir/$$name" || exit 1; \
	   "$(VCS)" -full64 -sverilog -top "tb_$$name" -o simv \
	     "$$root/systemverilog/verification/$$name.sv" 2>&1 | tee compile.log; \
	   timeout 120s ./simv "+ntb_random_seed=$(SEED)" 2>&1 | tee run.log; \
	   grep -q "^PASS $$name " run.log); \
	done
