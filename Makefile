PYTHON ?= python3

.PHONY: help lint validate-example tree

help:
	@echo "Targets:"
	@echo "  make lint             - compile Python helpers and syntax-check shell helpers"
	@echo "  make validate-example - validate the synthetic example profile"
	@echo "  make tree             - print the repository layout"

lint:
	$(PYTHON) -m compileall -q scripts
	bash -n scripts/fw_extract.sh scripts/qemu_user.sh scripts/port_forward.sh

validate-example:
	$(PYTHON) scripts/validate_profile.py examples/example-target/target.json

tree:
	@find . -maxdepth 3 -not -path './.git/*' -not -path './__pycache__/*' | sort
