"""MIDAS Civil NX MCP Server.

Exposes MIDAS Civil NX operations as MCP tools so Claude can control
structural engineering models via natural language.

Start with:
    python -m midas_mcp.server

Requires mock server running on port 5001 (for development without MIDAS):
    python tests/mocks/run_mock_server.py

Real MIDAS API reference: https://github.com/MIDASIT-Co-Ltd/midas-civil-python
"""

import os
from typing import Any
from dotenv import load_dotenv
from loguru import logger
import mcp.server.stdio
import mcp.types as types
from mcp.server import Server

from midas_mcp.midas.connection import MidasConnection
from midas_mcp.exceptions import MidasConnectionError, MidasToolError

load_dotenv()

app = Server("midas-civil")
_conn: MidasConnection | None = None


def get_connection() -> MidasConnection:
    global _conn
    if _conn is None or not _conn.is_connected():
        _conn = MidasConnection(
            base_url=os.getenv("MIDAS_BASE_URL", "http://localhost:5001"),
            api_key=os.getenv("MIDAS_API_KEY", "mock-dev-key"),
            mock_mode=os.getenv("MIDAS_MOCK_MODE", "true").lower() == "true",
        )
        _conn.connect()
    return _conn


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="model_info",
            description="Get current MIDAS model info: name, units, node/element counts.",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="node_create",
            description=(
                "Create one or more nodes (joints) in the MIDAS model. "
                "Each node needs an ID and X/Y/Z coordinates in the model's current length unit."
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
                                "id":  {"type": "integer", "description": "Unique node ID"},
                                "x":   {"type": "number",  "description": "X coordinate"},
                                "y":   {"type": "number",  "description": "Y coordinate"},
                                "z":   {"type": "number",  "description": "Z coordinate"},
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
            name="element_create",
            description=(
                "Create beam/truss/frame elements connecting existing nodes. "
                "Requires node IDs (must already exist), material ID, and section ID."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "elements": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id":       {"type": "integer", "description": "Unique element ID"},
                                "type":     {"type": "string",  "enum": ["BEAM", "TRUSS", "TENDON"], "description": "Element type"},
                                "node_i":   {"type": "integer", "description": "Start node ID"},
                                "node_j":   {"type": "integer", "description": "End node ID"},
                                "material": {"type": "integer", "description": "Material ID"},
                                "section":  {"type": "integer", "description": "Section ID"},
                                "angle":    {"type": "number",  "description": "Beta angle (degrees), default 0"},
                            },
                            "required": ["id", "type", "node_i", "node_j", "material", "section"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["elements"],
            },
        ),
        types.Tool(
            name="material_create",
            description=(
                "Define a material in the MIDAS model. "
                "Supports steel and concrete with standard or custom properties."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id":       {"type": "integer", "description": "Material ID"},
                    "name":     {"type": "string",  "description": "Material name (e.g. 'A992', 'f\'c=4000psi')"},
                    "type":     {"type": "string",  "enum": ["STEEL", "CONC", "USER"], "description": "Material type"},
                    "standard": {"type": "string",  "description": "Standard code (e.g. 'ASTM(S)', 'ASTM(RC)')"},
                    "grade":    {"type": "string",  "description": "Grade designation (e.g. 'A992', 'A36')"},
                    "E":        {"type": "number",  "description": "Elastic modulus (override, optional)"},
                    "nu":       {"type": "number",  "description": "Poisson's ratio (override, optional)"},
                },
                "required": ["id", "name", "type"],
            },
        ),
        types.Tool(
            name="section_create",
            description=(
                "Define a cross-section from a standard database (AISC, AASHTO) or with custom dimensions. "
                "For standard shapes: provide shape and designation. For custom: provide section properties."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id":          {"type": "integer", "description": "Section ID"},
                    "name":        {"type": "string",  "description": "Section name"},
                    "source":      {"type": "string",  "enum": ["DB", "USER"], "description": "'DB' for standard library, 'USER' for custom"},
                    "shape":       {"type": "string",  "description": "Shape code: 'H' (W-shape), 'B' (box), 'T' (tube) etc. (DB mode)"},
                    "standard":    {"type": "string",  "description": "Standard: 'AISC', 'AASHTO' (DB mode)"},
                    "designation": {"type": "string",  "description": "Section designation: 'W16x67', 'W8x35' (DB mode)"},
                    "A":   {"type": "number", "description": "Area (USER mode)"},
                    "Iy":  {"type": "number", "description": "Moment of inertia about y-axis (USER mode)"},
                    "Iz":  {"type": "number", "description": "Moment of inertia about z-axis (USER mode)"},
                },
                "required": ["id", "name", "source"],
            },
        ),
        types.Tool(
            name="boundary_support",
            description=(
                "Assign supports (boundary conditions) to nodes. "
                "Use 'pin' (fix translation), 'fix' (all 6 DOF), 'roller' (vertical only), "
                "or a 7-char string like '1111000' (Dx Dy Dz Rx Ry Rz Rw)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "supports": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "node_id":    {"type": "integer", "description": "Node ID to support"},
                                "constraint": {"type": "string",  "description": "'pin', 'fix', 'roller', or '1110000'"},
                            },
                            "required": ["node_id", "constraint"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["supports"],
            },
        ),
        types.Tool(
            name="loadcase_create",
            description="Create one or more static load cases in the MIDAS model.",
            inputSchema={
                "type": "object",
                "properties": {
                    "cases": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id":   {"type": "integer", "description": "Load case ID"},
                                "name": {"type": "string",  "description": "Load case name (e.g. 'Dead Load', 'HL-93')"},
                                "type": {"type": "string",  "description": "MIDAS load type code: 'D'=dead, 'L'=live, 'W'=wind, 'USER'=user-defined"},
                            },
                            "required": ["id", "name", "type"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["cases"],
            },
        ),
        types.Tool(
            name="load_selfweight",
            description="Apply self-weight (gravity) load to a load case.",
            inputSchema={
                "type": "object",
                "properties": {
                    "loadcase_name": {"type": "string", "description": "Load case name to apply self-weight to"},
                    "factor":        {"type": "number", "description": "Multiplier (default -1.0 for gravity in Z direction)"},
                },
                "required": ["loadcase_name"],
            },
        ),
        types.Tool(
            name="analysis_run",
            description=(
                "Run linear static analysis on the current MIDAS model. "
                "Model must have nodes, elements, boundary conditions, and load cases defined."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="result_reactions",
            description="Get support reactions after analysis. Returns forces and moments at each support node.",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="result_displacements",
            description="Get node displacements after analysis.",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="section_create_composite",
            description=(
                "Define a steel-concrete composite I-girder section (钢板组合梁). "
                "The steel plate girder is defined by web and flange dimensions; "
                "the concrete slab sits on top. Used for composite bridge superstructures."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id":   {"type": "integer", "description": "Section ID"},
                    "name": {"type": "string",  "description": "Section name, e.g. 'G1-MID'"},
                    "Hw":   {"type": "number",  "description": "Web height (m)"},
                    "Tw":   {"type": "number",  "description": "Web thickness (m)"},
                    "B1":   {"type": "number",  "description": "Top flange width (m)"},
                    "TF1":  {"type": "number",  "description": "Top flange thickness (m)"},
                    "B2":   {"type": "number",  "description": "Bottom flange width (m)"},
                    "TF2":  {"type": "number",  "description": "Bottom flange thickness (m)"},
                    "Bc":   {"type": "number",  "description": "Effective slab width (m)"},
                    "tc":   {"type": "number",  "description": "Slab thickness (m)"},
                    "Hh":   {"type": "number",  "description": "Haunch height (m), 0 if none"},
                    "EsEc": {"type": "number",  "description": "Modular ratio Es/Ec (default 7.0 for steel/concrete)"},
                },
                "required": ["id", "name", "Hw", "Tw", "B1", "TF1", "B2", "TF2", "Bc", "tc"],
            },
        ),
    ]


