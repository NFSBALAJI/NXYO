# Nyxo Backend CI/CD and Deployment Fixes

## Issues Resolved

### 1. Python Version Compatibility
- **Problem**: `langgraph` requires Python 3.9+ but scripts were checking for 3.8+
- **Solution**: Updated all scripts to require Python 3.9+
- **Files Updated**: `package.sh`, `package.py`, deployment scripts

### 2. Dependency Conflicts in requirements.txt
- **Problem**: Conflicting packages (`dotenv` vs `python-dotenv`, `jwt` vs `PyJWT`)
- **Solution**: Cleaned up requirements.txt and created fallback files
- **Files Created**: 
  - `requirements-pinned.txt` - Version-pinned dependencies
  - `install-deps.sh` - Smart installer with fallback strategies
  - `verify-dependencies.sh` - Dependency verification script

### 3. Bitbucket Pipeline Enhancements
- **Problem**: Pipeline failing on dependency installation
- **Solution**: Enhanced pipeline with better error handling and verification
- **Files Updated**: `bitbucket-pipelines.yml`

## New Files Created

### 1. `install-deps.sh`
Smart dependency installer that:
- Tries original requirements.txt first
- Falls back to pinned versions if needed
- Installs packages individually if bulk install fails
- Verifies critical packages are importable

### 2. `verify-dependencies.sh`
Comprehensive verification script that:
- Shows Python environment details
- Tests package imports
- Provides detailed debugging information

### 3. `requirements-pinned.txt`
Version-pinned requirements for stable CI/CD builds

### 4. `EC2-DEPLOYMENT.md`
Comprehensive EC2 deployment guide with:
- Python 3.9+ requirement instructions
- Step-by-step EC2 setup
- Troubleshooting guide
- Security best practices

## Usage Instructions

### For Local Development
```bash
# Use the smart installer
./install-deps.sh

# Or traditional approach
pip install -r requirements.txt
```

### For Packaging
```bash
# Create deployment package
./package.sh -t tar -v 1.0.0 -c

# Create all package types
./package.sh -t all -v 1.0.0 -c
```

### For CI/CD (Bitbucket)
The pipeline now automatically:
1. Uses Python 3.11 (which satisfies 3.9+ requirement)
2. Runs smart dependency installation
3. Verifies all packages are working
4. Creates deployment packages
5. Provides clear error messages if issues occur

### For EC2 Deployment
1. Download the tar package from CI/CD artifacts
2. Upload to EC2: `scp nyxo-backend-*.tar.gz ec2-user@your-instance:~/`
3. Extract: `tar -xzf nyxo-backend-*.tar.gz`
4. Install: `cd nyxo-backend-* && ./install.sh`
5. Configure: `cp env.example .env && nano .env`
6. Start: `./run.sh`

## Troubleshooting

### If Pipeline Still Fails
1. Check the verification script output in pipeline logs
2. Look for specific package conflicts
3. Update `requirements-pinned.txt` with working versions
4. Run `verify-dependencies.sh` locally to test

### If EC2 Deployment Fails
1. Ensure Python 3.9+ is installed: `python3 --version`
2. Install Python 3.9+ if needed: `sudo yum install python39` (Amazon Linux)
3. Use the smart installer: `./install-deps.sh`
4. Check logs for specific errors

### Common Issues
- **Port conflicts**: Change port in `api/main.py`
- **Permission issues**: Run with proper user permissions
- **Memory issues**: Ensure EC2 instance has sufficient RAM for torch/transformers

## Next Steps
1. Commit all the new files to your repository
2. Push to trigger the updated pipeline
3. Test the deployment package on your EC2 instance
4. Monitor the pipeline logs for any remaining issues

## Files Modified/Created
- ✏️  `requirements.txt` - Fixed conflicting dependencies
- ✏️  `package.sh` - Updated Python version requirement
- ✏️  `package.py` - Updated Python version requirement  
- ✏️  `bitbucket-pipelines.yml` - Enhanced with smart installation
- ✅ `install-deps.sh` - Smart dependency installer
- ✅ `verify-dependencies.sh` - Verification script
- ✅ `requirements-pinned.txt` - Pinned versions
- ✅ `EC2-DEPLOYMENT.md` - EC2 deployment guide
- ✅ `CI-CD-FIXES.md` - This documentation
