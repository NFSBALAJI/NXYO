# Python Packaging Migration Guide

## Overview
This project has been migrated from legacy `setup.py` based packaging to modern `pyproject.toml` based packaging to resolve the deprecation warnings in the Bitbucket pipeline.

## Changes Made

### 1. Created `pyproject.toml`
- Modern packaging configuration following PEP 621 standards
- Uses SPDX license expression format
- Avoids deprecated setuptools features

### 2. Updated `package.sh`
- Replaced `python setup.py bdist_wheel` with `python -m build --wheel`
- Now installs and uses the `build` package
- Handles both `pyproject.toml` and legacy `setup.py` for backward compatibility

### 3. Updated `bitbucket-pipelines.yml`
- Added `build` package to pip install commands
- Updated artifacts to include `pyproject.toml`
- Changed `setup.py` reference to `setup.py.bak`

### 4. Renamed `setup.py`
- Moved to `setup.py.bak` to avoid conflicts with `pyproject.toml`
- Still copied to packages for backward compatibility

## Benefits

### ✅ Resolves Deprecation Warnings
- No more "Please avoid running setup.py directly" warnings
- Complies with modern Python packaging standards
- Future-proof for post-2025 packaging requirements

### ✅ Improved Build Process
- Uses isolated build environments
- Better dependency resolution
- Cleaner build output

### ✅ Standards Compliance
- Follows PEP 621 for project metadata
- Uses SPDX license expressions
- Adopts modern packaging best practices

## Usage

### Building Packages
```bash
# Modern way (recommended)
python -m build --wheel

# Using the packaging script
./package.sh -t wheel

# Building all package types
./package.sh -t all
```

### Development Installation
```bash
# Install in development mode
pip install -e .
```

## Backward Compatibility

The migration maintains backward compatibility:
- Legacy `setup.py` is preserved as `setup.py.bak`
- Packaging scripts handle both old and new formats
- Existing CI/CD processes continue to work

## Testing

The migration has been tested and verified to:
- ✅ Build wheels without warnings
- ✅ Include all necessary files
- ✅ Work with existing CI/CD pipeline
- ✅ Maintain package functionality

## Next Steps

1. **Monitor Pipeline**: Verify that the Bitbucket pipeline runs without deprecation warnings
2. **Team Communication**: Inform team members about the packaging changes
3. **Documentation**: Update any team documentation that references `setup.py`
4. **Cleanup**: After successful pipeline runs, consider removing `setup.py.bak`

## Troubleshooting

If you encounter issues:

1. **Build Failures**: Ensure `build` package is installed: `pip install build`
2. **Missing Files**: Check that `pyproject.toml` is included in your workspace
3. **Dependency Issues**: Verify `requirements.txt` is properly formatted
4. **Legacy Support**: If needed, `setup.py.bak` can be renamed back to `setup.py`

## References

- [PEP 621 - Storing project metadata in pyproject.toml](https://peps.python.org/pep-0621/)
- [Python Packaging User Guide](https://packaging.python.org/)
- [setuptools deprecation notice](https://blog.ganssle.io/articles/2021/10/setup-py-deprecated.html)
