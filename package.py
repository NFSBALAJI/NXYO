#!/usr/bin/env python3
"""
Nyxo Backend Packaging Script (Python Version)
This script packages the nyxo-backend for deployment using Python
"""

import os
import sys
import shutil
import tarfile
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

class NyxoPackager:
    def __init__(self, version="1.0.0", output_dir="dist", clean=False):
        self.version = version
        self.output_dir = Path(output_dir)
        self.package_name = "nyxo-backend"
        self.package_dir = self.output_dir / f"{self.package_name}-{self.version}"
        self.clean = clean
        
        # Files and directories to include
        self.include_files = [
            "requirements.txt",
            "pyproject.toml",
            "README.md",
            "docs/env.example"
        ]
        
        self.include_dirs = [
            "backend",
            "api",
            "certs",
            "docs"
        ]
    
    def log(self, message, level="INFO"):
        """Simple logging function"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        colors = {
            "INFO": "\033[0;34m",
            "SUCCESS": "\033[0;32m", 
            "WARNING": "\033[1;33m",
            "ERROR": "\033[0;31m"
        }
        reset_color = "\033[0m"
        color = colors.get(level, colors["INFO"])
        print(f"{color}[{level}]{reset_color} {timestamp} - {message}")
    
    def clean_build(self):
        """Clean build directories"""
        self.log("Cleaning build directories...")
        
        # Remove directories
        for dir_path in ["build", "dist", "*.egg-info"]:
            if os.path.exists(dir_path):
                shutil.rmtree(dir_path, ignore_errors=True)
        
        # Remove Python cache files
        for root, dirs, files in os.walk("."):
            for dir_name in dirs[:]:
                if dir_name == "__pycache__":
                    shutil.rmtree(os.path.join(root, dir_name), ignore_errors=True)
                    dirs.remove(dir_name)
            for file_name in files:
                if file_name.endswith(".pyc"):
                    os.remove(os.path.join(root, file_name))
        
        self.log("Build directories cleaned", "SUCCESS")
    
    def check_prerequisites(self):
        """Check if all required files and directories exist"""
        self.log("Checking prerequisites...")
        
        missing_items = []
        
        # Check required files
        for file_path in self.include_files:
            if not os.path.exists(file_path):
                missing_items.append(file_path)
        
        # Check required directories
        for dir_path in self.include_dirs:
            if not os.path.exists(dir_path):
                missing_items.append(dir_path)
        
        if missing_items:
            for item in missing_items:
                self.log(f"Missing: {item}", "WARNING")
        
        # Check critical files
        critical_files = ["requirements.txt", "api/main.py", "backend/", "docs/env.example"]
        for critical in critical_files:
            if not os.path.exists(critical):
                self.log(f"Critical file missing: {critical}", "ERROR")
                sys.exit(1)
        
        self.log("Prerequisites check passed", "SUCCESS")
    
    def create_structure(self):
        """Create package directory structure"""
        self.log("Creating package structure...")
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.package_dir.mkdir(parents=True, exist_ok=True)
        
        self.log("Directory structure created", "SUCCESS")
    
    def copy_source_files(self):
        """Copy source files to package directory"""
        self.log("Copying source files...")
        
        # Copy files
        for file_path in self.include_files:
            if os.path.exists(file_path):
                if file_path == "docs/env.example":
                    # Copy env.example to root of package
                    shutil.copy2(file_path, self.package_dir / "env.example")
                else:
                    shutil.copy2(file_path, self.package_dir)
        
        # Copy directories
        for dir_path in self.include_dirs:
            if os.path.exists(dir_path):
                dest_path = self.package_dir / dir_path
                if dest_path.exists():
                    shutil.rmtree(dest_path)
                shutil.copytree(dir_path, dest_path)
        
        self.log("Source files copied", "SUCCESS")
    
    def create_deployment_scripts(self):
        """Create deployment scripts"""
        self.log("Creating deployment scripts...")
        
        # Create run script
        run_script = self.package_dir / "run.sh"
        run_script.write_text('''#!/bin/bash

# Nyxo Backend Run Script
set -e

echo "Starting Nyxo Backend..."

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

# Set default environment if .env doesn't exist
if [[ ! -f ".env" ]]; then
    echo "Creating default .env file..."
    if [[ -f "env.example" ]]; then
        cp env.example .env
        echo "Please edit .env file with your configuration"
    fi
fi

# Create data directory
mkdir -p data

# Run the FastAPI application
echo "Starting FastAPI server..."
python api/main.py
''')
        run_script.chmod(0o755)
        
        # Create install script
        install_script = self.package_dir / "install.sh"
        install_script.write_text('''#!/bin/bash

# Nyxo Backend Install Script
set -e

echo "Installing Nyxo Backend..."

# Check Python version
python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
required_version="3.8"

if ! python3 -c "import sys; exit(0 if sys.version_info >= (3,9) else 1)"; then
    echo "Error: Python 3.9 or higher is required. Found: $python_version"
    exit 1
fi

echo "Python version check passed: $python_version"

# Install system dependencies (Ubuntu/Debian)
if command -v apt-get &> /dev/null; then
    echo "Installing system dependencies (Ubuntu/Debian)..."
    sudo apt-get update
    sudo apt-get install -y python3-venv python3-pip build-essential
fi

# Install system dependencies (CentOS/RHEL)
if command -v yum &> /dev/null; then
    echo "Installing system dependencies (CentOS/RHEL)..."
    sudo yum install -y python3-venv python3-pip gcc
fi

echo "Installation completed successfully!"
echo "Run ./run.sh to start the application"
''')
        install_script.chmod(0o755)
        
        # Create systemd service file
        service_file = self.package_dir / "nyxo-backend.service"
        service_file.write_text(f'''[Unit]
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
''')
        
        # Create Python run script
        python_run = self.package_dir / "run.py"
        python_run.write_text('''#!/usr/bin/env python3
"""
Nyxo Backend Runner
Simple Python script to run the Flask application
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    # Check if virtual environment exists
    venv_path = script_dir / "venv"
    if not venv_path.exists():
        print("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
    
    # Determine pip and python paths
    if os.name == 'nt':  # Windows
        pip_path = venv_path / "Scripts" / "pip"
        python_path = venv_path / "Scripts" / "python"
    else:  # Unix-like
        pip_path = venv_path / "bin" / "pip"
        python_path = venv_path / "bin" / "python"
    
    # Install dependencies
    print("Installing dependencies...")
    subprocess.run([str(pip_path), "install", "-r", "requirements.txt"], check=True)
    
    # Create .env if it doesn't exist
    env_file = script_dir / ".env"
    if not env_file.exists():
        env_example = script_dir / "env.example"
        if env_example.exists():
            print("Creating .env from env.example...")
            env_file.write_text(env_example.read_text())
            print("Please edit .env file with your configuration")
    
    # Create data directory
    data_dir = script_dir / "data"
    data_dir.mkdir(exist_ok=True)
    
    # Run FastAPI application
    print("Starting Nyxo Backend...")
    subprocess.run([str(python_path), "api/main.py"], check=True)

if __name__ == "__main__":
    main()
''')
        python_run.chmod(0o755)
        
        self.log("Deployment scripts created", "SUCCESS")
    
    def create_documentation(self):
        """Create deployment documentation"""
        self.log("Creating documentation...")
        
        deployment_md = self.package_dir / "DEPLOYMENT.md"
        deployment_md.write_text(f'''# Nyxo Backend Deployment Guide

## Version: {self.version}

## Quick Start

### Method 1: Using Shell Scripts (Linux/macOS)

1. Extract the package:
   ```bash
   tar -xzf nyxo-backend-{self.version}.tar.gz
   cd nyxo-backend-{self.version}
   ```

2. Install system dependencies:
   ```bash
   ./install.sh
   ```

3. Configure environment:
   ```bash
   cp env.example .env
   # Edit .env with your actual configuration values
   ```

4. Start the application:
   ```bash
   ./run.sh
   ```

### Method 2: Using Python Script (Cross-platform)

1. Extract the package and navigate to directory
2. Run the Python runner:
   ```bash
   python3 run.py
   ```

## Configuration

### Required Environment Variables

Edit the `.env` file with the following variables:

```
# Flask Configuration
FLASK_ENV=production
FLASK_DEBUG=false

# JWT Configuration  
JWT_SECRET=your_jwt_secret_key_here

# Database Configuration
DATABASE_URL=sqlite:///data/nyxo.db

# API Keys (required for functionality)
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key  
TAVILY_API_KEY=your_tavily_api_key
```

### Database Setup

- Default: SQLite (recommended for development)
- Production: PostgreSQL or Oracle Database
- Data files stored in `data/` directory

## Production Deployment

### Using systemd (Linux)

1. Copy to production location:
   ```bash
   sudo cp -r nyxo-backend-{self.version} /opt/nyxo-backend
   cd /opt/nyxo-backend
   ```

2. Install as systemd service:
   ```bash
   sudo cp nyxo-backend.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable nyxo-backend
   sudo systemctl start nyxo-backend
   ```

3. Check status:
   ```bash
   sudo systemctl status nyxo-backend
   ```

### Using Docker

Build and run using the included Dockerfile:

```bash
docker build -t nyxo-backend:{self.version} .
docker run -d -p 5001:5001 --name nyxo-backend \\
  --env-file .env \\
  nyxo-backend:{self.version}
```

## API Endpoints

- Health Check: `GET /health`
- Chat History: `GET /chat/history`
- Chat Stream: `POST /chat/stream`

## Port Configuration

The application runs on port 5001 by default. You can access it at:
- HTTP: http://localhost:5001
- HTTPS: https://localhost:5001 (if SSL certificates are configured)

## Monitoring and Logs

- Application logs: Check systemd journal `journalctl -u nyxo-backend -f`
- Health check: `curl http://localhost:5001/health`
- Process monitoring: Use systemd, supervisord, or pm2

## Troubleshooting

1. **Port already in use**: Change port in main.py or kill existing process
2. **Permission denied**: Ensure proper file permissions and user privileges
3. **Module not found**: Verify virtual environment is activated and dependencies installed
4. **Database errors**: Check DATABASE_URL and ensure data directory exists
5. **API key errors**: Verify all required API keys are set in .env file

## Security Considerations

- Change default JWT_SECRET in production
- Use HTTPS in production (configure reverse proxy)
- Restrict database access
- Keep API keys secure and rotate regularly
- Enable proper logging and monitoring

## Support

For issues and support:
1. Check the application logs
2. Verify configuration settings
3. Ensure all dependencies are installed
4. Contact the development team

Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
''')
        
        self.log("Documentation created", "SUCCESS")
    
    def create_tar_package(self):
        """Create tar.gz package"""
        self.log("Creating tar package...")
        
        tar_path = self.output_dir / f"{self.package_name}-{self.version}.tar.gz"
        
        with tarfile.open(tar_path, "w:gz") as tar:
            tar.add(self.package_dir, arcname=f"{self.package_name}-{self.version}")
        
        # Get file size
        size_mb = tar_path.stat().st_size / (1024 * 1024)
        
        self.log(f"Tar package created: {tar_path} ({size_mb:.2f} MB)", "SUCCESS")
        return tar_path
    
    def create_wheel_package(self):
        """Create Python wheel package"""
        self.log("Creating wheel package...")
        
        try:
            # Update setup.py with requirements
            setup_content = f'''from setuptools import setup, find_packages

# Read requirements
with open("requirements.txt", "r") as fh:
    requirements = fh.read().splitlines()

setup(
    name="nyxo-backend",
    version="{self.version}",
    author="Nyxo Team", 
    description="Nyxo Backend - Law Firm KPI Analytics",
    long_description="AI-powered analytics platform for law firms",
    long_description_content_type="text/markdown",
    packages=find_packages(),
    install_requires=requirements,
    python_requires=">=3.9",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    entry_points={{
        'console_scripts': [
            'nyxo-backend=api.main:app',
        ],
    }},
    include_package_data=True,
    package_data={{
        'backend': ['*.json', '*.py'],
        'api': ['*.py'],
    }},
)
'''
            with open("setup.py", "w") as f:
                f.write(setup_content)
            
            # Build wheel
            result = subprocess.run([sys.executable, "setup.py", "bdist_wheel"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                # Move wheel to output directory
                for wheel_file in Path("dist").glob("*.whl"):
                    shutil.move(str(wheel_file), self.output_dir)
                    self.log(f"Wheel package created: {self.output_dir / wheel_file.name}", "SUCCESS")
            else:
                self.log(f"Wheel creation failed: {result.stderr}", "ERROR")
                
        except Exception as e:
            self.log(f"Error creating wheel: {str(e)}", "ERROR")
    
    def package(self, package_type="tar"):
        """Main packaging method"""
        self.log(f"Starting Nyxo Backend packaging (Type: {package_type})...")
        
        if self.clean:
            self.clean_build()
        
        self.check_prerequisites()
        self.create_structure()
        
        if package_type in ["tar", "all"]:
            self.copy_source_files()
            self.create_deployment_scripts()
            self.create_documentation()
            tar_path = self.create_tar_package()
        
        if package_type in ["wheel", "all"]:
            self.create_wheel_package()
        
        self.log("Packaging completed successfully!", "SUCCESS")
        
        # List created packages
        if self.output_dir.exists():
            self.log("Created packages:")
            for item in self.output_dir.iterdir():
                if item.is_file():
                    size_mb = item.stat().st_size / (1024 * 1024)
                    print(f"  - {item.name} ({size_mb:.2f} MB)")

def main():
    parser = argparse.ArgumentParser(description="Nyxo Backend Packaging Tool")
    parser.add_argument("-t", "--type", choices=["tar", "wheel", "all"], 
                       default="tar", help="Package type")
    parser.add_argument("-v", "--version", default="1.0.0", 
                       help="Package version")
    parser.add_argument("-o", "--output", default="dist", 
                       help="Output directory")
    parser.add_argument("-c", "--clean", action="store_true", 
                       help="Clean build directories")
    
    args = parser.parse_args()
    
    packager = NyxoPackager(
        version=args.version,
        output_dir=args.output,
        clean=args.clean
    )
    
    packager.package(args.type)

if __name__ == "__main__":
    main()
