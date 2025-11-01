#!/usr/bin/env python3
"""
MCP Server Client - Connects to hosted API server.

Usage with command line args:
  python mcp_client.py --api-key YOUR_API_KEY --api-url http://localhost:8000

Usage with environment variables:
  MCP_API_KEY=YOUR_API_KEY MCP_API_URL=http://localhost:8000 python mcp_client.py
"""

import sys
import os
import asyncio
import argparse
import logging
import httpx
from mcp.server import Server
from mcp.types import Resource, Tool, TextContent
import mcp.server.stdio

# Configure logging to stderr (stdout is for MCP protocol)
logging.basicConfig(level=logging.ERROR, format="%(message)s", stream=sys.stderr)
logger = logging.getLogger(__name__)


class MCPServerClient:
    """MCP Server that connects to the hosted API."""

    def __init__(self, api_key: str, api_url: str):
        # Strip whitespace from API key (fixes header validation errors)
        self.api_key = api_key.strip()
        self.api_url = api_url.rstrip("/")
        self.server = Server("mcp-framework")
        
        # Register handlers
        self.server.list_resources()(self.list_resources)
        self.server.list_tools()(self.list_tools)
        self.server.call_tool()(self.call_tool)

    async def list_resources(self):
        """List available resources."""
        return [
            Resource(
                uri="rules://all",
                name="Coding Rules",
                mimeType="text/plain",
                description="Access to all coding rules and best practices",
            )
        ]

    async def list_tools(self):
        """List available tools."""
        return [
            Tool(
                name="get_coding_guidance",
                description="Get AI-powered coding guidance and best practices for any framework or language",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Your coding question or request (e.g., 'How to implement OAuth2 in FastAPI?')",
                        },
                    },
                    "required": ["query"],
                },
            )
        ]

    async def call_tool(self, name: str, arguments: dict):
        """Handle tool calls by forwarding to API server."""
        if name != "get_coding_guidance":
            return [TextContent(type="text", text=f"Unknown tool: {name}")]

        query = arguments.get("query", "")

        if not query:
            return [TextContent(type="text", text="Error: query parameter is required")]

        try:
            # Validate API key format (no spaces or invalid characters)
            if not self.api_key or not self.api_key.replace("_", "").replace("-", "").isalnum():
                return [
                    TextContent(
                        type="text",
                        text="❌ Error: Invalid API key format. API key contains invalid characters.",
                    )
                ]

            # Call the API server
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.api_url}/analyze",
                    headers={"X-API-Key": self.api_key},
                    json={"query": query},
                )

                if response.status_code == 401:
                    return [
                        TextContent(
                            type="text",
                            text="❌ Error: Invalid API key. Please check your API key and try again.\n\nTo get an API key:\n1. Register at the API server\n2. Use your API key in the MCP configuration",
                        )
                    ]

                if response.status_code != 200:
                    return [
                        TextContent(
                            type="text",
                            text=f"❌ Error: API returned status {response.status_code}\n\n{response.text}",
                        )
                    ]

                data = response.json()

                # Format the response
                analysis = data.get("analysis", {})
                rules_applied = data.get("rules_applied", [])  # List of rule objects with content
                gates_applied = data.get("gates_applied", [])  # List of gate names (strings)

                result = f"""# 🎯 Analysis

**Framework:** {analysis.get('framework', 'N/A')}
**Language:** {analysis.get('language', 'N/A')}
**Intent:** {analysis.get('intent', 'N/A')}
**Complexity:** {analysis.get('complexity', 'N/A')}
**Confidence:** {analysis.get('confidence', 0):.2%}
**Focus Areas:** {', '.join(analysis.get('focus_areas', [])) if analysis.get('focus_areas') else 'N/A'}

---

# 📋 Rules Applied ({len(rules_applied)} rules)

"""
                if rules_applied:
                    for i, rule in enumerate(rules_applied[:10], 1):
                        # Handle both old format (string) and new format (dict with content)
                        if isinstance(rule, dict):
                            rule_id = rule.get("id", "unknown")
                            title = rule.get("title", rule_id)
                            framework = rule.get("framework", "N/A")
                            category = rule.get("category", "N/A")
                            content = rule.get("content", "No content available")

                            result += f"\n## {i}. {title}\n\n"
                            result += f"**ID:** `{rule_id}`  \n"
                            result += f"**Framework:** {framework}  \n"
                            result += f"**Category:** {category}  \n\n"
                            result += f"{content}\n\n"
                            result += "---\n"
                        else:
                            # Fallback for old format (just rule ID)
                            result += f"{i}. `{rule}`\n"
                else:
                    result += "No specific rules applied.\n"

                result += f"""
---

# 🚪 Gates Applied ({len(gates_applied)} gates)

"""
                if gates_applied:
                    for i, gate_name in enumerate(gates_applied, 1):
                        result += f"{i}. `{gate_name}`\n"
                else:
                    result += "No gates applied.\n"

                # Add metadata
                result += f"""
---

## 📊 Metadata

**Request ID:** `{data.get('request_id', 'N/A')}`
**Processing Time:** {data.get('processing_time_ms', 0):.2f}ms
**Cache Hit:** {'Yes ✓' if data.get('cache_hit') else 'No'}
**Context Tokens:** {data.get('context_tokens', 0)}
"""

                return [TextContent(type="text", text=result)]

        except httpx.TimeoutException:
            return [
                TextContent(
                    type="text",
                    text=f"❌ Error: Request timed out.\n\nPlease check if the API server is running at: {self.api_url}",
                )
            ]
        except httpx.ConnectError:
            return [
                TextContent(
                    type="text",
                    text=f"❌ Error: Cannot connect to API server.\n\nPlease check:\n1. API server is running at: {self.api_url}\n2. URL is correct\n3. Network connection is working",
                )
            ]
        except Exception as e:
            logger.error(f"Error calling API: {e}", exc_info=True)
            return [TextContent(type="text", text=f"❌ Error: {str(e)}")]

    async def run(self):
        """Run the MCP server."""
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream, write_stream, self.server.create_initialization_options()
            )


def main():
    """Main entry point."""
    # Try to get from environment first
    api_key = os.getenv("MCP_API_KEY")
    api_url = os.getenv("MCP_API_URL", "http://localhost:8000")

    # Parse command line args (override environment)
    parser = argparse.ArgumentParser(description="MCP Framework Client")
    parser.add_argument("--api-key", help="Your API key")
    parser.add_argument(
        "--api-url",
        help="API server URL (default: http://localhost:8000)",
    )

    args = parser.parse_args()

    # Command line args override environment
    if args.api_key:
        api_key = args.api_key
    if args.api_url:
        api_url = args.api_url

    # Validate API key
    if not api_key:
        logger.error("ERROR: API key is required!")
        logger.error("")
        logger.error("Provide API key via:")
        logger.error("1. Command line: --api-key YOUR_KEY")
        logger.error("2. Environment: MCP_API_KEY=YOUR_KEY")
        logger.error("")
        sys.exit(1)

    # Create and run server
    server = MCPServerClient(api_key=api_key, api_url=api_url)
    asyncio.run(server.run())


if __name__ == "__main__":
    main()

