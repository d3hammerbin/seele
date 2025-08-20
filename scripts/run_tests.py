#!/usr/bin/env python3
"""
Test runner script for Seele Resource Management System.

This script provides various options for running tests including:
- Unit tests
- Integration tests
- End-to-end tests
- Coverage reports
- Performance tests

Usage:
    python scripts/run_tests.py [options]

Examples:
    python scripts/run_tests.py --unit
    python scripts/run_tests.py --integration --verbose
    python scripts/run_tests.py --all --coverage
    python scripts/run_tests.py --performance
"""

import argparse
import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

# Add the backend directory to Python path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))


class TestRunner:
    """Test runner for the Seele application."""
    
    def __init__(self):
        self.backend_dir = Path(__file__).parent.parent / "backend"
        self.test_dir = self.backend_dir / "tests"
        self.coverage_dir = self.backend_dir / "htmlcov"
        
    def run_command(self, command: List[str], cwd: Optional[Path] = None) -> int:
        """Run a command and return the exit code."""
        if cwd is None:
            cwd = self.backend_dir
            
        print(f"Running: {' '.join(command)}")
        print(f"Working directory: {cwd}")
        print("-" * 50)
        
        try:
            result = subprocess.run(
                command,
                cwd=cwd,
                check=False,
                text=True
            )
            return result.returncode
        except FileNotFoundError as e:
            print(f"Error: Command not found - {e}")
            return 1
        except Exception as e:
            print(f"Error running command: {e}")
            return 1
    
    def install_dependencies(self) -> int:
        """Install test dependencies."""
        print("Installing test dependencies...")
        
        dependencies = [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.10.0",
            "pytest-timeout>=2.1.0",
            "httpx>=0.24.0",
            "factory-boy>=3.2.0",
            "faker>=18.0.0"
        ]
        
        for dep in dependencies:
            result = self.run_command(["python", "-m", "pip", "install", dep])
            if result != 0:
                print(f"Failed to install {dep}")
                return result
        
        return 0
    
    def setup_test_environment(self) -> int:
        """Set up the test environment."""
        print("Setting up test environment...")
        
        # Create test directories
        test_dirs = [
            self.backend_dir / "test_uploads",
            self.coverage_dir
        ]
        
        for directory in test_dirs:
            directory.mkdir(exist_ok=True)
            print(f"Created directory: {directory}")
        
        # Set environment variables for testing
        test_env = {
            "ENVIRONMENT": "testing",
            "DATABASE_URL": "sqlite+aiosqlite:///./test.db",
            "SECRET_KEY": "test-secret-key-for-testing-only",
            "ENABLE_METRICS": "false",
            "LOG_LEVEL": "WARNING"
        }
        
        for key, value in test_env.items():
            os.environ[key] = value
            print(f"Set {key}={value}")
        
        return 0
    
    def run_unit_tests(self, verbose: bool = False, coverage: bool = False) -> int:
        """Run unit tests."""
        print("Running unit tests...")
        
        command = ["python", "-m", "pytest", "tests/test_models.py", "tests/test_services.py"]
        
        if verbose:
            command.append("-v")
        
        if coverage:
            command.extend(["--cov=app", "--cov-report=term-missing"])
        
        command.extend(["-m", "unit"])
        
        return self.run_command(command)
    
    def run_integration_tests(self, verbose: bool = False, coverage: bool = False) -> int:
        """Run integration tests."""
        print("Running integration tests...")
        
        command = ["python", "-m", "pytest", "tests/test_routes.py", "tests/test_integration.py"]
        
        if verbose:
            command.append("-v")
        
        if coverage:
            command.extend(["--cov=app", "--cov-report=term-missing"])
        
        command.extend(["-m", "integration"])
        
        return self.run_command(command)
    
    def run_all_tests(self, verbose: bool = False, coverage: bool = True) -> int:
        """Run all tests."""
        print("Running all tests...")
        
        command = ["python", "-m", "pytest", "tests/"]
        
        if verbose:
            command.append("-v")
        
        if coverage:
            command.extend([
                "--cov=app",
                "--cov-report=term-missing",
                "--cov-report=html:htmlcov",
                "--cov-report=xml:coverage.xml"
            ])
        
        return self.run_command(command)
    
    def run_performance_tests(self, verbose: bool = False) -> int:
        """Run performance tests."""
        print("Running performance tests...")
        
        command = ["python", "-m", "pytest", "tests/", "-m", "performance"]
        
        if verbose:
            command.append("-v")
        
        return self.run_command(command)
    
    def run_security_tests(self, verbose: bool = False) -> int:
        """Run security tests."""
        print("Running security tests...")
        
        command = ["python", "-m", "pytest", "tests/", "-m", "security"]
        
        if verbose:
            command.append("-v")
        
        return self.run_command(command)
    
    def run_smoke_tests(self, verbose: bool = False) -> int:
        """Run smoke tests."""
        print("Running smoke tests...")
        
        command = ["python", "-m", "pytest", "tests/", "-m", "smoke"]
        
        if verbose:
            command.append("-v")
        
        return self.run_command(command)
    
    def generate_coverage_report(self) -> int:
        """Generate detailed coverage report."""
        print("Generating coverage report...")
        
        # Run tests with coverage
        result = self.run_command([
            "python", "-m", "pytest", "tests/",
            "--cov=app",
            "--cov-report=html:htmlcov",
            "--cov-report=xml:coverage.xml",
            "--cov-report=term-missing"
        ])
        
        if result == 0:
            print(f"\nCoverage report generated:")
            print(f"  HTML: {self.coverage_dir / 'index.html'}")
            print(f"  XML: {self.backend_dir / 'coverage.xml'}")
        
        return result
    
    def lint_code(self) -> int:
        """Run code linting."""
        print("Running code linting...")
        
        # Try to run flake8
        flake8_result = self.run_command(["python", "-m", "flake8", "app/", "tests/"])
        
        # Try to run black check
        black_result = self.run_command(["python", "-m", "black", "--check", "app/", "tests/"])
        
        # Try to run isort check
        isort_result = self.run_command(["python", "-m", "isort", "--check-only", "app/", "tests/"])
        
        return max(flake8_result, black_result, isort_result)
    
    def format_code(self) -> int:
        """Format code using black and isort."""
        print("Formatting code...")
        
        # Format with black
        black_result = self.run_command(["python", "-m", "black", "app/", "tests/"])
        
        # Sort imports with isort
        isort_result = self.run_command(["python", "-m", "isort", "app/", "tests/"])
        
        return max(black_result, isort_result)
    
    def clean_test_artifacts(self) -> int:
        """Clean test artifacts and cache files."""
        print("Cleaning test artifacts...")
        
        import shutil
        
        # Directories to clean
        clean_dirs = [
            self.backend_dir / "__pycache__",
            self.backend_dir / ".pytest_cache",
            self.backend_dir / "htmlcov",
            self.backend_dir / "test_uploads",
            self.backend_dir / ".coverage"
        ]
        
        # Files to clean
        clean_files = [
            self.backend_dir / "test.db",
            self.backend_dir / "coverage.xml",
            self.backend_dir / ".coverage"
        ]
        
        for directory in clean_dirs:
            if directory.exists():
                if directory.is_dir():
                    shutil.rmtree(directory)
                    print(f"Removed directory: {directory}")
                else:
                    directory.unlink()
                    print(f"Removed file: {directory}")
        
        for file_path in clean_files:
            if file_path.exists():
                file_path.unlink()
                print(f"Removed file: {file_path}")
        
        return 0


