#!/usr/bin/env python3
"""
Environment setup script for the Sales Funnel Analysis Engine.
Initializes development environment with all necessary configurations.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Dict, Any

def run_command(command: List[str], description: str) -> bool:
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def create_directory_structure() -> bool:
    """Create necessary directories"""
    print("📁 Creating directory structure...")
    
    directories = [
        "models",
        "data/raw",
        "data/processed",
        "data/external",
        "logs",
        "reports",
        "build",
        "temp"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"  ✅ Created: {directory}")
    
    return True

def setup_python_environment() -> bool:
    """Setup Python virtual environment"""
    print("🐍 Setting up Python environment...")
    
    # Check if virtual environment exists
    if not Path("venv").exists():
        print("  Creating virtual environment...")
        if not run_command([sys.executable, "-m", "venv", "venv"], "Creating virtual environment"):
            return False
    
    # Determine activation script
    if os.name == 'nt':  # Windows
        activate_script = "venv\\Scripts\\activate"
        pip_path = "venv\\Scripts\\pip"
        python_path = "venv\\Scripts\\python"
    else:  # Unix/Linux/MacOS
        activate_script = "venv/bin/activate"
        pip_path = "venv/bin/pip"
        python_path = "venv/bin/python"
    
    # Upgrade pip
    if not run_command([pip_path, "install", "--upgrade", "pip"], "Upgrading pip"):
        return False
    
    # Install requirements
    if not run_command([pip_path, "install", "-r", "requirements.txt"], "Installing dependencies"):
        return False
    
    return True

def create_config_files() -> bool:
    """Create configuration files"""
    print("⚙️  Creating configuration files...")
    
    # Create .env file from example
    if not Path(".env").exists() and Path("env.example").exists():
        shutil.copy("env.example", ".env")
        print("  ✅ Created .env file from template")
    
    # Create models directory with .gitkeep
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    gitkeep_file = models_dir / ".gitkeep"
    gitkeep_file.touch(exist_ok=True)
    
    # Create logs directory with .gitkeep
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    gitkeep_file = logs_dir / ".gitkeep"
    gitkeep_file.touch(exist_ok=True)
    
    return True

def setup_git_hooks() -> bool:
    """Setup Git hooks for code quality"""
    print("🔧 Setting up Git hooks...")
    
    hooks_dir = Path(".git/hooks")
    if not hooks_dir.exists():
        print("  ⚠️  Git repository not found, skipping hooks setup")
        return True
    
    # Pre-commit hook
    pre_commit_hook = hooks_dir / "pre-commit"
    pre_commit_content = """#!/bin/sh
# Pre-commit hook for code quality checks

echo "Running code quality checks..."

# Run flake8
python -m flake8 src/ tests/ --max-line-length=100 --ignore=E501,W503

# Run black check
python -m black --check src/ tests/

# Run basic tests
python -m pytest tests/test_basic.py -v

echo "Pre-commit checks completed"
"""
    
    with open(pre_commit_hook, 'w') as f:
        f.write(pre_commit_content)
    
    # Make executable
    os.chmod(pre_commit_hook, 0o755)
    print("  ✅ Created pre-commit hook")
    
    return True

def generate_sample_data() -> bool:
    """Generate sample data for testing"""
    print("📊 Generating sample data...")
    
    try:
        # Import after virtual environment setup
        sys.path.insert(0, str(Path.cwd()))
        from data.generate_sample_data import SampleDataGenerator
        
        generator = SampleDataGenerator(seed=42)
        file_paths = generator.generate_complete_dataset(num_leads=1000, output_dir="data/processed")
        
        print(f"  ✅ Generated sample data: {len(file_paths)} files")
        return True
        
    except Exception as e:
        print(f"  ⚠️  Sample data generation failed: {e}")
        print("  You can generate data later using: python data/generate_sample_data.py")
        return True  # Don't fail setup for this

def run_initial_tests() -> bool:
    """Run initial tests to verify setup"""
    print("🧪 Running initial tests...")
    
    # Determine python path
    if os.name == 'nt':  # Windows
        python_path = "venv\\Scripts\\python"
    else:  # Unix/Linux/MacOS
        python_path = "venv/bin/python"
    
    # Run basic tests
    if not run_command([python_path, "-m", "pytest", "tests/test_basic.py", "-v"], "Running basic tests"):
        return False
    
    return True

def print_next_steps() -> None:
    """Print next steps for the user"""
    print("\n" + "="*60)
    print("🎉 Environment setup completed successfully!")
    print("="*60)
    
    print("\n📋 Next steps:")
    print("1. Activate the virtual environment:")
    if os.name == 'nt':  # Windows
        print("   venv\\Scripts\\activate")
    else:  # Unix/Linux/MacOS
        print("   source venv/bin/activate")
    
    print("\n2. Configure your environment variables:")
    print("   - Copy env.example to .env")
    print("   - Update database credentials")
    print("   - Set AWS credentials (if using cloud features)")
    
    print("\n3. Generate sample data (if not already done):")
    print("   python data/generate_sample_data.py --num-leads 10000")
    
    print("\n4. Train the initial model:")
    print("   python training/train_xgb.py --data data/processed/train_data.parquet")
    
    print("\n5. Run the full test suite:")
    print("   python -m pytest tests/ -v")
    
    print("\n6. Start development:")
    print("   - Edit src/ files for your custom logic")
    print("   - Update configs/ for your settings")
    print("   - Use monitoring/ for system monitoring")
    
    print("\n📚 Documentation:")
    print("   - README.md: Project overview")
    print("   - docs/API_DOCUMENTATION.md: API reference")
    print("   - configs/: Configuration examples")
    
    print("\n🔧 Useful commands:")
    print("   python src/health_check.py          # Check system health")
    print("   python training/evaluate_model.py   # Evaluate model performance")
    print("   python -m pytest tests/ -v          # Run all tests")
    print("   python -m black src/ tests/         # Format code")
    print("   python -m flake8 src/ tests/        # Lint code")

def main():
    """Main setup function"""
    print("🚀 Sales Funnel Analysis Engine - Environment Setup")
    print("="*60)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} detected")
    
    # Setup steps
    steps = [
        ("Creating directory structure", create_directory_structure),
        ("Setting up Python environment", setup_python_environment),
        ("Creating configuration files", create_config_files),
        ("Setting up Git hooks", setup_git_hooks),
        ("Generating sample data", generate_sample_data),
        ("Running initial tests", run_initial_tests)
    ]
    
    failed_steps = []
    
    for step_name, step_func in steps:
        print(f"\n{'='*20} {step_name} {'='*20}")
        if not step_func():
            failed_steps.append(step_name)
    
    # Summary
    print(f"\n{'='*60}")
    if failed_steps:
        print("❌ Setup completed with errors:")
        for step in failed_steps:
            print(f"   - {step}")
        print("\nPlease fix the errors and run the setup again.")
        sys.exit(1)
    else:
        print("✅ Setup completed successfully!")
        print_next_steps()

if __name__ == "__main__":
    main()
