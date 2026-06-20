# Steel Composite Bridge Superstructure Skill

Use this skill when the user wants to model the superstructure of a straight or curved steel composite girder bridge (钢板组合梁桥上部结构).

## Trigger phrases
- "model a steel composite bridge"
- "create a composite girder bridge"
- "steel plate girder bridge"
- "钢板组合梁" / "组合梁桥" / "建桥上部结构"
- "建20m的梁" / "建一跨" / "build a span"

## Bridge type scope

This skill covers **single-span or multi-span** straight or horizontally curved bridges with:
- **Steel plate girder** (welded I-girder) composite with a **concrete deck slab**
- **Grillage model**: 3 girder lines connected by cross-frames
- MIDAS `SECTTYPE=COMPOSITE, SHAPE=I` section for girders
- MIDAS `SECTTYPE=DBUSER, SHAPE=L` angle section for cross-frame diagonals

---

## CRITICAL: Geometry generation rule

**NEVER call `node_create` with only two endpoint nodes for a span.**

Always use `geometry_span_generate` to produce nodes and elements for each span.
This tool:
1. Checks if the span is on a straight or curved alignment
2. Divides the span into equal segments (≤ `element_spacing`, default 2.0 m)
3. Computes node coordinates at each point (straight or arc formula)
4. For curved bridges, applies the correct radius for each girder offset
5. Creates all nodes and BEAM elements in one call

---

## Information to collect from user

| Parameter | Default / example |
|-----------|-------------------|
| Span length(s) | e.g. [20, 20, 20, 30, 30] m for 5 spans |
| Alignment | Straight, or curve radius R (m) + direction (left/right) |
| Element spacing | 2.0 m (≤ 2 m per MIDAS best practice) |
| Number of girders | 3 |
| Girder spacing | 8 m → offsets [-8, 0, 8] |
| Web height Hw | ~1.5 m (for 20 m span) / ~2.0 m (for 30 m span) |
| Web thickness Tw | 0.016 m |
| Top flange B1 × TF1 | 0.4 × 0.02 m |
| Bottom flange B2 × TF2 | 0.5 × 0.025 m |
| Effective slab width Bc | 2.5 m per girder |
| Slab thickness tc | 0.25 m |
| Steel grade | Q355C (E=206000, unitw=78.5) |
| Concrete grade | C50 (E=34500, nu=0.2, unitw=25) |
| Boundary conditions | pin at abutments; pin/roller at pier tops |
| Load cases | DC (self-weight) + DW (wearing surface) + LL (AASHTO HL-93) |

---

## Tool call sequence (single span, 3-girder grillage)

```
Step 0 — Units (always first)
  unit_set  length="M"  force="KN"

Step 1 — Materials
  material_create  id=1  name="Q355C"   type="STEEL"   E=206000  unitw=78.5
  material_create  id=2  name="C50"     type="CONC"    E=34500   nu=0.2  unitw=25

Step 2 — Sections
  section_create_composite  id=1  name="G-20m"
      Hw=1.5  Tw=0.016  B1=0.4  TF1=0.02  B2=0.5  TF2=0.025
      Bc=2.5  tc=0.25  Hh=0  EsEc=7.0
  section_create_angle  id=2  name="L100x100x10"
      H=0.1  B=0.1  tw=0.01  tf=0.01

Step 3 — Geometry: use geometry_span_generate (NOT manual node_create)
  
  For a STRAIGHT 20 m span, 3 girders at ±8 m:
  geometry_span_generate
      span_length=20
      element_spacing=2.0
      material_id=1
      section_id=1
      start_node_id=1
      start_element_id=1
      girder_offsets=[-8, 0, 8]
      alignment={type: "straight", start_x: 0, start_y: 0, start_z: 0, start_bearing: 0}

  For a CURVED span (e.g. R=800 m, left curve):
  geometry_span_generate
      span_length=20
      element_spacing=2.0
      material_id=1
      section_id=1
      start_node_id=1
      start_element_id=1
      girder_offsets=[-8, 0, 8]
      alignment={type: "curve", radius: 800, direction: "left",
                 start_x: 0, start_y: 0, start_z: 0, start_bearing: 0}

  → Returns: next_node_id and next_element_id to use for subsequent spans/features

Step 4 — Cross-frames at mid-span
  Cross-frame positions are at 10 m from start (for 20 m span).
  For a 3-girder model, each cross-frame connects left–center–right girder nodes
  at that position. Use element_create with type="TRUSS" for diagonals.
  (Use next_node_id / next_element_id from Step 3 for continuation)

Step 5 — Boundary conditions
  Assign supports at start and end nodes of each girder.
  For abutments: left end → pin (1110000); right end → roller (0010000)
  boundary_support  supports=[
      {node_id: <start of girder L>, constraint: "pin"},
      {node_id: <start of girder C>, constraint: "pin"},
      {node_id: <start of girder R>, constraint: "pin"},
      {node_id: <end of girder L>,   constraint: "roller"},
      {node_id: <end of girder C>,   constraint: "roller"},
      {node_id: <end of girder R>,   constraint: "roller"},
  ]

Step 6 — Load cases
  loadcase_create  cases=[
      {id:1, name:"DC", type:"DC"},
      {id:2, name:"DW", type:"DW"},
  ]

Step 7 — Loads
  load_selfweight  loadcase_name="DC"  factor=-1.0

Step 8 — Analysis
  analysis_run

Step 9 — Results
  result_reactions
  result_displacements
  result_forces
```

---

## Multi-span workflow

For spans [L1, L2, L3, ...], call `geometry_span_generate` once per span.
Pass `start_node_id` and `start_element_id` from the previous span's "next" values.
Pass `start_x`, `start_y`, `start_bearing` from the end of the previous span.

For a left horizontal curve with R=800 m, the end bearing after arc L is:
  `start_bearing_next = start_bearing + L/R * (180/π)` degrees

End position on curved alignment (left curve):
  `x_end = x0 - R·sin(β) + R·sin(β + L/R)`
  `y_end = y0 + R·cos(β) - R·cos(β + L/R)`

---

## Curved geometry formula (for reference)

**Left curve** (center to the left of travel):
- Node at arc s, lateral offset d (positive=left/inner), bearing β (rad):
  ```
  α = s / R  (deflection angle in radians)
  x = x0 - R·sin(β) + (R-d)·sin(β+α)
  y = y0 + R·cos(β) - (R-d)·cos(β+α)
  ```

**Right curve** (center to the right):
  ```
  α = s / R
  x = x0 + R·sin(β) - (R+d)·sin(β-α)
  y = y0 - R·cos(β) + (R+d)·cos(β-α)
  ```

(These formulas are implemented inside `geometry_span_generate`; you do not need to compute them manually.)

---

## Typical section dimensions (reference)

| Span (m) | Hw (m) | B-flange (m) | Slab t (m) |
|----------|--------|--------------|------------|
| 20       | 1.2–1.5 | 0.35–0.45   | 0.22–0.25 |
| 30       | 1.5–1.8 | 0.40–0.50   | 0.25–0.30 |
| 40–60    | 1.8–2.2 | 0.45–0.55   | 0.25–0.30 |

---

## Notes

- `geometry_span_generate` creates girder elements only; add cross-frame elements separately with `element_create`.
- Material ID on elements should be the **steel** material (composite section carries concrete properties internally via EsEc).
- Cross-frame diagonal = TRUSS element with angle section; chord = BEAM element.
- This skill does NOT model stud connectors, staged construction, or creep/shrinkage (Phase 5+ features).
