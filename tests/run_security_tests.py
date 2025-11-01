#!/usr/bin/env python3
"""
Run security and edge case tests for MCP Framework.
This script runs comprehensive security penetration tests and edge case tests.
"""

import sys
import subprocess
import argparse
import time
import requests
from pathlib import Path


def check_server(url="http://localhost:8000", timeout=5):
    """Check if API server is running."""
    try:
        response = requests.get(f"{url}/health", timeout=timeout)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False


def wait_for_server(url="http://localhost:8000", max_wait=30):
    """Wait for server to be ready."""
    print(f"Waiting for server at {url}...")
    start_time = time.time()
    
    while time.time() - start_time < max_wait:
        if check_server(url):
            print("✓ Server is ready!")
            return True
        time.sleep(1)
        print(".", end="", flush=True)
    
    print("\n✗ Server did not start in time")
    return False


def run_security_tests(verbose=False, stop_on_fail=False):
    """Run security penetration tests."""
    print("="*70)
    print("SECURITY PENETRATION TESTS")
    print("="*70)
    print()
    
    cmd = [
        sys.executable, "-m", "pytest",
        "tests/test_security_vulnerabilities.py",
        "-v",
        "-s",
        "--tb=short"
    ]
    
    if stop_on_fail:
        cmd.append("-x")
    
    if verbose:
        cmd.append("-vv")
    
    print("Running security tests...")
    print("Command:", " ".join(cmd))
    print("="*70)
    print()
    
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent)
        return result.returncode
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\nError running tests: {e}")
        return 1


def run_edge_case_tests(verbose=False, stop_on_fail=False):
    """Run edge case and boundary tests."""
    print("\n")
    print("="*70)
    print("EDGE CASE AND BOUNDARY TESTS")
    print("="*70)
    print()
    
    cmd = [
        sys.executable, "-m", "pytest",
        "tests/test_edge_cases.py",
        "-v",
        "-s",
        "--tb=short"
    ]
    
    if stop_on_fail:
        cmd.append("-x")
    
    if verbose:
        cmd.append("-vv")
    
    print("Running edge case tests...")
    print("Command:", " ".join(cmd))
    print("="*70)
    print()
    
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent)
        return result.returncode
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\nError running tests: {e}")
        return 1


def run_all_tests(verbose=False, stop_on_fail=False):
    """Run all security and edge case tests."""
    print("="*70)
    print("MCP FRAMEWORK - COMPREHENSIVE SECURITY TESTS")
    print("="*70)
    print()
    
    # Run security tests
    security_result = run_security_tests(verbose, stop_on_fail)
    
    # Run edge case tests
    edge_case_result = run_edge_case_tests(verbose, stop_on_fail)
    
    return security_result + edge_case_result


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run security and edge case tests for MCP Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_security_tests.py                    # Run all tests
  python run_security_tests.py --security-only    # Run only security tests
  python run_security_tests.py --edge-only        # Run only edge case tests
  python run_security_tests.py --verbose          # Run with verbose output
  python run_security_tests.py --stop-on-fail     # Stop on first failure
  
IMPORTANT:
  Make sure the API server is running before running tests!
  Start it with: python start_api_server.py
        """
    )
    
    parser.add_argument(
        "--security-only",
        action="store_true",
        help="Run only security penetration tests"
    )
    
    parser.add_argument(
        "--edge-only",
        action="store_true",
        help="Run only edge case and boundary tests"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Run tests with verbose output"
    )
    
    parser.add_argument(
        "--stop-on-fail",
        action="store_true",
        help="Stop on first test failure"
    )
    
    parser.add_argument(
        "--no-server-check",
        action="store_true",
        help="Skip server availability check"
    )
    
    args = parser.parse_args()
    
    # Check if server is running
    if not args.no_server_check:
        if not check_server():
            print("\n❌ Server is not running!")
            print("\nPlease start the server first:")
            print("  python start_api_server.py")
            print("\nOr skip this check with --no-server-check")
            sys.exit(1)
        print("✓ Server is running\n")
    
    # Run tests
    if args.security_only:
        exit_code = run_security_tests(args.verbose, args.stop_on_fail)
    elif args.edge_only:
        exit_code = run_edge_case_tests(args.verbose, args.stop_on_fail)
    else:
        exit_code = run_all_tests(args.verbose, args.stop_on_fail)
    
    # Print summary
    print()
    print("="*70)
    if exit_code == 0:
        print("✅ ALL TESTS PASSED!")
    else:
        print("❌ SOME TESTS FAILED")
    print("="*70)
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

