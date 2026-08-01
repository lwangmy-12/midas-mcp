"""MIDAS Civil NX MCP Server.

Exposes MIDAS Civil NX operations as MCP tools so Claude can control
structural engineering models via natural language.

Start with:
    python -m midas_mcp.server

Requires mock server running on port 5001 (for development without MIDAS):
    python tests/mocks/run_mock_server.py

Real MIDAS API reference: https://github.com/MIDASIT-Co-Ltd/midas-civil-python
"""

import json
import math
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
        # ---- Model / Project ----
        types.Tool(
            name="model_info",
            description="Get current MIDAS model info: name, units, node/element counts.",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="model_create",
            description="Create a new MIDAS model and reset the current in-memory model state.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Model name"},
                    "unit": {
                        "type": "object",
                        "description": "Optional unit configuration for the new model",
                        "properties": {
                            "length": {"type": "string", "description": "Length unit, e.g. m or ft"},
                            "force": {"type": "string", "description": "Force unit, e.g. kN or kip"},
                        },
                    },
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="model_open",
            description="Open an existing MIDAS model by file path or model identifier.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path or identifier of the model to open"},
                },
                "required": ["path"],
            },
        ),
        types.Tool(
            name="model_save",
            description="Save the current MIDAS model to a file path or model repository.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path or identifier to save the current model"},
                },
                "required": ["path"],
            },
        ),
        types.Tool(
            name="unit_set",
            description=(
                "Set the unit system for the MIDAS model. "
                "Call before creating any geometry. Common combos: SI (m/kN), US (ft/kip)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "length": {"type": "string", "enum": ["M", "CM", "MM", "FT", "IN"], "description": "Length unit"},
                    "force":  {"type": "string", "enum": ["KN", "N", "KGF", "TONF", "LBF", "KIPS"], "description": "Force unit"},
                },
                "required": ["length", "force"],
            },
        ),
        # ---- Geometry ----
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
                "Create beam or truss elements connecting existing nodes. "
                "BEAM for composite girders and cross-frame chords; TRUSS for cross-frame diagonals (angle sections). "
                "Requires node IDs, material ID, and section ID."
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
                                "type":     {"type": "string",  "enum": ["BEAM", "TRUSS"], "description": "Element type"},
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
            name="geometry_span_generate",
            description=(
                "Generate nodes and beam elements along a bridge span alignment — straight or horizontal curve. "
                "This is the correct way to build a span: nodes are placed at equal spacing (≤ element_spacing) "
                "along the arc, then BEAM elements connect consecutive nodes on each girder line. "
                "For a curved bridge, provide alignment.type='curve', alignment.radius=R (m), and alignment.direction='left'|'right'. "
                "For a multi-girder grillage, provide girder_offsets as lateral distances from the centerline (m, positive=left). "
                "Returns next available node and element IDs."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "span_length":      {"type": "number",  "description": "Total arc length of the span (m)"},
                    "element_spacing":  {"type": "number",  "description": "Maximum element length (m). Span is divided into equal segments ≤ this value. Default 2.0"},
                    "material_id":      {"type": "integer", "description": "Material ID assigned to elements"},
                    "section_id":       {"type": "integer", "description": "Section ID assigned to elements"},
                    "start_node_id":    {"type": "integer", "description": "First node ID to use (default 1)"},
                    "start_element_id": {"type": "integer", "description": "First element ID to use (default 1)"},
                    "girder_offsets": {
                        "type": "array",
                        "items": {"type": "number"},
                        "description": (
                            "Lateral offsets from centerline (m) for each girder, positive=left of travel direction. "
                            "E.g. [-8, 0, 8] for 3 girders at 8 m spacing. Default [0] (centerline spine model)."
                        ),
                    },
                    "alignment": {
                        "type": "object",
                        "description": "Bridge horizontal alignment",
                        "properties": {
                            "type":          {"type": "string", "enum": ["straight", "curve"], "description": "Alignment type"},
                            "radius":        {"type": "number", "description": "Curve radius (m), required for type='curve'"},
                            "direction":     {"type": "string", "enum": ["left", "right"], "description": "Curve direction, default 'left'"},
                            "start_x":       {"type": "number", "description": "Start X coordinate (m), default 0"},
                            "start_y":       {"type": "number", "description": "Start Y coordinate (m), default 0"},
                            "start_z":       {"type": "number", "description": "Start Z coordinate (elevation, m), default 0"},
                            "start_bearing": {"type": "number", "description": "Initial bearing (degrees from +X axis counterclockwise), default 0"},
                        },
                        "required": ["type"],
                    },
                },
                "required": ["span_length", "material_id", "section_id"],
            },
        ),
        # ---- Materials ----
        types.Tool(
            name="material_create",
            description=(
                "Define a material. For STEEL provide E (MPa) and unit_weight (kN/m³). "
                "For CONC provide E and Poisson's ratio. "
                "Common values: Q355C → E=206000 MPa, unitw=78.5 kN/m³; C50 → E=34500 MPa, nu=0.2, unitw=25 kN/m³."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id":       {"type": "integer", "description": "Material ID"},
                    "name":     {"type": "string",  "description": "Material name, e.g. 'Q355C', 'C50'"},
                    "type":     {"type": "string",  "enum": ["STEEL", "CONC", "USER"], "description": "Material type"},
                    "E":        {"type": "number",  "description": "Elastic modulus (MPa if SI)"},
                    "nu":       {"type": "number",  "description": "Poisson's ratio, default 0.3 steel / 0.2 concrete"},
                    "unitw":    {"type": "number",  "description": "Unit weight (kN/m³), default 78.5 steel / 25 concrete"},
                    "standard": {"type": "string",  "description": "Standard code (optional, e.g. 'GB(S)', 'ASTM(S)')"},
                    "grade":    {"type": "string",  "description": "Grade designation (optional, for DB lookup)"},
                },
                "required": ["id", "name", "type"],
            },
        ),
        # ---- Sections ----
        types.Tool(
            name="section_create",
            description=(
                "Define a cross-section from standard DB (AISC W-shapes, etc.) or with custom properties. "
                "DB mode: provide shape + standard + designation. USER mode: provide A, Iy, Iz directly."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id":          {"type": "integer", "description": "Section ID"},
                    "name":        {"type": "string",  "description": "Section name"},
                    "source":      {"type": "string",  "enum": ["DB", "USER"], "description": "'DB' for standard library, 'USER' for custom"},
                    "shape":       {"type": "string",  "description": "Shape code: 'H' (W-shape), 'B' (box) — DB mode"},
                    "standard":    {"type": "string",  "description": "Standard: 'AISC', 'AASHTO' — DB mode"},
                    "designation": {"type": "string",  "description": "Section designation: 'W16x67' — DB mode"},
                    "A":           {"type": "number",  "description": "Area (USER mode)"},
                    "Iy":          {"type": "number",  "description": "Moment of inertia about y (USER mode)"},
                    "Iz":          {"type": "number",  "description": "Moment of inertia about z (USER mode)"},
                },
                "required": ["id", "name", "source"],
            },
        ),
        types.Tool(
            name="section_create_composite",
            description=(
                "Define a steel plate girder + concrete slab composite I-section (钢板组合梁). "
                "Steel web and flanges defined by dimensions; concrete slab defined by effective width and thickness. "
                "Used for composite bridge superstructures."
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
                    "EsEc": {"type": "number",  "description": "Modular ratio Es/Ec (default 7.0)"},
                },
                "required": ["id", "name", "Hw", "Tw", "B1", "TF1", "B2", "TF2", "Bc", "tc"],
            },
        ),
        types.Tool(
            name="section_create_angle",
            description=(
                "Define an angle (L-shape) section for cross-frame diagonals. "
                "Parameters follow MIDAS DBUSER convention: H (leg height), B (leg width), tw (web/leg thickness), tf (flange/leg thickness). "
                "For equal-leg angles set H=B and tw=tf."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id":   {"type": "integer", "description": "Section ID"},
                    "name": {"type": "string",  "description": "Section name, e.g. 'L100x100x10'"},
                    "H":    {"type": "number",  "description": "Vertical leg height (m)"},
                    "B":    {"type": "number",  "description": "Horizontal leg width (m)"},
                    "tw":   {"type": "number",  "description": "Vertical leg thickness (m)"},
                    "tf":   {"type": "number",  "description": "Horizontal leg thickness (m)"},
                },
                "required": ["id", "name", "H", "B", "tw", "tf"],
            },
        ),
        # ---- Boundary Conditions ----
        types.Tool(
            name="boundary_support",
            description=(
                "Assign supports to nodes. "
                "Presets: 'pin' (Dx Dy Dz fixed), 'fix' (all 6 DOF), 'roller' (Dz only). "
                "Custom: 7-char string '1110000' (Dx Dy Dz Rx Ry Rz Rw, 1=fixed 0=free). "
                "For curved bridges assign supports along girder-local axes if needed."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "supports": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "node_id":    {"type": "integer", "description": "Node ID"},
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
        # ---- Groups ----
        types.Tool(
            name="group_create",
            description=(
                "Create a structure group containing nodes and/or elements. "
                "Groups are used for staged construction, selective result output, and cross-frame load distribution. "
                "Examples: 'Span-1', 'Girder-L', 'CrossFrames'."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "groups": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name":     {"type": "string",  "description": "Group name"},
                                "nodes":    {"type": "array",   "items": {"type": "integer"}, "description": "Node IDs in group"},
                                "elements": {"type": "array",   "items": {"type": "integer"}, "description": "Element IDs in group"},
                            },
                            "required": ["name"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["groups"],
            },
        ),
        # ---- Load Cases ----
        types.Tool(
            name="loadcase_create",
            description=(
                "Create static load cases. "
                "AASHTO type codes: 'DC'=structural dead, 'DW'=wearing surface/barriers, "
                "'LL'=live load, 'W'=wind, 'TU'=uniform temp, 'TG'=gradient temp, 'USER'=other."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "cases": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id":   {"type": "integer", "description": "Load case ID"},
                                "name": {"type": "string",  "description": "Load case name"},
                                "type": {"type": "string",  "description": "MIDAS type code: DC, DW, LL, W, TU, TG, USER, D, L…"},
                            },
                            "required": ["id", "name", "type"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["cases"],
            },
        ),
        # ---- Loads ----
        types.Tool(
            name="load_selfweight",
            description=(
                "Apply structural self-weight to a load case (DC). "
                "MIDAS automatically computes weight from material unit weight × section area. "
                "Default direction is -Z (gravity). Real MIDAS endpoint: /db/BODF."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "loadcase_name": {"type": "string", "description": "Load case name (must already exist)"},
                    "factor":        {"type": "number", "description": "Scale factor, default -1.0 (full gravity in -Z)"},
                    "group_name":    {"type": "string", "description": "Load group name (optional)"},
                },
                "required": ["loadcase_name"],
            },
        ),
        types.Tool(
            name="loadcomb_create",
            description=(
                "Create a load combination from existing load cases. "
                "Useful for AASHTO LRFD combinations such as 1.25DC + 1.5DW + 1.75LL."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Load combination name"},
                    "cases": {
                        "type": "array",
                        "description": "List of load cases and factors to combine.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "loadcase_name": {"type": "string", "description": "Existing load case name"},
                                "factor": {"type": "number", "description": "Factor for this load case"},
                            },
                            "required": ["loadcase_name", "factor"],
                        },
                        "minItems": 1,
                    },
                },
                "required": ["name", "cases"],
            },
        ),
        types.Tool(
            name="load_apply_nodal",
            description=(
                "Apply one or more nodal loads to a load case. "
                "Supports force and moment components at the specified node IDs."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "loadcase_name": {"type": "string", "description": "Load case name"},
                    "loads": {
                        "type": "array",
                        "description": "Nodal loads to apply",
                        "items": {
                            "type": "object",
                            "properties": {
                                "node_id": {"type": "integer", "description": "Node ID"},
                                "FX": {"type": "number", "description": "Force in global X"},
                                "FY": {"type": "number", "description": "Force in global Y"},
                                "FZ": {"type": "number", "description": "Force in global Z"},
                                "MX": {"type": "number", "description": "Moment about global X"},
                                "MY": {"type": "number", "description": "Moment about global Y"},
                                "MZ": {"type": "number", "description": "Moment about global Z"},
                            },
                            "required": ["node_id"],
                        },
                        "minItems": 1,
                    },
                },
                "required": ["loadcase_name", "loads"],
            },
        ),
        types.Tool(
            name="load_beam_distributed",
            description=(
                "Apply a distributed load along beam elements (e.g. wearing surface, barriers, wind). "
                "Can apply uniform or trapezoidal load over the full element or a partial length. "
                "Direction 'GZ' = global Z (gravity), 'GY' = global Y (wind transverse). "
                "Real MIDAS endpoint: /db/bmld."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "loadcase_name": {"type": "string", "description": "Load case name"},
                    "direction":     {"type": "string", "enum": ["GX","GY","GZ","LX","LY","LZ"], "description": "Load direction"},
                    "loads": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "element_id": {"type": "integer", "description": "Element ID"},
                                "w":          {"type": "number",  "description": "Load intensity (kN/m, negative = downward for GZ)"},
                                "w_end":      {"type": "number",  "description": "End intensity for trapezoidal load (optional, defaults to w)"},
                                "d_start":    {"type": "number",  "description": "Relative start position 0.0–1.0, default 0.0"},
                                "d_end":      {"type": "number",  "description": "Relative end position 0.0–1.0, default 1.0"},
                            },
                            "required": ["element_id", "w"],
                        },
                        "minItems": 1,
                    }
                },
                "required": ["loadcase_name", "direction", "loads"],
            },
        ),
        # ---- Analysis ----
        types.Tool(
            name="analysis_run",
            description=(
                "Run linear static analysis. "
                "Model must have nodes, elements, boundary conditions, and at least one load case. "
                "Real MIDAS endpoint: /doc/ANAL."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="analysis_get_status",
            description="Get the current analysis status from MIDAS.",
            inputSchema={"type": "object", "properties": {}},
        ),
        # ---- Results ----
        types.Tool(
            name="result_reactions",
            description="Get support reactions after analysis (forces and moments at each support node).",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="result_displacements",
            description="Get node displacements (UX, UY, UZ, RX, RY, RZ) after analysis.",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="result_forces",
            description=(
                "Get beam element internal forces after analysis: "
                "axial force (Fx), shear (Fy, Fz), torsion (Mx), bending moments (My, Mz) at element I and J ends."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="result_export",
            description="Export current analysis results as JSON or CSV text.",
            inputSchema={
                "type": "object",
                "properties": {
                    "format": {"type": "string", "enum": ["json", "csv"], "description": "Output format"},
                },
                "required": ["format"],
            },
        ),
        types.Tool(
            name="validation_run",
            description="Run a lightweight structural validation pass over the current MIDAS model and summarize issues.",
            inputSchema={"type": "object", "properties": {}},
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
            "model_info":              lambda: _model_info(conn),
            "model_create":            lambda: _model_create(conn, arguments),
            "model_open":              lambda: _model_open(conn, arguments),
            "model_save":              lambda: _model_save(conn, arguments),
            "unit_set":                lambda: _unit_set(conn, arguments),
            "node_create":             lambda: _node_create(conn, arguments),
            "element_create":          lambda: _element_create(conn, arguments),
            "geometry_span_generate":  lambda: _geometry_span_generate(conn, arguments),
            "material_create":         lambda: _material_create(conn, arguments),
            "section_create":          lambda: _section_create(conn, arguments),
            "section_create_composite": lambda: _section_create_composite(conn, arguments),
            "section_create_angle":    lambda: _section_create_angle(conn, arguments),
            "boundary_support":        lambda: _boundary_support(conn, arguments),
            "group_create":            lambda: _group_create(conn, arguments),
            "loadcase_create":         lambda: _loadcase_create(conn, arguments),
            "load_selfweight":         lambda: _load_selfweight(conn, arguments),
            "loadcomb_create":         lambda: _loadcomb_create(conn, arguments),
            "load_apply_nodal":        lambda: _load_apply_nodal(conn, arguments),
            "load_beam_distributed":   lambda: _load_beam_distributed(conn, arguments),
            "analysis_run":            lambda: _analysis_run(conn),
            "analysis_get_status":     lambda: _analysis_get_status(conn),
            "result_reactions":        lambda: _result_reactions(conn),
            "result_displacements":    lambda: _result_displacements(conn),
            "result_forces":           lambda: _result_forces(conn),
            "result_export":           lambda: _result_export(conn, arguments),
            "validation_run":          lambda: _validation_run(conn),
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

async def _model_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    payload = {
        "name": args.get("name", "Untitled Model"),
        "unit": args.get("unit", {"length": "m", "force": "kN"}),
    }
    resp = conn.post("/model/new", data=payload)
    info = resp.get("data", {}).get("info", {})
    text = f"Created model '{info.get('name', payload['name'])}'"
    if info.get("unit"):
        text += f" (unit={info['unit']})"
    return [types.TextContent(type="text", text=text)]


async def _model_open(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    path = args["path"]
    resp = conn.post("/model/open", data={"path": path})
    info = resp.get("data", {}).get("info", {})
    text = f"Opened model '{path}'"
    if info.get("name"):
        text += f" -> {info['name']}"
    return [types.TextContent(type="text", text=text)]


async def _model_save(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    path = args["path"]
    resp = conn.post("/model/save", data={"path": path})
    message = resp.get("data", {}).get("message", f"Model saved to {path}")
    if "saved" not in message.lower():
        message = f"Model saved to {path}"
    return [types.TextContent(type="text", text=message)]


async def _model_info(conn: MidasConnection) -> list[types.TextContent]:
    info = conn.get_model_info()
    node_resp = conn.get("/db/NODE")
    elem_resp = conn.get("/db/ELEM")
    matl_resp = conn.get("/db/MATL")
    sect_resp = conn.get("/db/SECT")

    def count(resp: dict) -> int:
        d = resp.get("data", {})
        return len(d) if isinstance(d, dict) else 0

    lines = [
        f"Model:    {info.get('name', 'Unknown')}",
        f"Version:  {info.get('version', '?')}",
        f"Units:    length={info.get('unit', {}).get('length', '?')}, force={info.get('unit', {}).get('force', '?')}",
        f"Nodes:    {count(node_resp)}",
        f"Elements: {count(elem_resp)}",
        f"Materials:{count(matl_resp)}",
        f"Sections: {count(sect_resp)}",
        f"Mode:     {'Mock (dev)' if conn.config.mock_mode else 'Real MIDAS'}",
    ]
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _unit_set(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    length = args["length"]
    force  = args["force"]
    conn.put("/db/UNIT", data={"Assign": {"1": {
        "LENGTH": length,
        "FORCE":  force,
        "HEAT":   "CAL",
        "TEMPER": "C",
    }}})
    return [types.TextContent(type="text", text=f"Units set: length={length}, force={force}")]


async def _node_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    nodes = args["nodes"]
    assign = {str(n["id"]): {"X": n["x"], "Y": n["y"], "Z": n["z"]} for n in nodes}
    conn.put("/db/NODE", data={"Assign": assign})
    lines = [f"Created {len(nodes)} node(s):"]
    for n in nodes[:10]:
        lines.append(f"  Node {n['id']}: ({n['x']:.4f}, {n['y']:.4f}, {n['z']:.4f})")
    if len(nodes) > 10:
        lines.append(f"  ... and {len(nodes)-10} more")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _element_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    elements = args["elements"]
    assign = {}
    for e in elements:
        assign[str(e["id"])] = {
            "TYPE":  e["type"],
            "MATL":  e["material"],
            "SECT":  e["section"],
            "NODE":  [e["node_i"], e["node_j"]],
            "ANGLE": e.get("angle", 0),
        }
    conn.put("/db/ELEM", data={"Assign": assign})
    lines = [f"Created {len(elements)} element(s):"]
    for e in elements[:10]:
        lines.append(f"  Elem {e['id']}: {e['type']} N{e['node_i']}→N{e['node_j']} (matl={e['material']}, sect={e['section']})")
    if len(elements) > 10:
        lines.append(f"  ... and {len(elements)-10} more")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _geometry_span_generate(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Generate nodes + beam elements for one bridge span along a straight or curved alignment.

    Horizontal curve formulas (left curve, initial bearing β):
      center C = (x0 - R·sin β,  y0 + R·cos β)
      at arc s (deflection α = s/R):
        centerline: x = x0 - R·sin β + R·sin(β+α)
                    y = y0 + R·cos β - R·cos(β+α)
        girder at lateral offset d (positive=left/inner):
          x = x0 - R·sin β + (R-d)·sin(β+α)
          y = y0 + R·cos β - (R-d)·cos(β+α)
    Right curve: α accumulates clockwise, bearing decreases.
    """
    span_length     = args["span_length"]
    max_spacing     = args.get("element_spacing", 2.0)
    material_id     = args["material_id"]
    section_id      = args["section_id"]
    start_node_id   = args.get("start_node_id", 1)
    start_elem_id   = args.get("start_element_id", 1)
    girder_offsets  = args.get("girder_offsets", [0.0])
    alignment       = args.get("alignment", {"type": "straight"})

    # Divide span into equal segments no longer than max_spacing
    n_elem_per_girder = math.ceil(span_length / max_spacing)
    actual_spacing    = span_length / n_elem_per_girder
    arc_positions     = [i * actual_spacing for i in range(n_elem_per_girder + 1)]

    align_type  = alignment.get("type", "straight")
    x0          = alignment.get("start_x", 0.0)
    y0          = alignment.get("start_y", 0.0)
    z0          = alignment.get("start_z", 0.0)
    beta        = math.radians(alignment.get("start_bearing", 0.0))  # initial bearing in rad

    def point_at(s: float, d: float) -> tuple[float, float, float]:
        """Compute (X, Y, Z) at arc length s with lateral offset d (positive = left)."""
        if align_type == "straight":
            cx = x0 + s * math.cos(beta)
            cy = y0 + s * math.sin(beta)
            # left normal: (-sin β, cos β)
            return (
                round(cx - d * math.sin(beta), 6),
                round(cy + d * math.cos(beta), 6),
                z0,
            )
        else:
            R   = alignment["radius"]
            direction = alignment.get("direction", "left")
            alpha = s / R  # deflection angle

            if direction == "left":
                # bearing increases by alpha
                bearing_at_s = beta + alpha
                eff_R = R - d  # inner girder (d>0) on tighter radius
                px = x0 - R * math.sin(beta) + eff_R * math.sin(bearing_at_s)
                py = y0 + R * math.cos(beta) - eff_R * math.cos(bearing_at_s)
            else:
                # right curve: bearing decreases by alpha
                bearing_at_s = beta - alpha
                eff_R = R + d  # positive d = left = outer for right curve → larger radius
                px = x0 + R * math.sin(beta) - eff_R * math.sin(bearing_at_s)
                py = y0 - R * math.cos(beta) + eff_R * math.cos(bearing_at_s)

            return (round(px, 6), round(py, 6), z0)

    # Build node list: iterate girders × arc positions
    all_nodes: list[dict] = []
    node_map: list[list[int]] = []  # [girder_idx][pos_idx] = node_id
    nid = start_node_id

    for d in girder_offsets:
        girder_nodes: list[int] = []
        for s in arc_positions:
            x, y, z = point_at(s, d)
            all_nodes.append({"id": nid, "x": x, "y": y, "z": z})
            girder_nodes.append(nid)
            nid += 1
        node_map.append(girder_nodes)

    # Build element list: connect consecutive nodes along each girder
    all_elements: list[dict] = []
    eid = start_elem_id
    for girder_nodes in node_map:
        for i in range(len(girder_nodes) - 1):
            all_elements.append({
                "id":       eid,
                "type":     "BEAM",
                "node_i":   girder_nodes[i],
                "node_j":   girder_nodes[i + 1],
                "material": material_id,
                "section":  section_id,
            })
            eid += 1

    # Push to MIDAS
    await _node_create(conn, {"nodes": all_nodes})
    await _element_create(conn, {"elements": all_elements})

    n_girders   = len(girder_offsets)
    n_nodes     = len(all_nodes)
    n_elems     = len(all_elements)
    next_node   = start_node_id + n_nodes
    next_elem   = start_elem_id + n_elems

    summary = [
        f"Span geometry generated:",
        f"  Alignment:        {align_type}" + (
            f" (R={alignment.get('radius')} m, {alignment.get('direction','left')} curve)"
            if align_type == "curve" else ""
        ),
        f"  Span length:      {span_length} m",
        f"  Element spacing:  {actual_spacing:.4f} m  ({n_elem_per_girder} elements/girder)",
        f"  Girders:          {n_girders}  offsets={girder_offsets}",
        f"  Nodes created:    {n_nodes}  (IDs {start_node_id}–{next_node-1})",
        f"  Elements created: {n_elems}  (IDs {start_elem_id}–{next_elem-1})",
        f"  Next node ID:     {next_node}",
        f"  Next element ID:  {next_elem}",
    ]
    return [types.TextContent(type="text", text="\n".join(summary))]


async def _material_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    mtype = args["type"]
    data: dict[str, Any] = {
        "NAME": args["name"],
        "TYPE": mtype,
    }
    # Default physical properties by material type
    defaults: dict[str, Any] = {}
    if mtype == "STEEL":
        defaults = {"ELAST": 206000, "POISN": 0.3, "UNITW": 78.5}
    elif mtype == "CONC":
        defaults = {"ELAST": 32500,  "POISN": 0.2, "UNITW": 25.0}

    data.update(defaults)

    # User-provided overrides
    if "E" in args:
        data["ELAST"] = args["E"]
    if "nu" in args:
        data["POISN"] = args["nu"]
    if "unitw" in args:
        data["UNITW"] = args["unitw"]
    if "standard" in args:
        data["STANDARD"] = args["standard"]
    if "grade" in args:
        data["DB"] = args["grade"]

    conn.put("/db/MATL", data={"Assign": {str(args["id"]): data}})
    return [types.TextContent(
        type="text",
        text=(
            f"Created material {args['id']}: {args['name']} ({mtype})\n"
            f"  E={data.get('ELAST')} MPa, nu={data.get('POISN')}, unitw={data.get('UNITW')} kN/m³"
        ),
    )]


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
    """Steel plate girder + concrete slab composite I-section. SDK: _SS_COMP_STEEL_I_TYPE1."""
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
            "MATL_ELAST":        EsEc,
            "MATL_DENS":         1.0,
            "MATL_POIS_S":       0,
            "MATL_POIS_C":       0,
            "MATL_THERMAL":      0,
            "USE_MULTI_ELAST":   False,
            "LONGTERM_ESEC":     0,
            "SHRINK_ESEC":       0,
            "USE_SHEAR_DEFORM":  True,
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
            f"  Web: {args['Hw']} × {args['Tw']} m\n"
            f"  Top flange: {args['B1']} × {args['TF1']} m\n"
            f"  Bottom flange: {args['B2']} × {args['TF2']} m\n"
            f"  Slab: width={args['Bc']} m, t={args['tc']} m, haunch={args.get('Hh',0)} m\n"
            f"  Modular ratio Es/Ec={EsEc}"
        ),
    )]


async def _section_create_angle(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """L-angle section for cross-frame diagonals. SDK: _SS_DBUSER with SHAPE='L'.
    vSIZE = [H, B, tw, tf] — vertical leg height, horiz leg width, leg thicknesses.
    """
    data: dict[str, Any] = {
        "SECTTYPE": "DBUSER",
        "SECT_NAME": args["name"],
        "SECT_BEFORE": {
            "SHAPE": "L",
            "DATATYPE": 2,
            "SECT_I": {
                "vSIZE": [args["H"], args["B"], args["tw"], args["tf"]],
            },
            "USE_SHEAR_DEFORM":  True,
            "USE_WARPING_EFFECT": False,
        },
    }
    conn.put("/db/SECT", data={"Assign": {str(args["id"]): data}})
    return [types.TextContent(
        type="text",
        text=(
            f"Created angle section {args['id']}: {args['name']}\n"
            f"  L {args['H']*1000:.0f}×{args['B']*1000:.0f}×{args['tw']*1000:.0f} mm"
        ),
    )]


async def _boundary_support(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    supports = args["supports"]
    assign = {}
    for idx, s in enumerate(supports, start=1):
        c = s["constraint"]
        if c == "pin":    c = "1110000"
        elif c == "fix":  c = "1111111"
        elif c == "roller": c = "0010000"
        if len(c) < 7:
            c = c + "0" * (7 - len(c))
        assign[str(s["node_id"])] = {
            "ITEMS": [{"ID": idx, "CONSTRAINT": c[:7], "GROUP_NAME": ""}]
        }
    conn.put("/db/cons", data={"Assign": assign})
    lines = [f"Assigned supports to {len(supports)} node(s):"]
    for s in supports:
        lines.append(f"  Node {s['node_id']}: {s['constraint']}")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _group_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Structure groups. SDK: Group.Structure → PUT /db/GRUP."""
    groups = args["groups"]
    assign = {}
    for idx, g in enumerate(groups, start=1):
        assign[str(idx)] = {
            "NAME":   g["name"],
            "P_TYPE": 0,
            "N_LIST": g.get("nodes", []),
            "E_LIST": g.get("elements", []),
        }
    conn.put("/db/GRUP", data={"Assign": assign})
    lines = [f"Created {len(groups)} group(s):"]
    for g in groups:
        n = len(g.get("nodes", []))
        e = len(g.get("elements", []))
        lines.append(f"  '{g['name']}': {n} nodes, {e} elements")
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
    """Self-weight. Real MIDAS endpoint: /db/BODF  (Body Force).
    FV = [Fx, Fy, Fz] direction vector; factor applied in Z.
    """
    lcname = args["loadcase_name"]
    factor = args.get("factor", -1.0)
    group  = args.get("group_name", "")
    conn.put("/db/BODF", data={"Assign": {"1": {
        "LCNAME":     lcname,
        "GROUP_NAME": group,
        "FV":         [0, 0, factor],
    }}})
    return [types.TextContent(
        type="text",
        text=f"Applied self-weight (GZ factor={factor}) to load case '{lcname}'",
    )]


async def _loadcomb_create(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Create a load combination from existing load cases."""
    combo_name = args["name"]
    cases = args["cases"]
    assign = {
        str(len(cases) + 1): {
            "NAME": combo_name,
            "TYPE": "GEN",
            "CASES": [
                {"LCNAME": case["loadcase_name"], "FACTOR": case["factor"]}
                for case in cases
            ],
        }
    }
    conn.put("/db/LCOM-GEN", data={"Assign": assign})
    return [types.TextContent(
        type="text",
        text=f"Created load combination '{combo_name}' with {len(cases)} case(s)",
    )]


async def _load_apply_nodal(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Apply nodal loads to a load case."""
    lcname = args["loadcase_name"]
    loads = args["loads"]
    assign = {}
    for idx, load in enumerate(loads, start=1):
        assign[str(idx)] = {
            "LCNAME": lcname,
            "NODE": load["node_id"],
            "FX": load.get("FX", 0.0),
            "FY": load.get("FY", 0.0),
            "FZ": load.get("FZ", 0.0),
            "MX": load.get("MX", 0.0),
            "MY": load.get("MY", 0.0),
            "MZ": load.get("MZ", 0.0),
        }
    conn.put("/db/CNLD", data={"Assign": assign})
    lines = [f"Applied nodal load(s) to load case '{lcname}':"]
    for load in loads[:10]:
        lines.append(
            f"  Node {load['node_id']}: FX={load.get('FX',0)} FY={load.get('FY',0)} FZ={load.get('FZ',0)}"
        )
    if len(loads) > 10:
        lines.append(f"  ... and {len(loads)-10} more")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _load_beam_distributed(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Distributed load on beam elements. Real MIDAS endpoint: /db/bmld.
    TYPE=UNILOAD for uniform/trapezoidal; D=[rel_start, rel_end]; P=[w_start, w_end].
    """
    lcname    = args["loadcase_name"]
    direction = args["direction"]
    loads     = args["loads"]
    assign    = {}
    for idx, ld in enumerate(loads, start=1):
        d_start = ld.get("d_start", 0.0)
        d_end   = ld.get("d_end",   1.0)
        w_start = ld["w"]
        w_end   = ld.get("w_end", w_start)
        assign[str(idx)] = {
            "ELEMENT":        ld["element_id"],
            "LCNAME":         lcname,
            "LDGR":           "",
            "CMD":            "BLOAD",
            "TYPE":           "UNILOAD",
            "DIRECTION":      direction,
            "D":              [d_start, d_end],
            "P":              [w_start, w_end],
            "USE_ECCEN":      False,
            "USE_PROJECTION": False,
        }
    conn.put("/db/bmld", data={"Assign": assign})
    lines = [f"Applied distributed loads to {len(loads)} element(s) (LC='{lcname}', dir={direction}):"]
    for ld in loads[:10]:
        w_end = ld.get("w_end", ld["w"])
        if ld["w"] == w_end:
            lines.append(f"  Elem {ld['element_id']}: {ld['w']} kN/m uniform")
        else:
            lines.append(f"  Elem {ld['element_id']}: {ld['w']}→{w_end} kN/m trapezoidal")
    if len(loads) > 10:
        lines.append(f"  ... and {len(loads)-10} more")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _analysis_run(conn: MidasConnection) -> list[types.TextContent]:
    resp = conn.post("/analysis/run")
    data = resp.get("data", {})
    status   = data.get("status", "unknown")
    warnings = data.get("warnings", 0)
    errors   = data.get("errors", 0)
    msg      = data.get("message", "")
    text = f"Analysis {status}\n  Warnings: {warnings}\n  Errors: {errors}\n  {msg}"
    return [types.TextContent(type="text", text=text)]


async def _analysis_get_status(conn: MidasConnection) -> list[types.TextContent]:
    resp = conn.get("/analysis/status")
    status = resp.get("data", {}).get("status", "unknown")
    return [types.TextContent(type="text", text=f"Analysis Status: {status}")]


async def _result_reactions(conn: MidasConnection) -> list[types.TextContent]:
    resp  = conn.get("/post/reactions")
    data  = resp.get("data", {})
    nodes = data.get("NODE", {})
    if not nodes:
        return [types.TextContent(type="text", text="No reaction data. Run analysis first.")]
    lines = ["Support Reactions (kN / kN·m):"]
    for nid, r in nodes.items():
        lines.append(
            f"  Node {nid}: FX={r.get('FX',0):8.3f}  FY={r.get('FY',0):8.3f}  FZ={r.get('FZ',0):8.3f}"
            f"  MX={r.get('MX',0):8.3f}  MY={r.get('MY',0):8.3f}  MZ={r.get('MZ',0):8.3f}"
        )
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _result_displacements(conn: MidasConnection) -> list[types.TextContent]:
    resp  = conn.get("/post/displacements")
    data  = resp.get("data", {})
    nodes = data.get("NODE", {})
    if not nodes:
        return [types.TextContent(type="text", text="No displacement data. Run analysis first.")]
    lines = ["Node Displacements (m / rad):"]
    for nid, d in nodes.items():
        lines.append(
            f"  Node {nid}: UX={d.get('UX',0):10.6f}  UY={d.get('UY',0):10.6f}  UZ={d.get('UZ',0):10.6f}"
        )
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _result_forces(conn: MidasConnection) -> list[types.TextContent]:
    resp  = conn.get("/post/forces")
    data  = resp.get("data", {})
    elems = data.get("ELEM", {})
    if not elems:
        return [types.TextContent(type="text", text="No force data. Run analysis first.")]
    lines = ["Element Internal Forces (kN / kN·m):"]
    lines.append(f"  {'Elem':>5}  {'End':>3}  {'Fx':>9}  {'Fy':>9}  {'Fz':>9}  {'Mx':>9}  {'My':>9}  {'Mz':>9}")
    for eid, ef in elems.items():
        for end_label, end_key in [("I", "I"), ("J", "J")]:
            r = ef.get(end_key, {})
            lines.append(
                f"  {eid:>5}  {end_label:>3}"
                f"  {r.get('FX',0):9.3f}  {r.get('FY',0):9.3f}  {r.get('FZ',0):9.3f}"
                f"  {r.get('MX',0):9.3f}  {r.get('MY',0):9.3f}  {r.get('MZ',0):9.3f}"
            )
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _result_export(conn: MidasConnection, args: dict) -> list[types.TextContent]:
    """Export analysis results to JSON or CSV text."""
    fmt = args.get("format", "json").lower()
    reactions = conn.get("/post/reactions")
    displacements = conn.get("/post/displacements")
    forces = conn.get("/post/forces")

    payload = {
        "status": "success",
        "results": {
            "reactions": reactions.get("data", {}),
            "displacements": displacements.get("data", {}),
            "forces": forces.get("data", {}),
        },
    }

    if fmt == "json":
        return [types.TextContent(type="text", text=json.dumps(payload, indent=2))]

    lines = ["type,node,component,value"]
    for section_name, section_data in payload["results"].items():
        if not isinstance(section_data, dict):
            continue
        for key, values in section_data.items():
            if isinstance(values, dict):
                for subkey, subvalue in values.items():
                    if isinstance(subvalue, dict):
                        for subsubkey, number in subvalue.items():
                            lines.append(f"{section_name},{key},{subsubkey},{number}")
                    else:
                        lines.append(f"{section_name},{key},{subkey},{subvalue}")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _validation_run(conn: MidasConnection) -> list[types.TextContent]:
    """Run lightweight model validation checks."""
    node_resp = conn.get("/db/NODE")
    elem_resp = conn.get("/db/ELEM")
    cons_resp = conn.get("/db/cons")
    loadcase_resp = conn.get("/db/STLD")

    nodes = node_resp.get("data", {})
    elems = elem_resp.get("data", {})
    supports = cons_resp.get("data", {})
    loadcases = loadcase_resp.get("data", {})

    issues: list[str] = []
    warnings: list[str] = []

    if not nodes:
        issues.append("Model has no nodes.")
    if not elems:
        issues.append("Model has no elements.")
    if not supports:
        warnings.append("No supports/boundary conditions defined.")
    if not loadcases:
        warnings.append("No load cases defined.")

    text_lines = ["Validation Summary:"]
    if issues:
        text_lines.append("  Errors:")
        for issue in issues:
            text_lines.append(f"    - {issue}")
    else:
        text_lines.append("  Errors: none")

    if warnings:
        text_lines.append("  Warnings:")
        for warning in warnings:
            text_lines.append(f"    - {warning}")
    else:
        text_lines.append("  Warnings: none")

    text_lines.append(f"  Nodes: {len(nodes)} | Elements: {len(elems)} | Supports: {len(supports)} | Load cases: {len(loadcases)}")
    return [types.TextContent(type="text", text="\n".join(text_lines))]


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
