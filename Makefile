PYTHON ?= python
UVICORN_APP ?= src.api.main:app

.PHONY: install-backend run-api run-frontend validate clean marts eda train predict test lint format

install-backend:
	$(PYTHON) -m pip install -r requirements.txt

run-api:
	$(PYTHON) -m uvicorn $(UVICORN_APP) --reload

run-frontend:
	cd frontend && npm run dev

validate:
	$(PYTHON) -m src.data.validate

clean:
	$(PYTHON) -m src.data.clean

marts:
	$(PYTHON) -m src.data.build_marts

eda:
	$(PYTHON) -m src.eda.report

train:
	$(PYTHON) -m src.models.train

predict:
	$(PYTHON) -m src.models.predict

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .

format:
	$(PYTHON) -m ruff format .
