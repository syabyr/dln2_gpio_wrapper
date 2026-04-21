.PHONY: help install install-dev test lint format clean build

help:  ## Show available targets
	@echo "Available targets:"
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage:\n  make \033[36m<target>\033[0m\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

install:  ## Install package
	pip install .

install-dev:  ## Install package in editable mode with dev extras
	pip install -e ".[dev]"

test:  ## Run tests
	pytest tests/ -v --cov=dln2_gpio_wrapper --cov-report=term

lint:  ## Run lint checks
	flake8 dln2_gpio_wrapper/
	mypy dln2_gpio_wrapper/

format:  ## Format sources with black
	black dln2_gpio_wrapper/ tests/

clean:  ## Remove generated files
	rm -rf build/ dist/ *.egg-info/ .pytest_cache/ .mypy_cache/ htmlcov/ .coverage
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -name "*.pyc" -delete

build:  ## Build wheel and source distribution
	python -m build
