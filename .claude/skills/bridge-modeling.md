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
3. **Cross-section** — steel W-shape or concrete box; ask for designation if not given
4. **Material** — steel (A992) or concrete (C30)
5. **Boundary conditions** — pinned at one end, roller at other (simply supported) unless user says otherwise
6. **Load** — self-weight only unless user specifies live load

## Tool call sequence

```
1. material_create  — define material (STEEL or CONC)
2. section_create   — define cross-section (DB standard or USER custom)
3. node_create      — create nodes at span endpoints (and intermediate points if multiple spans)
4. element_create   — BEAM elements connecting the nodes
5. boundary_support — pin at node 1, roller at last node
6. loadcase_create  — create "Dead" load case (type "D")
7. load_selfweight  — apply self-weight (GZ = -1.0) to "Dead" case
8. analysis_run     — run linear static analysis
9. result_reactions / result_displacements — retrieve results
```

## Example: 15 m simply-supported steel beam (W16x67, A992)

```
node 1: (0,0,0)   node 2: (15,0,0)
element 1: BEAM node1→node2, matl=1, sect=1
support node1: pin (1110000)
support node2: roller (0010000)
loadcase "Dead" type D
selfweight GZ=-1.0
```

## Unit note
Default units are SI (m, kN). If user says "feet" or "kips", state the units explicitly in every node coordinate.

## After analysis
Report:
- Max reaction at supports (kN or kips)
- Mid-span displacement (mm or in)
- Note whether results look reasonable for the span/load