def main():
    """Main function to parse arguments and run tests."""
    parser = argparse.ArgumentParser(
        description="Test runner for Seele Resource Management System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --unit                    # Run unit tests only
  %(prog)s --integration --verbose   # Run integration tests with verbose output
  %(prog)s --all --coverage          # Run all tests with coverage
  %(prog)s --performance             # Run performance tests
  %(prog)s --smoke                   # Run smoke tests
  %(prog)s --lint                    # Run code linting
  %(prog)s --format                  # Format code
  %(prog)s --clean                   # Clean test artifacts
        """
    )
    
    # Test type options
    test_group = parser.add_mutually_exclusive_group()
    test_group.add_argument("--unit", action="store_true", help="Run unit tests only")
    test_group.add_argument("--integration", action="store_true", help="Run integration tests only")
    test_group.add_argument("--all", action="store_true", help="Run all tests (default)")
    test_group.add_argument("--performance", action="store_true", help="Run performance tests")
    test_group.add_argument("--security", action="store_true", help="Run security tests")
    test_group.add_argument("--smoke", action="store_true", help="Run smoke tests")
    
    # Action options
    action_group = parser.add_mutually_exclusive_group()
    action_group.add_argument("--lint", action="store_true", help="Run code linting")
    action_group.add_argument("--format", action="store_true", help="Format code")
    action_group.add_argument("--clean", action="store_true", help="Clean test artifacts")
    action_group.add_argument("--install-deps", action="store_true", help="Install test dependencies")
    action_group.add_argument("--coverage-report", action="store_true", help="Generate coverage report")
    
    # Modifier options
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--coverage", "-c", action="store_true", help="Generate coverage report")
    parser.add_argument("--no-setup", action="store_true", help="Skip test environment setup")
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    # Handle action options first
    if args.install_deps:
        return runner.install_dependencies()
    
    if args.lint:
        return runner.lint_code()
    
    if args.format:
        return runner.format_code()
    
    if args.clean:
        return runner.clean_test_artifacts()
    
    if args.coverage_report:
        return runner.generate_coverage_report()
    
    # Set up test environment unless skipped
    if not args.no_setup:
        setup_result = runner.setup_test_environment()
        if setup_result != 0:
            print("Failed to set up test environment")
            return setup_result
    
    # Run tests based on arguments
    if args.unit:
        return runner.run_unit_tests(args.verbose, args.coverage)
    elif args.integration:
        return runner.run_integration_tests(args.verbose, args.coverage)
    elif args.performance:
        return runner.run_performance_tests(args.verbose)
    elif args.security:
        return runner.run_security_tests(args.verbose)
    elif args.smoke:
        return runner.run_smoke_tests(args.verbose)
    else:
        # Default: run all tests
        return runner.run_all_tests(args.verbose, args.coverage)


if __name__ == "__main__":
    sys.exit(main())