# EC2 Deployment Guide for Nyxo Backend

## Prerequisites

### Python Version Requirement
**Important**: Nyxo Backend requires **Python 3.9 or higher** due to dependencies like `langgraph`. 

### Check your current Python version:
```bash
python3 --version
```

If you're using Python 3.8 or lower, you'll need to upgrade.

## Installing Python 3.9+ on EC2

### For Amazon Linux 2023 (AL2023):
```bash
# Python 3.9+ should be available by default
sudo yum update -y
sudo yum install -y python3 python3-pip python3-devel
```

### For Amazon Linux 2:
```bash
# Install Python 3.9 manually
sudo yum install -y gcc openssl-devel bzip2-devel libffi-devel
cd /tmp
wget https://www.python.org/ftp/python/3.9.18/Python-3.9.18.tgz
tar xzf Python-3.9.18.tgz
cd Python-3.9.18
./configure --enable-optimizations
make altinstall
sudo ln -sf /usr/local/bin/python3.9 /usr/local/bin/python3
```

### For Ubuntu 20.04+:
```bash
sudo apt update
sudo apt install -y python3.9 python3.9-venv python3.9-dev python3-pip
# Set Python 3.9 as default python3
sudo update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.9 1
```

## Bitbucket Pipeline Fix

Your Bitbucket pipeline should use Python 3.9+ image. Update your `bitbucket-pipelines.yml`:

```yaml
image: python:3.11-slim  # Use 3.9, 3.10, or 3.11

definitions:
  steps:
    - step: &build
        name: Build and Package
        script:
          - python --version  # Verify version is 3.9+
          - pip install --upgrade pip
          - pip install -r requirements.txt
          - chmod +x package.sh
          - ./package.sh -t tar -v $BITBUCKET_BUILD_NUMBER
        artifacts:
          - dist/**
```

## Deployment Steps

### 1. Upload Package to EC2
```bash
# From your local machine
scp nyxo-backend-*.tar.gz ec2-user@your-ec2-instance:~/
```

### 2. Connect to EC2 and Extract
```bash
ssh ec2-user@your-ec2-instance
cd ~
tar -xzf nyxo-backend-*.tar.gz
cd nyxo-backend-*
```

### 3. Verify Python Version
```bash
python3 --version
# Should show 3.9.x or higher
```

### 4. Install System Dependencies
```bash
./install.sh
```

### 5. Configure Environment
```bash
cp env.example .env
nano .env  # or vim .env
```

Edit the `.env` file with your actual values:
```env
# Flask Configuration
FLASK_ENV=production
FLASK_DEBUG=false

# JWT Configuration
JWT_SECRET=your_actual_secret_key_here

# Database Configuration
DATABASE_URL=sqlite:///data/nyxo.db

# API Keys (required)
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key
TAVILY_API_KEY=your_tavily_api_key
```

### 6. Start the Application
```bash
./run.sh
```

## Troubleshooting Python Version Issues

### 1. Check which python3 is being used:
```bash
which python3
ls -la /usr/bin/python3*
```

### 2. Create a specific python3.9 symlink:
```bash
sudo ln -sf /usr/local/bin/python3.9 /usr/bin/python3
```

### 3. For langgraph installation issues:
```bash
# Make sure you're using Python 3.9+
python3 --version
pip install --upgrade pip
pip install langgraph
```

### 4. Missing system dependencies:
```bash
# For Amazon Linux
sudo yum groupinstall -y "Development Tools"
sudo yum install -y openssl-devel libffi-devel

# For Ubuntu
sudo apt install -y build-essential libssl-dev libffi-dev
```

### 5. Virtual environment issues:
```bash
# Remove and recreate venv
rm -rf venv
python3.9 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```