# ---------------------------------------------------------------------------
# Tool dispatcher
# ---------------------------------------------------------------------------

@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
    try:
        conn = get_connection()
        dispatch = {
            "model_info":          lambda: _model_info(conn),
            "node_create":         lambda: _node_create(conn, arguments),
            "element_create":      lambda: _element_create(conn, arguments),
            "material_create":     lambda: _material_create(conn, arguments),
            "section_create":      lambda: _section_create(conn, arguments),
            "boundary_support":    lambda: _boundary_support(conn, arguments),
            "loadcase_create":     lambda: _loadcase_create(conn, arguments),
            "load_selfweight":     lambda: _load_selfweight(conn, arguments),
            "analysis_run":        lambda: _analysis_run(conn),
            "result_reactions":    lambda: _result_reactions(conn),
            "result_displacements":      lambda: _result_displacements(conn),
            "section_create_composite":  lambda: _section_create_composite(conn, arguments),
        }
        if name not in dispatch:
            return [types.TextContent(type="text", text=f"Unknown tool: {name}")]
        return await dispatch[name]()

    except MidasConnectionError as e:
        return [types.TextContent(type="text", text=f"Connection error: {e}\n\nIs mock server running?\n  python tests/mocks/run_mock_server.py")]
    except Exception as e:
        logger.error(f"Tool {name} failed: {e}")
        return [types.TextContent(type="text", text=f"Error in {name}: {e}")]


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

