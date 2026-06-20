"""MIDAS Civil NX MCP Server - Minimal Working Prototype.

Exposes MIDAS Civil NX operations as MCP tools so Claude can control
structural engineering models via natural language.

Start with:
    python -m midas_mcp.server

Requires mock server running on port 5001 (for development without MIDAS):
    python tests/mocks/run_mock_server.py
"""

import os
from typing import Any
from dotenv import load_dotenv
from loguru import logger
import mcp.server.stdio
import mcp.types as types
from mcp.server import Server

from midas_mcp.midas.connection import MidasConnection, MidasConnectionError

load_dotenv()

# --- Server setup ---
app = Server("midas-civil")

_conn: MidasConnection | None = None


def get_connection() -> MidasConnection:
    """Get or create MIDAS connection (lazy init)."""
    global _conn
    if _conn is None or not _conn.is_connected():
        _conn = MidasConnection(
            base_url=os.getenv("MIDAS_BASE_URL", "http://localhost:5001"),
            api_key=os.getenv("MIDAS_API_KEY", "mock-dev-key"),
            mock_mode=os.getenv("MIDAS_MOCK_MODE", "true").lower() == "true",
        )
        _conn.connect()
    return _conn


# --- Tool definitions ---

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="node_create",
            description=(
                "Create one or more nodes (joints) in the MIDAS structural model. "
                "Each node is defined by X, Y, Z coordinates in the model's current unit system. "
                "Returns the created node IDs."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "nodes": {
                        "type": "array",
                        "description": "List of nodes to create",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer", "description": "Node ID (must be unique)"},
                                "x": {"type": "number", "description": "X coordinate"},
                                "y": {"type": "number", "description": "Y coordinate"},
                                "z": {"type": "number", "description": "Z coordinate"},
                            },
                            "required": ["id", "x", "y", "z"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["nodes"],
            },
        ),
        types.Tool(
            name="model_info",
            description=(
                "Get information about the current MIDAS model: name, units, "
                "node count, element count, and connection status."
            ),
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


# --- Tool implementations ---

@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
    try:
        conn = get_connection()

        if name == "node_create":
            return await _node_create(conn, arguments)
        elif name == "model_info":
            return await _model_info(conn)
        else:
            return [types.TextContent(type="text", text=f"Unknown tool: {name}")]

    except MidasConnectionError as e:
        logger.error(f"Connection error in tool {name}: {e}")
        return [types.TextContent(
            type="text",
            text=f"Connection error: {e}\n\nMake sure the mock server is running:\n  python tests/mocks/run_mock_server.py"
        )]
    except Exception as e:
        logger.error(f"Error in tool {name}: {e}")
        return [types.TextContent(type="text", text=f"Error: {e}")]


async def _node_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Create nodes in MIDAS model."""
    nodes = args["nodes"]

    assign_data = {}
    for node in nodes:
        assign_data[str(node["id"])] = {
            "X": node["x"],
            "Y": node["y"],
            "Z": node["z"],
        }

    conn.put("/db/NODE", data={"Assign": assign_data})

    node_ids = [n["id"] for n in nodes]
    lines = [f"Created {len(nodes)} node(s) successfully:"]
    for node in nodes:
        lines.append(f"  Node {node['id']}: ({node['x']}, {node['y']}, {node['z']})")

    return [types.TextContent(type="text", text="\n".join(lines))]


async def _model_info(conn: MidasConnection) -> list[types.TextContent]:
    """Get model info from MIDAS."""
    info = conn.get_model_info()
    node_data = conn.get("/db/NODE")
    elem_data = conn.get("/db/ELEM")

    node_count = len(node_data.get("data", {})) if isinstance(node_data.get("data"), dict) else 0
    elem_count = len(elem_data.get("data", {})) if isinstance(elem_data.get("data"), dict) else 0

    text = (
        f"Model: {info.get('name', 'Unknown')}\n"
        f"Version: {info.get('version', 'Unknown')}\n"
        f"Units: length={info.get('unit', {}).get('length', '?')}, "
        f"force={info.get('unit', {}).get('force', '?')}\n"
        f"Nodes: {node_count}\n"
        f"Elements: {elem_count}\n"
        f"Connection: {'Mock (dev mode)' if conn.config.mock_mode else 'Real MIDAS'}"
    )
    return [types.TextContent(type="text", text=text)]


# --- Entry point ---

async def main():
    logger.info("Starting MIDAS Civil NX MCP Server...")
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
