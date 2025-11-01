#!/usr/bin/env python3
"""
Live Integration Test Runner
Runs integration tests against a live API server
"""

import sys
import subprocess
import time
import requests
import argparse
from pathlib import Path


def check_server(url="http://localhost:8000", max_attempts=3):
    """Check if server is running."""
    print(f"Checking if server is running at {url}...")
    for attempt in range(max_attempts):
        try:
            response = requests.get(f"{url}/", timeout=2)
            if response.status_code == 200:
                print(f"✅ Server is running!")
                return True
        except requests.exceptions.RequestException:
            if attempt < max_attempts - 1:
                time.sleep(1)
    return False


def start_server():
    """Start the API server."""
    print("\n" + "="*70)
    print("STARTING API SERVER")
    print("="*70)
    print("Starting server in background...")
    print("This may take a few seconds...")
    print()
    
    # Start server in background
    process = subprocess.Popen(
        [sys.executable, "start_api_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=Path(__file__).parent
    )
    
    # Wait for server to start
    print("Waiting for server to be ready...")
    for i in range(30):
        try:
            response = requests.get("http://localhost:8000/", timeout=2)
            if response.status_code == 200:
                print(f"✅ Server started successfully!")
                print()
                return process
        except requests.exceptions.RequestException:
            time.sleep(1)
            if i % 5 == 0:
                print(f"   Still waiting... ({i+1}s)")
    
    print("❌ Server failed to start")
    process.kill()
    return None


def run_live_tests(verbose=False, stop_on_fail=False):
    """Run live integration tests."""
    print("="*70)
    print("MCP FRAMEWORK - LIVE INTEGRATION TESTS")
    print("="*70)
    print()
    
    # Build pytest command
    cmd = [
        sys.executable, "-m", "pytest",
        "tests/test_live_integration.py",
        "-v",
        "-s",  # Show print statements
        "--tb=short"
    ]
    
    if stop_on_fail:
        cmd.append("-x")
    
    if verbose:
        cmd.append("-vv")
    
    print("Running tests...")
    print("Command:", " ".join(cmd))
    print("="*70)
    print()
    
    # Run tests
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent)
        return result.returncode
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\nError running tests: {e}")
        return 1


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run live integration tests against API server",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_live_tests.py                    # Check for running server, run tests
  python run_live_tests.py --start-server     # Start server automatically, run tests
  python run_live_tests.py --verbose          # Run with verbose output
  python run_live_tests.py --stop-on-fail     # Stop on first failure
  
IMPORTANT:
  Make sure the API server is running before running tests!
  Start it with: python start_api_server.py
  
  Or use --start-server to start it automatically.
        """
    )
    
    parser.add_argument(
        "--start-server",
        action="store_true",
        help="Automatically start the API server before running tests"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )
    
    parser.add_argument(
        "--stop-on-fail", "-x",
        action="store_true",
        help="Stop on first test failure"
    )
    
    args = parser.parse_args()
    
    server_process = None
    
    try:
        # Check if server is running or start it
        if args.start_server:
            server_process = start_server()
            if not server_process:
                print("\n❌ Failed to start server")
                print("Please start the server manually with: python start_api_server.py")
                sys.exit(1)
        else:
            if not check_server():
                print("\n❌ Server is not running!")
                print("\nPlease start the server first:")
                print("  python start_api_server.py")
                print("\nOr run with --start-server to start it automatically:")
                print("  python run_live_tests.py --start-server")
                sys.exit(1)
        
        # Run tests
        exit_code = run_live_tests(
            verbose=args.verbose,
            stop_on_fail=args.stop_on_fail
        )
        
        print()
        print("="*70)
        if exit_code == 0:
            print("✅ ALL LIVE INTEGRATION TESTS PASSED!")
        else:
            print("❌ SOME TESTS FAILED")
        print("="*70)
        
        return exit_code
        
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        return 1
    
    finally:
        # Clean up server if we started it
        if server_process:
            print("\n" + "="*70)
            print("STOPPING API SERVER")
            print("="*70)
            print("Shutting down server...")
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
                print("✅ Server stopped")
            except subprocess.TimeoutExpired:
                print("⚠️  Server didn't stop gracefully, killing...")
                server_process.kill()
            print("="*70)


if __name__ == "__main__":
    sys.exit(main())

