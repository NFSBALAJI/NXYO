#!/usr/bin/env python3
"""
Setup script for Nyxo AI Agent Testing Framework

This script helps you set up and verify the testing framework.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Error: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    print("🔍 Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} is not compatible. Need Python 3.8+")
        return False

def install_dependencies():
    """Install required dependencies"""
    print("📦 Installing dependencies...")
    
    # Check if we're in a virtual environment
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("✅ Virtual environment detected")
    else:
        print("⚠️  Warning: Not in a virtual environment. Consider activating .venv")
    
    # Install requirements
    return run_command("pip install -r requirements.txt", "Installing requirements")

def create_test_directories():
    """Create necessary test directories"""
    print("📁 Creating test directories...")
    
    test_dirs = [
        "backend/testing/test_data",
        "backend/testing/results",
        "logs"
    ]
    
    for dir_path in test_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        print(f"   Created: {dir_path}")
    
    print("✅ Test directories created")
    return True

def verify_installation():
    """Verify the installation works"""
    print("🧪 Verifying installation...")
    
    try:
        # Try importing the main components
        from backend.testing import NyxoAgentEvaluator, TestCaseManager, BenchmarkRunner
        print("✅ Core components imported successfully")
        
        # Try creating an evaluator (this will test workflow integration)
        evaluator = NyxoAgentEvaluator()
        print("✅ Evaluator initialized successfully")
        
        # Check if test data files exist
        test_manager = TestCaseManager()
        suites = test_manager.get_test_suites()
        print(f"✅ Found {len(suites)} test suites: {', '.join(suites)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Verification failed: {e}")
        return False

def run_example_test():
    """Run a simple example test"""
    print("🚀 Running example test...")
    
    try:
        # Run the examples script
        return run_command(
            "python -c \"import asyncio; from backend.testing.examples import example_single_query_evaluation; asyncio.run(example_single_query_evaluation())\"",
            "Running example evaluation"
        )
    except Exception as e:
        print(f"❌ Example test failed: {e}")
        return False

def print_usage_instructions():
    """Print usage instructions"""
    print("\n" + "🎉" + "="*58 + "🎉")
    print("🚀 NYXO AI AGENT TESTING FRAMEWORK SETUP COMPLETE!")
    print("🎉" + "="*58 + "🎉")
    
    print("\n📚 Quick Start Guide:")
    print("="*40)
    
    print("\n1️⃣  Evaluate a single query:")
    print("   python -m backend.testing.cli evaluate-query \"What is our revenue this year?\"")
    
    print("\n2️⃣  Run a test suite:")
    print("   python -m backend.testing.cli run-suite legal_queries")
    
    print("\n3️⃣  Run performance benchmark:")
    print("   python -m backend.testing.cli benchmark --iterations 3")
    
    print("\n4️⃣  List available test suites:")
    print("   python -m backend.testing.cli list-suites")
    
    print("\n5️⃣  Create a new test case:")
    print("   python -m backend.testing.cli create-test \"Show me billable hours\" --suite my_tests")
    
    print("\n6️⃣  Run comprehensive examples:")
    print("   python -m backend.testing.examples")
    
    print("\n📖 Documentation:")
    print("   See backend/testing/README.md for detailed documentation")
    
    print("\n🔧 Configuration:")
    print("   - Test data: backend/testing/test_data/")
    print("   - Results: backend/testing/results/")
    print("   - Logs: logs/")
    
    print("\n💡 Tips:")
    print("   - Use --output results.json to save evaluation results")
    print("   - Create custom test suites for your specific use cases")
    print("   - Run benchmarks regularly to monitor performance")
    print("   - Check the examples.py file for advanced usage patterns")

def main():
    """Main setup function"""
    print("🔧 Nyxo AI Agent Testing Framework Setup")
    print("="*50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies. Please check the error messages above.")
        sys.exit(1)
    
    # Create directories
    if not create_test_directories():
        sys.exit(1)
    
    # Verify installation
    if not verify_installation():
        print("❌ Installation verification failed. Please check the error messages above.")
        sys.exit(1)
    
    # Print usage instructions
    print_usage_instructions()
    
    print(f"\n✅ Setup completed successfully!")
    print(f"   You can now start testing your AI agent with DeepEval!")

if __name__ == "__main__":
    main()
