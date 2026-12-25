.PHONY: install data run synthetic test all
install:
	pip install -r requirements.txt
data:
	python scripts/make_data.py
run:
	python -m flowguard.pipeline
synthetic:
	python -m flowguard.pipeline --synthetic
test:
	python -m pytest -q
all: install test data run
