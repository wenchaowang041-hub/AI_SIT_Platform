PYTHON ?= python

.PHONY: test lint format compile

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check backend

format:
	$(PYTHON) -m ruff format backend

compile:
	$(PYTHON) -m compileall backend/app backend/tests backend/alembic
