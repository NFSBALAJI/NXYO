# Nyxo Backend Packaging

This directory contains packaging scripts to prepare the Nyxo Backend for deployment across different environments.

## Available Packaging Scripts

### 1. Shell Script (`package.sh`)
Full-featured Bash script for Linux/macOS environments.

### 2. Python Script (`package.py`) 
Cross-platform Python script that works on Windows, Linux, and macOS.

## Quick Start

### Using Shell Script (Recommended for Linux/macOS)

```bash
# Basic tar package
./package.sh

# Create all package types with clean build
./package.sh -t all -c

# Create Docker image
./package.sh -t docker

# Create specific version
./package.sh -t tar -v 2.0.0

# Show help
./package.sh -h
```

### Using Python Script (Cross-platform)

```bash 
# Basic tar package
python3 package.py

# Create all package types
python3 package.py -t all

# Create wheel package
python3 package.py -t wheel

# Clean build and create package
python3 package.py -c

# Show help
python3 package.py -h
```

## Package Types

### 1. TAR Package (`-t tar`)
- **Output**: `dist/nyxo-backend-{version}.tar.gz`
- **Contents**: Complete source code with deployment scripts
- **Use Case**: Manual deployment on servers
- **Includes**:
  - Source code (backend/, api/)
  - Dependencies (requirements.txt)
  - Deployment scripts (run.sh, install.sh, run.py)
  - Systemd service file
  - Deployment documentation

### 2. Wheel Package (`-t wheel`) 
- **Output**: `dist/nyxo_backend-{version}-py3-none-any.whl`
- **Contents**: Python package for pip installation
- **Use Case**: Installation via pip
- **Installation**: `pip install nyxo_backend-{version}-py3-none-any.whl`

### 3. Docker Image (`-t docker`)
- **Output**: 
  - Docker image: `nyxo-backend:{version}`
  - Exported tar: `dist/nyxo-backend-{version}-docker.tar.gz`
- **Use Case**: Container deployment
- **Usage**: `docker load < nyxo-backend-{version}-docker.tar.gz`

### 4. All Packages (`-t all`)
Creates all package types above.

## Package Contents

Each package includes:

```
nyxo-backend-{version}/
├── backend/              # Core backend code
├── api/                  # Flask API code  
├── certs/               # SSL certificates (if present)
├── requirements.txt     # Python dependencies
├── setup.py            # Python package setup
├── env.example         # Environment template
├── README.md           # Original README
├── run.sh              # Shell run script
├── run.py              # Python run script  
├── install.sh          # System install script
├── nyxo-backend.service # Systemd service file
└── DEPLOYMENT.md       # Deployment guide
```

## Deployment Options

### 1. Manual Deployment

```bash
# Extract package
tar -xzf nyxo-backend-1.0.0.tar.gz  
cd nyxo-backend-1.0.0

# Install system dependencies
./install.sh

# Configure environment
cp env.example .env
# Edit .env with your values

# Start application
./run.sh
```

### 2. Python-based Deployment

```bash
# Extract and run (handles venv automatically)
tar -xzf nyxo-backend-1.0.0.tar.gz
cd nyxo-backend-1.0.0
python3 run.py
```

### 3. Systemd Service (Production)

```bash
# Copy to system location
sudo cp -r nyxo-backend-1.0.0 /opt/nyxo-backend

# Install service
sudo cp /opt/nyxo-backend/nyxo-backend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable nyxo-backend
sudo systemctl start nyxo-backend
```

### 4. Docker Deployment

```bash
# Load image
docker load < nyxo-backend-1.0.0-docker.tar.gz

# Run container
docker run -d -p 8000:8000 \
  --env-file .env \
  --name nyxo-backend \
  nyxo-backend:1.0.0
```

## Configuration

### Required Environment Variables

Create `.env` file with:

```env
# Flask Configuration
FLASK_ENV=production
FLASK_DEBUG=false

# JWT Configuration
JWT_SECRET=your_secret_key_here

# Database
DATABASE_URL=sqlite:///data/nyxo.db

# API Keys
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key
TAVILY_API_KEY=your_tavily_api_key
```

## Command Line Options

### Shell Script Options

```
-t, --type TYPE     Package type: tar, docker, wheel, or all (default: tar)
-o, --output DIR    Output directory (default: dist)
-v, --version VER   Package version (default: 1.0.0)
-c, --clean         Clean build directories before packaging
-h, --help          Show help message
```

### Python Script Options

```
-t, --type {tar,wheel,all}  Package type (default: tar)
-v, --version VERSION       Package version (default: 1.0.0)  
-o, --output OUTPUT         Output directory (default: dist)
-c, --clean                Clean build directories
```

## Examples

```bash
# Development build
./package.sh -c

# Production release  
./package.sh -t all -v 2.1.0 -c

# Docker only
./package.sh -t docker -v latest

# Custom output location
./package.py -t tar -o /tmp/releases -v 1.5.0

# Clean build with all packages
python3 package.py -t all -c -v 3.0.0
```

## Requirements

### For Shell Script:
- Bash shell
- Python 3.8+
- Docker (for Docker packaging)

### For Python Script:
- Python 3.8+
- setuptools (for wheel packaging)

## Troubleshooting

### Common Issues:

1. **Permission denied**: Make scripts executable with `chmod +x`
2. **Missing requirements.txt**: Ensure file exists in root directory
3. **Docker not found**: Install Docker for Docker packaging
4. **Python version**: Ensure Python 3.8+ is installed

### Package Validation:

```bash
# Test tar package
tar -tzf dist/nyxo-backend-1.0.0.tar.gz | head -20

# Test wheel package  
python3 -m zipfile -l dist/nyxo_backend-1.0.0-py3-none-any.whl

# Test Docker image
docker images nyxo-backend
```

## CI/CD Integration

### GitHub Actions Example:

```yaml
- name: Package Application
  run: |
    cd nyxo-backend
    ./package.sh -t all -v ${{ github.ref_name }} -c
    
- name: Upload Artifacts
  uses: actions/upload-artifact@v3
  with:
    name: nyxo-backend-packages
    path: nyxo-backend/dist/
```

### Jenkins Pipeline Example:

```groovy
stage('Package') {
    steps {
        sh '''
            cd nyxo-backend
            ./package.sh -t all -v ${BUILD_NUMBER} -c
        '''
        
        archiveArtifacts artifacts: 'nyxo-backend/dist/*', fingerprint: true
    }
}
```

## Support

For packaging issues:
1. Check script permissions and Python version
2. Verify all required files are present
3. Review error messages in script output
4. Ensure sufficient disk space for packaging

---

*Last updated: $(date)*
