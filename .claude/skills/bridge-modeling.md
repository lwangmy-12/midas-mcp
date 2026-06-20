# Bridge Modeling Skill

Use this skill when the user wants to create a bridge structural model in MIDAS Civil NX.

## Trigger phrases
- "create a bridge model"
- "model a bridge"
- "build a beam bridge"
- "建桥" / "建立桥梁模型"

## Workflow

When the user describes a bridge, collect the following before calling any tools:

1. **Span length** — total or per-span (m or ft)
2. **Number of spans** — default 1
3. **Alignment** — straight line, or horizontal curve (radius R in m, direction left/right)
4. **Cross-section** — steel W-shape or concrete box; ask for designation if not given
5. **Number of girders** — default 1 (spine model); for grillage provide spacing
6. **Material** — steel (A992/Q355C) or concrete (C30/C50)
7. **Boundary conditions** — pinned at one end, roller at other (simply supported) unless user says otherwise
8. **Load** — self-weight only unless user specifies live load

## CRITICAL: Always use geometry_span_generate for spans

**NEVER call `node_create` with only 2 nodes (endpoints) for a span.**

Use `geometry_span_generate` for every span. It:
- Divides the span into equal elements (≤ `element_spacing`, default 2.0 m)
- Computes node coordinates along straight or curved alignment
- Creates all nodes and BEAM elements in one call
- Returns next available node/element IDs for chaining

## Tool call sequence

```
Step 1 — Units
  unit_set  length="M"  force="KN"

Step 2 — Materials
  material_create  id=1  name="Q355C"  type="STEEL"

Step 3 — Sections
  section_create  id=1  name="W16x67"  source="DB"  shape="H"  standard="AISC"  designation="W16x67"

Step 4 — Geometry  (one call per span)
  geometry_span_generate
      span_length=15
      element_spacing=2.0
      material_id=1
      section_id=1
      start_node_id=1
      start_element_id=1
      girder_offsets=[0]          ← centerline spine model
      alignment={type:"straight"} ← or {type:"curve", radius:800, direction:"left"}

  → Returns: next_node_id and next_element_id

Step 5 — Boundary conditions (use start/end node IDs from Step 4)
  boundary_support  supports=[
      {node_id:1,  constraint:"pin"},
      {node_id:N,  constraint:"roller"},   ← N = last node (start_node_id + n_nodes - 1)
  ]

Step 6 — Load cases
  loadcase_create  cases=[{id:1, name:"DC", type:"DC"}]

Step 7 — Self-weight
  load_selfweight  loadcase_name="DC"  factor=-1.0

Step 8 — Analysis
  analysis_run

Step 9 — Results
  result_reactions
  result_displacements
```

## Node ID calculation

For a single girder span of length L with element_spacing=2.0 m:
- Number of elements = ceil(L / 2.0)
- Number of nodes = ceil(L / 2.0) + 1
- Last node ID = start_node_id + number_of_nodes - 1
- Example: L=15 m → 8 elements, 9 nodes, IDs 1–9

## Multi-span chaining

Call `geometry_span_generate` once per span, passing:
- `start_node_id` = previous span's `next_node_id` (but share the pier node!)
- `start_x/y` = previous span's end position
- `start_bearing` = updated bearing (for curved alignment)

For a left curve after span L at bearing β:
  `next_bearing = β + L/R × (180/π)` degrees
  `x_end = x0 - R·sin(β) + R·sin(β + L/R)`
  `y_end = y0 + R·cos(β) - R·cos(β + L/R)`

## Unit note

Default units are SI (m, kN). If user says "feet" or "kips", set units explicitly with unit_set.

## After analysis

Report:
- Sum of vertical reactions = total model weight (equilibrium check)
- Mid-span displacement (mm); compare to L/400 serviceability limit
- Note whether results look reasonable for the span/load
