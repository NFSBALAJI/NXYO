#!/bin/bash
# Interactive Database Test Runner
# This script runs the interactive database workflow test

set -e  # Exit on any error

echo "🚀 Starting Interactive Database Test..."

# Check if we're in the right directory
if [ ! -f "interactive_db_test.py" ]; then
    echo "❌ Error: interactive_db_test.py not found in current directory"
    echo "Please run this script from the nyxo-backend directory"
    exit 1
fi

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: python3 not found"
    echo "Please install Python 3 or make sure it's in your PATH"
    exit 1
fi

# Make the Python script executable
chmod +x interactive_db_test.py

# Check if we're in a proper terminal
if [ ! -t 0 ]; then
    echo "❌ Error: This script requires an interactive terminal"
    echo "Please run it directly in your terminal, not through pipes or redirects"
    exit 1
fi

echo "✅ Environment checks passed"
echo "📱 Launching interactive test..."
echo ""

# Run the interactive test with proper terminal handling
exec python3 interactive_db_test.py