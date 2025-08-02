#!/bin/bash
# Production Backend Server Runner
# Runs the backend server in production mode with logs to /home/ubuntu/bitbucket/nyxo-backend/logs

set -e  # Exit on error

LOG_DIR="/home/ubuntu/bitbucket/nyxo-backend/logs"
LOG_FILE="$LOG_DIR/server_$(date +%Y%m%d_%H%M%S).log"

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# Set environment variables for production
export ENV=production
export PYTHON_ENV=production

# Run the backend server (update the python file path if needed)
# No file watching, no reload
nohup python3 api/main.py \
    > "$LOG_FILE" 2>&1 &

PID=$!
echo "🚀 Backend server started in production mode (PID: $PID)"
echo "📄 Logs: $LOG_FILE"
