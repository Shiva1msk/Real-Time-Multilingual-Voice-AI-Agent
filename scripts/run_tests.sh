#!/bin/bash
# Run tests with coverage

set -e

echo "=== Running Tests ==="
echo ""

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Run pytest with coverage
pytest tests/ \
    --cov=src \
    --cov-report=html \
    --cov-report=term \
    -v

echo ""
echo "Coverage report generated in htmlcov/index.html"
