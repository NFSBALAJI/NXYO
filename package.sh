#!/bin/bash

# Nyxo Backend Packaging Script
# This script packages the nyxo-backend for deployment

set -e  # Exit on any error

# Configuration
PACKAGE_NAME="nyxo-backend"
VERSION="1.0.0"
BUILD_DIR="build"
DIST_DIR="dist"
PACKAGE_DIR="${DIST_DIR}/${PACKAGE_NAME}-${VERSION}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -t, --type TYPE     Package type: tar, wheel, or all (default: tar)"
    echo "  -o, --output DIR    Output directory (default: dist)"
    echo "  -v, --version VER   Package version (default: 1.0.0)"
    echo "  -c, --clean         Clean build directories before packaging"
    echo "  -h, --help          Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                          # Create tar package"
    echo "  $0 -t wheel                # Create wheel package"
    echo "  $0 -t all -c               # Create all packages with clean build"
    echo "  $0 -t tar -v 2.0.0         # Create tar with custom version"
}

# Parse command line arguments
PACKAGE_TYPE="tar"
CLEAN_BUILD=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -t|--type)
            PACKAGE_TYPE="$2"
            shift 2
            ;;
        -o|--output)
            DIST_DIR="$2"
            PACKAGE_DIR="${DIST_DIR}/${PACKAGE_NAME}-${VERSION}"
            shift 2
            ;;
        -v|--version)
            VERSION="$2"
            PACKAGE_DIR="${DIST_DIR}/${PACKAGE_NAME}-${VERSION}"
            shift 2
            ;;
        -c|--clean)
            CLEAN_BUILD=true
            shift
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Validate package type
case $PACKAGE_TYPE in
    tar|wheel|all)
        ;;
    *)
        log_error "Invalid package type: $PACKAGE_TYPE"
        log_error "Valid types: tar, wheel, all"
        exit 1
        ;;
esac

# Function to clean build directories
clean_build() {
    log_info "Cleaning build directories..."
    rm -rf "$BUILD_DIR" "$DIST_DIR"
    rm -rf "*.egg-info"
    rm -rf "__pycache__"
    find . -name "*.pyc" -delete
    find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
    log_success "Build directories cleaned"
}

# Function to check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Python is available
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 is not installed"
        exit 1
    fi
    
    # Check if pip is available
    if ! command -v pip3 &> /dev/null; then
        log_error "pip3 is not installed"
        exit 1
    fi
    
    # Check if required files exist
    if [[ ! -f "requirements.txt" ]]; then
        log_error "requirements.txt not found"
        exit 1
    fi
    
    if [[ ! -f "api/main.py" ]]; then
        log_error "api/main.py not found"
        exit 1
    fi
    
    if [[ ! -d "backend" ]]; then
        log_error "backend directory not found"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Function to create directory structure
create_structure() {
    log_info "Creating package structure..."
    mkdir -p "$PACKAGE_DIR"
    mkdir -p "$BUILD_DIR"
    log_success "Directory structure created"
}

# Function to copy source files
copy_source_files() {
    log_info "Copying source files..."
    
    # Copy Python source code directories
    if [[ -d "backend" ]]; then
        cp -r backend "$PACKAGE_DIR/"
    fi
    
    if [[ -d "api" ]]; then
        cp -r api "$PACKAGE_DIR/"
    fi
    
    # Copy configuration files
    if [[ -f "requirements.txt" ]]; then
        cp requirements.txt "$PACKAGE_DIR/"
    fi
    
    if [[ -f "setup.py" ]]; then
        cp setup.py "$PACKAGE_DIR/"
    fi
    
    # Copy certificates if they exist
    if [[ -d "certs" ]]; then
        log_info "Copying certificates..."
        cp -r certs "$PACKAGE_DIR/"
    fi
    
    # Copy environment example
    if [[ -f "env.example" ]]; then
        cp env.example "$PACKAGE_DIR/"
    fi
    
    # Copy README if it exists
    if [[ -f "README.md" ]]; then
        cp README.md "$PACKAGE_DIR/"
    fi
    
    # Copy Dockerfile if it exists
    if [[ -f "Dockerfile" ]]; then
        cp Dockerfile "$PACKAGE_DIR/"
    fi
    
    log_success "Source files copied"
}

