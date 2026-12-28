PYTHON ?= python

.PHONY: setup progress core ex1 ex2 ex3 demo

setup:
	$(PYTHON) -m pip install -e .

progress:
	$(PYTHON) -m lab.demo.progress

core:
	$(PYTHON) -m pytest tests/core

ex1:
	$(PYTHON) -m pytest tests/exercises/test_ex1_permissions.py

ex2:
	$(PYTHON) -m pytest tests/exercises/test_ex2_approvals.py

ex3:
	$(PYTHON) -m pytest tests/exercises/test_ex3_audit.py

demo:
	$(PYTHON) -m lab.demo.run
