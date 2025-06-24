#!/bin/bash

# Smart dependency installer for CI/CD environments
# This script tries multiple approaches to resolve dependency conflicts

set -e

echo "=== Smart Dependency Installation ==="

# Function to try installing with different strategies
install_with_fallback() {
    echo "Strategy 1: Installing with original requirements.txt..."
    if pip install -r requirements.txt; then
        echo "✓ Original requirements installed successfully"
        return 0
    fi
    
    echo "✗ Original requirements failed, trying pinned versions..."
    if [ -f "requirements-pinned.txt" ]; then
        if pip install -r requirements-pinned.txt; then
            echo "✓ Pinned requirements installed successfully"
            return 0
        fi
    fi
    
    echo "✗ Pinned requirements failed, trying minimal core dependencies..."
    pip install --no-deps langgraph==0.0.8 || true
    pip install langchain-core langchain flask flask-cors python-dotenv
    
    echo "Installing remaining dependencies individually..."
    while IFS= read -r requirement; do
        if [[ ! $requirement =~ ^#.* ]] && [[ ! -z "$requirement" ]]; then
            echo "Installing: $requirement"
            pip install "$requirement" || echo "Warning: Failed to install $requirement"
        fi
    done < requirements.txt
}

# Upgrade pip first
echo "Upgrading pip and build tools..."
pip install --upgrade pip wheel setuptools

# Try the installation strategies
install_with_fallback

# Verify critical packages
echo ""
echo "=== Verifying Critical Packages ==="
python -c "
critical_packages = [
    'langgraph', 'langchain_core', 'langchain', 'flask', 
    'python_dotenv', 'sqlalchemy', 'openai'
]

failed_packages = []
for package in critical_packages:
    try:
        __import__(package.replace('-', '_'))
        print(f'✓ {package}')
    except ImportError:
        print(f'✗ {package}')
        failed_packages.append(package)

if failed_packages:
    print(f'Failed to import: {failed_packages}')
    exit(1)
else:
    print('All critical packages imported successfully!')
"

echo "=== Installation Complete ==="
