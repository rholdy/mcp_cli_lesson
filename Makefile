.PHONY: cli mcp compare

PYTHON := python3
VENV := .venv
PIP := $(VENV)/bin/python -m pip

$(VENV)/bin/python:
	$(PYTHON) -m venv $(VENV)

cli: $(VENV)/bin/python
	$(PIP) install requests

mcp: $(VENV)/bin/python
	$(PIP) install requests "mcp[cli]"

compare: $(VENV)/bin/python
	$(PIP) install requests "mcp[cli]" tiktoken
	$(VENV)/bin/python compare/compare.py
