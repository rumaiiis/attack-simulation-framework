.PHONY: test lint clean install

install:
	pip install -r requirements.txt

test:
	python -m pytest tests/ -v

lint:
	flake8 src/ tests/ --max-line-length=120
	mypy src/ --ignore-missing-imports

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
	rm -rf .pytest_cache .mypy_cache htmlcov .coverage
