#!/usr/bin/env python3
import os
import sys

def cleanup():
    """Clean up test artifacts"""
    print("🧹 Cleaning up test databases...")
    for file in os.listdir('.'):
        if file.startswith('test_') and file.endswith('.db'):
            os.remove(file)
            print(f"  ✓ Removed {file}")
    
    print("🧹 Clearing Python cache...")
    os.system("find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null")
    print("  ✓ Cache cleared")

def check_dependencies():
    """Check if all dependencies are installed"""
    print("📦 Checking dependencies...")
    
    required = [
        'fastapi', 'sqlalchemy', 'pydantic', 'pytest',
        'nltk', 'numpy' 
    ]
    
    missing = []
    for package in required:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - MISSING")
            missing.append(package)
    
    if missing:
        print(f"\n❌ Missing packages: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies installed")
    return True

def check_nltk_data():
    """Check NLTK data"""
    print("📚 Checking NLTK data...")
    
    import nltk
    required = ['punkt', 'stopwords', 'wordnet']
    missing = []
    
    for resource in required:
        try:
            nltk.data.find(f'tokenizers/{resource}')
            print(f"  ✓ {resource}")
        except LookupError:
            try:
                nltk.data.find(f'corpora/{resource}')
                print(f"  ✓ {resource}")
            except LookupError:
                print(f"  ✗ {resource} - MISSING")
                missing.append(resource)
    
    if missing:
        print(f"\n⬇️  Downloading missing NLTK data...")
        for resource in missing:
            nltk.download(resource, quiet=True)
            print(f"  ✓ Downloaded {resource}")
    
    print("✅ NLTK data ready")
    return True

def main():
    print("🔧 Test Environment Setup\n")
    
    cleanup()
    print()
    
    if not check_dependencies():
        sys.exit(1)
    print()
    
    if not check_nltk_data():
        sys.exit(1)
    print()
    
    print("✅ Environment ready!")
    print("\nRun tests with:")
    print("  pytest tests/test_analysis.py -v -s")

if __name__ == "__main__":
    main()