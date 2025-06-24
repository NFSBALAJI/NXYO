#!/bin/bash

# Dependency Verification Script for Bitbucket Pipelines
# This script helps debug dependency issues in CI/CD

set -e

echo "=== Python Environment Information ==="
echo "Python version: $(python --version)"
echo "Python executable: $(which python)"
echo "Pip version: $(pip --version)"
echo "Pip executable: $(which pip)"

echo ""
echo "=== System Information ==="
echo "OS: $(uname -a)"
echo "Architecture: $(uname -m)"

echo ""
echo "=== Available Python versions ==="
ls -la /usr/bin/python* || true
ls -la /usr/local/bin/python* || true

echo ""
echo "=== Pip Configuration ==="
pip config list || true

echo ""
echo "=== Upgrading pip ==="
pip install --upgrade pip

echo ""
echo "=== Installing build dependencies ==="
pip install wheel setuptools build

echo ""
echo "=== Analyzing requirements.txt ==="
echo "Requirements file contents:"
cat requirements.txt

echo ""
echo "=== Checking individual problematic packages ==="
echo "Checking langgraph availability..."
pip search langgraph || pip index versions langgraph || true

echo ""
echo "=== Attempting to install requirements ==="
echo "Installing with verbose output..."
pip install -v -r requirements.txt

echo ""
echo "=== Verifying installation ==="
echo "Installed packages:"
pip list

echo ""
echo "=== Testing imports ==="
python -c "
try:
    import langgraph
    print('✓ langgraph imported successfully')
    print(f'  Version: {langgraph.__version__}')
except ImportError as e:
    print(f'✗ langgraph import failed: {e}')

try:
    import langchain_core
    print('✓ langchain_core imported successfully')
except ImportError as e:
    print(f'✗ langchain_core import failed: {e}')

try:
    import backend.workflow
    print('✓ backend.workflow imported successfully')
except ImportError as e:
    print(f'✗ backend.workflow import failed: {e}')

try:
    from api.main import app
    print('✓ Flask app imported successfully')
except ImportError as e:
    print(f'✗ Flask app import failed: {e}')
"

echo ""
echo "=== Verification Complete ==="
