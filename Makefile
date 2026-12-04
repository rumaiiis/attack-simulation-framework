.PHONY: install dev test lint format typecheck clean demo-server demo-agent report docs docs-deploy

install:
	pip install -r requirements.txt
	pip install -e .

dev:
	pip install -r requirements-dev.txt
	pip install -e ".[dev]"
	pre-commit install

test:
	pytest --cov=attack_sim --cov-report=term-missing tests/

lint:
	ruff check src/ tests/

format:
	ruff format src/ tests/

typecheck:
	mypy src/attack_sim/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov dist build *.egg-info

demo-server:
	python -m attack_sim.server.app --demo

demo-agent:
	python -m attack_sim.agent.agent --demo

report:
	python -m attack_sim.server.reporter

docs:
	mkdocs serve

docs-deploy:
	mkdocs gh-deploy --force

docker:
	docker build -t rumaiiis/attack-simulation-framework .
