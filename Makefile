# Sales Funnel Analysis Engine - Makefile
# Common development tasks and commands

.PHONY: help setup install test lint format clean data train evaluate deploy health

# Default target
help:
	@echo "Sales Funnel Analysis Engine - Available Commands"
	@echo "================================================"
	@echo ""
	@echo "Setup & Installation:"
	@echo "  setup     - Initialize development environment"
	@echo "  install   - Install dependencies"
	@echo "  clean     - Clean build artifacts and temporary files"
	@echo ""
	@echo "Development:"
	@echo "  test      - Run all tests"
	@echo "  lint      - Run code linting"
	@echo "  format    - Format code with black"
	@echo "  data      - Generate sample data"
	@echo ""
	@echo "Machine Learning:"
	@echo "  train     - Train the model"
	@echo "  evaluate  - Evaluate model performance"
	@echo ""
	@echo "Operations:"
	@echo "  health    - Check system health"
	@echo "  deploy    - Deploy to production"
	@echo ""

# Setup and installation
setup:
	@echo "🚀 Setting up development environment..."
	python scripts/setup_environment.py

install:
	@echo "📦 Installing dependencies..."
	pip install -r requirements.txt

clean:
	@echo "🧹 Cleaning build artifacts..."
	rm -rf build/
	rm -rf temp/
	rm -rf logs/*.log
	rm -rf reports/*.png
	rm -rf reports/*.json
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.pyd" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +

# Development tasks
test:
	@echo "🧪 Running tests..."
	python -m pytest tests/ -v --cov=src --cov-report=html --cov-report=term

test-basic:
	@echo "🧪 Running basic tests..."
	python -m pytest tests/test_basic.py -v

test-integration:
	@echo "🧪 Running integration tests..."
	python -m pytest tests/test_integration.py -v

lint:
	@echo "🔍 Running code linting..."
	flake8 src/ tests/ --max-line-length=100 --ignore=E501,W503
	bandit -r src/ -f json -o reports/security_scan.json

format:
	@echo "🎨 Formatting code..."
	black src/ tests/ --line-length=100
	isort src/ tests/

format-check:
	@echo "🔍 Checking code formatting..."
	black --check src/ tests/ --line-length=100
	isort --check-only src/ tests/

# Data management
data:
	@echo "📊 Generating sample data..."
	python data/generate_sample_data.py --num-leads 10000

data-small:
	@echo "📊 Generating small sample dataset..."
	python data/generate_sample_data.py --num-leads 1000

# Machine learning tasks
train:
	@echo "🤖 Training model..."
	python training/train_xgb.py --data data/processed/train_data.parquet

train-custom:
	@echo "🤖 Training model with custom parameters..."
	python training/train_xgb.py --data data/processed/train_data.parquet --max_depth 8 --n_estimators 500

evaluate:
	@echo "📈 Evaluating model performance..."
	python training/evaluate_model.py --data data/processed/test_data.parquet --output reports

# Operations
health:
	@echo "🏥 Checking system health..."
	python src/health_check.py

deploy:
	@echo "🚀 Deploying to production..."
	bash deploy/package_lambda.sh

# Docker commands
docker-build:
	@echo "🐳 Building Docker image..."
	docker build -t sales-funnel-engine .

docker-run:
	@echo "🐳 Running Docker container..."
	docker run -p 8000:8000 sales-funnel-engine

docker-compose-up:
	@echo "🐳 Starting services with Docker Compose..."
	docker-compose up -d

docker-compose-down:
	@echo "🐳 Stopping services..."
	docker-compose down

# Monitoring
monitor:
	@echo "📊 Starting monitoring services..."
	docker-compose -f monitoring/docker-compose.yml up -d

# Database
db-setup:
	@echo "🗄️ Setting up database..."
	psql -h localhost -U postgres -d project_db -f database/schema.sql

# CI/CD
ci-test:
	@echo "🔄 Running CI tests..."
	python -m pytest tests/ --cov=src --cov-report=xml
	flake8 src/ tests/ --max-line-length=100
	black --check src/ tests/ --line-length=100

# Documentation
docs:
	@echo "📚 Generating documentation..."
	python -c "import pdoc; pdoc.render('src', output_dir='docs/api')"

# Quick start
quick-start: setup data train evaluate health
	@echo "🎉 Quick start completed!"
	@echo "System is ready for development."

# Development workflow
dev: format lint test
	@echo "✅ Development checks completed!"

# Production preparation
prod-prep: clean test lint format
	@echo "✅ Production preparation completed!"