async def _model_info(conn: MidasConnection) -> list[types.TextContent]:
    info = conn.get_model_info()
    node_resp = conn.get("/db/NODE")
    elem_resp = conn.get("/db/ELEM")
    matl_resp = conn.get("/db/MATL")
    sect_resp = conn.get("/db/SECT")

    def count(resp: dict, key: str) -> int:
        d = resp.get("data", {})
        if isinstance(d, dict):
            return len(d)
        return 0

    lines = [
        f"Model:    {info.get('name', 'Unknown')}",
        f"Version:  {info.get('version', '?')}",
        f"Units:    length={info.get('unit', {}).get('length', '?')}, force={info.get('unit', {}).get('force', '?')}",
        f"Nodes:    {count(node_resp, 'NODE')}",
        f"Elements: {count(elem_resp, 'ELEM')}",
        f"Materials:{count(matl_resp, 'MATL')}",
        f"Sections: {count(sect_resp, 'SECT')}",
        f"Mode:     {'Mock (dev)' if conn.config.mock_mode else 'Real MIDAS'}",
    ]
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _node_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    nodes = args["nodes"]
    assign = {str(n["id"]): {"X": n["x"], "Y": n["y"], "Z": n["z"]} for n in nodes}
    conn.put("/db/NODE", data={"Assign": assign})
    lines = [f"Created {len(nodes)} node(s):"]
    for n in nodes:
        lines.append(f"  Node {n['id']}: ({n['x']}, {n['y']}, {n['z']})")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _element_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    elements = args["elements"]
    assign = {}
    for e in elements:
        assign[str(e["id"])] = {
            "TYPE":  e["type"],
            "MATL":  e["material"],
            "SECT":  e["section"],
            "NODE":  [e["node_i"], e["node_j"]],  # real MIDAS uses NODE not NODES
            "ANGLE": e.get("angle", 0),
        }
    conn.put("/db/ELEM", data={"Assign": assign})
    lines = [f"Created {len(elements)} element(s):"]
    for e in elements:
        lines.append(f"  Elem {e['id']}: {e['type']} N{e['node_i']}→N{e['node_j']} (matl={e['material']}, sect={e['section']})")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _material_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    data: dict[str, Any] = {
        "NAME":  args["name"],
        "TYPE":  args["type"],
    }
    if "standard" in args:
        data["STANDARD"] = args["standard"]
    if "grade" in args:
        data["DB"] = args["grade"]
    if "E" in args:
        data["ELAST"] = args["E"]
    if "nu" in args:
        data["POISN"] = args["nu"]

    conn.put("/db/MATL", data={"Assign": {str(args["id"]): data}})
    return [types.TextContent(type="text", text=f"Created material {args['id']}: {args['name']} ({args['type']})")]


async def _section_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    if args["source"] == "DB":
        data: dict[str, Any] = {
            "NAME":     args["name"],
            "SHAPE":    args.get("shape", "H"),
            "STANDARD": args.get("standard", "AISC"),
            "DB":       args.get("designation", args["name"]),
        }
    else:
        data = {
            "NAME":  args["name"],
            "SHAPE": "USER",
            "A":     args.get("A", 0),
            "IY":    args.get("Iy", 0),
            "IZ":    args.get("Iz", 0),
        }
    conn.put("/db/SECT", data={"Assign": {str(args["id"]): data}})
    label = args.get("designation", args["name"])
    return [types.TextContent(type="text", text=f"Created section {args['id']}: {label} ({args['source']})")]


