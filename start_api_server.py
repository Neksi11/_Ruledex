#!/usr/bin/env python3
"""
Simple script to start the REST API Server.

This script starts the FastAPI REST API server which provides
HTTP endpoints for the MCP Framework.

Usage:
    python start_api_server.py
    
    Optional arguments:
        --host HOST     Host to bind to (default: 0.0.0.0)
        --port PORT     Port to bind to (default: 8000)
        --no-reload     Disable auto-reload
"""

import sys
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def main():
    """Start the API server."""
    parser = argparse.ArgumentParser(description="Start the MCP Framework REST API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to (default: 8000)")
    parser.add_argument("--no-reload", action="store_true", help="Disable auto-reload")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("MCP FRAMEWORK - REST API SERVER")
    print("=" * 60)
    print()
    print(f"Starting API server on {args.host}:{args.port}...")
    print(f"API Documentation: http://localhost:{args.port}/docs")
    print(f"ReDoc Documentation: http://localhost:{args.port}/redoc")
    print(f"Health Check: http://localhost:{args.port}/health")
    print(f"Dashboard: http://localhost:{args.port}/dashboard")
    print()
    if not args.no_reload:
        print("Auto-reload is ENABLED (development mode)")
    else:
        print("Auto-reload is DISABLED (production mode)")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    print()
    
    try:
        import uvicorn
        uvicorn.run(
            "src.api:app",
            host=args.host,
            port=args.port,
            reload=not args.no_reload,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n\nAPI Server stopped by user")
    except Exception as e:
        print(f"\n\nError starting API Server: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