# Function to create deployment scripts
create_deployment_scripts() {
    log_info "Creating deployment scripts..."
    
    # Create run script
    cat > "$PACKAGE_DIR/run.sh" << 'EOF'
#!/bin/bash

# Nyxo Backend Run Script
set -e

# Check if virtual environment exists
if [[ ! -d "venv" ]]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Set default environment variables if .env doesn't exist
if [[ ! -f ".env" ]]; then
    echo "Creating default .env file..."
    if [[ -f "env.example" ]]; then
        cp env.example .env
    else
        cat > .env << 'ENVEOF'
# Flask Configuration
FLASK_ENV=production
FLASK_DEBUG=false

# JWT Configuration
JWT_SECRET=your_secret_key_here

# Database Configuration
DATABASE_URL=sqlite:///data/nyxo.db

# API Keys (replace with actual values)
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key
TAVILY_API_KEY=your_tavily_api_key
ENVEOF
    fi
    echo "Please edit .env file with your actual configuration values"
fi

# Create data directory
mkdir -p data

# Run the Flask application
echo "Starting Nyxo Backend..."
python api/main.py
EOF

    # Make run script executable
    chmod +x "$PACKAGE_DIR/run.sh"
    
    # Create install script
    cat > "$PACKAGE_DIR/install.sh" << 'EOF'
#!/bin/bash

# Nyxo Backend Install Script
set -e

echo "Installing Nyxo Backend..."

# Check Python version
python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
required_version="3.9"

if [[ $(echo "$python_version $required_version" | awk '{print ($1 >= $2)}') -eq 0 ]]; then
    echo "Error: Python $required_version or higher is required. Found: $python_version"
    exit 1
fi

# Install system dependencies (Ubuntu/Debian)
if command -v apt-get &> /dev/null; then
    echo "Installing system dependencies..."
    sudo apt-get update
    sudo apt-get install -y python3-venv python3-pip build-essential
fi

# Install system dependencies (CentOS/RHEL)
if command -v yum &> /dev/null; then
    echo "Installing system dependencies..."
    sudo yum install -y python3-venv python3-pip gcc
fi

echo "Installation completed successfully!"
echo "Run ./run.sh to start the application"
EOF

    # Make install script executable
    chmod +x "$PACKAGE_DIR/install.sh"
    
    # Create systemd service file
    cat > "$PACKAGE_DIR/nyxo-backend.service" << EOF
[Unit]
Description=Nyxo Backend Service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/nyxo-backend
Environment=PATH=/opt/nyxo-backend/venv/bin
ExecStart=/opt/nyxo-backend/venv/bin/python api/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    log_success "Deployment scripts created"
}

# Function to create tar package
create_tar_package() {
    log_info "Creating tar package..."
    
    cd "$DIST_DIR"
    tar -czf "${PACKAGE_NAME}-${VERSION}.tar.gz" "${PACKAGE_NAME}-${VERSION}/"
    cd ..
    
    log_success "Tar package created: ${DIST_DIR}/${PACKAGE_NAME}-${VERSION}.tar.gz"
}

