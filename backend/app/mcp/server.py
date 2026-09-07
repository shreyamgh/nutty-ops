"""
Nutty Ops — Model Context Protocol (MCP) JSON-RPC 2.0 Server

Implements the open Model Context Protocol (2024-11-05) over stdio and HTTP.
Allows Claude Desktop, Cursor, OpenAI Agents, or custom agentic supervisors
to control and audit the Nutty Ops ERP system natively.
"""

import json
import sys
from typing import Any, Dict

import app.models  # Ensures all SQLAlchemy models and relationships are registered
from app.mcp.tools import MCP_TOOLS, execute_tool, DecimalEncoder

SERVER_NAME = "nutty-ops-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"


def handle_json_rpc(request: Dict[str, Any]) -> Dict[str, Any] | None:
    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params", {})

    # 1. Initialize Handshake
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {
                    "tools": {
                        "listChanged": False,
                    }
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION,
                },
            },
        }

    # 2. Initialized Notification (no response needed per spec)
    elif method == "notifications/initialized":
        return None

    # 3. Ping
    elif method == "ping":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {},
        }

    # 4. List Tools
    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": MCP_TOOLS,
            },
        }

    # 5. Call Tool
    elif method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        output = execute_tool(name=tool_name, arguments=arguments)
        is_error = "error" in output

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(output, indent=2, cls=DecimalEncoder),
                    }
                ],
                "isError": is_error,
            },
        }

    # Unknown Method
    else:
        if req_id is not None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Method '{method}' not found",
                },
            }
        return None


def run_stdio_server():
    """Run standard I/O loop for Claude Desktop / Cursor / LangChain MCP client."""
    sys.stderr.write(f"[{SERVER_NAME}] Starting stdio MCP server v{SERVER_VERSION}...\n")
    sys.stderr.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            req = json.loads(line)
            res = handle_json_rpc(req)
            if res is not None:
                sys.stdout.write(json.dumps(res, cls=DecimalEncoder) + "\n")
                sys.stdout.flush()
        except Exception as e:
            sys.stderr.write(f"[{SERVER_NAME}] Error processing request: {e}\n")
            sys.stderr.flush()


if __name__ == "__main__":
    run_stdio_server()