async def _section_create_composite(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Steel-concrete composite I-girder section (MIDAS SECTTYPE=COMPOSITE, SHAPE=I)."""
    EsEc = args.get("EsEc", 7.0)
    data: dict[str, Any] = {
        "SECTTYPE": "COMPOSITE",
        "SECT_NAME": args["name"],
        "SECT_BEFORE": {
            "SHAPE": "I",
            "SECT_I": {
                "vSIZE": [
                    args["Hw"],   # web height
                    args["Tw"],   # web thickness
                    args["B1"],   # top flange width
                    args["TF1"],  # top flange thickness
                    args["B2"],   # bottom flange width
                    args["TF2"],  # bottom flange thickness
                ],
            },
            "MATL_ELAST":     EsEc,
            "MATL_DENS":      1.0,
            "MATL_POIS_S":    0,
            "MATL_POIS_C":    0,
            "MATL_THERMAL":   0,
            "USE_MULTI_ELAST": False,
            "LONGTERM_ESEC":  0,
            "SHRINK_ESEC":    0,
            "USE_SHEAR_DEFORM": True,
            "USE_WARPING_EFFECT": False,
        },
        "SECT_AFTER": {
            "SLAB": [args["Bc"], args["tc"], args.get("Hh", 0)],
        },
    }
    conn.put("/db/SECT", data={"Assign": {str(args["id"]): data}})
    return [types.TextContent(
        type="text",
        text=(
            f"Created composite section {args['id']}: {args['name']}\n"
            f"  Web: {args['Hw']}×{args['Tw']} m\n"
            f"  Top flange: {args['B1']}×{args['TF1']} m\n"
            f"  Bottom flange: {args['B2']}×{args['TF2']} m\n"
            f"  Slab: width={args['Bc']} m, t={args['tc']} m, haunch={args.get('Hh',0)} m\n"
            f"  Modular ratio Es/Ec={EsEc}"
        ),
    )]


async def _boundary_support(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    supports = args["supports"]
    assign = {}
    _sup_count = 1
    for s in supports:
        c = s["constraint"]
        if c == "pin":    c = "1110000"
        elif c == "fix":  c = "1111111"
        elif c == "roller": c = "0010000"
        if len(c) < 7:
            c = c + "0" * (7 - len(c))
        # Real MIDAS endpoint: /db/cons  format: ITEMS array with CONSTRAINT string
        assign[str(s["node_id"])] = {
            "ITEMS": [{"ID": _sup_count, "CONSTRAINT": c[:7], "GROUP_NAME": ""}]
        }
        _sup_count += 1
    conn.put("/db/cons", data={"Assign": assign})
    lines = [f"Assigned supports to {len(supports)} node(s):"]
    for s in supports:
        lines.append(f"  Node {s['node_id']}: {s['constraint']}")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _loadcase_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    cases = args["cases"]
    assign = {}
    for c in cases:
        assign[str(c["id"])] = {
            "NO":   c["id"],
            "NAME": c["name"],
            "TYPE": c["type"],
        }
    conn.put("/db/STLD", data={"Assign": assign})
    lines = [f"Created {len(cases)} load case(s):"]
    for c in cases:
        lines.append(f"  LC {c['id']}: {c['name']} ({c['type']})")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _load_selfweight(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    lcname = args["loadcase_name"]
    factor = args.get("factor", -1.0)
    conn.put("/db/SELF", data={"Assign": {"1": {"LCNAME": lcname, "GX": 0, "GY": 0, "GZ": factor}}})
    return [types.TextContent(type="text", text=f"Applied self-weight (factor={factor}) to load case '{lcname}'")]


async def _analysis_run(conn: MidasConnection) -> list[types.TextContent]:
    resp = conn.post("/analysis/run")
    data = resp.get("data", {})
    status = data.get("status", "unknown")
    warnings = data.get("warnings", 0)
    errors = data.get("errors", 0)
    msg = data.get("message", "")
    text = f"Analysis {status}\n  Warnings: {warnings}\n  Errors: {errors}\n  {msg}"
    return [types.TextContent(type="text", text=text)]


async def _result_reactions(conn: MidasConnection) -> list[types.TextContent]:
    resp = conn.get("/post/reactions")
    data = resp.get("data", {})
    nodes = data.get("NODE", {})
    if not nodes:
        return [types.TextContent(type="text", text="No reaction data. Run analysis first.")]
    lines = ["Support Reactions:"]
    for nid, r in nodes.items():
        lines.append(f"  Node {nid}: FX={r.get('FX',0):.3f}  FY={r.get('FY',0):.3f}  FZ={r.get('FZ',0):.3f}")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _result_displacements(conn: MidasConnection) -> list[types.TextContent]:
    resp = conn.get("/post/displacements")
    data = resp.get("data", {})
    nodes = data.get("NODE", {})
    if not nodes:
        return [types.TextContent(type="text", text="No displacement data. Run analysis first.")]
    lines = ["Node Displacements:"]
    for nid, d in nodes.items():
        lines.append(f"  Node {nid}: UX={d.get('UX',0):.6f}  UY={d.get('UY',0):.6f}  UZ={d.get('UZ',0):.6f}")
    return [types.TextContent(type="text", text="\n".join(lines))]


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

async def main():
    logger.info("Starting MIDAS Civil NX MCP Server...")
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