# Function to create wheel package
create_wheel_package() {
    log_info "Creating wheel package..."
    
    # Update setup.py with requirements
    cat > setup.py << EOF
from setuptools import setup, find_packages

with open("requirements.txt", "r") as fh:
    requirements = fh.read().splitlines()

setup(
    name="nyxo-backend",
    version="$VERSION",
    author="Nyxo Team",
    description="Nyxo Backend - Law Firm KPI Analytics",
    long_description_content_type="text/markdown",
    packages=find_packages(),
    install_requires=requirements,
    python_requires=">=3.9",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    entry_points={
        'console_scripts': [
            'nyxo-backend=api.main:main',
        ],
    },
    include_package_data=True,
    package_data={
        'backend': ['*.json', '*.py'],
        'api': ['*.py'],
    },
)
EOF

    python3 setup.py bdist_wheel
    mv dist/*.whl "$DIST_DIR/"
    
    log_success "Wheel package created in $DIST_DIR"
}

# Function to create documentation
create_documentation() {
    log_info "Creating deployment documentation..."
    
    cat > "$PACKAGE_DIR/DEPLOYMENT.md" << EOF
# Nyxo Backend Deployment Guide

## Quick Start

1. Extract the package:
   \`\`\`bash
   tar -xzf nyxo-backend-${VERSION}.tar.gz
   cd nyxo-backend-${VERSION}
   \`\`\`

2. Install dependencies:
   \`\`\`bash
   ./install.sh
   \`\`\`

3. Configure environment:
   \`\`\`bash
   cp env.example .env
   # Edit .env with your configuration
   \`\`\`

4. Start the application:
   \`\`\`bash
   ./run.sh
   \`\`\`

## Configuration

### Environment Variables

- \`FLASK_ENV\`: Set to 'production' for production deployment
- \`JWT_SECRET\`: Secret key for JWT token generation
- \`DATABASE_URL\`: Database connection string
- \`GROQ_API_KEY\`: Groq API key for LLM services
- \`OPENAI_API_KEY\`: OpenAI API key
- \`TAVILY_API_KEY\`: Tavily API key for web search

### Database Setup

The application supports SQLite by default. For production, consider using PostgreSQL or Oracle.

## Production Deployment (EC2)

### Using systemd

1. Copy files to production directory:
   \`\`\`bash
   sudo cp -r . /opt/nyxo-backend/
   \`\`\`

2. Install systemd service:
   \`\`\`bash
   sudo cp nyxo-backend.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable nyxo-backend
   sudo systemctl start nyxo-backend
   \`\`\`

3. Check service status:
   \`\`\`bash
   sudo systemctl status nyxo-backend
   \`\`\`

### EC2 Deployment Steps

1. **Upload package to EC2:**
   \`\`\`bash
   scp nyxo-backend-${VERSION}.tar.gz ec2-user@your-ec2-instance:~/
   \`\`\`

2. **Extract and setup on EC2:**
   \`\`\`bash
   ssh ec2-user@your-ec2-instance
   tar -xzf nyxo-backend-${VERSION}.tar.gz
   cd nyxo-backend-${VERSION}
   ./install.sh
   \`\`\`

3. **Configure and start:**
   \`\`\`bash
   cp env.example .env
   # Edit .env with your actual values
   ./run.sh
   \`\`\`

## Health Check

The application provides a health check endpoint at \`/health\`.

## Troubleshooting

1. Check logs: \`journalctl -u nyxo-backend -f\`
2. Verify environment variables are set correctly
3. Ensure all required API keys are configured
4. Check database connectivity
5. Verify EC2 security groups allow traffic on the application port

## Support

For support, please refer to the project documentation or contact the development team.
EOF

    log_success "Documentation created"
}

# Main packaging function
main() {
    log_info "Starting Nyxo Backend packaging process..."
    log_info "Package type: $PACKAGE_TYPE"
    log_info "Version: $VERSION"
    log_info "Output directory: $DIST_DIR"
    
    # Clean if requested
    if [[ "$CLEAN_BUILD" == true ]]; then
        clean_build
    fi
    
    # Check prerequisites
    check_prerequisites
    
    # Create directory structure
    create_structure
    
    # Package based on type
    case $PACKAGE_TYPE in
        tar)
            copy_source_files
            create_deployment_scripts
            create_documentation
            create_tar_package
            ;;
        wheel)
            create_wheel_package
            ;;
        all)
            copy_source_files
            create_deployment_scripts
            create_documentation
            create_tar_package
            create_wheel_package
            ;;
    esac
    
    log_success "Packaging completed successfully!"
    log_info "Package(s) created in: $DIST_DIR"
    
    # Show package contents
    if [[ -d "$DIST_DIR" ]]; then
        log_info "Created packages:"
        ls -la "$DIST_DIR"
    fi
}

# Run main function
main "$@"
