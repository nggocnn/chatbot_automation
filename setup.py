"""
Setup Script for JSON-Only LLM Chatbot Testing Framework

This script installs all required dependencies including Playwright browsers.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{description}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"{description} completed successfully")
        if result.stdout:
            print(f"   Output: {result.stdout.strip()}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"{description} failed")
        print(f"   Error: {e.stderr.strip() if e.stderr else str(e)}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    print("Checking Python version")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"Python {version.major}.{version.minor}.{version.micro} is not compatible")
        print("   Requires Python 3.8 or higher")
        return False

def install_python_packages():
    """Install Python packages from requirements.txt"""
    requirements_file = Path(__file__).parent / "requirements.txt"
    
    if not requirements_file.exists():
        print("requirements.txt not found")
        return False
    
    return run_command(
        f'"{sys.executable}" -m pip install -r "{requirements_file}"',
        "Installing Python packages"
    )

def install_playwright_browsers():
    """Install Playwright browser binaries"""
    return run_command(
        f'"{sys.executable}" -m playwright install chromium',
        "Installing Playwright Chromium browser"
    )

def verify_installation():
    """Verify that key packages are installed correctly"""
    print("\nVerifying installation")
    
    packages_to_check = [
        ("openai", "OpenAI API client"),
        ("playwright", "Playwright browser automation"),
        ("pydantic", "Pydantic data validation"),
        ("numpy", "NumPy for numerical operations"),
        ("dotenv", "Python-dotenv for environment variables")
    ]
    
    all_good = True
    
    for package, description in packages_to_check:
        try:
            __import__(package)
            print(f"{description} installed")
        except ImportError:
            print(f"{description} not found")
            all_good = False
    
    return all_good

def create_data_directory():
    """Create data directory for test results"""
    data_dir = Path(__file__).parent / "data"
    data_dir.mkdir(exist_ok=True)
    print(f"Created data directory: {data_dir}")
    return True

def check_env_file():
    """Check if .env file exists and provide guidance"""
    env_file = Path(__file__).parent / ".env"
    env_example = Path(__file__).parent / ".env.example"
    
    if env_file.exists():
        print(".env file found")
        return True
    elif env_example.exists():
        print(".env file not found")
        print(f"   Please copy {env_example} to .env and configure your settings")
        return False
    else:
        print("Neither .env nor .env.example found")
        return False

def main():
    """Main setup function"""
    print("Setting up JSON-Only LLM Chatbot Testing Framework")
    print("="*60)
    
    setup_steps = [
        ("Checking Python version", check_python_version),
        ("Installing Python packages", install_python_packages),
        ("Installing Playwright browsers", install_playwright_browsers),
        ("Creating data directory", create_data_directory),
        ("Verifying installation", verify_installation),
        ("Checking environment configuration", check_env_file)
    ]
    
    results = []
    
    for step_name, step_function in setup_steps:
        print(f"\n{step_name}")
        try:
            success = step_function()
            results.append((step_name, success))
        except Exception as e:
            print(f"{step_name} failed with error: {e}")
            results.append((step_name, False))
    
    # Summary
    print("\n" + "="*60)
    print("SETUP SUMMARY")
    print("="*60)
    
    successful_steps = sum(1 for _, success in results if success)
    total_steps = len(results)
    
    for step_name, success in results:
        status = "succecced" if success else "failed"
        print(f"{status} {step_name}")
    
    print(f"\nSuccess Rate: {successful_steps}/{total_steps}")
    
    if successful_steps == total_steps:
        print("\nSetup completed successfully!")
        print("\nNext steps:")
        print("1. Configure your .env file with API keys and chatbot URL")
        print("2. Test configuration: python test_config.py")
        print("3. Run tests: pytest tests/test_json_chatbot.py -v")
    else:
        print("\nSetup completed with some issues.")
        print("Please resolve the failed steps before proceeding.")
        print("\nCommon solutions:")
        print("- Ensure you have internet connection for downloads")
        print("- Run as administrator if permission errors occur")
        print("- Check that Python 3.8+ is installed and in PATH")
    
    return successful_steps == total_steps

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit")
    sys.exit(0 if success else 1)