#!/bin/bash

# Oracle Query Runner Script
# This script activates the virtual environment and runs the interactive Oracle query runner

set -e

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Change to the script directory
cd "$SCRIPT_DIR"

echo "=== Oracle Query Runner ==="
echo "Activating virtual environment..."

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Please run 'python -m venv .venv' first."
    exit 1
fi

# Activate virtual environment
source .venv/bin/activate

echo "✅ Virtual environment activated"
echo "Starting Oracle Query Runner..."
echo ""

# Run the Oracle query runner
python scripts/oracle_query_runner.py 