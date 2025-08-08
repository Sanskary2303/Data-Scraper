#!/usr/bin/env python3
"""
Setup script for the Open Source Conference Speaker Database Collector
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 7):
        print("❌ Python 3.7 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ All packages installed successfully")
    except subprocess.CalledProcessError:
        print("❌ Failed to install packages. Please install manually:")
        print("pip install -r requirements.txt")
        sys.exit(1)

def setup_environment():
    """Setup environment file"""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print("✅ .env file already exists")
        return
    
    if env_example.exists():
        print("📝 Creating .env file from template...")
        with open(env_example, 'r') as f:
            content = f.read()
        
        with open(env_file, 'w') as f:
            f.write(content)
        
        print("✅ .env file created")
        print("⚠️  Please edit .env file and add your GitHub token")
        print("   You can create a token at: https://github.com/settings/tokens")
    else:
        print("❌ .env.example file not found")

def create_github_token_guide():
    """Create a guide for GitHub token creation"""
    guide_content = """# GitHub Token Setup Guide

To use the GitHub API features of this tool, you'll need a personal access token.

## Steps to create a GitHub token:

1. Go to https://github.com/settings/tokens
2. Click "Generate new token" → "Generate new token (classic)"
3. Give your token a descriptive name (e.g., "Speaker Collector")
4. Select the following scopes:
   - `public_repo` (to access public repositories)
   - `read:user` (to read user profile information)
   - `user:email` (to access user email addresses)
5. Click "Generate token"
6. Copy the token and paste it in your .env file

## Important Notes:
- Keep your token secure and never share it publicly
- The token gives access to your GitHub account
- You can revoke the token at any time from the same settings page

## Rate Limiting:
- With a token: 5,000 requests per hour
- Without a token: 60 requests per hour

The tool will work without a token but with severe rate limiting.
"""
    
    with open("GITHUB_TOKEN_GUIDE.md", "w") as f:
        f.write(guide_content)
    
    print("✅ Created GITHUB_TOKEN_GUIDE.md")

def run_test():
    """Run a quick test to verify setup"""
    print("\n🧪 Running setup verification...")
    
    try:
        # Test imports
        import requests
        from bs4 import BeautifulSoup
        import pandas
        print("✅ All required packages can be imported")
        
        # Test GitHub API (without token)
        response = requests.get("https://api.github.com/rate_limit", timeout=10)
        if response.status_code == 200:
            print("✅ GitHub API is accessible")
        else:
            print("⚠️  GitHub API test failed (this is normal without a token)")
        
        # Test web scraping
        response = requests.get("https://httpbin.org/html", timeout=10)
        if response.status_code == 200:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            print("✅ Web scraping functionality works")
        
        print("\n🎉 Setup verification completed successfully!")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please check your package installation")
    except Exception as e:
        print(f"⚠️  Test completed with warnings: {e}")

def main():
    """Main setup function"""
    print("🚀 Setting up Open Source Conference Speaker Database Collector\n")
    
    # Check Python version
    check_python_version()
    
    # Install requirements
    install_requirements()
    
    # Setup environment
    setup_environment()
    
    # Create guides
    create_github_token_guide()
    
    # Run verification test
    run_test()
    
    print("\n" + "="*60)
    print("✅ Setup completed!")
    print("\nNext steps:")
    print("1. Edit the .env file and add your GitHub token (see GITHUB_TOKEN_GUIDE.md)")
    print("2. Customize config.py if needed")
    print("3. Run: python speaker_collector.py")
    print("\nFor utilities, run: python utils.py <command> [options]")
    print("="*60)

if __name__ == "__main__":
    main()
